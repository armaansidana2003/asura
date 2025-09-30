import os
import PyPDF2
import requests
from typing import Dict, List, Optional
import json

class PDFProcessor:
    def __init__(self):
        pass
    
    def extract_text(self, pdf_path: str) -> str:
        """Extract text from PDF file"""
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() + "\n"
                return text
        except Exception as e:
            print(f"PDF extraction error: {e}")
            return ""
    
    def extract_metadata(self, pdf_path: str) -> Dict:
        """Extract basic metadata from PDF"""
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

class PaperChat:
    def __init__(self):
        pass
    
    def ask_question(self, paper_text: str, question: str) -> str:
        """Answer questions about paper content using Ollama"""
        try:
            prompt = f"""
            You are a research assistant analyzing an academic paper. 
            Answer the user's question based on the paper content below.
            
            PAPER CONTENT:
            {paper_text[:8000]}  # Limit context length
            
            QUESTION: {question}
            
            Please provide a concise, accurate answer based only on the paper content.
            If the answer cannot be found in the paper, say so.
            """
            
            response = requests.post(
                "http://ollama:11434/api/generate",
                json={
                    "model": "codellama:7b",
                    "prompt": prompt,
                    "stream": False
                },
                timeout=60
            )
            
            if response.status_code == 200:
                return response.json().get("response", "I couldn't process that question.")
            else:
                return "Error connecting to AI service."
                
        except Exception as e:
            return f"Error: {str(e)}"