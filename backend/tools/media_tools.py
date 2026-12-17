import os
import subprocess
import tempfile
import uuid

from google import genai
from google.genai import types
from strands import tool

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES_DIR = os.path.join(BACKEND_DIR, "static", "frames")
GEMINI_MODEL_ID = "gemini-3.5-flash-lite"
INLINE_AUDIO_MAX_BYTES = 18 * 1024 * 1024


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
    """Extract audio with FFmpeg and transcribe Hinglish/Hindi speech using Gemini.

    Args:
        local_video_path: Path to the local cooking video file.

    Returns:
        A timestamped Hinglish/Hindi transcript grouped into ~5-second chunks,
        such as "[12.4s] thoda sa ghee daal do".
    """
    video_path = _resolve_local_path(local_video_path)
    client = _get_genai_client()

    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp_file:
        temp_mp3_path = tmp_file.name

    uploaded_file = None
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

        file_size = os.path.getsize(temp_mp3_path)
        if file_size == 0:
            return "[0.0s] (No spoken audio detected)"

        if file_size <= INLINE_AUDIO_MAX_BYTES:
            with open(temp_mp3_path, "rb") as audio_file:
                audio_bytes = audio_file.read()
            audio_part = types.Part.from_bytes(data=audio_bytes, mime_type="audio/mp3")
        else:
            uploaded_file = client.files.upload(file=temp_mp3_path)
            audio_part = uploaded_file

        prompt = (
            "Listen carefully to this Hindi/Hinglish cooking audio. "
            "Transcribe the spoken audio verbatim in Romanized Hinglish/Hindi "
            "(preserve exact culinary phrases like 'thoda sa', 'itna', 'halka brown', "
            "'ache se', 'swaad anusaar', 'ek chutki', etc.). "
            "Group the transcript into roughly 5-second chunks, each on a new line "
            "prefixed with its start timestamp in seconds like:\n"
            "[0.0s] ...\n"
            "[5.2s] ...\n"
            "[12.4s] thoda sa ghee daal do\n"
            "Return only the timestamped transcript lines with no extra commentary."
        )

        response = client.models.generate_content(
            model=GEMINI_MODEL_ID,
            contents=[audio_part, prompt],
            config=types.GenerateContentConfig(temperature=0.1),
        )
        transcript_text = (response.text or "").strip()
        return transcript_text if transcript_text else "[0.0s] (No spoken audio detected)"
    finally:
        if uploaded_file is not None and getattr(uploaded_file, "name", None):
            try:
                client.files.delete(name=uploaded_file.name)
            except Exception:
                pass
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
