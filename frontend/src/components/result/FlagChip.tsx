"use client";

import type { Flag } from "@/types/api";
import { severityClasses } from "@/lib/verdict";
import { ChevronRight } from "lucide-react";

interface FlagChipProps {
  flag: Flag;
  onClick?: () => void;
}

export function FlagChip({ flag, onClick }: FlagChipProps) {
  return (
    <button
      onClick={onClick}
      className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1.5 transition-all duration-150 hover:scale-105 hover:shadow-sm ${severityClasses(flag.severity)}`}
    >
      <span className="font-mono text-[11px] font-medium">{flag.code}</span>
      <ChevronRight className="h-3 w-3 opacity-60" />
    </button>
  );
}
