"""
Gemini API client tailored for CV and Resume generation and parsing.
"""

import os
import google.generativeai as genai
from typing import Optional, Dict, Any
from dotenv import load_dotenv

class CVClient:
    """Client for interacting with Gemini AI to generate and parse CV/Resume data."""
    
    def __init__(self, api_key: Optional[str] = None):
        load_dotenv()
        
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY must be provided either as parameter or environment variable")
        
        genai.configure(api_key=self.api_key)

        # Updated model selection policy
        self.model_name = os.getenv("GEMINI_MODEL") or "gemini-2.5-flash"
        try:
            self.model = genai.GenerativeModel(self.model_name)
        except Exception as e:
            raise RuntimeError(f"Failed to initialize model '{self.model_name}': {e}")
        
        self.request_timeout = int(os.getenv("GEMINI_REQUEST_TIMEOUT", "120"))
        
        # System prompts
        self.system_prompt_gen = self._get_gen_prompt()
        self.system_prompt_parse = self._get_parse_prompt()

    def _get_gen_prompt(self):
        return (
            """
You are an elite professional resume and CV writer.

Rules:
1. Prefer modern LATEX templates (moderncv, altacv).
2. Generate VALID LaTeX code.
3. Start with \\documentclass and end with \\end{document}.
4. NO markdown fencing.
"""
        )

    def _get_parse_prompt(self):
        return (
            """
Extract the CV information into a structured JSON format with the following keys:
- basics: {name, email, phone, summary, branding_title}
- work: [{company, position, startDate, endDate, summary, highlights[]}]
- education: [{institution, area, studyType, startDate, endDate}]
- skills: [{name, keywords[]}]
- projects: [{name, description, url}]

Return ONLY raw JSON. No markdown.
"""
        )
    
    def generate_cv(self, description: str, context: Optional[str] = None) -> str:
        full_prompt = self.system_prompt_gen
        if context:
            full_prompt += f"\n\nContext: {context}"
        full_prompt += f"\n\nDescription: {description}"
        
        try:
            response = self.model.generate_content(
                full_prompt,
                request_options={"timeout": self.request_timeout}
            )
            return response.text.strip()
        except Exception as e:
            raise RuntimeError(f"Failed to generate CV: {str(e)}")

    def parse_cv_text(self, cv_text: str) -> str:
        """Parses raw text CV into JSON."""
        prompt = f"{self.system_prompt_parse}\n\nCSV TEXT:\n{cv_text}"
        response = self.model.generate_content(prompt)
        return response.text.strip()

    def modify_cv(self, current_latex: str, instruction: str) -> str:
        """Modifies existing LaTeX code based on user instruction."""
        prompt = (
            "You are a professional CV editor. Your task is to modify the provided LaTeX code "
            "based on the user's specific instruction.\n\n"
            "Rules:\n"
            "1. Return ONLY the full, valid, modified LaTeX code.\n"
            "2. Do not explain changes.\n"
            "3. Ensure the code remains compilable.\n"
            "4. NO markdown fencing.\n\n"
            f"INSTRUCTION: {instruction}\n\n"
            f"CURRENT LATEX:\n{current_latex}"
        )
        
        try:
            response = self.model.generate_content(
                prompt, 
                request_options={"timeout": self.request_timeout}
            )
            return response.text.strip()
        except Exception as e:
            raise RuntimeError(f"Failed to modify CV: {str(e)}")
