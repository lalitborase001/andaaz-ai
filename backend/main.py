import json
import os
import shutil
import uuid
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError

from agent import RecipeResponse, run_andaaz_agent
from tools.media_tools import compare_pan_photos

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


class PanCheckResponse(BaseModel):
    status: Literal["ready", "almost", "needs_work"]
    match_score: int = Field(..., ge=0, le=100)
    verdict: str
    feedback: str
    next_action: str


def _detect_image_mime_type(upload: UploadFile) -> str:
    content_type = (upload.content_type or "").lower()
    if content_type in {"image/jpeg", "image/jpg"}:
        return "image/jpeg"
    if content_type == "image/png":
        return "image/png"
    if content_type == "image/webp":
        return "image/webp"

    _, ext = os.path.splitext(upload.filename or "")
    ext = ext.lower()
    if ext == ".png":
        return "image/png"
    if ext == ".webp":
        return "image/webp"
    return "image/jpeg"


@app.post("/api/check-pan", response_model=PanCheckResponse)
def check_pan(
    user_image: UploadFile = File(...),
    reference_frame_url: str = Form(""),
    step_instruction: str = Form(...),
    visual_checkpoint: str = Form(...),
) -> PanCheckResponse:
    """Compare a beginner's pan photo against a step's reference keyframe."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your-gemini-api-key":
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is not configured. Copy .env.example to .env and set your API key.",
        )

    try:
        user_image_bytes = user_image.file.read()
    finally:
        user_image.file.close()

    if not user_image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded pan image is empty.")

    user_mime_type = _detect_image_mime_type(user_image)

    try:
        result = compare_pan_photos(
            reference_path=reference_frame_url,
            user_image_bytes=user_image_bytes,
            step_instruction=step_instruction,
            visual_checkpoint=visual_checkpoint,
            user_mime_type=user_mime_type,
        )
        return PanCheckResponse.model_validate(result)
    except (json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Vision comparison returned invalid JSON: {exc}",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Pan check failed: {exc}",
        ) from exc
