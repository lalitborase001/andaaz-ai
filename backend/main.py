import json
import os
import shutil
import uuid

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from agent import RecipeResponse, run_andaaz_agent

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BACKEND_DIR, "static")
FRAMES_DIR = os.path.join(STATIC_DIR, "frames")
UPLOADS_DIR = os.path.join(BACKEND_DIR, "uploads")

load_dotenv(os.path.join(BACKEND_DIR, ".env"))

os.makedirs(FRAMES_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)

app = FastAPI(
    title="Andaaz Se API",
    description="Local multimodal culinary preservation pipeline for Hinglish/Hindi cooking videos.",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/health")
def health_check() -> dict[str, str]:
    """Simple health check endpoint."""
    return {"status": "ok"}


@app.post("/api/process-video", response_model=RecipeResponse)
def process_video(file: UploadFile = File(...)) -> RecipeResponse:
    """Upload a cooking video locally and extract a beginner-proof recipe via Gemini."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your-gemini-api-key":
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is not configured. Copy .env.example to .env and set your API key.",
        )

    if not file.filename:
        raise HTTPException(status_code=400, detail="Uploaded file must have a filename.")

    _, ext = os.path.splitext(file.filename)
    ext = ext.lower() if ext else ".mp4"
    unique_filename = f"{uuid.uuid4().hex}{ext}"
    local_video_path = os.path.join(UPLOADS_DIR, unique_filename)

    try:
        with open(local_video_path, "wb") as out_file:
            shutil.copyfileobj(file.file, out_file)
    finally:
        file.file.close()

    try:
        return run_andaaz_agent(local_video_path)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Agent returned invalid recipe JSON: {exc}",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Video processing failed: {exc}",
        ) from exc
