import { Sparkles } from "lucide-react";

export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <div className="flex items-center gap-2">
      <div className="grid size-8 place-items-center rounded-lg bg-gradient-to-br from-violet-600 to-sky-500 shadow-lg shadow-violet-500/30">
        <Sparkles className="size-4 text-white" />
      </div>
      {!compact && (
        <span className="text-lg font-semibold tracking-tight">
          NEXUS <span className="gradient-text">AI</span>
        </span>
      )}
    </div>
  );
}
