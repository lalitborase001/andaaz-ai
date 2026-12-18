import { useEffect, useState } from "react";
import {
  Camera,
  Check,
  Eye,
  Maximize2,
  MessageSquareQuote,
  Printer,
  UtensilsCrossed,
  X,
} from "lucide-react";
import { resolveFrameSrc } from "../constants";
import AgentTracePanel from "./AgentTracePanel";
import CheckPanModal from "./CheckPanModal";

export default function RecipeView({ recipe, isSample }) {
  const [checkedIngredients, setCheckedIngredients] = useState({});
  const [lightboxStep, setLightboxStep] = useState(null);
  const [checkPanStep, setCheckPanStep] = useState(null);

  useEffect(() => {
    setCheckedIngredients({});
  }, [recipe]);

  useEffect(() => {
    if (!lightboxStep) return undefined;
    const handleKeyDown = (e) => {
      if (e.key === "Escape") setLightboxStep(null);
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [lightboxStep]);

  const toggleIngredient = (idx) => {
    setCheckedIngredients((prev) => ({
      ...prev,
      [idx]: !prev[idx],
    }));
  };

  const ingredients = recipe.ingredients || [];
  const steps = recipe.steps || [];
  const checkedCount = Object.values(checkedIngredients).filter(Boolean).length;

  return (
    <article className="mx-auto max-w-6xl px-4 py-8 sm:px-6 sm:py-10">
      {/* Recipe Header */}
      <header className="rounded-3xl border border-[#EAE2D6] bg-white p-6 shadow-sm sm:p-8">
        <div className="flex flex-col gap-5 sm:flex-row sm:items-start sm:justify-between">
          <div className="max-w-3xl">
            <div className="mb-3 flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#D95D39]/10 px-3 py-1 text-xs font-semibold text-[#C84B31]">
                <UtensilsCrossed className="h-3.5 w-3.5" />
                Visual Checkpoint Recipe
              </span>
              {isSample && (
                <span className="rounded-full border border-[#EAE2D6] bg-[#FAF7F2] px-3 py-1 text-xs font-medium text-[#6B6257]">
                  Sample Preview
                </span>
              )}
            </div>

            <h1 className="font-serif text-3xl font-bold tracking-tight text-[#1F1D1A] sm:text-4xl">
              {recipe.title}
            </h1>
            {recipe.prep_summary && (
              <p className="mt-3 text-base leading-relaxed text-[#5C544B]">
                {recipe.prep_summary}
              </p>
            )}
          </div>

          <button
            type="button"
            onClick={() => window.print()}
            className="no-print inline-flex shrink-0 items-center justify-center gap-2 rounded-xl border border-[#EAE2D6] bg-[#FAF7F2] px-4 py-2.5 text-sm font-semibold text-[#1F1D1A] transition hover:border-[#D95D39]/50 hover:bg-[#FFF7F3] hover:text-[#C84B31]"
          >
            <Printer className="h-4 w-4" />
            Print / Save PDF
          </button>
        </div>
      </header>

      {/* Strands Agent Execution Trace */}
      <AgentTracePanel trace={recipe.agent_trace} />

      {/* Two-Column Layout */}
      <div className="mt-8 grid grid-cols-1 gap-8 lg:grid-cols-12">
        {/* Left Column: Ingredients Checklist */}
        <aside className="lg:col-span-4">
          <div className="rounded-3xl border border-[#EAE2D6] bg-white p-6 shadow-sm lg:sticky lg:top-24">
            <div className="flex items-center justify-between border-b border-[#F1EAE0] pb-4">
              <h2 className="font-serif text-xl font-bold text-[#1F1D1A]">Ingredients</h2>
              <span className="rounded-full bg-[#FAF7F2] px-2.5 py-1 text-xs font-semibold text-[#6B6257]">
                {checkedCount} / {ingredients.length} ready
              </span>
            </div>

            <ul className="mt-4 space-y-2.5">
              {ingredients.map((item, idx) => {
                const isChecked = Boolean(checkedIngredients[idx]);
                return (
                  <li key={`${idx}-${item}`}>
                    <label
                      className={`flex cursor-pointer items-start gap-3 rounded-xl px-2.5 py-2 transition ${
                        isChecked ? "bg-[#FAF7F2]" : "hover:bg-[#FFF9F5]"
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={isChecked}
                        onChange={() => toggleIngredient(idx)}
                        className="sr-only"
                      />
                      <span
                        className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition ${
                          isChecked
                            ? "border-[#D95D39] bg-[#D95D39] text-white"
                            : "border-[#CFC4B4] bg-white"
                        }`}
                      >
                        {isChecked && <Check className="h-3.5 w-3.5 stroke-[2.5]" />}
                      </span>
                      <span
                        className={`text-sm leading-snug transition ${
                          isChecked ? "text-[#8C8275] line-through" : "text-[#1F1D1A]"
                        }`}
                      >
                        {item}
                      </span>
                    </label>
                  </li>
                );
              })}
            </ul>
          </div>
        </aside>

        {/* Right Column: Visual Steps */}
        <section className="space-y-6 lg:col-span-8">
          <div className="flex items-center justify-between px-1">
            <h2 className="font-serif text-2xl font-bold text-[#1F1D1A]">
              Step-by-Step Visual Checkpoints
            </h2>
            <span className="text-sm font-medium text-[#6B6257]">
              {steps.length} {steps.length === 1 ? "step" : "steps"}
            </span>
          </div>

          {steps.map((step, index) => {
            const stepNum = step.step_number ?? index + 1;
            const frameSrc = resolveFrameSrc(step.frame_url);

            return (
              <div
                key={stepNum}
                className="print-break-inside-avoid rounded-3xl border border-[#EAE2D6] bg-white p-6 shadow-sm transition hover:border-[#DFD2C0]"
              >
                <div className="flex items-start gap-4">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#D95D39] font-serif text-base font-bold text-white shadow-sm">
                    {stepNum}
                  </div>

                  <div className="min-w-0 flex-1 space-y-4">
                    <p className="text-base leading-relaxed text-[#1F1D1A] sm:text-[17px]">
                      {step.instruction}
                    </p>

                    {step.original_cue && (
                      <div>
                        <span className="inline-flex items-center gap-1.5 rounded-full border border-[#D95D39]/25 bg-[#FFF4EE] px-3 py-1 text-xs font-semibold text-[#C84B31]">
                          <MessageSquareQuote className="h-3.5 w-3.5 shrink-0" />
                          Spoken cue: &ldquo;{step.original_cue}&rdquo;
                        </span>
                      </div>
                    )}

                    {step.visual_checkpoint && (
                      <div className="rounded-2xl border border-[#F0D7C5] bg-[#FFF8F3] p-4">
                        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-[#C84B31]">
                          <Eye className="h-4 w-4" />
                          Visual Checkpoint
                        </div>
                        <p className="mt-1.5 text-sm leading-relaxed text-[#3E352D]">
                          {step.visual_checkpoint}
                        </p>
                      </div>
                    )}

                    {frameSrc && (
                      <button
                        type="button"
                        onClick={() =>
                          setLightboxStep({
                            stepNum,
                            frameSrc,
                            originalCue: step.original_cue,
                            visualCheckpoint: step.visual_checkpoint,
                          })
                        }
                        className="group relative block w-full overflow-hidden rounded-2xl border border-[#EAE2D6] bg-[#FAF7F2] text-left focus:outline-none focus:ring-2 focus:ring-[#D95D39]"
                      >
                        <img
                          src={frameSrc}
                          alt={`Step ${stepNum} visual checkpoint`}
                          className="max-h-72 w-full object-cover transition duration-300 group-hover:scale-[1.02]"
                        />
                        <span className="no-print absolute bottom-3 right-3 inline-flex items-center gap-1.5 rounded-lg bg-[#1F1D1A]/75 px-2.5 py-1.5 text-xs font-semibold text-white backdrop-blur-sm transition group-hover:bg-[#1F1D1A]">
                          <Maximize2 className="h-3.5 w-3.5" />
                          Click to enlarge
                        </span>
                      </button>
                    )}

                    <div className="no-print flex flex-wrap items-center justify-between gap-3 pt-1">
                      <button
                        type="button"
                        onClick={() => setCheckPanStep({ ...step, step_number: stepNum })}
                        className="inline-flex items-center gap-2 rounded-xl border border-[#D95D39]/35 bg-[#FFF7F3] px-4 py-2 text-xs font-semibold text-[#C84B31] shadow-sm transition hover:border-[#D95D39] hover:bg-[#D95D39] hover:text-white"
                      >
                        <Camera className="h-4 w-4" />
                        Check My Pan
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </section>
      </div>

      {/* Lightbox Modal */}
      {lightboxStep && (
        <div
          className="no-print fixed inset-0 z-50 flex items-center justify-center bg-[#1F1D1A]/80 p-4 backdrop-blur-sm"
          onClick={() => setLightboxStep(null)}
          role="dialog"
          aria-modal="true"
          aria-label={`Step ${lightboxStep.stepNum} keyframe`}
        >
          <div
            className="relative max-h-[90vh] w-full max-w-4xl overflow-hidden rounded-3xl bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-[#EAE2D6] px-5 py-3.5">
              <div className="flex items-center gap-2.5">
                <span className="inline-flex h-7 w-7 items-center justify-center rounded-lg bg-[#D95D39] text-xs font-bold text-white">
                  {lightboxStep.stepNum}
                </span>
                <span className="font-serif text-base font-bold text-[#1F1D1A]">
                  Visual Checkpoint Frame
                </span>
              </div>
              <button
                type="button"
                onClick={() => setLightboxStep(null)}
                aria-label="Close modal"
                className="rounded-xl p-1.5 text-[#5C544B] transition hover:bg-[#FAF7F2] hover:text-[#1F1D1A]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="bg-[#1F1D1A]">
              <img
                src={lightboxStep.frameSrc}
                alt={`Step ${lightboxStep.stepNum} enlarged frame`}
                className="mx-auto max-h-[62vh] w-full object-contain"
              />
            </div>

            {(lightboxStep.originalCue || lightboxStep.visualCheckpoint) && (
              <div className="space-y-2 bg-[#FAF7F2] px-6 py-4">
                {lightboxStep.originalCue && (
                  <p className="text-xs font-semibold text-[#C84B31]">
                    Spoken cue: &ldquo;{lightboxStep.originalCue}&rdquo;
                  </p>
                )}
                {lightboxStep.visualCheckpoint && (
                  <p className="text-sm leading-relaxed text-[#1F1D1A]">
                    {lightboxStep.visualCheckpoint}
                  </p>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Check My Pan Modal */}
      {checkPanStep && (
        <CheckPanModal
          step={checkPanStep}
          onClose={() => setCheckPanStep(null)}
        />
      )}
    </article>
  );
}
