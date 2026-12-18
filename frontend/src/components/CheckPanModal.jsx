import { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  Camera,
  CheckCircle2,
  Clock,
  Eye,
  Loader2,
  RefreshCw,
  Sparkles,
  UploadCloud,
  X,
} from "lucide-react";
import { API_BASE_URL, resolveFrameSrc } from "../constants";

const ACCEPTED_IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp"];

const STATUS_META = {
  ready: {
    label: "Ready for next step",
    badgeClass: "border-emerald-200 bg-emerald-50 text-emerald-800",
    barClass: "bg-emerald-600",
    cardClass: "border-emerald-200 bg-emerald-50/40",
    Icon: CheckCircle2,
  },
  almost: {
    label: "Almost there",
    badgeClass: "border-amber-200 bg-amber-50 text-amber-800",
    barClass: "bg-amber-500",
    cardClass: "border-amber-200 bg-amber-50/40",
    Icon: Clock,
  },
  needs_work: {
    label: "Needs adjustment",
    badgeClass: "border-[#C84B31]/30 bg-[#FFF0EC] text-[#A83820]",
    barClass: "bg-[#C84B31]",
    cardClass: "border-[#C84B31]/30 bg-[#FFF6F3]",
    Icon: AlertCircle,
  },
};

function isSupportedImage(file) {
  if (!file || !file.name) return false;
  const lower = file.name.toLowerCase();
  return ACCEPTED_IMAGE_EXTENSIONS.some((ext) => lower.endsWith(ext));
}

