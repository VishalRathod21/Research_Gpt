# AI Research Assistant

An AI-powered research assistant that helps with academic research by managing papers, extracting information, and generating summaries.

## Features

- PDF document processing and text extraction
- ArXiv paper search and download
- Reference management
- Interactive web interface
- Multi-model support (Gemini, Groq)

## Setup

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and fill in your API keys
4. Run the application:
   ```bash
   streamlit run main.py
   ```

## Project Structure

```
AI_Research_Assistant/
├── config/               # Configuration files
│   └── settings.py       # Application settings
├── data/                 # Data storage
│   ├── cache/           # Cached data
│   ├── input/           # User-uploaded files
│   └── output/          # Generated output files
├── src/                 # Source code
│   ├── core/            # Core functionality
│   ├── frontend/        # Web interface
│   └── tools/           # Utility tools
├── main.py              # Application entry point
├── requirements.txt     # Python dependencies
└── .env.example        # Example environment variables
```

## Environment Variables

- `GOOGLE_API_KEY`: Google API key for Gemini
- `GROQ_API_KEY`: Groq API key for Llama models
- `GROQ_MODEL`: (Optional) Override default Groq model

## Usage

1. Start the application:
   ```bash
   streamlit run main.py
   ```
2. Use the web interface to:
   - Search for papers on ArXiv
   - Upload and process PDFs
   - Manage references
   - Generate summaries and insights

## License

MIT License
