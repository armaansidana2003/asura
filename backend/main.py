import os
import uuid
import shutil
import subprocess
import re
import requests
import json
import time
from fastapi import FastAPI, File, UploadFile, Form
from typing import List, Optional
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
import xml.etree.ElementTree as ET
import PyPDF2

# --- THE CORRECTED CODE ---

# Read the persistent data directory from an environment variable
# Default to a local dir for non-docker development
DATA_DIR = os.getenv("RESEARCH_DATA_DIR", "research_data")

# Create the directory if it doesn't exist
os.makedirs(DATA_DIR, exist_ok=True)

OUTPUT_DIR = "temp_jobs" # This can remain temporary
RESEARCH_DIR = os.path.join(DATA_DIR, "research_papers")
# Use the actual filename string here
BIB_FILE = os.path.join(DATA_DIR, "references.bib") # <--- THIS IS THE FIX

# Also create the research papers subdir
os.makedirs(RESEARCH_DIR, exist_ok=True)

app = FastAPI()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models
class AlchemistRequest(BaseModel):
    command_type: str
    user_prompt: str
    context: Optional[str] = None

class AlchemistResponse(BaseModel):
    success: bool
    latex_code: str
    explanation: str
    error: Optional[str] = None

class PaperSearchRequest(BaseModel):
    query: str
    max_results: Optional[int] = 10

class PaperImportRequest(BaseModel):
    paper_data: dict
    download_pdf: Optional[bool] = True

class PaperChatRequest(BaseModel):
    paper_id: str
    question: str

class PaperDeleteRequest(BaseModel):
    paper_id: str

class ResearchChatRequest(BaseModel):
    question: str
    paper_ids: Optional[List[str]] = None

# Service Classes
class ArxivClient:
    def __init__(self):
        self.base_url = "http://export.arxiv.org/api/query"
    
    def search(self, query: str, max_results: int = 5) -> List[dict]:
        try:
            params = {
                'search_query': query,
                'start': 0,
                'max_results': max_results,
                'sortBy': 'relevance',
                'sortOrder': 'descending'
            }
            
            response = requests.get(self.base_url, params=params, timeout=30)
            response.raise_for_status()
            
            return self._parse_arxiv_response(response.text)
        except Exception as e:
            print(f"arXiv API error: {e}")
            return []
    
    def _parse_arxiv_response(self, xml_content: str) -> List[dict]:
        papers = []
        try:
            root = ET.fromstring(xml_content)
            
            for entry in root.findall('{http://www.w3.org/2005/Atom}entry'):
                paper = {}
                
                title_elem = entry.find('{http://www.w3.org/2005/Atom}title')
                paper['title'] = title_elem.text.strip() if title_elem is not None else "No title"
                
                authors = []
                for author in entry.findall('{http://www.w3.org/2005/Atom}author'):
                    name_elem = author.find('{http://www.w3.org/2005/Atom}name')
                    if name_elem is not None:
                        authors.append(name_elem.text)
                paper['authors'] = authors
                
                summary_elem = entry.find('{http://www.w3.org/2005/Atom}summary')
                paper['abstract'] = summary_elem.text.strip() if summary_elem is not None else "No abstract"
                
                for link in entry.findall('{http://www.w3.org/2005/Atom}link'):
                    if link.get('title') == 'pdf':
                        paper['pdf_url'] = link.get('href')
                        break
                
                published_elem = entry.find('{http://www.w3.org/2005/Atom}published')
                if published_elem is not None:
                    paper['year'] = published_elem.text[:4]
                
                id_elem = entry.find('{http://www.w3.org/2005/Atom}id')
                if id_elem is not None:
                    paper['arxiv_id'] = id_elem.text.split('/')[-1]
                    paper['citation_key'] = f"arxiv{paper['arxiv_id']}"
                
                paper['source'] = 'arXiv'
                papers.append(paper)
        except Exception as e:
            print(f"arXiv parsing error: {e}")
        
        return papers

class SemanticScholarClient:
    def __init__(self):
        self.base_url = "https://api.semanticscholar.org/graph/v1"
    
    def search(self, query: str, max_results: int = 5) -> List[dict]:
        try:
            url = f"{self.base_url}/paper/search"
            params = {
                'query': query,
                'limit': max_results,
                'fields': 'title,authors,year,abstract,url,openAccessPdf,citationCount,venue'
            }
            
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            return self._parse_semantic_scholar_response(data)
        except Exception as e:
            print(f"Semantic Scholar API error: {e}")
            return []
    
    def _parse_semantic_scholar_response(self, data: dict) -> List[dict]:
        papers = []
        
        for paper_data in data.get('data', []):
            paper = {
                'title': paper_data.get('title', 'No title'),
                'authors': [author.get('name', '') for author in paper_data.get('authors', [])],
                'abstract': paper_data.get('abstract', 'No abstract'),
                'year': paper_data.get('year'),
                'citation_count': paper_data.get('citationCount', 0),
                'venue': paper_data.get('venue', ''),
                'source': 'Semantic Scholar'
            }
            
            open_access_pdf = paper_data.get('openAccessPdf')
            if open_access_pdf:
                paper['pdf_url'] = open_access_pdf.get('url')
            
            if paper_data.get('authors'):
                first_author = paper_data['authors'][0].get('name', '').split()[-1]
                year = paper_data.get('year', '0000')
                paper['citation_key'] = f"{first_author}{year}"
            
            papers.append(paper)
        
        return papers

