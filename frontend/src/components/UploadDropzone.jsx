import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle,
  BookOpen,
  ChefHat,
  Film,
  RefreshCw,
  UploadCloud,
  X,
} from "lucide-react";
import { ACCEPTED_VIDEO_EXTENSIONS } from "../constants";

function formatBytes(bytes) {
  if (!bytes) return "0 MB";
  const mb = bytes / (1024 * 1024);
  if (mb >= 1) return `${mb.toFixed(1)} MB`;
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

function isSupportedVideo(file) {
  if (!file || !file.name) return false;
  const lower = file.name.toLowerCase();
  return ACCEPTED_VIDEO_EXTENSIONS.some((ext) => lower.endsWith(ext));
}

export default function UploadDropzone({
  selectedFile,
  onSelectFile,
  onDecode,
  onPreviewSample,
  error,
  onDismissError,
}) {
  const inputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);
  const [localValidationError, setLocalValidationError] = useState("");

  const previewUrl = useMemo(() => {
    if (!selectedFile) return null;
    return URL.createObjectURL(selectedFile);
  }, [selectedFile]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const handleFile = (file) => {
    if (!file) return;
    if (!isSupportedVideo(file)) {
      setLocalValidationError("Please choose a valid .mp4, .mov, or .webm cooking clip.");
      return;
    }
    setLocalValidationError("");
    if (error && onDismissError) onDismissError();
    onSelectFile(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer?.files?.[0];
    handleFile(file);
  };

  const activeError = error || localValidationError;

  return (
    <section className="mx-auto max-w-4xl px-4 py-10 sm:px-6 sm:py-14">
      <div className="text-center">
        <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-[#EAE2D6] bg-white px-3.5 py-1 text-xs font-semibold uppercase tracking-wider text-[#C84B31] shadow-sm">
          <ChefHat className="h-3.5 w-3.5" />
          Multimodal Culinary Preservation
        </div>
        <h1 className="font-serif text-3xl font-bold tracking-tight text-[#1F1D1A] sm:text-5xl sm:leading-[1.12]">
          Turn Dadi&apos;s <span className="text-[#D95D39]">&apos;thoda sa&apos;</span> into exact recipes.
        </h1>
        <p className="mx-auto mt-4 max-w-2xl text-base text-[#5C544B] sm:text-lg">
          Upload a short Hinglish or Hindi family cooking video. Andaaz AI extracts keyframes,
          listens to spoken intuition, and translates vague gestures into beginner-proof visual checkpoints.
        </p>
      </div>

      {activeError && (
        <div
          role="alert"
          className="mt-7 flex flex-col gap-3 rounded-2xl border border-[#C84B31]/30 bg-[#FFF3EF] p-4 text-sm text-[#8F2D19] shadow-sm sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="flex items-start gap-3">
            <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-[#C84B31]" />
            <div>
              <p className="font-semibold">Unable to process video</p>
              <p className="mt-0.5 text-[#7A3525]">{activeError}</p>
            </div>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            {selectedFile && error && (
              <button
                type="button"
                onClick={onDecode}
                className="inline-flex items-center gap-1.5 rounded-xl bg-[#C84B31] px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-[#B23F27]"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                Retry
              </button>
            )}
            <button
              type="button"
              onClick={() => {
                setLocalValidationError("");
                if (onDismissError) onDismissError();
              }}
              aria-label="Dismiss error"
              className="rounded-lg p-1.5 text-[#8F2D19]/70 transition hover:bg-[#C84B31]/10 hover:text-[#8F2D19]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}

      <div className="mt-8 rounded-3xl border border-[#EAE2D6] bg-white p-6 shadow-sm sm:p-8">
        {!selectedFile ? (
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            onClick={() => inputRef.current?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === "Enter" || e.key === " ") {
                e.preventDefault();
                inputRef.current?.click();
              }
            }}
            className={`group flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-12 text-center transition-all ${
              isDragging
                ? "border-[#D95D39] bg-[#FFF7F3]"
                : "border-[#DFD5C7] bg-[#FAF7F2]/60 hover:border-[#D95D39]/70 hover:bg-[#FFF9F5]"
            }`}
          >
            <input
              ref={inputRef}
              type="file"
              accept=".mp4,.mov,.webm,video/mp4,video/quicktime,video/webm"
              onChange={(e) => handleFile(e.target.files?.[0])}
              className="hidden"
            />
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-[#D95D39]/10 text-[#D95D39] transition-transform group-hover:scale-105">
              <UploadCloud className="h-8 w-8" />
            </div>
            <p className="mt-4 font-serif text-xl font-semibold text-[#1F1D1A]">
              Drop your family cooking clip here
            </p>
            <p className="mt-1.5 text-sm text-[#6B6257]">
              or <span className="font-semibold text-[#C84B31] underline underline-offset-2">browse files</span>{" "}
              from your computer
            </p>
            <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
              {[".MP4", ".MOV", ".WEBM"].map((fmt) => (
                <span
                  key={fmt}
                  className="rounded-lg border border-[#EAE2D6] bg-white px-2.5 py-1 text-xs font-medium text-[#6B6257]"
                >
                  {fmt}
                </span>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-5">
            <div className="overflow-hidden rounded-2xl border border-[#EAE2D6] bg-[#1F1D1A]">
              <video
                key={previewUrl}
                src={previewUrl}
                controls
                className="mx-auto max-h-[360px] w-full object-contain"
              />
            </div>

            <div className="flex flex-col gap-3 rounded-2xl border border-[#EAE2D6] bg-[#FAF7F2] px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex min-w-0 items-center gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#D95D39]/12 text-[#C84B31]">
                  <Film className="h-5 w-5" />
                </div>
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-[#1F1D1A]">
                    {selectedFile.name}
                  </p>
                  <p className="text-xs text-[#6B6257]">{formatBytes(selectedFile.size)}</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => onSelectFile(null)}
                className="inline-flex items-center gap-1.5 self-start rounded-xl border border-[#EAE2D6] bg-white px-3 py-1.5 text-xs font-semibold text-[#5C544B] transition hover:border-[#C84B31]/40 hover:text-[#C84B31] sm:self-auto"
              >
                <X className="h-3.5 w-3.5" />
                Change clip
              </button>
            </div>
          </div>
        )}

        <div className="mt-6 flex flex-col items-stretch justify-center gap-3 sm:flex-row sm:items-center">
          <button
            type="button"
            disabled={!selectedFile}
            onClick={onDecode}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#D95D39] px-6 py-3.5 text-sm font-semibold text-white shadow-sm transition hover:bg-[#C84B31] disabled:cursor-not-allowed disabled:bg-[#D95D39]/40"
          >
            <ChefHat className="h-4 w-4" />
            Decode Recipe
          </button>

          <button
            type="button"
            onClick={onPreviewSample}
            className="inline-flex items-center justify-center gap-2 rounded-xl border border-[#EAE2D6] bg-white px-5 py-3.5 text-sm font-semibold text-[#1F1D1A] transition hover:border-[#D95D39]/40 hover:bg-[#FFF9F5] hover:text-[#C84B31]"
          >
            <BookOpen className="h-4 w-4" />
            Preview Sample Card
          </button>
        </div>
      </div>
    </section>
  );
}
