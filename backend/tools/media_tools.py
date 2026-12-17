import os
import subprocess
import tempfile
import uuid

from faster_whisper import WhisperModel
from google import genai
from google.genai import types
from strands import tool

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES_DIR = os.path.join(BACKEND_DIR, "static", "frames")
GEMINI_MODEL_ID = "gemini-3.5-flash-lite"

_whisper_model: WhisperModel | None = None


def _get_whisper_model() -> WhisperModel:
    """Lazy-load and cache the local faster-whisper model."""
    global _whisper_model
    if _whisper_model is None:
        _whisper_model = WhisperModel("base", device="cpu", compute_type="int8")
    return _whisper_model


def _format_mm_ss(seconds: float) -> str:
    """Format seconds into MM:SS."""
    total_sec = max(0, int(seconds))
    mins, secs = divmod(total_sec, 60)
    return f"{mins:02d}:{secs:02d}"


def _get_video_duration(video_path: str) -> float | None:
    """Return total video duration in seconds using ffprobe, or None if unavailable."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        video_path,
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode == 0 and result.stdout.strip():
            return float(result.stdout.strip())
    except Exception:
        pass
    return None


def _get_genai_client() -> genai.Client:
    """Create a Google GenAI client using GEMINI_API_KEY from environment."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your-gemini-api-key":
        raise RuntimeError(
            "GEMINI_API_KEY is not configured. Copy .env.example to .env and set your API key."
        )
    return genai.Client(api_key=api_key)


def _resolve_local_path(path: str) -> str:
    """Resolve a local file path from CWD, backend root, or /static/... URL path."""
    cleaned = path.strip()
    if os.path.exists(cleaned):
        return cleaned

    rel_path = cleaned.lstrip("/\\").replace("/", os.sep).replace("\\", os.sep)
    candidate = os.path.join(BACKEND_DIR, rel_path)
    if os.path.exists(candidate):
        return candidate

    raise FileNotFoundError(f"File not found: {path}")


@tool
def transcribe_cooking_video(local_video_path: str) -> str:
    """Extract audio with FFmpeg and transcribe speech locally using faster-whisper.

    Args:
        local_video_path: Path to the local cooking video file.

    Returns:
        Total video duration followed by timestamped transcript lines formatted as
        "[MM:SS / {segment.start:.1f}s] {segment.text}".
    """
    video_path = _resolve_local_path(local_video_path)
    duration_sec = _get_video_duration(video_path)

    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp_file:
        temp_mp3_path = tmp_file.name

    try:
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            video_path,
            "-vn",
            "-acodec",
            "libmp3lame",
            "-q:a",
            "4",
            temp_mp3_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode != 0 or not os.path.exists(temp_mp3_path):
            raise RuntimeError(
                f"ffmpeg failed to extract audio from '{video_path}': {result.stderr.strip()}"
            )

        if os.path.getsize(temp_mp3_path) == 0:
            dur_val = duration_sec or 0.0
            header = f"Total Video Duration: {_format_mm_ss(dur_val)} ({dur_val:.1f}s)"
            print(header)
            return f"{header}\n[00:00 / 0.0s] (No spoken audio detected)"

        model = _get_whisper_model()
        segments_iter, info = model.transcribe(temp_mp3_path, beam_size=5)
        segments = list(segments_iter)

        if duration_sec is None:
            if segments:
                duration_sec = float(segments[-1].end)
            elif getattr(info, "duration", None):
                duration_sec = float(info.duration)
            else:
                duration_sec = 0.0

        header = f"Total Video Duration: {_format_mm_ss(duration_sec)} ({duration_sec:.1f}s)"
        print(header)

        lines = [header]
        for segment in segments:
            text = segment.text.strip()
            if text:
                mm_ss = _format_mm_ss(segment.start)
                lines.append(f"[{mm_ss} / {segment.start:.1f}s] {text}")

        if len(lines) == 1:
            lines.append("[00:00 / 0.0s] (No spoken audio detected)")

        return "\n".join(lines)
    finally:
        if os.path.exists(temp_mp3_path):
            try:
                os.remove(temp_mp3_path)
            except OSError:
                pass


@tool
def extract_keyframe(local_video_path: str, timestamp_sec: float) -> str:
    """Extract a single JPEG keyframe from a local video file at the given timestamp.

    Args:
        local_video_path: Path to the local video file.
        timestamp_sec: Timestamp in seconds where the frame should be extracted.

    Returns:
        Web URL path to the saved JPEG frame (e.g., "/static/frames/frame_...jpg").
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

    return f"/static/frames/{filename}"


@tool
def analyze_cooking_frame(image_path: str, spoken_phrase: str) -> str:
    """Analyze a cooking video keyframe with Gemini 2.5 Flash Vision.

    Translates vague Hinglish/Hindi gestures or textures into concrete measurements
    or beginner-friendly visual doneness cues in 1-2 sentences.

    Args:
        image_path: Path or /static/frames/... URL to the extracted JPEG frame.
        spoken_phrase: The vague spoken phrase from the transcript at this timestamp.

    Returns:
        A concise 1-2 sentence concrete measurement or visual doneness cue.
    """
    resolved_image_path = _resolve_local_path(image_path)
    with open(resolved_image_path, "rb") as image_file:
        image_bytes = image_file.read()

    client = _get_genai_client()
    prompt = (
        f'The cook says: "{spoken_phrase}". '
        "Inspect this cooking frame and translate the vague gesture, quantity, "
        "or texture into a concrete kitchen measurement (e.g., teaspoons, "
        "tablespoons, cups) or a clear visual doneness cue (e.g., color, "
        "bubbling, oil separation, consistency). Respond in 1-2 concise, "
        "beginner-friendly sentences."
    )

    response = client.models.generate_content(
        model=GEMINI_MODEL_ID,
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"),
            prompt,
        ],
        config=types.GenerateContentConfig(
            temperature=0.2,
            max_output_tokens=300,
        ),
    )
    return (response.text or "").strip()
