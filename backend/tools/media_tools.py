import json
import os
import subprocess
import time
import urllib.parse
import urllib.request
import uuid

import boto3
from botocore.config import Config
from strands import tool

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES_DIR = os.path.join(BACKEND_DIR, "static", "frames")
NOVA_PRO_MODEL_ID = "us.amazon.nova-pro-v1:0"
SUPPORTED_TRANSCRIBE_FORMATS = {"mp3", "mp4", "wav", "flac", "ogg", "amr", "webm", "m4a"}

_CLIENTS: dict[tuple[str, str], object] = {}


def _get_aws_region() -> str:
    return os.getenv("AWS_REGION", "us-east-1")


def _get_client(service_name: str):
    """Return a cached boto3 client configured with adaptive retries."""
    region = _get_aws_region()
    key = (service_name, region)
    if key not in _CLIENTS:
        config = Config(retries={"max_attempts": 5, "mode": "adaptive"})
        _CLIENTS[key] = boto3.client(service_name, region_name=region, config=config)
    return _CLIENTS[key]


def _resolve_local_path(path: str) -> str:
    """Resolve an existing file path from CWD or backend root."""
    if os.path.exists(path):
        return path
    candidate = os.path.join(BACKEND_DIR, path)
    if os.path.exists(candidate):
        return candidate
    raise FileNotFoundError(f"File not found: {path}")


def _chunk_transcript_items(items: list[dict], chunk_seconds: float = 5.0) -> str:
    """Group Transcribe word items into timestamped ~5-second chunks."""
    chunks: list[str] = []
    current_start: float | None = None
    current_tokens: list[str] = []

    for item in items:
        item_type = item.get("type")
        alternatives = item.get("alternatives") or []
        if not alternatives:
            continue
        content = alternatives[0].get("content", "").strip()
        if not content:
            continue

        if item_type == "pronunciation":
            start_time = float(item["start_time"])
            if current_start is None:
                current_start = start_time
            elif (start_time - current_start) >= chunk_seconds and current_tokens:
                chunks.append(f"[{current_start:.1f}s] {' '.join(current_tokens)}")
                current_start = start_time
                current_tokens = []
            current_tokens.append(content)
        elif item_type == "punctuation" and current_tokens:
            current_tokens[-1] = f"{current_tokens[-1]}{content}"

    if current_start is not None and current_tokens:
        chunks.append(f"[{current_start:.1f}s] {' '.join(current_tokens)}")

    return "\n".join(chunks)


@tool
def transcribe_cooking_video(s3_uri: str) -> str:
    """Transcribe a Hinglish/Hindi cooking video stored in S3 using Amazon Transcribe.

    Args:
        s3_uri: The S3 URI of the uploaded video (e.g., "s3://bucket-name/uploads/video.mp4").

    Returns:
        A timestamped transcript grouped into ~5-second chunks, such as
        "[12.4s] thoda sa ghee daal do".
    """
    transcribe = _get_client("transcribe")
    job_name = f"andaaz-{uuid.uuid4().hex[:12]}"

    parsed_uri = urllib.parse.urlparse(s3_uri)
    ext = os.path.splitext(parsed_uri.path)[1].lstrip(".").lower()

    job_kwargs: dict = {
        "TranscriptionJobName": job_name,
        "Media": {"MediaFileUri": s3_uri},
        "IdentifyMultipleLanguages": True,
        "LanguageOptions": ["en-IN", "hi-IN"],
    }
    if ext in SUPPORTED_TRANSCRIBE_FORMATS:
        job_kwargs["MediaFormat"] = ext

    transcribe.start_transcription_job(**job_kwargs)

    max_wait_seconds = 600
    poll_interval_seconds = 5
    elapsed = 0

    while elapsed < max_wait_seconds:
        status_resp = transcribe.get_transcription_job(TranscriptionJobName=job_name)
        job = status_resp["TranscriptionJob"]
        status = job["TranscriptionJobStatus"]

        if status == "COMPLETED":
            transcript_uri = job["Transcript"]["TranscriptFileUri"]
            with urllib.request.urlopen(transcript_uri, timeout=30) as resp:
                transcript_data = json.loads(resp.read().decode("utf-8"))

            results = transcript_data.get("results", {})
            items = results.get("items", [])
            chunked = _chunk_transcript_items(items, chunk_seconds=5.0)
            if chunked:
                return chunked

            transcripts = results.get("transcripts") or []
            if transcripts and transcripts[0].get("transcript"):
                return f"[0.0s] {transcripts[0]['transcript']}"
            return "[0.0s] (No spoken audio detected)"

        if status == "FAILED":
            reason = job.get("FailureReason", "Unknown transcription error")
            raise RuntimeError(f"Amazon Transcribe job '{job_name}' failed: {reason}")

        time.sleep(poll_interval_seconds)
        elapsed += poll_interval_seconds

    raise TimeoutError(
        f"Amazon Transcribe job '{job_name}' timed out after {max_wait_seconds} seconds."
    )


