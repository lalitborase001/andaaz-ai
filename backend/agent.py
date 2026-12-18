import json
import os
import re
import time
from typing import Any, Optional

from pydantic import BaseModel, Field
from strands import Agent
from strands.hooks import AfterModelCallEvent, AfterToolCallEvent, HookProvider, HookRegistry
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


class TraceEvent(BaseModel):
    step_name: str
    status: str
    timestamp: str
    details: str
    payload: Optional[dict[str, Any]] = None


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
    agent_trace: list[TraceEvent] = Field(default_factory=list)


def _truncate_text(text: str, max_len: int = 220) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_len:
        return cleaned
    return f"{cleaned[: max_len - 3]}..."


def _sanitize_tool_input(tool_input: dict[str, Any]) -> dict[str, Any]:
    sanitized: dict[str, Any] = {}
    for key, value in tool_input.items():
        if key == "local_video_path" and isinstance(value, str):
            sanitized[key] = os.path.basename(value)
        elif isinstance(value, str) and len(value) > 160:
            sanitized[key] = _truncate_text(value, 160)
        else:
            sanitized[key] = value
    return sanitized


class AgentTraceCollector(HookProvider):
    """Strands HookProvider that records autonomous model reasoning and tool calls."""

    def __init__(self, start_time: float | None = None) -> None:
        self.start_time = start_time if start_time is not None else time.perf_counter()
        self.events: list[TraceEvent] = []

    def elapsed(self) -> str:
        return f"+{max(0.0, time.perf_counter() - self.start_time):.1f}s"

    def add_event(
        self,
        step_name: str,
        status: str,
        details: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        self.events.append(
            TraceEvent(
                step_name=step_name,
                status=status,
                timestamp=self.elapsed(),
                details=details,
                payload=payload,
            )
        )

    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:
        registry.add_callback(AfterModelCallEvent, self.on_after_model_call)
        registry.add_callback(AfterToolCallEvent, self.on_after_tool_call)

    def on_after_model_call(self, event: AfterModelCallEvent) -> None:
        if event.exception is not None or event.stop_response is None:
            return

        stop_reason = str(event.stop_response.stop_reason)
        message = event.stop_response.message or {}
        content_blocks = message.get("content") or []

        tool_names: list[str] = []
        reasoning_snippets: list[str] = []
        for block in content_blocks:
            if "toolUse" in block:
                tool_names.append(block["toolUse"].get("name", "unknown"))
            elif "text" in block and block["text"].strip():
                reasoning_snippets.append(block["text"].strip())

        if stop_reason == "tool_use" and tool_names:
            unique_tools = list(dict.fromkeys(tool_names))
            if "transcribe_cooking_video" in unique_tools:
                step_name = "Reasoning: Planning Media Pipeline"
            elif "extract_keyframe" in unique_tools or "analyze_cooking_frame" in unique_tools:
                step_name = "Reasoning: Analyzing Vague Cues"
            else:
                step_name = "Reasoning: Selecting Next Tool"

            if reasoning_snippets:
                details = _truncate_text(" ".join(reasoning_snippets), 200)
            else:
                details = f"Model scheduled autonomous tool call(s): {', '.join(tool_names)}"

            self.add_event(
                step_name=step_name,
                status="info",
                details=details,
                payload={"stop_reason": stop_reason, "planned_tools": tool_names},
            )

    def on_after_tool_call(self, event: AfterToolCallEvent) -> None:
        tool_name = event.tool_use.get("name", "unknown_tool")
        raw_input = dict(event.tool_use.get("input") or {})
        safe_input = _sanitize_tool_input(raw_input)

        result_blocks = (event.result or {}).get("content") or []
        output_texts = [
            block["text"] for block in result_blocks if isinstance(block, dict) and "text" in block
        ]
        output_text = "\n".join(output_texts).strip()

        duration_sec = round(event.duration, 2) if event.duration is not None else None
        duration_note = f" ({duration_sec:.2f}s)" if duration_sec is not None else ""

        if event.exception is not None:
            self.add_event(
                step_name=f"Tool Call: {tool_name}",
                status="info",
                details=f"Tool failed{duration_note}: {event.exception}",
                payload={"input": safe_input, "error": str(event.exception)},
            )
            return

        if tool_name == "transcribe_cooking_video":
            lines = [ln for ln in output_text.splitlines() if ln.strip()]
            first_line = lines[0] if lines else "Transcript generated"
            seg_count = max(0, len(lines) - 1) if first_line.startswith("Total Video Duration:") else len(lines)
            details = f"{first_line} — extracted {seg_count} timestamped segment(s){duration_note}"
        elif tool_name == "extract_keyframe":
            ts = safe_input.get("timestamp_sec", "?")
            details = f"Extracted keyframe at {ts}s -> {output_text or 'saved'}{duration_note}"
        elif tool_name == "analyze_cooking_frame":
            phrase = safe_input.get("spoken_phrase", "")
            details = f"Generated visual checkpoint for '{phrase}'{duration_note}"
        else:
            details = f"Completed {tool_name}{duration_note}"

        self.add_event(
            step_name=f"Tool Call: {tool_name}",
            status="success",
            details=details,
            payload={
                "input": safe_input,
                "output_preview": _truncate_text(output_text, 240) if output_text else "",
                "duration_sec": duration_sec,
            },
        )


def create_recipe_agent(hooks: list[HookProvider] | None = None) -> Agent:
    """Create a fresh Strands Agent configured with Gemini and local media tools."""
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
        hooks=hooks,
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
    collector = AgentTraceCollector()
    collector.add_event(
        step_name="Initializing Strands Agent",
        status="info",
        details=f"Initialized Strands Agent ({GEMINI_MODEL_ID}) with 3 multimodal kitchen tools",
        payload={
            "model_id": GEMINI_MODEL_ID,
            "video_file": os.path.basename(local_video_path),
            "tools": [
                "transcribe_cooking_video",
                "extract_keyframe",
                "analyze_cooking_frame",
            ],
        },
    )

    agent = create_recipe_agent(hooks=[collector])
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

    collector.add_event(
        step_name="Assembling Recipe",
        status="success",
        details=(
            f"Assembled '{payload.get('title', 'Recipe')}' with "
            f"{len(payload.get('ingredients', []))} ingredients and "
            f"{len(payload.get('steps', []))} visual checkpoints"
        ),
        payload={
            "ingredients_count": len(payload.get("ingredients", [])),
            "steps_count": len(payload.get("steps", [])),
        },
    )

    payload["agent_trace"] = [event.model_dump() for event in collector.events]
    return RecipeResponse.model_validate(payload)
