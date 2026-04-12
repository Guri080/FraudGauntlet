"use client";

import { Check } from "lucide-react";
import type { LucideIcon } from "lucide-react";

interface ProcessingCheckItemProps {
  icon: LucideIcon;
  label: string;
  status: "pending" | "running" | "done";
}

function ArcSpinner() {
  return (
    <svg className="h-7 w-7" viewBox="0 0 28 28" fill="none">
      <circle
        cx="14"
        cy="14"
        r="12"
        strokeWidth="1.5"
        className="stroke-zinc-200"
      />
      <circle
        cx="14"
        cy="14"
        r="12"
        strokeWidth="1.5"
        strokeDasharray="20 56"
        strokeLinecap="round"
        className="animate-spin stroke-zinc-900"
        style={{ animationDuration: "1s", transformOrigin: "center" }}
      />
    </svg>
  );
}

export function ProcessingCheckItem({
  icon: Icon,
  label,
  status,
}: ProcessingCheckItemProps) {
  return (
    <div className="relative flex h-9 items-center gap-3">
      {/* State indicator */}
      <div className="flex h-7 w-7 shrink-0 items-center justify-center">
        {status === "pending" && (
          <div className="flex h-7 w-7 items-center justify-center rounded-full border border-zinc-200">
            <Icon className="h-4 w-4 text-zinc-400" />
          </div>
        )}
        {status === "running" && <ArcSpinner />}
        {status === "done" && (
          <div className="flex h-7 w-7 animate-pop-in items-center justify-center rounded-full border border-emerald-200 bg-emerald-50">
            <Check className="h-4 w-4 text-emerald-600" />
          </div>
        )}
      </div>

      {/* Label */}
      <span
        className={`text-sm transition-colors duration-200 ${
          status === "pending" ? "text-zinc-400" : "text-zinc-900"
        }`}
      >
        {label}
      </span>

      {/* Progress sweep line */}
      {status === "done" && (
        <div className="absolute bottom-0 left-10 right-0 h-px">
          <div className="h-full animate-progress-sweep bg-emerald-200" />
        </div>
      )}
    </div>
  );
}
