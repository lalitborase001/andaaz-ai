import { Flame, RotateCcw, Sparkles } from "lucide-react";

export default function Navbar({ showReset, onReset }) {
  return (
    <header className="no-print sticky top-0 z-30 border-b border-[#EAE2D6] bg-[#FAF7F2]/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6">
        <button
          type="button"
          onClick={onReset}
          className="flex items-center gap-3 text-left transition-opacity hover:opacity-90"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#D95D39] text-white shadow-sm">
            <Flame className="h-5 w-5" />
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="font-serif text-xl font-bold tracking-tight text-[#1F1D1A] sm:text-2xl">
              Andaaz AI
            </span>
            <span className="inline-flex items-center gap-1 rounded-full border border-[#D95D39]/25 bg-[#D95D39]/10 px-2.5 py-0.5 text-xs font-semibold text-[#C84B31]">
              <Sparkles className="h-3 w-3" />
              Powered by AWS Strands Agents
            </span>
          </div>
        </button>

        {showReset && (
          <button
            type="button"
            onClick={onReset}
            className="inline-flex items-center gap-2 rounded-xl border border-[#EAE2D6] bg-white px-3.5 py-2 text-sm font-semibold text-[#1F1D1A] shadow-sm transition hover:border-[#D95D39]/40 hover:bg-[#FFF9F5] hover:text-[#C84B31]"
          >
            <RotateCcw className="h-4 w-4" />
            New Recipe
          </button>
        )}
      </div>
    </header>
  );
}
