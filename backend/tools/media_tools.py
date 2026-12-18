import json
import os
import re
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

_whisper_model = WhisperModel("tiny", device="cpu", compute_type="int8")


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

        segments_iter, info = _whisper_model.transcribe(temp_mp3_path, vad_filter=True)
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


def _extract_json_object(raw_text: str) -> dict:
    """Parse a JSON object from model output, stripping accidental markdown fences."""
    text = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()
    else:
        first_brace = text.find("{")
        last_brace = text.rfind("}")
        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
            text = text[first_brace : last_brace + 1]
    return json.loads(text)


def _resolve_reference_frame_path(reference_frame_url: str) -> str | None:
    """Safely resolve a reference frame URL under static/frames/, or return None."""
    if not reference_frame_url:
        return None
    cleaned = reference_frame_url.strip()
    if cleaned.startswith("data:") or cleaned.startswith("http://") or cleaned.startswith("https://"):
        return None

    rel_path = cleaned.lstrip("/\\").replace("/", os.sep).replace("\\", os.sep)
    candidate = os.path.abspath(os.path.join(BACKEND_DIR, rel_path))
    frames_root = os.path.abspath(FRAMES_DIR)
    if candidate.startswith(frames_root + os.sep) and os.path.isfile(candidate):
        return candidate
    return None


def compare_pan_photos(
    reference_path: str,
    user_image_bytes: bytes,
    step_instruction: str,
    visual_checkpoint: str,
    user_mime_type: str = "image/jpeg",
) -> dict:
    """Compare a beginner's pan photo against the reference keyframe using Gemini Vision."""
    client = _get_genai_client()
    resolved_ref = _resolve_reference_frame_path(reference_path)

    contents: list = []
    if resolved_ref is not None:
        with open(resolved_ref, "rb") as ref_file:
            ref_bytes = ref_file.read()
        contents.append(types.Part.from_bytes(data=ref_bytes, mime_type="image/jpeg"))
        contents.append(
            types.Part.from_bytes(data=user_image_bytes, mime_type=user_mime_type)
        )
        prompt = (
            "You are a warm, practical Indian home-cooking mentor helping a beginner.\n"
            "Image 1 is the target Reference Checkpoint frame from the family recipe video.\n"
            "Image 2 is the beginner's current pan photo.\n\n"
            f"Step instruction: {step_instruction}\n"
            f"Target visual checkpoint: {visual_checkpoint}\n\n"
            "Compare Image 2 directly against Image 1 and the target visual checkpoint "
            "(focusing on color, browning, moisture/reduction, bubbling, or oil/ghee separation). "
            "Return ONLY valid JSON with no markdown fences matching this schema:\n"
            "{\n"
            '  "status": "ready" | "almost" | "needs_work",\n'
            '  "match_score": <integer 0-100>,\n'
            '  "verdict": "<short 4-6 word headline>",\n'
            '  "feedback": "<1-2 concrete sentences comparing color, texture, or oil separation against the reference frame>",\n'
            '  "next_action": "<one clear immediate cooking action>"\n'
            "}"
        )
    else:
        contents.append(
            types.Part.from_bytes(data=user_image_bytes, mime_type=user_mime_type)
        )
        prompt = (
            "You are a warm, practical Indian home-cooking mentor helping a beginner.\n"
            "The reference keyframe is unavailable, so evaluate the beginner's current pan photo "
            "directly against the step instruction and target visual checkpoint.\n\n"
            f"Step instruction: {step_instruction}\n"
            f"Target visual checkpoint: {visual_checkpoint}\n\n"
            "Evaluate color, browning, moisture/reduction, bubbling, or oil/ghee separation. "
            "Return ONLY valid JSON with no markdown fences matching this schema:\n"
            "{\n"
            '  "status": "ready" | "almost" | "needs_work",\n'
            '  "match_score": <integer 0-100>,\n'
            '  "verdict": "<short 4-6 word headline>",\n'
            '  "feedback": "<1-2 concrete sentences describing what you see vs the target visual checkpoint>",\n'
            '  "next_action": "<one clear immediate cooking action>"\n'
            "}"
        )

    contents.append(prompt)

    response = client.models.generate_content(
        model=GEMINI_MODEL_ID,
        contents=contents,
        config=types.GenerateContentConfig(
            temperature=0.2,
            max_output_tokens=400,
            response_mime_type="application/json",
        ),
    )

    raw_text = (response.text or "").strip()
    parsed = _extract_json_object(raw_text)

    raw_status = str(parsed.get("status", "almost")).strip().lower()
    if raw_status not in {"ready", "almost", "needs_work"}:
        raw_status = "almost"

    try:
        score = int(round(float(parsed.get("match_score", 50))))
    except (TypeError, ValueError):
        score = 50
    score = max(0, min(100, score))

    return {
        "status": raw_status,
        "match_score": score,
        "verdict": str(parsed.get("verdict", "Keep watching the pan")).strip(),
        "feedback": str(parsed.get("feedback", "")).strip(),
        "next_action": str(parsed.get("next_action", "")).strip(),
    }
