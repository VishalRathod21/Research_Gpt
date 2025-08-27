# Step1: Import deps
from langchain_core.tools import tool
from datetime import datetime
from pathlib import Path
import subprocess
import shutil
import re

@tool
def render_latex_pdf(latex_content: str) -> str:
    """Generate LaTeX document and automatically compile to PDF with references.

    Args:
        latex_content: The LaTeX document content as a string

    Returns:
        Path to the generated PDF file or error message
    """
    try:
        # Step2: Create directory
        output_dir = Path("output").absolute()
        output_dir.mkdir(exist_ok=True)
        
        # Step3: Setup filenames
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        tex_filename = f"paper_{timestamp}.tex"
        pdf_filename = f"paper_{timestamp}.pdf"
        bib_filename = f"references_{timestamp}.bib"
        
        # Step4: Generate references if citations exist
        citations = re.findall(r'\\cite\{([^}]+)\}', latex_content)
        if citations:
            # Create a basic .bib file with placeholder entries
            bib_content = ""
            for citation in set(citations):
                for cite_key in citation.split(','):
                    cite_key = cite_key.strip()
                    bib_content += f"""@article{{{cite_key},
    title={{Research Paper Title}},
    author={{Author Name}},
    journal={{Journal Name}},
    year={{2024}},
    note={{Please update with actual citation details}}
}}

"""
            
            bib_file = output_dir / bib_filename
            bib_file.write_text(bib_content)
            print(f"Generated references file: {bib_file}")
        
        # Step5: Clean and save LaTeX file
        # Fix escaped backslashes and newlines that may come from AI generation
        cleaned_latex = latex_content.replace('\\\\', '\\').replace('\\n', '\n')
        
        # Fix common LaTeX table issues that cause \noalign errors
        cleaned_latex = re.sub(r'\\begin\{tabular\}\{[^}]+\}\\', r'\\begin{tabular}{@{}lccc@{}}', cleaned_latex)
        cleaned_latex = re.sub(r'\\begin\{tabular\}\{[^}]+\}\s*\\\\', r'\\begin{tabular}{@{}lccc@{}}', cleaned_latex)
        
        tex_file = output_dir / tex_filename
        tex_file.write_text(cleaned_latex)
        print(f"LaTeX file saved: {tex_file}")
        
        # Step6: Compile to PDF using tectonic
        if shutil.which("tectonic"):
            print("Compiling LaTeX to PDF using tectonic...")
            
            # Run tectonic compilation
            result = subprocess.run(
                ["tectonic", tex_filename],
                cwd=output_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            pdf_file = output_dir / pdf_filename
            if pdf_file.exists():
                print(f"✅ PDF successfully generated: {pdf_file}")
                return f"PDF successfully generated at {pdf_file}"
            else:
                print(f"PDF compilation failed. Error: {result.stderr}")
                return f"LaTeX saved at {tex_file}. PDF compilation failed: {result.stderr[:200]}"
        
        else:
            return f"LaTeX file saved at {tex_file}. Install tectonic to generate PDF automatically."

    except subprocess.TimeoutExpired:
        return f"LaTeX compilation timed out. File saved at {tex_file}"
    except Exception as e:
        print(f"Error in PDF generation: {str(e)}")
        return f"Error occurred: {str(e)}. LaTeX file may still be saved."