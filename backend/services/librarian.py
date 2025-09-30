import re
from typing import Dict, List

class BibTeXGenerator:
    def __init__(self):
        pass
    
    def generate_bibtex(self, paper: Dict) -> str:
        """Generate BibTeX entry from paper metadata"""
        citation_key = paper.get('citation_key', 'unknown')
        
        # Clean authors for BibTeX
        authors = self._format_authors(paper.get('authors', []))
        
        bibtex = f"""@article{{{citation_key},
    title = {{{{{paper.get('title', 'Unknown Title')}}}}},
    author = {{{authors}}},
    year = {{{paper.get('year', '0000')}}},
    journal = {{{paper.get('venue', 'arXiv')}}},"""
        
        if paper.get('arxiv_id'):
            bibtex += f"\n    eprint = {{{paper['arxiv_id']}}},"
        
        bibtex += f"""
    url = {{{paper.get('pdf_url', '')}}}
}}"""
        
        return bibtex
    
    def _format_authors(self, authors: List[str]) -> str:
        """Format authors for BibTeX"""
        if not authors:
            return "Unknown"
        
        formatted_authors = []
        for author in authors:
            # Simple name parsing - could be improved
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
        """Add BibTeX entry to references file"""
        try:
            with open(self.bib_file_path, 'a', encoding='utf-8') as f:
                f.write(f"\n{bibtex_entry}\n")
            return True
        except Exception as e:
            print(f"Error adding citation: {e}")
            return False
    
    def get_all_citations(self) -> List[str]:
        """Get all citation keys from BibTeX file"""
        try:
            with open(self.bib_file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extract citation keys from @article{key, ...}
            keys = re.findall(r'@\w+\{([^,]+),', content)
            return keys
        except FileNotFoundError:
            return []