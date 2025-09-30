import requests
import json
import re
from typing import List, Dict, Optional
from datetime import datetime
import time

class ArxivClient:
    def __init__(self):
        self.base_url = "http://export.arxiv.org/api/query"
    
    def search(self, query: str, max_results: int = 10) -> List[Dict]:
        """Search arXiv for papers"""
        try:
            params = {
                'search_query': query,
                'start': 0,
                'max_results': max_results,
                'sortBy': 'relevance',
                'sortOrder': 'descending'
            }
            
            response = requests.get(self.base_url, params=params)
            response.raise_for_status()
            
            return self._parse_arxiv_response(response.text)
        except Exception as e:
            print(f"arXiv API error: {e}")
            return []
    
    def _parse_arxiv_response(self, xml_content: str) -> List[Dict]:
        """Parse arXiv XML response"""
        import xml.etree.ElementTree as ET
        
        papers = []
        root = ET.fromstring(xml_content)
        
        # arXiv uses Atom feed format
        for entry in root.findall('{http://www.w3.org/2005/Atom}entry'):
            paper = {}
            
            # Title
            title_elem = entry.find('{http://www.w3.org/2005/Atom}title')
            paper['title'] = title_elem.text.strip() if title_elem is not None else "No title"
            
            # Authors
            authors = []
            for author in entry.findall('{http://www.w3.org/2005/Atom}author'):
                name_elem = author.find('{http://www.w3.org/2005/Atom}name')
                if name_elem is not None:
                    authors.append(name_elem.text)
            paper['authors'] = authors
            
            # Abstract
            summary_elem = entry.find('{http://www.w3.org/2005/Atom}summary')
            paper['abstract'] = summary_elem.text.strip() if summary_elem is not None else "No abstract"
            
            # PDF URL
            for link in entry.findall('{http://www.w3.org/2005/Atom}link'):
                if link.get('title') == 'pdf':
                    paper['pdf_url'] = link.get('href')
                    break
            
            # Published date
            published_elem = entry.find('{http://www.w3.org/2005/Atom}published')
            if published_elem is not None:
                paper['year'] = published_elem.text[:4]
            
            # arXiv ID
            id_elem = entry.find('{http://www.w3.org/2005/Atom}id')
            if id_elem is not None:
                paper['arxiv_id'] = id_elem.text.split('/')[-1]
                paper['citation_key'] = f"arxiv{paper['arxiv_id']}"
            
            paper['source'] = 'arXiv'
            papers.append(paper)
        
        return papers

class SemanticScholarClient:
    def __init__(self):
        self.base_url = "https://api.semanticscholar.org/graph/v1"
    
    def search(self, query: str, max_results: int = 10) -> List[Dict]:
        """Search Semantic Scholar for papers"""
        try:
            url = f"{self.base_url}/paper/search"
            params = {
                'query': query,
                'limit': max_results,
                'fields': 'title,authors,year,abstract,url,openAccessPdf,citationCount,venue'
            }
            
            response = requests.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            return self._parse_semantic_scholar_response(data)
        except Exception as e:
            print(f"Semantic Scholar API error: {e}")
            return []
    
    def _parse_semantic_scholar_response(self, data: Dict) -> List[Dict]:
        """Parse Semantic Scholar API response"""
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
            
            # PDF URL
            open_access_pdf = paper_data.get('openAccessPdf')
            if open_access_pdf:
                paper['pdf_url'] = open_access_pdf.get('url')
            
            # Generate citation key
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
    
    def search_papers(self, query: str, max_results: int = 20) -> List[Dict]:
        """Search both arXiv and Semantic Scholar"""
        print(f"Searching for: {query}")
        
        # Search both APIs in parallel (simplified)
        arxiv_results = self.arxiv_client.search(query, max_results // 2)
        semantic_results = self.semantic_scholar_client.search(query, max_results // 2)
        
        # Combine and deduplicate results
        all_results = arxiv_results + semantic_results
        return self._deduplicate_results(all_results)
    
    def _deduplicate_results(self, papers: List[Dict]) -> List[Dict]:
        """Remove duplicate papers based on title similarity"""
        seen_titles = set()
        unique_papers = []
        
        for paper in papers:
            # Simple title normalization for deduplication
            normalized_title = re.sub(r'[^a-zA-Z0-9]', '', paper['title'].lower())[:50]
            
            if normalized_title not in seen_titles:
                seen_titles.add(normalized_title)
                unique_papers.append(paper)
        
        # Sort by relevance (simplified - could use citation count, recency, etc.)
        unique_papers.sort(key=lambda x: len(x.get('abstract', '')), reverse=True)
        return unique_papers
    
    def download_paper(self, paper: Dict, download_path: str) -> bool:
        """Download paper PDF"""
        try:
            if not paper.get('pdf_url'):
                return False
            
            response = requests.get(paper['pdf_url'], stream=True)
            response.raise_for_status()
            
            with open(download_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            return True
        except Exception as e:
            print(f"Download error: {e}")
            return False