import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output"
CACHE_DIR = DATA_DIR / "cache"
INPUT_DIR = DATA_DIR / "input"
LOGS_DIR = PROJECT_ROOT / "logs"

# Create directories if they don't exist
for directory in [DATA_DIR, OUTPUT_DIR, CACHE_DIR, INPUT_DIR, LOGS_DIR]:
    directory.mkdir(exist_ok=True)

# API Keys
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# Model settings - Primary (Gemini)
PRIMARY_MODEL_NAME = "gemini-2.0-flash-exp"
PRIMARY_PROVIDER = "google"

# Model settings - Fallback (Groq)
# Allow override via environment variable GROQ_MODEL; default to llama3-70b-8192 as requested
FALLBACK_MODEL_NAME = os.getenv("GROQ_MODEL", "llama3-70b-8192")
FALLBACK_PROVIDER = "groq"

# Common model settings
TEMPERATURE = 0.7
MAX_TOKENS = 8192

# Request timeouts
REQUEST_TIMEOUT = 30
ARXIV_TIMEOUT = 10

# LaTeX settings
LATEX_COMPILER = "tectonic"
PDF_OUTPUT_DIR = OUTPUT_DIR

# Streamlit settings
STREAMLIT_PORT = 8501
STREAMLIT_HOST = "localhost"

# API Fallback settings
ENABLE_FALLBACK = True
QUOTA_ERROR_KEYWORDS = [
    "quota exceeded",
    "rate limit",
    "rate_limit_exceeded",
    "too many requests",
    "resource exhausted",
    "request too large",
    "tokens per minute",
    "billing",
    "usage limit"
]

# PDF Processing Configuration
PDF_TIMEOUT = 30  # seconds
MAX_PDF_SIZE = 50 * 1024 * 1024  # 50MB

# LaTeX Configuration
LATEX_TIMEOUT = 60  # seconds
LATEX_COMPILERS = ["tectonic", "pdflatex", "xelatex"]

# Logging Configuration
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# Create directories if they don't exist
for directory in [OUTPUT_DIR, INPUT_DIR, CACHE_DIR, LOGS_DIR]:
    directory.mkdir(parents=True, exist_ok=True)