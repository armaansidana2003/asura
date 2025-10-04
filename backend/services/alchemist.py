import requests
import re

class AlchemistService:
    def __init__(self):
        self.ollama_url = "http://ollama:11434/api/generate"
    
    def generate_latex(self, command_type: str, user_prompt: str, context: str = "") -> str:
        """Generate LaTeX code based on user prompt and command type"""
        prompt = self._create_generation_prompt(command_type, user_prompt, context)
        
        try:
            response = requests.post(
                self.ollama_url,
                json={
                    "model": "codellama:7b",
                    "prompt": prompt,
                    "stream": False
                },
                timeout=120 # Increased timeout for complex generation
            )
            response.raise_for_status() # Raise exception for bad status codes
            
            ai_response = response.json().get("response", "")
            return self._extract_latex_code(ai_response)
                
        except Exception as e:
            print(f"Alchemist generation failed: {e}")
            return self._fallback_generation(command_type, user_prompt)
    
    def _create_generation_prompt(self, command_type: str, user_prompt: str, context: str) -> str:
        base_prompts = {
            "table": f"""
            Task: Create a LaTeX table.
            Description: {user_prompt}
            Instructions:
            - Use the 'booktabs' package style (\\toprule, \\midrule, \\bottomrule).
            - Ensure proper column alignment and headers.
            - Provide sample data if none is given.
            - The output must be ONLY the LaTeX code block, without any explanation or markdown.
            """,
            
            "equation": f"""
            Task: Create a LaTeX equation.
            Description: {user_prompt}
            Instructions:
            - Use standard mathematical notation and environments like 'equation' or 'align'.
            - The output must be ONLY the LaTeX code block, without any explanation or markdown.
            """,
            
            "diagram": f"""
            Task: Create a TikZ diagram.
            Description: {user_prompt}
            Instructions:
            - Use the 'tikz' package with necessary libraries.
            - Define nodes, styles, and connections clearly.
            - The output must be ONLY the LaTeX code block, without any explanation or markdown.
            """,
            
            "research": f"""
            Task: Synthesize the provided excerpts into a coherent LaTeX section.
            Topic: {user_prompt}
            Instructions:
            - Create a well-structured LaTeX section (e.g., \\section{{...}}, \\subsection{{...}}).
            - Synthesize information from the provided text.
            - Use academic language.
            - The output must be ONLY the LaTeX code, without any explanation or markdown.
            """
        }
        
        return base_prompts.get(command_type, f"Create LaTeX code for: {user_prompt}")
    
    def _extract_latex_code(self, ai_response: str) -> str:
        """
        FIX #1 & #2: Robustly extract LaTeX code from the AI's full response.
        This handles cases where the AI adds conversational text before or after the code.
        """
        # First, try to find a markdown block
        match = re.search(r'```(?:latex)?\s*(.*?)\s*```', ai_response, re.DOTALL)
        if match:
            print("Found LaTeX code in a markdown block.")
            return match.group(1).strip()

        # If no markdown, find the first significant LaTeX command and the last one.
        lines = ai_response.split('\n')
        start_index = -1
        end_index = -1

        # Find the start of the LaTeX block
        for i, line in enumerate(lines):
            stripped_line = line.strip()
            if stripped_line.startswith(('\\documentclass', '\\begin', '\\section', '\\subsection')):
                if start_index == -1:
                    start_index = i
        
        # If a start was found, find the end
        if start_index != -1:
            for i in range(len(lines) - 1, start_index - 1, -1):
                stripped_line = lines[i].strip()
                if stripped_line.startswith('\\end') or stripped_line.endswith('}'):
                    end_index = i
                    break
        
        if start_index != -1 and end_index != -1 and end_index >= start_index:
            print(f"Extracted LaTeX code from line {start_index} to {end_index}.")
            return '\n'.join(lines[start_index:end_index + 1]).strip()
        
        # Fallback if the logic above fails, return the whole response as a last resort
        print("Warning: Could not find a clear LaTeX block. Returning the full response.")
        return ai_response.strip()

    def _fallback_generation(self, command_type: str, user_prompt: str) -> str:
        """Provide fallback LaTeX code when AI generation fails"""
        fallbacks = {
            "table": "\\begin{tabular}{l c r}\n\\toprule\nHeader 1 & Header 2 & Header 3 \\\\\n\\midrule\nData A & 1 & 10.0 \\\\\nData B & 2 & 20.0 \\\\\n\\bottomrule\n\\end{tabular}",
            "equation": "\\begin{equation}\n    E = mc^2\n\\end{equation}",
            "diagram": "\\begin{tikzpicture}\n    \\node[draw] (A) at (0,0) {Start};\n    \\node[draw] (B) at (2,0) {End};\n    \\draw[->] (A) -- (B);\n\\end{tikzpicture}",
            "research": "\\section{Research Summary}\n\nAI generation failed. Please check the context and try again."
        }
        
        return fallbacks.get(command_type, "% LaTeX generation failed.")