"use client";

import type { VerificationResult } from "@/types/api";
import { verdictClasses } from "@/lib/verdict";
import { TrustGauge } from "./TrustGauge";

interface VerdictHeaderProps {
  result: VerificationResult;
}

export function VerdictHeader({ result }: VerdictHeaderProps) {
  const vc = verdictClasses(result.verdict);

  return (
    <div className={`rounded-2xl border ${vc.border} ${vc.bg} p-8`}>
      <div className="grid gap-6 md:grid-cols-2 md:items-center">
        <div className="flex flex-col gap-2">
          <div className="flex items-baseline gap-3">
            <span className="text-xs uppercase tracking-wider text-zinc-500">
              VERIFICATION RESULT
            </span>
            <span className="font-mono text-xs text-zinc-500">
              {result.request_id.slice(0, 8)}
            </span>
          </div>
          <span className={`text-5xl font-bold tracking-tight ${vc.text}`}>
            {result.verdict}
          </span>
          <span className="font-mono text-sm text-zinc-500">
            {new Date(result.timestamp).toLocaleString()}
          </span>
        </div>
        <div className="flex items-center md:justify-end">
          <TrustGauge score={result.trust_score} />
        </div>
      </div>
    </div>
  );
}
