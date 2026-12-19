# 🍲 Andaaz AI

> **Turn Dadi's *"thoda sa"* into beginner-proof recipes with visual checkpoints.**

[![Built with AWS Strands Agents](https://img.shields.io/badge/AWS%20Open%20Source-Strands%20Agents%20SDK-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white)](https://github.com/strands-agents/sdk-python)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-Vite%20%2B%20Tailwind-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://vitejs.dev/)
[![Winter Hacks 2026](https://img.shields.io/badge/Winter%20Hacks-Bharat%20Builds%20Tour-D95D39?style=for-the-badge)](#)

**Built for Winter Hacks (Bharat Builds Tour by WeMakeDevs & AWS Builder Center).**

📺 **[Watch the 3-Minute Demo Video](#)** *(replace with your YouTube/Loom link)*

---

## ❄️ The Problem

Indian home cooking—especially classic winter dishes passed down from parents and grandparents—runs on ***andaaz*** (intuition), not measuring cups.

When you record your mom or dadi cooking, she says *"thoda sa ghee daal do"* or *"halka brown hone tak bhuno"* while gesturing at the pan. Standard transcription tools miss the hand gestures, spoon sizes, and visual cues like oil separation, leaving beginners guessing when they try to recreate family recipes on their own.

## ✨ The Solution

**Andaaz AI** is an autonomous multimodal culinary agent powered by the **AWS Strands Agents SDK**. Upload a short Hinglish or Hindi cooking clip, and the agent:

1. **Transcribes & Timestamps** Hinglish speech with `faster-whisper`.
2. **Detects Vague Cues** (*"thoda sa"*, *"halka sa"*, *"jab tak tel alag na ho"*).
3. **Slices Exact Keyframes** at those timestamps using **FFmpeg**.
4. **Translates Visuals to Measurements** using multimodal vision analysis to build a printable **Visual Checkpoint Recipe Card**.
5. **Verifies Your Pan Live ("Check My Pan")** by comparing a photo of your own pan side-by-side against the original video's reference keyframe.

---

## 🛠️ Built with AWS Open Source

Andaaz AI uses the official open-source **[AWS Strands Agents SDK](https://github.com/strands-agents/sdk-python)** as its core autonomous orchestration engine (`backend/agent.py`).

Instead of a static prompt wrapper, the Strands Agent autonomously plans and executes a multi-tool media pipeline (`transcribe_cooking_video` → `extract_keyframe` → `analyze_cooking_frame`), logging every reasoning step and tool invocation to the live **Strands Agent Execution Trace** UI.

Because Strands Agents is model-agnostic, the app runs 100% locally using `strands-agents[gemini]` (`gemini-3.5-flash-lite`) and can be switched to **Amazon Bedrock**, **Amazon S3**, and **Amazon Transcribe** with a one-line model provider swap.

---

## 🚀 Key Features

* **Visual Checkpoint Recipe Cards:** Interactive ingredient checklist, concrete step instructions, original Hinglish spoken cues, visual doneness descriptions, and exact extracted video frames.
* **Check My Pan (Live Visual Verification):** Upload a photo of your own pan on any step to get a side-by-side comparison, match score (`0–100%`), status verdict (`Ready` / `Almost` / `Needs Work`), and an immediate next action.
* **AWS Strands Agent Execution Trace:** Collapsible developer drawer displaying every autonomous tool call, elapsed timestamp, reasoning step, and inspectable I/O payload.
* **Print / Save as PDF:** Clean print-ready layout to save and share family recipes.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    U[User Uploads Cooking Clip] --> FE[React + Tailwind UI]
    FE -->|POST /api/process-video| API[FastAPI Backend]
    API --> SA[AWS Strands Agent]

    subgraph Autonomous Tool Loop
        SA -->|1. Transcribe| W[faster-whisper + FFmpeg Audio]
        SA -->|2. Slice Frames| FF[FFmpeg Keyframe Extractor]
        SA -->|3. Analyze Visuals| V[Multimodal Vision Model]
    end

    SA -->|Structured JSON + Agent Trace| FE
    FE -->|POST /api/check-pan| CMP[Side-by-Side Pan Comparison]
    CMP -->|Verdict & Next Action| FE
```

---

## 🧰 Tech Stack

| Layer | Technology |
| --- | --- |
| **Agent Orchestration** | AWS Strands Agents SDK (`strands-agents[gemini]`) |
| **Backend API** | Python, FastAPI, Uvicorn, Pydantic |
| **Media & Speech** | FFmpeg, `faster-whisper` (local CPU `int8`) |
| **Multimodal Vision / LLM** | Google Gemini (`gemini-3.5-flash-lite`) via `google-genai` |
| **Frontend** | React, Vite, Tailwind CSS, Lucide Icons |

---

## 💻 Local Setup

### Prerequisites
- Python 3.10+
- Node.js 18+
- FFmpeg installed and available in your system `PATH`
- A free Gemini API Key from [Google AI Studio](https://aistudio.google.com/apikey)

### 1. Clone the Repository

```bash
git clone https://github.com/lalitborase001/andaaz-ai.git
cd andaaz-ai
```

### 2. Start the Backend

```bash
cd backend
python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file inside `backend/`:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Run the FastAPI server:

```bash
python -m uvicorn main:app --reload
```

The API will be available at `http://127.0.0.1:8000` (Swagger UI at `/docs`).

### 3. Start the Frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## 📸 Screenshots

- **Visual Checkpoint Recipe Card** *(add `docs/recipe-card.png`)*
- **AWS Strands Agent Execution Trace** *(add `docs/agent-trace.png`)*
- **Check My Pan Live Comparison** *(add `docs/check-my-pan.png`)*

---

## 👤 Author

**Lalit Borase**
- GitHub: [@lalitborase001](https://github.com/lalitborase001)
- LinkedIn: [builtwithlalit](https://www.linkedin.com/in/builtwithlalit)
