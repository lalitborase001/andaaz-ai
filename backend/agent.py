import json
import os
import re

from botocore.config import Config
from pydantic import BaseModel, Field
from strands import Agent
from strands.models import BedrockModel

from tools.media_tools import (
    analyze_cooking_frame,
    extract_keyframe,
    transcribe_cooking_video,
)

NOVA_PRO_MODEL_ID = "us.amazon.nova-pro-v1:0"

SYSTEM_PROMPT = """You are AndaazAI, a multimodal culinary preservation assistant that turns short Hinglish/Hindi family cooking videos into beginner-proof recipes with visual checkpoints.

Follow this exact workflow for every video:
1. Call `transcribe_cooking_video(s3_uri)` to get the timestamped Hinglish/Hindi transcript.
2. Carefully read the transcript and identify 3 to 5 vague culinary cues (such as "thoda sa", "itna", "halka brown", "ache se", "swaad anusaar", "ek chutki", "andaaze se", etc.) and their timestamps in seconds.
3. For each vague cue:
   a. Call `extract_keyframe(local_video_path, timestamp_sec)` using the exact `local_video_path` provided in the prompt and the cue's timestamp in seconds.
   b. Call `analyze_cooking_frame(image_path, spoken_phrase)` using the returned frame path and the spoken phrase to obtain concrete measurements or visual doneness cues.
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
- Every step in `steps` must correspond to an extracted and analyzed keyframe.
- For `frame_url`, convert the relative path returned by `extract_keyframe` into a web path starting with `/static/frames/` using forward slashes (for example, `/static/frames/frame_12400ms_a1b2c3d4.jpg`).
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
    """Create a fresh Strands Agent configured with Amazon Nova Pro and media tools."""
    region_name = os.getenv("AWS_REGION", "us-east-1")
    model = BedrockModel(
        model_id=NOVA_PRO_MODEL_ID,
        region_name=region_name,
        max_tokens=4096,
        temperature=0.2,
        boto_client_config=Config(retries={"max_attempts": 5, "mode": "adaptive"}),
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


def process_cooking_video(local_video_path: str, s3_uri: str) -> RecipeResponse:
    """Run the Strands Agent pipeline on a cooking video and return a validated recipe."""
    agent = create_recipe_agent()
    prompt = (
        f"Process this family cooking video.\n"
        f"- local_video_path: {local_video_path}\n"
        f"- s3_uri: {s3_uri}\n\n"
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