class PaperImporter:
    def __init__(self):
        self.arxiv_client = ArxivClient()
        self.semantic_scholar_client = SemanticScholarClient()
    
    def search_papers(self, query: str, max_results: int = 10) -> List[dict]:
        print(f"Searching for: {query}")
        
        arxiv_results = self.arxiv_client.search(query, max_results // 2)
        semantic_results = self.semantic_scholar_client.search(query, max_results // 2)
        
        all_results = arxiv_results + semantic_results
        return self._deduplicate_results(all_results)
    
    def _deduplicate_results(self, papers: List[dict]) -> List[dict]:
        seen_titles = set()
        unique_papers = []
        
        for paper in papers:
            normalized_title = re.sub(r'[^a-zA-Z0-9]', '', paper['title'].lower())[:50]
            
            if normalized_title not in seen_titles:
                seen_titles.add(normalized_title)
                unique_papers.append(paper)
        
        unique_papers.sort(key=lambda x: len(x.get('abstract', '')), reverse=True)
        return unique_papers
    
    def download_paper(self, paper: dict, download_path: str) -> bool:
        try:
            if not paper.get('pdf_url'):
                return False
            
            response = requests.get(paper['pdf_url'], stream=True, timeout=30)
            response.raise_for_status()
            
            with open(download_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            return True
        except Exception as e:
            print(f"Download error: {e}")
            return False

class BibTeXGenerator:
    def __init__(self):
        pass
    
    def generate_bibtex(self, paper: dict) -> str:
        citation_key = paper.get('citation_key', 'unknown')
        authors = self._format_authors(paper.get('authors', []))
        
        bibtex = f"""@article{{{citation_key},
    title = {{{{{paper.get('title', 'Unknown Title')}}}}},
    author = {{{authors}}},"""
        
        if paper.get('year'):
            bibtex += f"\n    year = {{{paper['year']}}},"
        
        bibtex += f"""
    journal = {{{paper.get('venue', 'arXiv')}}},"""
        
        if paper.get('arxiv_id'):
            bibtex += f"\n    eprint = {{{paper['arxiv_id']}}},"
        
        if paper.get('pdf_url'):
            bibtex += f"\n    url = {{{paper['pdf_url']}}},"
        
        bibtex += "\n}"
        return bibtex
    
    def _format_authors(self, authors: List[str]) -> str:
        if not authors:
            return "Unknown"
        
        formatted_authors = []
        for author in authors:
            parts = author.split()
            if len(parts) >= 2:
                last_name = parts[-1]
                first_names = ' '.join(parts[:-1])
                formatted_authors.append(f"{last_name}, {first_names}")
            else:
                formatted_authors.append(author)
        
        return " and ".join(formatted_authors)

class CitationManager:
    def __init__(self, bib_file_path: str = "references.bib"):
        self.bib_file_path = bib_file_path
    
    def add_citation(self, bibtex_entry: str) -> bool:
        try:
            with open(self.bib_file_path, 'a', encoding='utf-8') as f:
                f.write(f"\n{bibtex_entry}\n")
            return True
        except Exception as e:
            print(f"Error adding citation: {e}")
            return False
    
    def get_all_citations(self) -> List[str]:
        try:
            with open(self.bib_file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            keys = re.findall(r'@\w+\{([^,]+),', content)
            return keys
        except FileNotFoundError:
            return []

class PDFProcessor:
    def __init__(self):
        pass
    
    def extract_text(self, pdf_path: str, max_pages: int = 10) -> str:
        """Extract text from PDF with page limits for better processing"""
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                text = ""
                
                # Limit the number of pages processed but more than before
                page_count = min(len(reader.pages), max_pages)
                
                for i in range(page_count):
                    page_text = reader.pages[i].extract_text()
                    if page_text:
                        text += page_text + "\n"
                
                return text
        except Exception as e:
            print(f"PDF extraction error: {e}")
            return ""
    
    def extract_metadata(self, pdf_path: str) -> dict:
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                metadata = reader.metadata
                return {
                    'title': metadata.get('/Title', ''),
                    'author': metadata.get('/Author', ''),
                    'pages': len(reader.pages)
                }
        except Exception as e:
            print(f"Metadata extraction error: {e}")
            return {}

class AIService:
    def __init__(self):
        self.base_url = "http://ollama:11434"
        self.model = "codellama:7b"
        self.is_available = self.check_availability()
    
    def check_availability(self) -> bool:
        """Check if Ollama service is available and model is loaded"""
        try:
            # Check if service is running
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code != 200:
                print("Ollama service not responding")
                return False
            
            # Check if model is available
            models = response.json().get('models', [])
            model_available = any(model.get('name', '').startswith(self.model) for model in models)
            
            if not model_available:
                print(f"Model {self.model} not found in Ollama. Available models: {[m.get('name') for m in models]}")
                return False
            
            print("Ollama service and model are available")
            return True
            
        except Exception as e:
            print(f"Ollama availability check failed: {e}")
            return False
    
    def generate_response(self, prompt: str, max_tokens: int = 1000, temperature: float = 0.3) -> str:
        """Generate response from Ollama with proper error handling"""
        if not self.is_available:
            raise Exception("Ollama service is not available")
        
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "num_predict": max_tokens,
                        "temperature": temperature,
                        "num_ctx": 4096
                    }
                },
                timeout=60  # Longer timeout for generation
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get("response", "").strip()
            else:
                raise Exception(f"Ollama API returned status {response.status_code}")
                
        except requests.exceptions.Timeout:
            raise Exception("Ollama request timed out")
        except requests.exceptions.ConnectionError:
            raise Exception("Cannot connect to Ollama service")
        except Exception as e:
            raise Exception(f"Ollama generation failed: {str(e)}")

class PaperChat:
    def __init__(self):
        self.ai_service = AIService()
        self.pdf_processor = PDFProcessor()
    
    def ask_question(self, paper_text: str, question: str, paper_metadata: dict = None) -> str:
        """Enhanced version for paper questioning with better context"""
        try:
            # Use more context for better answers
            context = paper_text[:4000] if paper_text else "No content available"
            
            metadata_info = ""
            if paper_metadata:
                title = paper_metadata.get('title', 'Unknown')
                authors = paper_metadata.get('authors', [])
                abstract = paper_metadata.get('abstract', '')
                
                metadata_info = f"""
PAPER TITLE: {title}
AUTHORS: {', '.join(authors) if authors else 'Unknown'}
ABSTRACT: {abstract[:500] if abstract else 'No abstract available'}

"""
            
            prompt = f"""You are an expert research assistant analyzing an academic paper. 
Answer the user's question based on the paper content below. Be specific, accurate, and helpful.

{metadata_info}
PAPER CONTENT (first 4000 characters):
{context}

USER QUESTION: {question}

Provide a comprehensive, accurate answer based on the paper content. If the information is not available in the provided content, clearly state what information you can provide from what's available.
"""
            
            response = self.ai_service.generate_response(prompt, max_tokens=800)
            return response
            
        except Exception as e:
            return f"I'm having trouble accessing the AI analysis service. Please ensure Ollama is running with the llama2 model. Error: {str(e)}"

class AlchemistService:
    def __init__(self):
        self.ai_service = AIService()
    
    def generate_table(self, user_prompt: str) -> str:
        """Generate LaTeX table based on user description"""
        try:
            prompt = f"""You are a LaTeX table expert. Create a professional LaTeX table based on this description:

USER REQUEST: {user_prompt}

Generate ONLY the LaTeX table code without any explanations, without \\documentclass, without \\begin{{document}} or \\end{{document}}. 

Requirements:
- Use proper table environment: \\begin{{table}}[h!] ... \\end{{table}}
- Include \\caption and \\label
- Use appropriate tabular formatting with meaningful column names and sample data
- Make it professional and suitable for academic papers
- The table should match the user's specific request

LaTeX code:"""
            
            response = self.ai_service.generate_response(prompt, max_tokens=500)
            
            # Clean and validate the response
            cleaned = self.clean_latex_response(response, "table")
            if cleaned and "\\begin{table}" in cleaned:
                return cleaned
            else:
                return self.create_dynamic_table(user_prompt)
                
        except Exception as e:
            print(f"Table generation failed: {e}")
            return self.create_dynamic_table(user_prompt)
    
    def generate_equation(self, user_prompt: str) -> str:
        """Generate LaTeX equation based on user description"""
        try:
            prompt = f"""You are a LaTeX mathematics expert. Create a professional mathematical equation based on this description:

USER REQUEST: {user_prompt}

Generate ONLY the LaTeX equation code without any explanations, without \\documentclass, without \\begin{{document}} or \\end{{document}}.

Requirements:
- Use appropriate math environment: \\[ ... \\] OR \\begin{{equation}} ... \\end{{equation}} OR \\begin{{align}} ... \\end{{align}}
- Use proper mathematical notation that matches the user's request
- Make it suitable for academic papers
- The equation should be relevant to the user's description

LaTeX code:"""
            
            response = self.ai_service.generate_response(prompt, max_tokens=300)
            
            # Clean and validate the response
            cleaned = self.clean_latex_response(response, "equation")
            if cleaned and any(env in cleaned for env in ['\\[', '\\begin{equation}', '\\begin{align}']):
                return cleaned
            else:
                return self.create_dynamic_equation(user_prompt)
                
        except Exception as e:
            print(f"Equation generation failed: {e}")
            return self.create_dynamic_equation(user_prompt)
    
    def generate_diagram(self, user_prompt: str) -> str:
        """Generate LaTeX TikZ diagram based on user description"""
        try:
            prompt = f"""You are a LaTeX TikZ diagram expert. Create a professional diagram based on this description:

USER REQUEST: {user_prompt}

Generate ONLY the LaTeX TikZ code without any explanations, without \\documentclass, without \\begin{{document}} or \\end{{document}}.

Requirements:
- Use \\begin{{tikzpicture}} ... \\end{{tikzpicture}}
- Include appropriate TikZ libraries if needed
- Make it clear and professional
- The diagram should match the user's description

LaTeX code:"""
            
            response = self.ai_service.generate_response(prompt, max_tokens=600)
            
            # Clean and validate the response
            cleaned = self.clean_latex_response(response, "diagram")
            if cleaned and "\\begin{tikzpicture}" in cleaned:
                return cleaned
            else:
                return self.create_dynamic_diagram(user_prompt)
                
        except Exception as e:
            print(f"Diagram generation failed: {e}")
            return self.create_dynamic_diagram(user_prompt)
    
    def clean_latex_response(self, response: str, command_type: str) -> str:
        """Clean and validate the AI response"""
        if not response:
            return ""
        
        # Remove markdown code blocks
        response = re.sub(r'```(?:latex)?\s*', '', response)
        response = re.sub(r'```\s*', '', response)
        response = response.strip()
        
        # Remove document class and begin/end document if present
        response = re.sub(r'\\documentclass.*?\\begin{document}', '', response, flags=re.DOTALL)
        response = re.sub(r'\\end{document}.*', '', response, flags=re.DOTALL)
        
        # Ensure proper environment closure
        if command_type == "table" and "\\begin{table}" in response and "\\end{table}" not in response:
            response += "\n\\end{table}"
        
        elif command_type == "equation":
            math_envs = ["equation", "align", "equation*", "align*"]
            for env in math_envs:
                begin_env = f"\\begin{{{env}}}"
                end_env = f"\\end{{{env}}}"
                if begin_env in response and end_env not in response:
                    response += f"\n{end_env}"
        
        elif command_type == "diagram" and "\\begin{tikzpicture}" in response and "\\end{tikzpicture}" not in response:
            response += "\n\\end{tikzpicture}"
        
        return response.strip()
    
    def create_dynamic_table(self, user_prompt: str) -> str:
        """Create a dynamic table based on user prompt when AI fails"""
        # Extract key information from prompt
        prompt_lower = user_prompt.lower()
        
        if any(word in prompt_lower for word in ['student', 'grade', 'score']):
            return """\\begin{table}[h!]
  \\centering
  \\caption{Student Grade Report}
  \\label{tab:grades}
  \\begin{tabular}{|l|c|c|c|}
    \\hline
    \\textbf{Student Name} & \\textbf{Math} & \\textbf{Science} & \\textbf{English} \\\\
    \\hline
    John Smith & 85 & 92 & 88 \\\\
    \\hline
    Sarah Johnson & 91 & 87 & 95 \\\\
    \\hline
    Michael Brown & 78 & 85 & 82 \\\\
    \\hline
  \\end{tabular}
\\end{table}"""
        
        elif any(word in prompt_lower for word in ['comparison', 'compare', 'performance']):
            return """\\begin{table}[h!]
  \\centering
  \\caption{Model Performance Comparison}
  \\label{tab:comparison}
  \\begin{tabular}{|l|c|c|c|}
    \\hline
    \\textbf{Model} & \\textbf{Accuracy} & \\textbf{Precision} & \\textbf{Recall} \\\\
    \\hline
    Model A & 0.92 & 0.89 & 0.94 \\\\
    \\hline
    Model B & 0.88 & 0.91 & 0.85 \\\\
    \\hline
    Model C & 0.95 & 0.93 & 0.96 \\\\
    \\hline
  \\end{tabular}
\\end{table}"""
        
        else:
            # Generic table based on prompt keywords
            columns = self.extract_columns_from_prompt(user_prompt)
            
            template = """\\begin{{table}}[h!]
  \\centering
  \\caption{{Generated Table}}
  \\label{{tab:generated}}
  \\begin{{tabular}}{{|{col_spec}|}}
    \\hline
    {header_row} \\\\
    \\hline
    {data_row} \\\\
    \\hline
  \\end{{tabular}}
\\end{{table}}"""

            col_spec = "|".join(['c' for _ in range(columns)])
            header_row = " & ".join([f'\\textbf{{Column {i+1}}}' for i in range(columns)])
            data_row = " & ".join([f'Data {i+1}' for i in range(columns)])

            return template.format(col_spec=col_spec, header_row=header_row, data_row=data_row)
    
    def extract_columns_from_prompt(self, prompt: str) -> int:
        """Extract number of columns from prompt"""
        prompt_lower = prompt.lower()
        if any(word in prompt_lower for word in ['three', '3']):
            return 3
        elif any(word in prompt_lower for word in ['four', '4']):
            return 4
        elif any(word in prompt_lower for word in ['five', '5']):
            return 5
        else:
            return 2
    
    def create_dynamic_equation(self, user_prompt: str) -> str:
        """Create a dynamic equation based on user prompt when AI fails"""
        prompt_lower = user_prompt.lower()
        
        if any(word in prompt_lower for word in ['quantum', 'schrodinger']):
            return "\\[ i\\hbar\\frac{\\partial}{\\partial t}\\Psi = \\hat{H}\\Psi \\]"
        
        elif any(word in prompt_lower for word in ['relativity', 'einstein']):
            return "\\[ E = mc^2 \\]"
        
        elif any(word in prompt_lower for word in ['pythagorean', 'triangle']):
            return "\\[ a^2 + b^2 = c^2 \\]"
        
        elif any(word in prompt_lower for word in ['quadratic', 'formula']):
            return "\\[ x = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a} \\]"
        
        else:
            return "\\[ \\sum_{i=1}^{n} i = \\frac{n(n+1)}{2} \\]"
    
    def create_dynamic_diagram(self, user_prompt: str) -> str:
        """Create a dynamic diagram based on user prompt when AI fails"""
        prompt_lower = user_prompt.lower()
        
        if any(word in prompt_lower for word in ['flowchart', 'flow']):
            return """\\begin{tikzpicture}[node distance=2cm]
  \\node (start) [startstop] {Start};
  \\node (process) [process, below of=start] {Process};
  \\node (decision) [decision, below of=process] {Decision};
  \\node (stop) [startstop, below of=decision] {Stop};
  \\draw [arrow] (start) -- (process);
  \\draw [arrow] (process) -- (decision);
  \\draw [arrow] (decision) -- node[anchor=east] {Yes} (stop);
\\end{tikzpicture}"""
        
        elif any(word in prompt_lower for word in ['neural', 'network']):
            return """\\begin{tikzpicture}
  \\foreach \\i in {1,...,3}
    \\node[circle,draw] (input\\i) at (0,\\i) {Input \\i};
  \\foreach \\i in {1,...,2}
    \\node[circle,draw] (hidden\\i) at (2,1.5+\\i) {Hidden \\i};
  \\foreach \\i in {1,...,2}
    \\node[circle,draw] (output\\i) at (4,1.5+\\i) {Output \\i};
  \\foreach \\i in {1,...,3}
    \\foreach \\j in {1,...,2}
      \\draw[->] (input\\i) -- (hidden\\j);
  \\foreach \\i in {1,...,2}
    \\foreach \\j in {1,...,2}
      \\draw[->] (hidden\\i) -- (output\\j);
\\end{tikzpicture}"""
        
        else:
            return """\\begin{tikzpicture}
  \\draw (0,0) circle (1cm);
  \\draw (2,0) circle (1cm);
  \\draw (1,2) circle (1cm);
  \\draw[->] (0,0) -- (1,2);
  \\draw[->] (2,0) -- (1,2);
\\end{tikzpicture}"""

class ResearchCompiler:
    def __init__(self):
        self.ai_service = AIService()
    
    def compile_research(self, papers_data: List[dict], research_question: str) -> str:
        """Generate LaTeX content based on research across multiple papers"""
        try:
            papers_context = ""
            for i, paper_data in enumerate(papers_data):
                paper_content = paper_data.get('content', '')[:1500]  # Limit each paper content
                metadata = paper_data.get('metadata', {})
                
                papers_context += f"""
PAPER {i+1}:
Title: {metadata.get('title', 'Unknown')}
Authors: {', '.join(metadata.get('authors', [])) if metadata.get('authors') else 'Unknown'}
Content: {paper_content}

"""
            
            prompt = f"""You are an expert academic writer. Based on the following research papers, create a comprehensive LaTeX document section that addresses this research question/topic:

RESEARCH TOPIC/QUESTION: {research_question}

AVAILABLE PAPERS:
{papers_context}

Please generate a well-structured LaTeX document section that synthesizes information from these papers. Include:
1. A clear introduction to the topic
2. Key findings from the papers
3. Comparative analysis if multiple papers
4. Proper LaTeX formatting with sections, citations, and academic style
5. Use \\cite{{}} for citations with keys like paper1, paper2, etc.

Generate only the LaTeX content (no markdown, no explanations). Start with \\section{{...}} or similar LaTeX structure.
"""
            
            response = self.ai_service.generate_response(prompt, max_tokens=1200)
            
            # Clean up the response
            latex_content = re.sub(r'^```latex\s*', '', response)
            latex_content = re.sub(r'```\s*$', '', latex_content)
            latex_content = latex_content.strip()
            
            if latex_content and "\\section" in latex_content:
                return latex_content
            else:
                return self.create_fallback_research(papers_data, research_question)
                
        except Exception as e:
            print(f"Research compilation failed: {e}")
            return self.create_fallback_research(papers_data, research_question)
    
    def create_fallback_research(self, papers_data: List[dict], research_question: str) -> str:
        """Create fallback research content when AI fails"""
        papers_summary = "\n".join([
            f"\\item \\textbf{{{paper.get('metadata', {}).get('title', 'Unknown')}}}: {paper.get('content', '')[:200]}..." 
            for paper in papers_data[:3]  # Limit to first 3 papers
        ])
        
        # FIX: Generate the list of references separately to avoid the nested f-string SyntaxError.
        references_list = "".join([
            f"\\item {paper.get('metadata', {}).get('title', 'Unknown')}"
            for paper in papers_data
        ])

        return f"""\\section{{Research Synthesis: {research_question}}}

\\subsection{{Introduction}}
This research synthesis addresses the topic: "{research_question}". The analysis is based on {len(papers_data)} relevant research papers from the available literature.

\\subsection{{Key Findings}}
Based on the analysis of the available papers, the following key findings emerge:

\\begin{{itemize}}
{papers_summary}
\\end{{itemize}}

\\subsection{{Conclusion}}
The research papers provide valuable insights into {research_question}. Further analysis and synthesis of these findings would benefit from additional context and detailed examination of the methodologies and results presented in each paper.

\\subsection{{References}}
The following papers were used in this synthesis:
\\begin{{itemize}}
{references_list}
\\end{{itemize}}"""

# Initialize services
paper_importer = PaperImporter()
bibtex_generator = BibTeXGenerator()
citation_manager = CitationManager(BIB_FILE)
pdf_processor = PDFProcessor()
paper_chat = PaperChat()
alchemist_service = AlchemistService()
research_compiler = ResearchCompiler()

# In-memory storage for papers
paper_database = {}

# Utility functions (keep all your existing utility functions as they are)
def sanitize_filename(filename: str) -> str:
    filename = filename.replace(" ", "_")
    filename = re.sub(r'[^a-zA-Z0-9_.-]', '', filename)
    return filename

def sanitize_latex_size(size_str: str) -> str:
    try:
        size = float(size_str)
        size = max(0.1, min(2.0, size))
        return f"{size:.2f}"
    except (ValueError, TypeError):
        return "0.80"

def sanitize_latex_text(text: str) -> str:
    special_chars = {
        '&': r'\&',
        '%': r'\%',
        '$': r'\$',
        '#': r'\#',
        '_': r'\_',
        '{': r'\{',
        '}': r'\}',
        '~': r'\textasciitilde{}',
        '^': r'\textasciicircum{}',
        '\\': r'\textbackslash{}'
    }
    
    for char, replacement in special_chars.items():
        text = text.replace(char, replacement)
    
    return text

def extract_context(latex_content: str, line_number: int, context_lines: int = 3) -> str:
    lines = latex_content.split('\n')
    start_line = max(0, line_number - context_lines - 1)
    end_line = min(len(lines), line_number + context_lines)
    
    context = []
    for i in range(start_line, end_line):
        prefix = ">>> " if i == line_number - 1 else "    "
        context.append(f"{prefix}Line {i+1}: {lines[i]}")
    
    return '\n'.join(context)

def parse_latex_error(error_log: str) -> tuple:
    patterns = [
        r"! (.*?)\n.*?l\.(\d+)",
        r"! Undefined control sequence\..*?l\.(\d+)\s*(.*?)\n",
        r"! Missing \\\\?{ inserted\..*?l\.(\d+)",
        r"! Extra \\\\?}, or forgotten \\\\?{\.*?l\.(\d+)",
        r"! LaTeX Error: (.*?)\..*?l\.(\d+)",
    ]
    
    for pattern in patterns:
        match = re.search(pattern, error_log, re.DOTALL)
        if match:
            if "Undefined control sequence" in pattern:
                return f"Undefined control sequence", int(match.group(1))
            elif "LaTeX Error" in pattern:
                return f"LaTeX Error: {match.group(1)}", int(match.group(2))
            else:
                return match.group(1), int(match.group(2))
    
    fallback_match = re.search(r"l\.(\d+)", error_log)
    if fallback_match:
        return "Unknown compilation error", int(fallback_match.group(1))
    
    return "Unknown compilation error", 1

def ensure_ollama_ready():
    """Check if Ollama is ready"""
    try:
        response = requests.get("http://ollama:11434/api/tags", timeout=5)
        return response.status_code == 200
    except:
        return False

def analyze_latex_error_with_ollama(error_message: str, line_number: int, latex_content: str) -> dict:
    context = extract_context(latex_content, line_number)
    
    prompt = f"""
    LaTeX error: {error_message} at line {line_number}
    Context: {context}
    Provide a simple fix:
    """
    
    try:
        ollama_response = requests.post(
            "http://ollama:11434/api/generate",
            json={
                "model": "llama2",
                "prompt": prompt,
                "stream": False
            },
            timeout=15
        )
        
        if ollama_response.status_code == 200:
            response_text = ollama_response.json().get("response", "")
            return {
                "explanation": "LaTeX compilation error detected",
                "suggestion": "Check the error message and review your code."
            }
        else:
            return analyze_latex_error_fallback(error_message, line_number, latex_content)
            
    except Exception as e:
        print(f"Ollama analysis failed: {e}")
        return analyze_latex_error_fallback(error_message, line_number, latex_content)

def extract_suggestion_from_text(response_text: str, error_message: str) -> dict:
    explanation = "LaTeX compilation error detected"
    suggestion = "Check the LaTeX syntax around the reported line"
    
    if "typo" in response_text.lower():
        explanation = "You have a typo in your LaTeX command"
        suggestion = "\\section{Introduction}"
    
    elif "missing" in response_text.lower() and "brace" in response_text.lower():
        explanation = "You are missing a curly brace"
        suggestion = "}"
    
    elif "missing" in response_text.lower() and "end" in response_text.lower():
        explanation = "Your document is missing the end tag"
        suggestion = "\\end{document}"
    
    return {
        "explanation": explanation,
        "suggestion": suggestion
    }

def analyze_latex_error_fallback(error_message: str, line_number: int, latex_content: str) -> dict:
    if "sction" in error_message:
        return {
            "explanation": "You have a typo in the section command (should be \\section)",
            "suggestion": "\\section{Introduction}"
        }
    elif "secion" in error_message:
        return {
            "explanation": "You have a typo in the section command (should be \\section)", 
            "suggestion": "\\section{Introduction}"
        }
    
    return {
        "explanation": f"LaTeX compilation failed: {error_message}",
        "suggestion": "Check the compilation log for details."
    }

def auto_include_packages(latex_content: str) -> str:
    packages_to_include = []
    
    if "\\toprule" in latex_content or "\\midrule" in latex_content or "\\bottomrule" in latex_content:
        if "\\usepackage{booktabs}" not in latex_content:
            packages_to_include.append("\\usepackage{booktabs}")
    
    if "\\begin{equation}" in latex_content or "\\begin{align}" in latex_content:
        if "\\usepackage{amsmath}" not in latex_content:
            packages_to_include.append("\\usepackage{amsmath}")
    
    if "\\begin{tikzpicture}" in latex_content:
        if "\\usepackage{tikz}" not in latex_content:
            packages_to_include.append("\\usepackage{tikz}")
    
    if packages_to_include:
        if "\\documentclass" in latex_content:
            insert_pos = latex_content.find("\\begin{document}")
            if insert_pos == -1:
                insert_pos = len(latex_content)
            
            packages_str = "\n".join(packages_to_include) + "\n"
            latex_content = latex_content[:insert_pos] + packages_str + latex_content[insert_pos:]
    
    return latex_content

def validate_latex_structure(latex_content: str) -> str:
    if "\\documentclass" not in latex_content:
        latex_content = "\\documentclass{article}\n" + latex_content
    
    if "\\usepackage{graphicx}" not in latex_content and "\\includegraphics" in latex_content:
        pos = latex_content.find("\\documentclass")
        if pos != -1:
            pos = latex_content.find("\n", pos) + 1
            latex_content = latex_content[:pos] + "\\usepackage{graphicx}\n" + latex_content[pos:]
    
    if "\\begin{document}" not in latex_content:
        latex_content += "\n\\begin{document}\n"
    
    if "\\end{document}" not in latex_content:
        latex_content += "\n\\end{document}"
    
    return latex_content

@app.on_event("startup")
def startup_event():
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    os.makedirs(OUTPUT_DIR)
    
    os.makedirs(RESEARCH_DIR, exist_ok=True)
    
    # Initialize references file if it doesn't exist
    if not os.path.exists(BIB_FILE):
        with open(BIB_FILE, 'w') as f:
            f.write("% References file\n")
    
    # Check AI service availability
    ai_service = AIService()
    if ai_service.is_available:
        print("✅ AI Service (Ollama) is ready!")
    else:
        print("❌ AI Service (Ollama) is not available. AI features will use fallback content.")
    
    print("Asura backend started successfully!")

@app.get("/")
def read_root():
    return {"message": "Asura Backend is running with AI Guardian, Alchemist, and Cartographer features."}

# Existing LaTeX compilation endpoint (WITH IMAGE SUPPORT)
@app.post("/compile")
async def compile_latex(
    latex_content: str = Form(...),
    images: Optional[List[UploadFile]] = File(None)
):
    job_id = str(uuid.uuid4())
    job_dir = os.path.join(OUTPUT_DIR, job_id)
    images_dir = os.path.join(job_dir, "images")
    os.makedirs(images_dir)

    processed_content = validate_latex_structure(latex_content)
    processed_content = auto_include_packages(processed_content)

    if images:
        for image in images:
            original_filename = image.filename
            sanitized_filename = sanitize_filename(original_filename)
            
            image_path = os.path.join(images_dir, sanitized_filename)
            with open(image_path, "wb") as buffer:
                shutil.copyfileobj(image.file, buffer)

            marker_pattern = f"%%INSERT_IMAGE: {original_filename}|size="
            
            start_pos = 0
            while True:
                marker_start = processed_content.find(marker_pattern, start_pos)
                if marker_start == -1:
                    break
                    
                marker_end = processed_content.find("%%", marker_start + len(marker_pattern))
                if marker_end == -1:
                    break
                    
                marker_end += 2
                full_marker = processed_content[marker_start:marker_end]
                
                try:
                    parts = full_marker.split('|')
                    if len(parts) >= 3:
                        size_part = parts[1]
                        caption_part = parts[2]
                        
                        size = size_part.replace('size=', '').strip()
                        caption = caption_part.replace('caption=', '').replace('%%', '').strip()
                        
                        sanitized_size = sanitize_latex_size(size)
                        display_caption = caption if caption else f"Image: {original_filename.replace('_', ' ')}"
                        safe_caption = sanitize_latex_text(display_caption)
                        
                        replacement = (
                            f"\\begin{{figure}}[h!]\n"
                            f"    \\centering\n"
                            f"    \\includegraphics[width={sanitized_size}\\textwidth]{{images/{sanitized_filename}}}\n"
                            f"    \\caption{{{safe_caption}}}\n"
                            f"\\end{{figure}}"
                        )
                        
                        processed_content = processed_content.replace(full_marker, replacement)
                        
                except Exception as e:
                    replacement = (
                        f"\\begin{{figure}}[h!]\n"
                        f"    \\centering\n"
                        f"    \\includegraphics[width=0.8\\textwidth]{{images/{sanitized_filename}}}\n"
                        f"    \\caption{{Image: {original_filename.replace('_', ' ')}}}\n"
                        f"\\end{{figure}}"
                    )
                    processed_content = processed_content.replace(full_marker, replacement)
                
                start_pos = marker_start + len(replacement)

    tex_filename = "document.tex"
    pdf_filename = "document.pdf"
    tex_filepath = os.path.join(job_dir, tex_filename)
    pdf_filepath = os.path.join(job_dir, pdf_filename)
    
    with open(tex_filepath, "w") as f:
        f.write(processed_content)

    command = [
        "pdflatex",
        "-output-directory=" + job_dir,
        "-interaction=nonstopmode",
        tex_filepath
    ]
    
    process1 = subprocess.run(command, capture_output=True, text=True)
    
    if process1.returncode != 0:
        error_message, line_number = parse_latex_error(process1.stdout + process1.stderr)
        
        ai_suggestion = analyze_latex_error_with_ollama(error_message, line_number, processed_content)
        
        return JSONResponse(
            status_code=400, 
            content={
                "status": "error", 
                "message": "Compilation Failed", 
                "log": process1.stdout + process1.stderr,
                "ai_suggestion": ai_suggestion,
                "error_line": line_number
            }
        )
    
    process2 = subprocess.run(command, capture_output=True, text=True)

    if os.path.exists(pdf_filepath):
        return FileResponse(pdf_filepath, media_type='application/pdf', filename=pdf_filename)
    else:
        error_message, line_number = parse_latex_error(process2.stdout + process2.stderr)
        ai_suggestion = analyze_latex_error_with_ollama(error_message, line_number, processed_content)
        
        log_content = process1.stdout + process1.stderr + process2.stdout + process2.stderr
        return JSONResponse(
            status_code=400, 
            content={
                "status": "error", 
                "message": "Compilation Failed", 
                "log": log_content,
                "ai_suggestion": ai_suggestion,
                "error_line": line_number
            }
        )

# Alchemist endpoints
@app.post("/alchemist/generate", response_model=AlchemistResponse)
async def alchemist_generate(request: AlchemistRequest):
    try:
        if request.command_type == "table":
            latex_code = alchemist_service.generate_table(request.user_prompt)
            explanation = "Generated table based on your description"
            
        elif request.command_type == "equation":
            latex_code = alchemist_service.generate_equation(request.user_prompt)
            explanation = "Generated equation based on your description"
            
        elif request.command_type == "diagram":
            latex_code = alchemist_service.generate_diagram(request.user_prompt)
            explanation = "Generated diagram based on your description"
            
        else:
            return AlchemistResponse(
                success=False,
                latex_code="",
                explanation="",
                error=f"Unknown command type: {request.command_type}"
            )
        
        return AlchemistResponse(
            success=True,
            latex_code=latex_code,
            explanation=explanation,
            error=None
        )
            
    except Exception as e:
        # Fallback to basic content
        if request.command_type == "table":
            fallback = alchemist_service.create_dynamic_table(request.user_prompt)
        elif request.command_type == "equation":
            fallback = alchemist_service.create_dynamic_equation(request.user_prompt)
        elif request.command_type == "diagram":
            fallback = alchemist_service.create_dynamic_diagram(request.user_prompt)
        else:
            fallback = "% Unable to generate content"
        
        return AlchemistResponse(
            success=True,
            latex_code=fallback,
            explanation=f"Generated basic {request.command_type} (AI service unavailable)",
            error=None
        )

@app.get("/alchemist/health")
async def alchemist_health():
    try:
        ai_service = AIService()
        return {
            "status": "healthy" if ai_service.is_available else "degraded",
            "ollama_ready": ai_service.is_available,
            "features": ["table", "equation", "diagram"]
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }

# Cartographer endpoints
@app.post("/cartographer/search")
async def search_papers(request: PaperSearchRequest):
    try:
        results = paper_importer.search_papers(request.query, request.max_results)
        
        return {
            "success": True,
            "papers": results,
            "count": len(results)
        }
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": f"Search failed: {str(e)}",
                "papers": []
            }
        )

