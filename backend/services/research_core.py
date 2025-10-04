import os
import requests
import json
import pypdfium2 as pdfium
import chromadb
from sentence_transformers import SentenceTransformer
from typing import Dict, List

# --- Constants ---
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
CHROMA_PATH = os.path.join(os.getenv("RESEARCH_DATA_DIR", "."), "chroma_db")

class ResearchCoreService:
    def __init__(self):
        print("Initializing Research Core Service...")
        # Ensure the ChromaDB path exists
        os.makedirs(CHROMA_PATH, exist_ok=True)
        
        # Initialize the embedding model (this will download it on first run)
        self.embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
        
        # Initialize the vector database client
        self.chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
        
        # Get or create the collection for research papers
        self.collection = self.chroma_client.get_or_create_collection(name="research_papers")
        
        self.ollama_url = "http://ollama:11434/api/generate"
        print("Research Core Service Initialized.")

    def _extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extracts text from a PDF file using pypdfium2 for better accuracy."""
        try:
            doc = pdfium.PdfDocument(pdf_path)
            text = ""
            for page in doc:
                text += page.get_textpage().get_text_range() + "\n\n"
            return text
        except Exception as e:
            print(f"PDF extraction error with pypdfium2: {e}")
            return ""

    def _chunk_text(self, text: str, chunk_size: int = 400, overlap: int = 50) -> List[str]:
        """Splits text into overlapping chunks based on word count."""
        words = text.split()
        if not words:
            return []
        
        chunks = []
        for i in range(0, len(words), chunk_size - overlap):
            chunk = " ".join(words[i:i + chunk_size])
            chunks.append(chunk)
        return chunks

    def process_and_embed_pdf(self, paper_id: str, pdf_path: str) -> bool:
        """Processes a PDF, extracts text, chunks, embeds, and stores in ChromaDB."""
        print(f"Processing and embedding PDF for paper_id: {paper_id}")
        try:
            # 1. Extract text
            text = self._extract_text_from_pdf(pdf_path)
            if not text:
                print(f"Warning: No text extracted from {pdf_path}")
                return False

            # 2. Chunk text
            chunks = self._chunk_text(text)
            if not chunks:
                print(f"Warning: Could not create chunks for {pdf_path}")
                return False

            # 3. Create embeddings
            embeddings = self.embedding_model.encode(chunks, show_progress_bar=False).tolist()

            # 4. Store in ChromaDB
            ids = [f"{paper_id}_chunk_{i}" for i in range(len(chunks))]
            metadatas = [{"paper_id": paper_id, "chunk_index": i} for i in range(len(chunks))]
            
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=chunks,
                metadatas=metadatas
            )
            print(f"Successfully embedded {len(chunks)} chunks for paper_id: {paper_id}")
            return True
        except Exception as e:
            print(f"Failed to process and embed PDF for paper_id {paper_id}: {e}")
            return False

    def retrieve_context(self, paper_ids: List[str], question: str, n_results: int = 7) -> str:
        """Retrieves the most relevant text chunks from the vector DB for a given question."""
        print(f"Retrieving context for question: '{question}' from papers: {paper_ids}")
        try:
            question_embedding = self.embedding_model.encode(question).tolist()
            
            results = self.collection.query(
                query_embeddings=[question_embedding],
                n_results=n_results,
                where={"paper_id": {"$in": paper_ids}} # Filter by the selected paper(s)
            )
            
            context = "\n\n---\n\n".join(results['documents'][0])
            return context
        except Exception as e:
            print(f"Error retrieving context: {e}")
            return ""

    def generate_response_stream(self, context: str, question: str):
        """Generates a response from Ollama in a streaming fashion."""
        try:
            system_prompt = (
                "You are Asura, an expert AI research assistant. "
                "Your task is to answer the user's questions or follow their instructions based *only* on the provided context from research papers. "
                "Be concise, accurate, and helpful. If the answer is not in the context, state that clearly. "
                "If the user makes a casual greeting, respond naturally. Format your answers clearly using markdown where appropriate (e.g., lists, bolding)."
            )
            
            full_prompt = f"""
            --- START OF CONTEXT FROM RESEARCH PAPER(S) ---
            {context}
            --- END OF CONTEXT ---

            Based on the context above, respond to the following user request:
            USER REQUEST: {question}
            """
            
            response = requests.post(
                self.ollama_url,
                json={
                    "model": "codellama:7b",
                    "prompt": full_prompt,
                    "system": system_prompt,
                    "stream": True # Enable streaming
                },
                stream=True,
                timeout=120
            )
            response.raise_for_status()
            
            # Yield each chunk of the response as it arrives
            for chunk in response.iter_lines():
                if chunk:
                    try:
                        data = json.loads(chunk.decode('utf-8'))
                        yield data.get("response", "")
                    except json.JSONDecodeError:
                        continue

        except requests.RequestException as e:
            print(f"Ollama request failed: {e}")
            yield f"Error: Could not connect to the AI service. Details: {e}"
        except Exception as e:
            print(f"Error in generation stream: {e}")
            yield f"An unexpected error occurred during generation: {e}"