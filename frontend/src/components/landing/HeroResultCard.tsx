"use client";

import { useEffect, useState } from "react";
import { CheckCircle2 } from "lucide-react";

const checks = [
  { label: "Face match", value: "0.91" },
  { label: "Barcode sync", value: "verified" },
  { label: "Compliance", value: "valid" },
];

function MiniSpinner() {
  return (
    <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
      <circle
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        strokeWidth="2"
        className="text-zinc-200"
      />
      <path
        d="M12 2a10 10 0 0 1 10 10"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        className="text-emerald-600"
      />
    </svg>
  );
}

export function HeroResultCard() {
  const [cyclingIndex, setCyclingIndex] = useState<number | null>(null);

  useEffect(() => {
    let idx = 0;
    const interval = setInterval(() => {
      setCyclingIndex(idx % 3);
      setTimeout(() => setCyclingIndex(null), 500);
      idx++;
    }, 8000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="ml-auto w-full max-w-[440px] rounded-xl border border-zinc-200 bg-white p-7 shadow-sm">
      <div className="flex items-baseline justify-between">
        <span className="text-xs uppercase tracking-wider text-zinc-500">
          VERIFICATION RESULT
        </span>
        <span className="font-mono text-xs text-zinc-500">#VRF-4821</span>
      </div>

      <div className="mt-4">
        <span className="text-4xl font-semibold leading-none text-emerald-600">
          PASS
        </span>
        <p className="mt-2 text-sm text-zinc-500">All checks cleared</p>
      </div>

      <div className="mt-5">
        <div className="flex items-center justify-between">
          <span className="text-sm text-zinc-700">Trust score</span>
          <span className="font-mono text-sm font-semibold">0.94</span>
        </div>
        <div className="mt-2 h-1 overflow-hidden rounded-full bg-zinc-100">
          <div className="h-full w-[94%] rounded-full bg-emerald-500" />
        </div>
      </div>

      <div className="mt-5 space-y-1.5">
        {checks.map((check, i) => (
          <div
            key={check.label}
            className="flex items-center justify-between rounded-lg border border-zinc-200 bg-zinc-50 px-3 py-2"
          >
            <div className="flex items-center gap-2">
              {cyclingIndex === i ? (
                <MiniSpinner />
              ) : (
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              )}
              <span className="text-sm text-zinc-700">{check.label}</span>
            </div>
            <span className="font-mono text-xs text-zinc-600">
              {check.value}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