@app.post("/cartographer/import-paper")
async def import_paper(request: PaperImportRequest):
    try:
        paper = request.paper_data
        paper_id = paper.get('citation_key', str(hash(paper.get('title', ''))))
        
        os.makedirs(RESEARCH_DIR, exist_ok=True)
        
        pdf_path = None
        if request.download_pdf and paper.get('pdf_url'):
            pdf_filename = f"{paper_id}.pdf"
            pdf_path = os.path.join(RESEARCH_DIR, pdf_filename)
            success = paper_importer.download_paper(paper, pdf_path)
            
            if success:
                paper['local_pdf_path'] = pdf_path
                # Extract limited text for faster processing
                paper_text = pdf_processor.extract_text(pdf_path, max_pages=3)
                paper_database[paper_id] = {
                    'metadata': paper,
                    'content': paper_text
                }
            else:
                # Still add to database even if PDF download fails
                paper_database[paper_id] = {
                    'metadata': paper,
                    'content': paper.get('abstract', '')
                }
        else:
            # Add paper with just metadata
            paper_database[paper_id] = {
                'metadata': paper,
                'content': paper.get('abstract', '')
            }
        
        # Generate and add BibTeX entry
        bibtex_entry = bibtex_generator.generate_bibtex(paper)
        citation_manager.add_citation(bibtex_entry)
        
        return {
            "success": True,
            "paper_id": paper_id,
            "bibtex": bibtex_entry,
            "downloaded_pdf": pdf_path is not None
        }
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": str(e)}
        )

