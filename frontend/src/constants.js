export const API_BASE_URL = "http://127.0.0.1:8000";

export const ACCEPTED_VIDEO_EXTENSIONS = [".mp4", ".mov", ".webm"];

export const PROCESSING_STEPS = [
  "Extracting audio & transcribing Hinglish...",
  "Detecting vague cues ('thoda sa', 'halka brown')...",
  "Slicing exact video keyframes with FFmpeg...",
  "Translating visual gestures into measurements...",
];

function createSampleFrameSvg(label, timestamp, bgTop, bgBottom, accent) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="450" viewBox="0 0 800 450">
    <defs>
      <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="${bgTop}"/>
        <stop offset="100%" stop-color="${bgBottom}"/>
      </linearGradient>
    </defs>
    <rect width="800" height="450" fill="url(#g)"/>
    <ellipse cx="400" cy="245" rx="220" ry="118" fill="#2A211B" opacity="0.9"/>
    <ellipse cx="400" cy="240" rx="195" ry="98" fill="${accent}" opacity="0.92"/>
    <ellipse cx="375" cy="222" rx="110" ry="42" fill="#FFFFFF" opacity="0.14"/>
    <rect x="28" y="24" width="128" height="34" rx="17" fill="#1F1D1A" opacity="0.72"/>
    <text x="92" y="46" font-family="sans-serif" font-size="15" font-weight="600" fill="#FAF7F2" text-anchor="middle">${timestamp}</text>
    <rect x="28" y="378" width="744" height="46" rx="12" fill="#1F1D1A" opacity="0.68"/>
    <text x="48" y="407" font-family="sans-serif" font-size="18" font-weight="600" fill="#FAF7F2">${label}</text>
  </svg>`;
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`;
}

