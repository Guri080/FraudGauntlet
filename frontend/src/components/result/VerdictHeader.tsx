"use client";

import type { VerificationResult } from "@/types/api";
import { verdictClasses } from "@/lib/verdict";
import { TrustGauge } from "./TrustGauge";
import { ShieldCheck, AlertTriangle, ShieldX } from "lucide-react";

const verdictIcons = {
  PASS: ShieldCheck,
  REVIEW: AlertTriangle,
  FAIL: ShieldX,
};

interface VerdictHeaderProps {
  result: VerificationResult;
}

export function VerdictHeader({ result }: VerdictHeaderProps) {
  const vc = verdictClasses(result.verdict);
  const VerdictIcon = verdictIcons[result.verdict];

  return (
    <div
      className={`animate-fade-up rounded-2xl border ${vc.border} ${vc.bg} p-8`}
    >
      <div className="grid gap-6 md:grid-cols-2 md:items-center">
        <div className="flex flex-col gap-2">
          <div className="flex items-center gap-3">
            <span className="text-xs uppercase tracking-wider text-zinc-500">
              VERIFICATION RESULT
            </span>
            <span className="rounded bg-zinc-100 px-1.5 py-0.5 font-mono text-[10px] text-zinc-500">
              {result.request_id.slice(0, 8)}
            </span>
          </div>
          <div className="flex items-center gap-3">
            <VerdictIcon className={`h-10 w-10 ${vc.text}`} />
            <span className={`text-5xl font-bold tracking-tight ${vc.text}`}>
              {result.verdict}
            </span>
          </div>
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
