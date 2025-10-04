from fastapi import APIRouter, UploadFile, File, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from services.cartographer import PaperImporter
from services.librarian import BibTeXGenerator, CitationManager
from services.research_core import ResearchCoreService
import os
import json
import shutil
import uuid
from datetime import datetime
import tempfile
import asyncio

router = APIRouter()
paper_importer = PaperImporter()
bibtex_generator = BibTeXGenerator()
# Ensure the references.bib file exists
bib_file_path = os.path.join(os.getenv("RESEARCH_DATA_DIR", "."), "references.bib")
citation_manager = CitationManager(bib_file_path=bib_file_path)

# Initialize the new Research Core Service
research_core_service = ResearchCoreService()

# Use a simple JSON file for persistence of metadata
DB_FILE = os.path.join(os.getenv("RESEARCH_DATA_DIR", "."), "library.json")

def load_library_from_disk():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, 'r') as f:
            return json.load(f)
    return []

def save_library_to_disk(library_data):
    with open(DB_FILE, 'w') as f:
        json.dump(library_data, f, indent=4)

class SearchRequest(BaseModel):
    query: str
    max_results: int = 10

class PaperImportRequest(BaseModel):
    paper_data: dict
    download_pdf: bool = True

class ChatRequest(BaseModel):
    paper_id: str
    question: str

class ResearchChatRequest(BaseModel):
    question: str
    paper_ids: list[str]

class DeleteRequest(BaseModel):
    paper_id: str

@router.post("/search")
async def search_papers(request: SearchRequest):
    try:
        papers = paper_importer.search_papers(request.query, request.max_results)
        return {"success": True, "papers": papers}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")

@router.post("/import-paper")
async def import_paper(request: PaperImportRequest):
    research_library = load_library_from_disk()
    try:
        paper_id = str(uuid.uuid4())
        paper_data = request.paper_data
        
        if request.download_pdf and paper_data.get('pdf_url'):
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_pdf:
                pdf_path = tmp_pdf.name
                downloaded = paper_importer.download_paper(paper_data, pdf_path)
                if downloaded:
                    persistent_pdf_path = os.path.join(os.getenv("RESEARCH_DATA_DIR", "."), f"{paper_id}.pdf")
                    shutil.copy(pdf_path, persistent_pdf_path)
                    
                    # --- NEW: Process and embed the PDF ---
                    research_core_service.process_and_embed_pdf(paper_id, persistent_pdf_path)
            os.unlink(pdf_path)

        bibtex = bibtex_generator.generate_bibtex(paper_data)
        citation_manager.add_citation(bibtex)
        
        library_entry = {
            "id": paper_id,
            "metadata": paper_data,
            "bibtex": bibtex,
            "added_date": datetime.now().isoformat()
        }
        
        research_library.append(library_entry)
        save_library_to_disk(research_library)
        
        return {"success": True, "paper_id": paper_id, "bibtex": bibtex}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Import failed: {str(e)}")

@router.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):
    research_library = load_library_from_disk()
    try:
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are allowed")
        
        paper_id = str(uuid.uuid4())
        pdf_path = os.path.join(os.getenv("RESEARCH_DATA_DIR", "."), f"{paper_id}.pdf")
        
        with open(pdf_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # --- NEW: Process and embed the uploaded PDF ---
        research_core_service.process_and_embed_pdf(paper_id, pdf_path)
        
        library_entry = {
            "id": paper_id,
            "metadata": {
                "title": file.filename,
                "authors": ['Uploaded PDF'],
                "source": "uploaded_pdf",
                "filename": file.filename
            },
            "added_date": datetime.now().isoformat()
        }
        
        research_library.append(library_entry)
        save_library_to_disk(research_library)
        
        return {"success": True, "paper_id": paper_id}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.get("/library")
async def get_library():
    research_library = load_library_from_disk()
    return {"success": True, "papers": research_library}

# --- NEW: Streaming Chat Endpoint ---
async def stream_generator(paper_id: str, question: str, http_request: Request):
    try:
        context = research_core_service.retrieve_context(paper_ids=[paper_id], question=question)
        if not context:
            error_msg = json.dumps({"error": "Could not find relevant information in the paper for your question."})
            yield f"data: {error_msg}\n\n"
            return
        
        for chunk in research_core_service.generate_response_stream(context, question):
            if await http_request.is_disconnected():
                print("Client disconnected, stopping generation.")
                break
            
            yield f"data: {json.dumps({'content': chunk})}\n\n"
            await asyncio.sleep(0.01) # Prevent tight loop
            
    except asyncio.CancelledError:
        print("Generation cancelled by client disconnect.")
    except Exception as e:
        print(f"Error during stream generation: {e}")
        error_msg = json.dumps({"error": f"An unexpected error occurred: {e}"})
        yield f"data: {error_msg}\n\n"

@router.post("/chat-stream")
async def chat_with_paper_stream(request: ChatRequest, http_request: Request):
    return StreamingResponse(
        stream_generator(request.paper_id, request.question, http_request),
        media_type="text/event-stream"
    )

@router.post("/research-chat")
async def research_chat(request: ResearchChatRequest):
    try:
        # --- UPGRADED: Use RAG for better context ---
        context = research_core_service.retrieve_context(paper_ids=request.paper_ids, question=request.question)

        if not context:
            raise HTTPException(status_code=400, detail="No relevant paper content available for the selected papers and topic.")
        
        from services.alchemist import AlchemistService
        alchemist = AlchemistService()
        
        # We reuse the research prompt from Alchemist, but provide it with high-quality context
        latex_content = alchemist.generate_latex(
            command_type="research",
            user_prompt=request.question,
            context=context # Pass the RAG-retrieved context
        )
        
        return {"success": True, "latex_content": latex_content}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Research compilation failed: {str(e)}")

@router.post("/delete-paper")
async def delete_paper(request: DeleteRequest):
    research_library = load_library_from_disk()
    try:
        paper_id_to_delete = request.paper_id
        
        pdf_path = os.path.join(os.getenv("RESEARCH_DATA_DIR", "."), f"{paper_id_to_delete}.pdf")
        if os.path.exists(pdf_path):
            os.remove(pdf_path)

        # TODO: Also remove from ChromaDB in a production system.
        # For now, this just removes from the UI list.
        # research_core_service.delete_paper(paper_id_to_delete)

        new_library = [p for p in research_library if p["id"] != paper_id_to_delete]
        
        if len(new_library) == len(research_library):
             raise HTTPException(status_code=404, detail="Paper not found")

        save_library_to_disk(new_library)
        return {"success": True, "message": "Paper deleted successfully."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")