export const SAMPLE_GAJAR_HALWA_RECIPE = {
  title: "Dadi's Slow-Simmered Gajar ka Halwa",
  prep_summary:
    "Classic winter carrot pudding slow-cooked in whole milk and finished with nutty desi ghee, crushed green cardamom, and roasted cashews — decoded from Dadi's kitchen intuition into exact beginner-proof checkpoints.",
  ingredients: [
    "1 kg red winter carrots (peeled and finely grated, ~6 cups)",
    "3 tbsp desi ghee (divided: 2 tbsp for sauteing, 1 tbsp at finish)",
    "750 ml full-fat whole milk (3 cups)",
    "1/2 cup granulated sugar (adjust after tasting)",
    "1/2 cup crumbled khoya / mawa (about 100 g)",
    "1/2 tsp freshly ground green cardamom powder (4-5 pods)",
    "15 whole cashews + 10 sliced almonds, roughly chopped",
    "1 tbsp golden raisins",
  ],
  steps: [
    {
      step_number: 1,
      instruction:
        "Warm a heavy-bottomed kadhai over medium heat and melt 2 tablespoons of desi ghee before adding the grated carrots. Saute for 6-7 minutes, stirring every minute, until the carrots soften and lose their raw smell.",
      original_cue: "thoda sa ghee daal ke ache se bhoon lo",
      visual_checkpoint:
        "About 2 tablespoons of melted ghee coats the bottom of the kadhai in a thin shimmering layer; grated carrots turn deep bright orange and shrink by roughly one-third with no watery puddle left.",
      frame_url: createSampleFrameSvg(
        "Sample Checkpoint 1: Ghee shimmer & softened bright-orange carrots",
        "00:14",
        "#F5E6D3",
        "#E8C39E",
        "#E06324"
      ),
    },
    {
      step_number: 2,
      instruction:
        "Pour in 750 ml (3 cups) of full-fat milk and bring to a gentle simmer on medium heat. Cook uncovered for 22-25 minutes, stirring occasionally and scraping the milk solids from the sides.",
      original_cue: "itna doodh daalo ki gaajar doob jaaye",
      visual_checkpoint:
        "Milk level sits just flush with the top of the carrots and simmers with steady, small edge bubbles until nearly 90% of the liquid evaporates into a thick, creamy coating.",
      frame_url: createSampleFrameSvg(
        "Sample Checkpoint 2: Milk reduced into thick creamy coating",
        "00:38",
        "#F2DEC7",
        "#D9B48F",
        "#C85A28"
      ),
    },
    {
      step_number: 3,
      instruction:
        "Stir in 1/2 cup sugar. The halwa will briefly turn glossy and wet as the sugar melts; continue cooking on medium-low for 6-8 minutes until the moisture tightens up again.",
      original_cue: "cheeni daal ke paani sukhne tak pakao",
      visual_checkpoint:
        "Clear sugary liquid disappears completely and a wooden spatula dragged across the pan leaves a clean trail for 2 seconds before the halwa settles back.",
      frame_url: createSampleFrameSvg(
        "Sample Checkpoint 3: Sugar syrup absorbed, clean spatula trail",
        "01:02",
        "#EAD1B8",
        "#C99B72",
        "#B8421B"
      ),
    },
    {
      step_number: 4,
      instruction:
        "Fold in 1/2 cup crumbled khoya, 1/2 teaspoon cardamom powder, the remaining 1 tablespoon of ghee, and roasted nuts. Cook 2-3 minutes more until aromatic and glossy.",
      original_cue: "bas jab ghee chhodne lage aur halka chamak aa jaaye",
      visual_checkpoint:
        "Tiny beads of golden ghee separate along the edges of the kadhai and the halwa pulls together into a rich, glossy crimson-orange mass.",
      frame_url: createSampleFrameSvg(
        "Sample Checkpoint 4: Glossy crimson finish & ghee separation",
        "01:26",
        "#E5C4A6",
        "#B97A57",
        "#9E2F16"
      ),
    },
  ],
  agent_trace: [
    {
      step_name: "Initializing Strands Agent",
      status: "info",
      timestamp: "+0.0s",
      details: "Initialized Strands Agent (gemini-3.5-flash-lite) with 3 multimodal kitchen tools",
      payload: {
        model_id: "gemini-3.5-flash-lite",
        video_file: "dadi_gajar_halwa.mp4",
        tools: ["transcribe_cooking_video", "extract_keyframe", "analyze_cooking_frame"],
      },
    },
    {
      step_name: "Reasoning: Planning Media Pipeline",
      status: "info",
      timestamp: "+0.6s",
      details: "Model scheduled autonomous tool call(s): transcribe_cooking_video",
      payload: { stop_reason: "tool_use", planned_tools: ["transcribe_cooking_video"] },
    },
    {
      step_name: "Tool Call: transcribe_cooking_video",
      status: "success",
      timestamp: "+3.1s",
      details: "Total Video Duration: 01:34 (94.0s) — extracted 14 timestamped segment(s) (2.48s)",
      payload: {
        input: { local_video_path: "dadi_gajar_halwa.mp4" },
        output_preview: "[00:14 / 14.2s] thoda sa ghee daal ke ache se bhoon lo...",
        duration_sec: 2.48,
      },
    },
    {
      step_name: "Reasoning: Analyzing Vague Cues",
      status: "info",
      timestamp: "+4.0s",
      details: "Identified 4 vague Hinglish cues after 10s intro ('thoda sa ghee', 'itna doodh', 'paani sukhne tak', 'ghee chhodne lage')",
      payload: {
        stop_reason: "tool_use",
        planned_tools: ["extract_keyframe"],
      },
    },
    {
      step_name: "Tool Call: extract_keyframe",
      status: "success",
      timestamp: "+4.6s",
      details: "Extracted keyframe at 14.2s -> /static/frames/frame_14200ms_sample1.jpg (0.55s)",
      payload: { input: { timestamp_sec: 14.2 }, duration_sec: 0.55 },
    },
    {
      step_name: "Tool Call: analyze_cooking_frame",
      status: "success",
      timestamp: "+6.2s",
      details: "Generated visual checkpoint for 'thoda sa ghee daal ke ache se bhoon lo' (1.58s)",
      payload: {
        input: { spoken_phrase: "thoda sa ghee daal ke ache se bhoon lo" },
        output_preview: "About 2 tablespoons of melted ghee coats the bottom of the kadhai...",
        duration_sec: 1.58,
      },
    },
    {
      step_name: "Assembling Recipe",
      status: "success",
      timestamp: "+11.4s",
      details: "Assembled 'Dadi's Slow-Simmered Gajar ka Halwa' with 8 ingredients and 4 visual checkpoints",
      payload: { ingredients_count: 8, steps_count: 4 },
    },
  ],
};

export function resolveFrameSrc(frameUrl) {
  if (!frameUrl) return "";
  if (frameUrl.startsWith("http://") || frameUrl.startsWith("https://") || frameUrl.startsWith("data:")) {
    return frameUrl;
  }
  const normalized = frameUrl.startsWith("/") ? frameUrl : `/${frameUrl}`;
  return `${API_BASE_URL}${normalized}`;
}
