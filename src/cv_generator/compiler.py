"""
LaTeX compiler tailored for CV generation with engine auto-detection.
"""

import os
import subprocess
import tempfile
import shutil
import re
from pathlib import Path
from typing import Optional, Tuple, List

class CVCompiler:
    """Handles compilation of CV LaTeX code to PDF with engine detection."""
    
    def __init__(self, default_engine: str = "pdflatex"):
        self.default_engine = default_engine
    
    def detect_engine(self, latex_code: str) -> str:
        """
        Detects the best LaTeX engine based on code content.
        Priority:
        1. Magic comment: % !TeX program = xelatex
        2. Packages: fontspec -> xelatex
        3. Default
        """
        # Check for magic comment
        match = re.search(r'%\s*!TeX\s+program\s*=\s*(\w+)', latex_code, re.IGNORECASE)
        if match:
            return match.group(1).lower()
        
        # Check for packages identifying newer engines
        if r'\usepackage{fontspec}' in latex_code or r'\RequirePackage{fontspec}' in latex_code:
            return 'xelatex'
        
        if r'\documentclass{altacv}' in latex_code: # altacv often needs xelatex for academicons/fontawesome usually
            return 'xelatex'

        return self.default_engine

    def compile_latex_to_pdf(
        self, 
        latex_code: str, 
        output_path: Optional[str] = None,
        working_dir: Optional[str] = None
    ) -> Tuple[str, str]:
        
        if working_dir is None:
            working_dir = tempfile.mkdtemp()
            cleanup_temp = True
        else:
            cleanup_temp = False
        
        try:
            # Create temporary LaTeX file
            tex_file = os.path.join(working_dir, "cv.tex")
            with open(tex_file, 'w', encoding='utf-8') as f:
                f.write(latex_code)
            
            # Detect engine
            primary_engine = self.detect_engine(latex_code)
            
            # Compile
            pdf_path, log = self._run_compilation(tex_file, working_dir, primary_engine)
            
            # Move PDF
            if output_path:
                final_pdf_path = Path(output_path)
                final_pdf_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(pdf_path, final_pdf_path)
                pdf_path = str(final_pdf_path)
            
            return pdf_path, log
            
        finally:
            if cleanup_temp and os.path.exists(working_dir):
                shutil.rmtree(working_dir, ignore_errors=True)
    
    def _run_compilation(self, tex_file: str, working_dir: str, primary_engine: str) -> Tuple[str, str]:
        compilation_log = []
        pdf_path = tex_file.replace('.tex', '.pdf')
        
        # Strategy: Try detected engine, then fallback to others if it wasn't explicitly forced by magic comment
        # If magic comment was present, we might still want to try others if it fails, but less likely to work.
        # Simple fallback strategy: Primary -> Others
        
        engines = [primary_engine]
        defaults = ["xelatex", "pdflatex", "lualatex"]
        for e in defaults:
            if e not in engines:
                engines.append(e)
                
        for engine in engines:
            try:
                compilation_log.append(f"\n=== Trying engine: {engine} ===")
                
                # Run twice for references
                success = True
                for i in range(2):
                    cmd = [
                        engine,
                        "-interaction=nonstopmode",
                        "-output-directory", working_dir,
                        os.path.basename(tex_file)
                    ]
                    
                    res = subprocess.run(
                        cmd, 
                        capture_output=True, 
                        text=True, 
                        cwd=working_dir,
                        timeout=60,
                        encoding='utf-8', 
                        errors='replace'
                    )
                    
                    compilation_log.append(f"Run {i+1}:\n{res.stdout}")
                    if res.returncode != 0:
                        success = False
                        break
                
                if success and os.path.exists(pdf_path):
                    return pdf_path, "\n".join(compilation_log)
                
            except Exception as e:
                compilation_log.append(f"Engine {engine} failed: {e}")
                continue
                
        raise RuntimeError(f"Compilation failed with all engines. Logs:\n" + "\n".join(compilation_log))
