from langchain_core.tools import tool
import requests
import re
from datetime import datetime
from pathlib import Path

@tool
def generate_references_bib(paper_titles: str) -> str:
    """Generate a references.bib file with proper citations for given paper titles.
    
    Args:
        paper_titles: Comma-separated string of paper titles to create citations for
        
    Returns:
        Path to the generated references.bib file
    """
    try:
        output_dir = Path("output").absolute()
        output_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        bib_filename = f"references_{timestamp}.bib"
        bib_file = output_dir / bib_filename
        
        bib_content = ""
        
        # Convert string to list if needed
        if isinstance(paper_titles, str):
            title_list = [title.strip() for title in paper_titles.split(',')]
        else:
            title_list = paper_titles
            
        for i, title in enumerate(title_list, 1):
            # Create a citation key from the title
            citation_key = re.sub(r'[^a-zA-Z0-9]', '', title.lower())[:20] + f"{i}"
            
            # Try to fetch paper info from arXiv API
            try:
                search_query = title.replace(" ", "+")
                arxiv_url = f"http://export.arxiv.org/api/query?search_query=ti:{search_query}&max_results=1"
                response = requests.get(arxiv_url, timeout=10)
                
                if response.status_code == 200:
                    content = response.text
                    
                    # Extract information using regex
                    authors_match = re.search(r'<name>(.*?)</name>', content)
                    published_match = re.search(r'<published>(.*?)</published>', content)
                    arxiv_id_match = re.search(r'<id>http://arxiv.org/abs/(.*?)</id>', content)
                    
                    authors = authors_match.group(1) if authors_match else "Unknown Author"
                    year = published_match.group(1)[:4] if published_match else str(datetime.now().year)
                    arxiv_id = arxiv_id_match.group(1) if arxiv_id_match else "unknown"
                    
                    # Create BibTeX entry
                    bib_entry = f"""@article{{{citation_key},
    title={{{title}}},
    author={{{authors}}},
    journal={{arXiv preprint arXiv:{arxiv_id}}},
    year={{{year}}},
    url={{https://arxiv.org/abs/{arxiv_id}}}
}}

"""
                else:
                    # Fallback entry if API fails
                    bib_entry = f"""@article{{{citation_key},
    title={{{title}}},
    author={{Unknown Author}},
    journal={{Research Paper}},
    year={{{datetime.now().year}}},
    note={{Citation details to be updated}}
}}

"""
                    
            except Exception as e:
                print(f"Error fetching info for '{title}': {e}")
                # Fallback entry
                bib_entry = f"""@article{{{citation_key},
    title={{{title}}},
    author={{Unknown Author}},
    journal={{Research Paper}},
    year={{{datetime.now().year}}},
    note={{Citation details to be updated}}
}}

"""
            
            bib_content += bib_entry
        
        # Write the .bib file
        bib_file.write_text(bib_content)
        print(f"References file generated: {bib_file}")
        
        return str(bib_file)
        
    except Exception as e:
        print(f"Error generating references: {e}")
        return f"Error generating references: {e}"

@tool 
def extract_citations_from_latex(latex_content: str) -> list:
    """Extract citation keys from LaTeX content to generate references.
    
    Args:
        latex_content: The LaTeX document content
        
    Returns:
        List of citation keys found in the document
    """
    # Find all \cite{} commands
    citations = re.findall(r'\\cite\{([^}]+)\}', latex_content)
    
    # Also find \citep{} and \citet{} commands
    citations.extend(re.findall(r'\\citep\{([^}]+)\}', latex_content))
    citations.extend(re.findall(r'\\citet\{([^}]+)\}', latex_content))
    
    # Split multiple citations in single command
    all_citations = []
    for citation in citations:
        all_citations.extend([c.strip() for c in citation.split(',')])
    
    return list(set(all_citations))  # Remove duplicates