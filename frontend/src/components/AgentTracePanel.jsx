import { useState } from "react";
import {
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Code2,
  Cpu,
  Loader2,
  Sparkles,
  Wrench,
} from "lucide-react";

function getEventVisuals(stepName, status) {
  if (status === "running") {
    return {
      Icon: Loader2,
      iconClass: "animate-spin text-[#D95D39]",
      dotBg: "border-[#D95D39]/40 bg-[#FFF4EE]",
      badgeClass: "border-[#D95D39]/30 bg-[#FFF4EE] text-[#C84B31]",
      badgeText: "Running",
    };
  }
  if (status === "success") {
    return {
      Icon: stepName.startsWith("Tool Call:") ? Wrench : CheckCircle2,
      iconClass: "text-emerald-700",
      dotBg: "border-emerald-200 bg-emerald-50",
      badgeClass: "border-emerald-200 bg-emerald-50 text-emerald-800",
      badgeText: "Completed",
    };
  }
  return {
    Icon: Sparkles,
    iconClass: "text-[#C84B31]",
    dotBg: "border-[#F0D7C5] bg-[#FFF8F3]",
    badgeClass: "border-[#EAE2D6] bg-[#FAF7F2] text-[#5C544B]",
    badgeText: "Agent Step",
  };
}

export default function AgentTracePanel({ trace }) {
  const [isOpen, setIsOpen] = useState(true);
  const [expandedPayloads, setExpandedPayloads] = useState({});

  if (!trace || trace.length === 0) return null;

  const toolCallsCount = trace.filter((ev) =>
    ev.step_name?.startsWith("Tool Call:")
  ).length;
  const totalElapsed = trace[trace.length - 1]?.timestamp || "+0.0s";

  const togglePayload = (idx) => {
    setExpandedPayloads((prev) => ({
      ...prev,
      [idx]: !prev[idx],
    }));
  };

  return (
    <section
      aria-label="Strands Agent Execution Trace"
      className="no-print mt-8 overflow-hidden rounded-3xl border border-[#EAE2D6] bg-white shadow-sm"
    >
      <button
        type="button"
        onClick={() => setIsOpen((prev) => !prev)}
        className="flex w-full flex-col gap-3 px-6 py-4 text-left transition hover:bg-[#FAF7F2]/60 sm:flex-row sm:items-center sm:justify-between"
      >
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#1F1D1A] text-[#FAF7F2]">
            <Cpu className="h-4.5 w-4.5" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="font-serif text-lg font-bold text-[#1F1D1A] sm:text-xl">
                Strands Agent Execution Trace
              </h2>
              <span className="rounded-full border border-[#D95D39]/25 bg-[#FFF4EE] px-2.5 py-0.5 text-[11px] font-semibold text-[#C84B31]">
                Autonomous Tool Loop
              </span>
            </div>
            <p className="text-xs text-[#6B6257]">
              Live reasoning steps, tool invocations, and elapsed timestamps captured from AWS Strands Agents.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-lg border border-[#EAE2D6] bg-[#FAF7F2] px-2.5 py-1 font-mono text-xs font-semibold text-[#1F1D1A]">
            {toolCallsCount} tool calls
          </span>
          <span className="rounded-lg border border-[#EAE2D6] bg-[#FAF7F2] px-2.5 py-1 font-mono text-xs font-semibold text-[#C84B31]">
            {totalElapsed} total
          </span>
          <span className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-semibold text-[#5C544B]">
            {isOpen ? "Hide" : "Show"}
            {isOpen ? (
              <ChevronDown className="h-4 w-4" />
            ) : (
              <ChevronRight className="h-4 w-4" />
            )}
          </span>
        </div>
      </button>

      {isOpen && (
        <div className="border-t border-[#F1EAE0] bg-[#FAF7F2]/45 px-6 py-5">
          <ol className="relative space-y-4 border-l-2 border-[#EAE2D6] pl-6">
            {trace.map((event, idx) => {
              const visuals = getEventVisuals(event.step_name || "", event.status);
              const isPayloadOpen = Boolean(expandedPayloads[idx]);
              const hasPayload =
                event.payload && Object.keys(event.payload).length > 0;

              return (
                <li key={`${idx}-${event.step_name}`} className="relative">
                  <span
                    className={`absolute -left-[35px] top-1 flex h-6 w-6 items-center justify-center rounded-full border ${visuals.dotBg}`}
                  >
                    <visuals.Icon className={`h-3.5 w-3.5 ${visuals.iconClass}`} />
                  </span>

                  <div className="rounded-2xl border border-[#EAE2D6] bg-white p-3.5 shadow-sm">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded-md bg-[#1F1D1A] px-2 py-0.5 font-mono text-[11px] font-semibold text-[#FAF7F2]">
                          {event.timestamp}
                        </span>
                        <span className="text-sm font-bold text-[#1F1D1A]">
                          {event.step_name}
                        </span>
                      </div>

                      <div className="flex items-center gap-2">
                        <span
                          className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold ${visuals.badgeClass}`}
                        >
                          {visuals.badgeText}
                        </span>
                        {hasPayload && (
                          <button
                            type="button"
                            onClick={() => togglePayload(idx)}
                            className="inline-flex items-center gap-1 rounded-lg border border-[#EAE2D6] bg-[#FAF7F2] px-2 py-0.5 text-[11px] font-semibold text-[#5C544B] transition hover:border-[#D95D39]/40 hover:text-[#C84B31]"
                          >
                            <Code2 className="h-3 w-3" />
                            {isPayloadOpen ? "Hide I/O" : "Inspect I/O"}
                          </button>
                        )}
                      </div>
                    </div>

                    <p className="mt-1.5 text-xs leading-relaxed text-[#4A433B] sm:text-sm">
                      {event.details}
                    </p>

                    {hasPayload && isPayloadOpen && (
                      <pre className="mt-3 max-h-48 overflow-auto rounded-xl border border-[#EAE2D6] bg-[#1F1D1A] p-3 font-mono text-xs text-[#FAF7F2]">
                        {JSON.stringify(event.payload, null, 2)}
                      </pre>
                    )}
                  </div>
                </li>
              );
            })}
          </ol>
        </div>
      )}
    </section>
  );
}
