"use client";

import { trustScoreBarClass } from "@/lib/verdict";

interface TrustGaugeProps {
  score: number;
}

export function TrustGauge({ score }: TrustGaugeProps) {
  const barClass = trustScoreBarClass(score);

  return (
    <div className="w-full max-w-xs">
      <div className="flex items-baseline justify-between">
        <span className="text-sm text-zinc-700">Trust score</span>
        <span className="font-mono text-2xl font-semibold text-zinc-900">
          {score.toFixed(2)}
        </span>
      </div>
      <div className="mt-2 h-2 overflow-hidden rounded-full bg-zinc-100">
        <div
          className={`h-full rounded-full ${barClass} transition-all duration-700`}
          style={{ width: `${score * 100}%` }}
        />
      </div>
      <p className="mt-1.5 font-mono text-xs text-zinc-500">
        Pass ≥ 0.80 · Review 0.50–0.79 · Fail &lt; 0.50
      </p>
    </div>
  );
}
