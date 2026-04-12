"use client";

import type { Flag } from "@/types/api";
import { severityClasses } from "@/lib/verdict";

interface FlagChipProps {
  flag: Flag;
  onClick?: () => void;
}

export function FlagChip({ flag, onClick }: FlagChipProps) {
  return (
    <button
      onClick={onClick}
      className={`inline-flex flex-col items-start rounded-md px-2 py-1 transition hover:opacity-80 ${severityClasses(flag.severity)}`}
    >
      <span className="font-mono text-[11px] font-medium">{flag.code}</span>
      {flag.rule?.authority && (
        <span className="text-[9px] uppercase tracking-wider opacity-70">
          {flag.rule.authority}
        </span>
      )}
    </button>
  );
}
