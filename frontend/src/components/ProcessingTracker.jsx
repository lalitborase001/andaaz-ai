import { useEffect, useState } from "react";
import { CheckCircle2, Loader2, Sparkles } from "lucide-react";
import { PROCESSING_STEPS } from "../constants";

export default function ProcessingTracker({ fileName }) {
  const [activeIndex, setActiveIndex] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setActiveIndex((prev) => (prev + 1) % PROCESSING_STEPS.length);
    }, 3200);
    return () => clearInterval(interval);
  }, []);

  const progressPercent = ((activeIndex + 1) / PROCESSING_STEPS.length) * 100;

  return (
    <section className="mx-auto max-w-2xl px-4 py-14 sm:px-6 sm:py-20">
      <div className="rounded-3xl border border-[#EAE2D6] bg-white p-6 shadow-sm sm:p-10">
        <div className="flex flex-col items-center text-center">
          <div className="relative flex h-16 w-16 items-center justify-center rounded-2xl bg-[#D95D39]/12 text-[#D95D39]">
            <Loader2 className="h-8 w-8 animate-spin" />
            <Sparkles className="absolute -right-1.5 -top-1.5 h-5 w-5 text-[#C84B31]" />
          </div>

          <h2 className="mt-5 font-serif text-2xl font-bold text-[#1F1D1A] sm:text-3xl">
            Decoding your family recipe...
          </h2>
          {fileName && (
            <p className="mt-1.5 max-w-md truncate text-sm text-[#6B6257]">
              Analyzing <span className="font-semibold text-[#1F1D1A]">{fileName}</span>
            </p>
          )}
        </div>

        <div className="mt-6 h-2 w-full overflow-hidden rounded-full bg-[#F2ECE3]">
          <div
            className="h-full rounded-full bg-gradient-to-r from-[#D95D39] to-[#C84B31] transition-all duration-700 ease-out"
            style={{ width: `${progressPercent}%` }}
          />
        </div>

        <ol className="mt-7 space-y-3">
          {PROCESSING_STEPS.map((label, idx) => {
            const isActive = idx === activeIndex;
            const isCompleted = idx < activeIndex;

            return (
              <li
                key={label}
                className={`flex items-center gap-3.5 rounded-2xl border px-4 py-3.5 transition-all duration-500 ${
                  isActive
                    ? "border-[#D95D39]/40 bg-[#FFF7F3] shadow-sm"
                    : isCompleted
                      ? "border-[#EAE2D6] bg-[#FAF7F2]/80"
                      : "border-[#EAE2D6]/70 bg-white opacity-60"
                }`}
              >
                <div className="flex h-7 w-7 shrink-0 items-center justify-center">
                  {isCompleted ? (
                    <CheckCircle2 className="h-5 w-5 text-[#2E7D32]" />
                  ) : isActive ? (
                    <Loader2 className="h-5 w-5 animate-spin text-[#D95D39]" />
                  ) : (
                    <span className="flex h-5 w-5 items-center justify-center rounded-full border border-[#D4C8B8] text-xs font-semibold text-[#6B6257]">
                      {idx + 1}
                    </span>
                  )}
                </div>

                <span
                  className={`text-sm sm:text-base ${
                    isActive
                      ? "font-semibold text-[#1F1D1A]"
                      : isCompleted
                        ? "font-medium text-[#4A433B]"
                        : "text-[#6B6257]"
                  }`}
                >
                  {label}
                </span>
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}
