import json
import os
import shutil
import uuid

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from agent import RecipeResponse, process_cooking_video

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BACKEND_DIR, "static")
FRAMES_DIR = os.path.join(STATIC_DIR, "frames")
UPLOADS_DIR = os.path.join(BACKEND_DIR, "uploads")

load_dotenv(os.path.join(BACKEND_DIR, ".env"))

os.makedirs(FRAMES_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)

app = FastAPI(
    title="AndaazAI API",
    description="Multimodal culinary preservation pipeline for Hinglish/Hindi cooking videos.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

_s3_client = None


def _get_s3_client():
    global _s3_client
    if _s3_client is None:
        region = os.getenv("AWS_REGION", "us-east-1")
        _s3_client = boto3.client(
            "s3",
            region_name=region,
            config=Config(retries={"max_attempts": 5, "mode": "adaptive"}),
        )
    return _s3_client


@app.get("/health")
def health_check() -> dict[str, str]:
    """Simple health check endpoint."""
    return {"status": "ok"}


@app.post("/api/process-video", response_model=RecipeResponse)
def process_video(file: UploadFile = File(...)) -> RecipeResponse:
    """Upload a cooking video, store in S3, and extract a beginner-proof recipe."""
    bucket_name = os.getenv("S3_BUCKET_NAME", "").strip()
    if not bucket_name or bucket_name == "your-bucket-name":
        raise HTTPException(
            status_code=500,
            detail="S3_BUCKET_NAME is not configured. Copy .env.example to .env and set your bucket name.",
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

    s3_key = f"uploads/{unique_filename}"
    s3_uri = f"s3://{bucket_name}/{s3_key}"
    s3_client = _get_s3_client()

    extra_args = {}
    if file.content_type:
        extra_args["ContentType"] = file.content_type

    try:
        if extra_args:
            s3_client.upload_file(local_video_path, bucket_name, s3_key, ExtraArgs=extra_args)
        else:
            s3_client.upload_file(local_video_path, bucket_name, s3_key)
    except (ClientError, BotoCoreError) as exc:
        raise HTTPException(status_code=502, detail=f"S3 upload failed: {exc}") from exc

    try:
        return process_cooking_video(local_video_path=local_video_path, s3_uri=s3_uri)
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
