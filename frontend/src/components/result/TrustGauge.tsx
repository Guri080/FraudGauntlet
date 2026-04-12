"use client";

import { trustScoreBarClass } from "@/lib/verdict";
import { Progress } from "@/components/ui/progress";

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
      <div className="relative mt-2">
        <Progress value={score * 100} className="h-2" />
        {/* Overlay to force bar color */}
        <div
          className={`absolute inset-0 h-2 overflow-hidden rounded-full`}
        >
          <div
            className={`h-full rounded-full ${barClass} transition-all duration-500`}
            style={{ width: `${score * 100}%` }}
          />
        </div>
      </div>
      <p className="mt-1.5 font-mono text-[10px] text-zinc-500">
        Pass ≥ 0.80 · Review 0.50–0.79 · Fail &lt; 0.50
      </p>
    </div>
  );
}
