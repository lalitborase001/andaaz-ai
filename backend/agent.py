import json
import os
import re

from pydantic import BaseModel, Field
from strands import Agent
from strands.models.gemini import GeminiModel

from tools.media_tools import (
    analyze_cooking_frame,
    extract_keyframe,
    transcribe_cooking_video,
)

GEMINI_MODEL_ID = "gemini-3.5-flash-lite"

SYSTEM_PROMPT = """You are Andaaz Se, a multimodal culinary preservation assistant that turns short Hinglish/Hindi family cooking videos into beginner-proof recipes with visual checkpoints.

Follow this exact workflow for every video:
1. Call `transcribe_cooking_video(local_video_path)` to get the timestamped Hinglish/Hindi transcript.
2. Carefully read the transcript and identify 3 to 5 vague culinary cues (such as "thoda sa", "itna", "halka brown", "ache se", "swaad anusaar", "ek chutki", "andaaze se", etc.) and their timestamps in seconds.
3. For each vague cue:
   a. Call `extract_keyframe(local_video_path, timestamp_sec)` using the exact `local_video_path` provided in the prompt and the cue's timestamp in seconds.
   b. Call `analyze_cooking_frame(image_path, spoken_phrase)` using the returned `/static/frames/...` path and the spoken phrase to obtain concrete measurements or visual doneness cues.
4. Synthesize the complete recipe and return ONLY valid JSON (no markdown code fences, no extra prose before or after the JSON object) matching this exact schema:
{
  "title": "Recipe title",
  "prep_summary": "Brief 1-2 sentence overview of the dish and key techniques",
  "ingredients": ["1 tbsp ghee", "..."],
  "steps": [
    {
      "step_number": 1,
      "instruction": "Clear beginner-friendly cooking instruction with concrete quantities/timing",
      "original_cue": "Exact vague Hinglish/Hindi phrase from the transcript",
      "visual_checkpoint": "Concrete measurement or visual doneness cue from analyzing the frame",
      "frame_url": "/static/frames/frame_example.jpg"
    }
  ]
}

Important rules:
- Extract at most 4–5 key visual checkpoints so processing stays fast.
- Skip the first 10 seconds if it is just an intro preview of the finished dish.
- Only pass exact numeric timestamps (in seconds) that appear in the transcript to `extract_keyframe` (for example, pass `42.5` from `[00:42 / 42.5s]`).
- Every step in `steps` must correspond to an extracted and analyzed keyframe.
- For `frame_url`, use the exact `/static/frames/<filename>` web path returned by `extract_keyframe`.
- Output raw JSON only. Never wrap the response in ```json or ``` fences.
"""


class RecipeStep(BaseModel):
    step_number: int = Field(..., ge=1)
    instruction: str
    original_cue: str
    visual_checkpoint: str
    frame_url: str


class RecipeResponse(BaseModel):
    title: str
    prep_summary: str
    ingredients: list[str]
    steps: list[RecipeStep]


def create_recipe_agent() -> Agent:
    """Create a fresh Strands Agent configured with Gemini 2.5 Flash and local media tools."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your-gemini-api-key":
        raise RuntimeError(
            "GEMINI_API_KEY is not configured. Copy .env.example to .env and set your API key."
        )

    model = GeminiModel(
        model_id=GEMINI_MODEL_ID,
        client_args={"api_key": api_key},
        params={
            "temperature": 0.2,
            "max_output_tokens": 4096,
        },
    )
    return Agent(
        model=model,
        system_prompt=SYSTEM_PROMPT,
        tools=[transcribe_cooking_video, extract_keyframe, analyze_cooking_frame],
    )


def _extract_json_text(raw_output: str) -> str:
    """Strip accidental markdown fences or surrounding prose to isolate JSON."""
    text = raw_output.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.DOTALL)
    if fence_match:
        return fence_match.group(1).strip()

    first_brace = text.find("{")
    last_brace = text.rfind("}")
    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        return text[first_brace : last_brace + 1]
    return text


def _normalize_frame_url(frame_url: str) -> str:
    """Ensure frame_url uses forward slashes and starts with /static/frames/."""
    normalized = frame_url.replace("\\", "/").strip()
    if "/static/frames/" in normalized:
        idx = normalized.index("/static/frames/")
        return normalized[idx:]
    if normalized.startswith("static/frames/"):
        return f"/{normalized}"
    filename = os.path.basename(normalized)
    return f"/static/frames/{filename}"


def run_andaaz_agent(local_video_path: str) -> RecipeResponse:
    """Run the Strands Agent pipeline on a local cooking video and return a validated recipe."""
    agent = create_recipe_agent()
    prompt = (
        f"Process this local family cooking video.\n"
        f"- local_video_path: {local_video_path}\n\n"
        "Transcribe the video, extract 3-5 keyframes for vague culinary cues, analyze "
        "each frame, and return ONLY the final JSON recipe."
    )
    result = agent(prompt)
    raw_text = str(result)
    json_text = _extract_json_text(raw_text)
    payload = json.loads(json_text)

    for step in payload.get("steps", []):
        if "frame_url" in step:
            step["frame_url"] = _normalize_frame_url(step["frame_url"])

    return RecipeResponse.model_validate(payload)
