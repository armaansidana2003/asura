import requests
import re

class AIGuardian:
    def __init__(self):
        self.ollama_url = "http://ollama:11434/api/generate"
    
    def analyze_error(self, error_log: str, latex_content: str) -> dict:
        """Analyze LaTeX error and provide AI-powered suggestions"""
        try:
            prompt = self._create_error_analysis_prompt(error_log, latex_content)
            
            response = requests.post(
                self.ollama_url,
                json={
                    "model": "codellama:7b",
                    "prompt": prompt,
                    "stream": False
                },
                timeout=30
            )
            
            if response.status_code == 200:
                ai_response = response.json().get("response", "")
                return self._parse_ai_response(ai_response, error_log)
            else:
                return self._fallback_analysis(error_log)
                
        except Exception as e:
            return self._fallback_analysis(error_log)
    
    def _create_error_analysis_prompt(self, error_log: str, latex_content: str) -> str:
        return f"""
        Analyze this LaTeX compilation error and provide a fix:

        ERROR LOG:
        {error_log[:2000]}

        LATEX CONTENT (relevant part):
        {latex_content[:3000]}

        Please provide:
        1. A clear explanation of the error
        2. The exact LaTeX code to fix it
        3. The line number where the fix should be applied

        Format your response as:
        EXPLANATION: [clear explanation]
        SUGGESTION: [exact LaTeX code to fix the issue]
        LINE: [line number or -1 if unknown]
        """
    
    def _parse_ai_response(self, ai_response: str, error_log: str) -> dict:
        """Parse AI response into structured format"""
        explanation = "LaTeX compilation error detected."
        suggestion = "Check the error log for details."
        line = -1
        
        # Extract explanation
        expl_match = re.search(r'EXPLANATION:\s*(.+)', ai_response, re.IGNORECASE | re.DOTALL)
        if expl_match:
            explanation = expl_match.group(1).strip()
        
        # Extract suggestion
        sugg_match = re.search(r'SUGGESTION:\s*(.+)', ai_response, re.IGNORECASE | re.DOTALL)
        if sugg_match:
            suggestion = sugg_match.group(1).strip()
        
        # Extract line number
        line_match = re.search(r'LINE:\s*(\d+)', ai_response)
        if line_match:
            line = int(line_match.group(1))
        
        return {
            "explanation": explanation,
            "suggestion": suggestion,
            "error_line": line,
            "fix_type": self._determine_fix_type(explanation, suggestion)
        }
    
    def _determine_fix_type(self, explanation: str, suggestion: str) -> str:
        """Determine the type of fix needed"""
        explanation_lower = explanation.lower()
        suggestion_lower = suggestion.lower()
        
        if 'package' in explanation_lower or 'usepackage' in suggestion_lower:
            return "missing_package"
        elif 'undefined' in explanation_lower or 'command' in explanation_lower:
            return "undefined_command"
        elif 'brace' in explanation_lower or 'bracket' in explanation_lower:
            return "syntax_error"
        elif 'figure' in explanation_lower or 'float' in explanation_lower:
            return "float_error"
        else:
            return "general_error"
    
    def _fallback_analysis(self, error_log: str) -> dict:
        """Provide fallback analysis when AI fails"""
        common_fixes = {
            "undefined control sequence": {
                "explanation": "An undefined LaTeX command was used.",
                "suggestion": "Check for typos in command names or add missing packages.",
                "fix_type": "undefined_command"
            },
            "missing $ inserted": {
                "explanation": "Math mode syntax error detected.",
                "suggestion": "Ensure all mathematical expressions are properly enclosed in $...$ or \\[...\\].",
                "fix_type": "math_mode_error"
            },
            "file not found": {
                "explanation": "A referenced file (image or package) could not be found.",
                "suggestion": "Check file paths and ensure all referenced files exist.",
                "fix_type": "file_not_found"
            }
        }
        
        for error_pattern, fix in common_fixes.items():
            if error_pattern.lower() in error_log.lower():
                return fix
        
        return {
            "explanation": "Unable to automatically determine the specific error.",
            "suggestion": "Please check the LaTeX compilation log for detailed error messages.",
            "fix_type": "unknown_error"
        }