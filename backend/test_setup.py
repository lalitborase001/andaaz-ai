import os
import sys

from dotenv import load_dotenv
from strands import Agent
from strands.models.gemini import GeminiModel


def main() -> int:
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    env_path = os.path.join(backend_dir, ".env")
    load_dotenv(env_path)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "your-gemini-api-key":
        print(
            "Error: GEMINI_API_KEY is not configured. Copy .env.example to .env and set your API key.",
            file=sys.stderr,
        )
        return 1

    print("GEMINI_API_KEY found. Testing Strands Agent with GeminiModel...")
    try:
        model = GeminiModel(
            model_id="gemini-3.5-flash-lite",
            client_args={"api_key": os.getenv("GEMINI_API_KEY")},
        )
        agent = Agent(model=model)
        response = agent('Reply with exactly: "Andaaz Se is ready!"')
        print(str(response).strip().strip('"'))
        return 0
    except Exception as exc:
        print(f"Gemini smoke test failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
