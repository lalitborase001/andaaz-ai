import { useState } from "react";
import Navbar from "./components/Navbar";
import ProcessingTracker from "./components/ProcessingTracker";
import RecipeView from "./components/RecipeView";
import UploadDropzone from "./components/UploadDropzone";
import { API_BASE_URL, SAMPLE_GAJAR_HALWA_RECIPE } from "./constants";

export default function App() {
  const [viewState, setViewState] = useState("upload"); // "upload" | "processing" | "recipe"
  const [selectedFile, setSelectedFile] = useState(null);
  const [recipe, setRecipe] = useState(null);
  const [isSample, setIsSample] = useState(false);
  const [error, setError] = useState("");

  const handleReset = () => {
    setViewState("upload");
    setSelectedFile(null);
    setRecipe(null);
    setIsSample(false);
    setError("");
  };

  const handlePreviewSample = () => {
    setError("");
    setRecipe(SAMPLE_GAJAR_HALWA_RECIPE);
    setIsSample(true);
    setViewState("recipe");
  };

  const handleDecodeRecipe = async () => {
    if (!selectedFile) return;

    setError("");
    setIsSample(false);
    setViewState("processing");

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
      const response = await fetch(`${API_BASE_URL}/api/process-video`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json().catch(() => null);
      if (!response.ok) {
        const message =
          data?.detail || `Server responded with status ${response.status}.`;
        throw new Error(message);
      }

      setRecipe(data);
      setViewState("recipe");
    } catch (err) {
      const fallbackMsg =
        err instanceof Error && err.message
          ? err.message
          : "Could not connect to the backend at http://127.0.0.1:8000.";
      setError(fallbackMsg);
      setViewState("upload");
    }
  };

  return (
    <div className="min-h-screen bg-[#FAF7F2] text-[#1F1D1A]">
      <Navbar showReset={viewState === "recipe"} onReset={handleReset} />

      <main>
        {viewState === "upload" && (
          <UploadDropzone
            selectedFile={selectedFile}
            onSelectFile={setSelectedFile}
            onDecode={handleDecodeRecipe}
            onPreviewSample={handlePreviewSample}
            error={error}
            onDismissError={() => setError("")}
          />
        )}

        {viewState === "processing" && (
          <ProcessingTracker fileName={selectedFile?.name} />
        )}

        {viewState === "recipe" && recipe && (
          <RecipeView recipe={recipe} isSample={isSample} />
        )}
      </main>
    </div>
  );
}
