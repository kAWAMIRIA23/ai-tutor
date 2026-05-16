"""
Hugging Face Spaces entry point for AI Tutor Agent
Run the FastAPI server for the ai-study-buddy frontend
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Setup paths
_PROJECT_ROOT = Path(__file__).resolve().parent
_APP_DIR = _PROJECT_ROOT / "learning-agent" / "app"
sys.path.insert(0, str(_APP_DIR))
os.chdir(_PROJECT_ROOT / "learning-agent")

load_dotenv(_PROJECT_ROOT / ".env")
load_dotenv(_PROJECT_ROOT / "learning-agent" / ".env")

# Import and run the API server
from app.api_server import app  # noqa: E402

if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", 7860))  # HF Spaces default port is 7860
    host = os.getenv("HOST", "0.0.0.0")
    
    uvicorn.run(app, host=host, port=port)