@app.post("/cartographer/delete-paper")
async def delete_paper(request: PaperDeleteRequest):
    try:
        paper_data = paper_database.get(request.paper_id)
        
        if not paper_data:
            return JSONResponse(
                status_code=404,
                content={
                    "success": False,
                    "error": "Paper not found"
                }
            )
        
        # Remove PDF file if exists
        pdf_path = paper_data.get('metadata', {}).get('local_pdf_path')
        if pdf_path and os.path.exists(pdf_path):
            os.remove(pdf_path)
        
        # Remove from database
        del paper_database[request.paper_id]
        
        return {
            "success": True,
            "message": "Paper deleted successfully"
        }
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": f"Delete failed: {str(e)}"
            }
        )

@app.get("/cartographer/library")
async def get_library():
    papers = []
    for paper_id, paper_data in paper_database.items():
        papers.append({
            'id': paper_id,
            'metadata': paper_data['metadata'],
            'has_content': len(paper_data.get('content', '')) > 0
        })
    
    return {
        "success": True,
        "papers": papers,
        "count": len(papers)
    }

@app.post("/cartographer/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):
    try:
        os.makedirs(RESEARCH_DIR, exist_ok=True)
        file_path = os.path.join(RESEARCH_DIR, file.filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Extract limited text
        paper_text = pdf_processor.extract_text(file_path, max_pages=3)
        metadata = pdf_processor.extract_metadata(file_path)
        
        paper_id = f"uploaded_{hash(file.filename)}"
        paper_database[paper_id] = {
            'metadata': {
                'title': metadata.get('title', file.filename),
                'authors': [metadata.get('author', 'Unknown')],
                'source': 'uploaded',
                'local_pdf_path': file_path
            },
            'content': paper_text
        }
        
        return {
            "success": True,
            "paper_id": paper_id,
            "metadata": metadata,
            "content_preview": paper_text[:300] + "..." if len(paper_text) > 300 else paper_text
        }
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": str(e)}
        )

@app.post("/cartographer/chat")
async def chat_with_paper(request: PaperChatRequest):
    try:
        paper_data = paper_database.get(request.paper_id)
        if not paper_data:
            return JSONResponse(
                status_code=404,
                content={"success": False, "error": "Paper not found"}
            )
        
        paper_content = paper_data.get('content', '')
        if not paper_content:
            return JSONResponse(
                status_code=400,
                content={"success": False, "error": "No content available for this paper"}
            )
        
        answer = paper_chat.ask_question(
            paper_content, 
            request.question,
            paper_data.get('metadata', {})
        )
        
        return {
            "success": True,
            "answer": answer,
            "paper_title": paper_data['metadata'].get('title', 'Unknown')
        }
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"success": False, "error": str(e)}
        )

