import sys
from pathlib import Path
import streamlit.web.cli as stcli
import os

def main():
    """Main entry point for the ResearchGPT application."""
    # Set up paths
    project_root = Path(__file__).parent
    src_dir = project_root / "src"
    
    # Add src to path for imports
    sys.path.insert(0, str(src_dir))
    
    # Set the frontend file path
    frontend_path = src_dir / "frontend" / "frontend.py"
    
    if not frontend_path.exists():
        print(f"Error: Frontend file not found at {frontend_path}")
        return 1
    
    # Configure Streamlit to run the frontend
    sys.argv = [
        "streamlit",
        "run",
        str(frontend_path),
        "--server.port=8501",
        "--server.address=localhost"
    ]
    
    # Run Streamlit
    stcli.main()
    return 0

if __name__ == "__main__":
    sys.exit(main())