@tool
def extract_keyframe(local_video_path: str, timestamp_sec: float) -> str:
    """Extract a single JPEG keyframe from a local video file at the given timestamp.

    Args:
        local_video_path: Path to the local video file.
        timestamp_sec: Timestamp in seconds where the frame should be extracted.

    Returns:
        Relative path to the saved JPEG frame inside static/frames/.
    """
    video_path = _resolve_local_path(local_video_path)
    os.makedirs(FRAMES_DIR, exist_ok=True)

    safe_ts = max(0.0, float(timestamp_sec))
    ts_ms = int(round(safe_ts * 1000))
    filename = f"frame_{ts_ms}ms_{uuid.uuid4().hex[:8]}.jpg"
    output_abs_path = os.path.join(FRAMES_DIR, filename)

    cmd = [
        "ffmpeg",
        "-ss",
        f"{safe_ts:.3f}",
        "-i",
        video_path,
        "-frames:v",
        "1",
        "-q:v",
        "2",
        "-y",
        output_abs_path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0 or not os.path.exists(output_abs_path):
        raise RuntimeError(
            f"ffmpeg failed to extract keyframe at {safe_ts}s: {result.stderr.strip()}"
        )

    return os.path.join("static", "frames", filename)


@tool
def analyze_cooking_frame(image_path: str, spoken_phrase: str) -> str:
    """Analyze a cooking video keyframe with Amazon Bedrock Nova Pro Vision.

    Translates vague Hinglish/Hindi gestures or textures into concrete measurements
    or beginner-friendly visual doneness cues in 1-2 sentences.

    Args:
        image_path: Path to the extracted JPEG frame.
        spoken_phrase: The vague spoken phrase from the transcript at this timestamp.

    Returns:
        A concise 1-2 sentence concrete measurement or visual doneness cue.
    """
    resolved_image_path = _resolve_local_path(image_path)
    with open(resolved_image_path, "rb") as image_file:
        image_bytes = image_file.read()

    bedrock_runtime = _get_client("bedrock-runtime")
    response = bedrock_runtime.converse(
        modelId=NOVA_PRO_MODEL_ID,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "image": {
                            "format": "jpeg",
                            "source": {"bytes": image_bytes},
                        }
                    },
                    {
                        "text": (
                            f'The cook says: "{spoken_phrase}". '
                            "Inspect this cooking frame and translate the vague gesture, quantity, "
                            "or texture into a concrete kitchen measurement (e.g., teaspoons, "
                            "tablespoons, cups) or a clear visual doneness cue (e.g., color, "
                            "bubbling, oil separation, consistency). Respond in 1-2 concise, "
                            "beginner-friendly sentences."
                        )
                    },
                ],
            }
        ],
        inferenceConfig={
            "maxTokens": 300,
            "temperature": 0.2,
        },
    )

    content_blocks = response.get("output", {}).get("message", {}).get("content", [])
    text_parts = [block["text"] for block in content_blocks if "text" in block]
    return " ".join(text_parts).strip()