export default function CheckPanModal({ step, onClose }) {
  const inputRef = useRef(null);
  const [selectedImage, setSelectedImage] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isComparing, setIsComparing] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const userPreviewUrl = useMemo(() => {
    if (!selectedImage) return null;
    return URL.createObjectURL(selectedImage);
  }, [selectedImage]);

  useEffect(() => {
    return () => {
      if (userPreviewUrl) URL.revokeObjectURL(userPreviewUrl);
    };
  }, [userPreviewUrl]);

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onClose]);

  const handleImageSelect = (file) => {
    if (!file) return;
    if (!isSupportedImage(file)) {
      setError("Please upload a .jpg, .png, or .webp photo of your pan.");
      return;
    }
    setError("");
    setResult(null);
    setSelectedImage(file);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer?.files?.[0];
    handleImageSelect(file);
  };

  const handleCompare = async () => {
    if (!selectedImage || isComparing) return;
    setError("");
    setIsComparing(true);

    const formData = new FormData();
    formData.append("user_image", selectedImage);
    formData.append("reference_frame_url", step.frame_url || "");
    formData.append("step_instruction", step.instruction || "");
    formData.append(
      "visual_checkpoint",
      step.visual_checkpoint || step.instruction || ""
    );

    try {
      const response = await fetch(`${API_BASE_URL}/api/check-pan`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json().catch(() => null);
      if (!response.ok) {
        const message =
          data?.detail || `Server responded with status ${response.status}.`;
        throw new Error(message);
      }

      setResult(data);
    } catch (err) {
      setError(
        err instanceof Error && err.message
          ? err.message
          : "Could not reach the backend at http://127.0.0.1:8000."
      );
    } finally {
      setIsComparing(false);
    }
  };

  const handleTryAnother = () => {
    setSelectedImage(null);
    setResult(null);
    setError("");
  };

  const stepNum = step.step_number ?? 1;
  const referenceSrc = resolveFrameSrc(step.frame_url);
  const statusInfo = result
    ? STATUS_META[result.status] || STATUS_META.almost
    : null;

  return (
    <div
      className="no-print fixed inset-0 z-50 flex items-center justify-center bg-[#1F1D1A]/75 p-4 backdrop-blur-sm"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label={`Step ${stepNum} Check My Pan`}
    >
      <div
        className="flex max-h-[92vh] w-full max-w-4xl flex-col overflow-hidden rounded-3xl border border-[#EAE2D6] bg-[#FAF7F2] shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Modal Header */}
        <div className="flex items-center justify-between border-b border-[#EAE2D6] bg-white px-5 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#D95D39] text-white shadow-sm">
              <Camera className="h-4.5 w-4.5" />
            </div>
            <div>
              <h3 className="font-serif text-lg font-bold text-[#1F1D1A] sm:text-xl">
                Check My Pan — Step {stepNum}
              </h3>
              {step.original_cue && (
                <p className="text-xs font-medium text-[#C84B31]">
                  Cue: &ldquo;{step.original_cue}&rdquo;
                </p>
              )}
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close Check My Pan modal"
            className="rounded-xl p-1.5 text-[#5C544B] transition hover:bg-[#FAF7F2] hover:text-[#1F1D1A]"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Scrollable Content */}
        <div className="overflow-y-auto p-5 sm:p-6">
          {/* Side-by-Side Comparison */}
          <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
            {/* Left: Target Checkpoint */}
            <div className="flex flex-col rounded-2xl border border-[#EAE2D6] bg-white p-4 shadow-sm">
              <div className="mb-3 flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#C84B31]">
                  <Eye className="h-3.5 w-3.5" />
                  Target Checkpoint
                </span>
                <span className="rounded-full bg-[#FAF7F2] px-2.5 py-0.5 text-[11px] font-semibold text-[#6B6257]">
                  Reference Frame
                </span>
              </div>

              {referenceSrc ? (
                <div className="overflow-hidden rounded-xl border border-[#EAE2D6] bg-[#1F1D1A]">
                  <img
                    src={referenceSrc}
                    alt={`Step ${stepNum} target checkpoint`}
                    className="h-52 w-full object-cover"
                  />
                </div>
              ) : (
                <div className="flex h-52 items-center justify-center rounded-xl border border-dashed border-[#DFD5C7] bg-[#FAF7F2] px-4 text-center text-xs text-[#6B6257]">
                  No video frame available — comparison uses the visual checkpoint description.
                </div>
              )}

              <div className="mt-3.5 rounded-xl border border-[#F0D7C5] bg-[#FFF8F3] p-3.5">
                <p className="text-xs font-bold uppercase tracking-wider text-[#C84B31]">
                  What to look for
                </p>
                <p className="mt-1 text-sm leading-relaxed text-[#3E352D]">
                  {step.visual_checkpoint || step.instruction}
                </p>
              </div>
            </div>

            {/* Right: Your Pan */}
            <div className="flex flex-col rounded-2xl border border-[#EAE2D6] bg-white p-4 shadow-sm">
              <div className="mb-3 flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#1F1D1A]">
                  <Camera className="h-3.5 w-3.5 text-[#D95D39]" />
                  Your Pan
                </span>
                {selectedImage && !isComparing && (
                  <button
                    type="button"
                    onClick={handleTryAnother}
                    className="text-xs font-semibold text-[#C84B31] hover:underline"
                  >
                    Change photo
                  </button>
                )}
              </div>

              <input
                ref={inputRef}
                type="file"
                accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
                onChange={(e) => handleImageSelect(e.target.files?.[0])}
                className="hidden"
              />

              {!selectedImage ? (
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
                  className={`flex h-full min-h-[240px] cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-4 py-8 text-center transition ${
                    isDragging
                      ? "border-[#D95D39] bg-[#FFF7F3]"
                      : "border-[#DFD5C7] bg-[#FAF7F2]/70 hover:border-[#D95D39]/70 hover:bg-[#FFF9F5]"
                  }`}
                >
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#D95D39]/10 text-[#D95D39]">
                    <UploadCloud className="h-6 w-6" />
                  </div>
                  <p className="mt-3 text-sm font-semibold text-[#1F1D1A]">
                    Upload or snap a photo of your pan
                  </p>
                  <p className="mt-1 text-xs text-[#6B6257]">
                    Drop image here or{" "}
                    <span className="font-semibold text-[#C84B31] underline">
                      choose file
                    </span>
                  </p>
                  <p className="mt-3 text-[11px] font-medium text-[#8C8275]">
                    Supports .JPG, .PNG, .WEBP
                  </p>
                </div>
              ) : (
                <div className="flex flex-1 flex-col justify-between space-y-3">
                  <div className="overflow-hidden rounded-xl border border-[#EAE2D6] bg-[#1F1D1A]">
                    <img
                      src={userPreviewUrl}
                      alt="Your current pan"
                      className="h-52 w-full object-cover"
                    />
                  </div>

                  <div className="flex items-center justify-between rounded-xl border border-[#EAE2D6] bg-[#FAF7F2] px-3 py-2 text-xs text-[#5C544B]">
                    <span className="truncate font-medium text-[#1F1D1A]">
                      {selectedImage.name}
                    </span>
                    <span className="ml-2 shrink-0">
                      {Math.max(1, Math.round(selectedImage.size / 1024))} KB
                    </span>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Error Banner */}
          {error && (
            <div
              role="alert"
              className="mt-5 flex items-start gap-3 rounded-2xl border border-[#C84B31]/30 bg-[#FFF3EF] p-4 text-sm text-[#8F2D19]"
            >
              <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-[#C84B31]" />
              <div className="flex-1">
                <p className="font-semibold">Comparison failed</p>
                <p className="mt-0.5 text-xs text-[#7A3525] sm:text-sm">{error}</p>
              </div>
            </div>
          )}

          {/* Action / Loading State */}
          {!result && (
            <div className="mt-5 flex justify-end">
              <button
                type="button"
                disabled={!selectedImage || isComparing}
                onClick={handleCompare}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#D95D39] px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-[#C84B31] disabled:cursor-not-allowed disabled:bg-[#D95D39]/40 sm:w-auto"
              >
                {isComparing ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Comparing color, texture &amp; consistency...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" />
                    Compare with Reference
                  </>
                )}
              </button>
            </div>
          )}

          {/* Result Card */}
          {result && statusInfo && (
            <div
              className={`mt-5 rounded-2xl border p-5 shadow-sm ${statusInfo.cardClass}`}
            >
              <div className="flex flex-wrap items-center justify-between gap-3">
                <span
                  className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-bold ${statusInfo.badgeClass}`}
                >
                  <statusInfo.Icon className="h-3.5 w-3.5" />
                  {statusInfo.label}
                </span>

                <div className="flex items-center gap-2.5">
                  <div className="h-2 w-24 overflow-hidden rounded-full bg-white/80">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${statusInfo.barClass}`}
                      style={{ width: `${result.match_score}%` }}
                    />
                  </div>
                  <span className="text-xs font-bold text-[#1F1D1A]">
                    {result.match_score}% match
                  </span>
                </div>
              </div>

              <h4 className="mt-3.5 font-serif text-xl font-bold text-[#1F1D1A]">
                {result.verdict}
              </h4>
              <p className="mt-1.5 text-sm leading-relaxed text-[#3E352D]">
                {result.feedback}
              </p>

              {result.next_action && (
                <div className="mt-4 rounded-xl border border-[#EAE2D6] bg-white p-3.5">
                  <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#C84B31]">
                    <ArrowRight className="h-3.5 w-3.5" />
                    Next Action
                  </p>
                  <p className="mt-1 text-sm font-medium text-[#1F1D1A]">
                    {result.next_action}
                  </p>
                </div>
              )}

              <div className="mt-4 flex flex-wrap justify-end gap-2.5">
                <button
                  type="button"
                  onClick={handleTryAnother}
                  className="inline-flex items-center gap-2 rounded-xl border border-[#EAE2D6] bg-white px-4 py-2.5 text-xs font-semibold text-[#1F1D1A] shadow-sm transition hover:border-[#D95D39]/50 hover:text-[#C84B31]"
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  Try Another Photo
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
