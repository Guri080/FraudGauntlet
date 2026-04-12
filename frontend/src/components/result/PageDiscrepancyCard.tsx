import type { PageDiscrepancy, Flag } from "@/types/api";
import { AlertTriangle } from "lucide-react";

interface PageDiscrepancyCardProps {
  discrepancy: PageDiscrepancy;
  flags: Flag[];
}

export function PageDiscrepancyCard({
  discrepancy,
  flags,
}: PageDiscrepancyCardProps) {
  const associatedFlag = flags.find(
    (f) => f.code === "MULTI_PAGE_INCONSISTENCY",
  );

  return (
    <div className="animate-fade-up rounded-lg border border-rose-200 border-l-4 border-l-rose-500 bg-white p-4">
      <div className="flex items-center gap-2">
        <AlertTriangle className="h-3.5 w-3.5 text-rose-500" />
        <span className="font-mono text-xs text-zinc-500">
          PAGE {discrepancy.page} · {discrepancy.field}
        </span>
      </div>

      <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
        <div>
          <p className="text-[10px] uppercase tracking-wider text-zinc-500">
            Expected (from ID)
          </p>
          <div className="mt-1 rounded bg-zinc-50 p-2 font-mono text-sm text-zinc-900">
            {discrepancy.expected}
          </div>
        </div>
        <div>
          <p className="text-[10px] uppercase tracking-wider text-zinc-500">
            Found on page {discrepancy.page}
          </p>
          <div className="mt-1 rounded bg-rose-50 p-2 font-mono text-sm text-rose-700">
            {discrepancy.found}
          </div>
        </div>
      </div>

      {associatedFlag?.rule && (
        <div className="mt-3 border-t border-zinc-100 pt-3">
          <p className="text-[10px] uppercase tracking-wider text-zinc-500">
            {associatedFlag.rule.authority}
            {associatedFlag.rule.section && ` · ${associatedFlag.rule.section}`}
          </p>
          <p className="mt-1 text-xs text-zinc-600">
            {associatedFlag.rule.description}
          </p>
        </div>
      )}
    </div>
  );
}