@app.post("/cartographer/research-chat")
async def research_chat(request: ResearchChatRequest):
    try:
        selected_papers = []
        
        if request.paper_ids:
            # Use specific papers
            for paper_id in request.paper_ids:
                paper_data = paper_database.get(paper_id)
                if paper_data:
                    selected_papers.append({
                        'metadata': paper_data.get('metadata', {}),
                        'content': paper_data.get('content', '')
                    })
        else:
            # Use all papers
            for paper_data in paper_database.values():
                selected_papers.append({
                    'metadata': paper_data.get('metadata', {}),
                    'content': paper_data.get('content', '')
                })
        
        if not selected_papers:
            return JSONResponse(
                status_code=400,
                content={
                    "success": False,
                    "error": "No papers available for research"
                }
            )
        
        latex_content = research_compiler.compile_research(
            selected_papers, 
            request.question
        )
        
        return {
            "success": True,
            "question": request.question,
            "latex_content": latex_content,
            "papers_used": len(selected_papers)
        }
        
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "success": False,
                "error": f"Research chat failed: {str(e)}"
            }
        )

@app.get("/cartographer/citations")
async def get_citations():
    citation_keys = citation_manager.get_all_citations()
    return {
        "success": True,
        "citations": citation_keys
    }

@app.get("/cartographer/bibtex")
async def get_bibtex_file():
    try:
        with open(BIB_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
        return {
            "success": True,
            "content": content
        }
    except FileNotFoundError:
        return {
            "success": True,
            "content": "% No references yet\n"
        }

@app.get("/cartographer/health")
async def cartographer_health():
    return {
        "status": "healthy",
        "features": ["search", "import", "upload", "chat", "delete", "research"],
        "paper_count": len(paper_database)
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)