"use client";

import type { CrossDocResult } from "@/types/api";
import { Check, X } from "lucide-react";
import { PageDiscrepancyCard } from "./PageDiscrepancyCard";

interface CrossDocPanelProps {
  crossDoc: CrossDocResult;
}

export function CrossDocPanel({ crossDoc }: CrossDocPanelProps) {
  const discrepancies = crossDoc.page_discrepancies ?? [];
  const discrepancyFields = new Set(discrepancies.map((d) => d.field));

  const regularFields = crossDoc.fields.filter(
    (f) => !discrepancyFields.has(f.field) && !f.field.includes("_page_"),
  );

  return (
    <div className="mt-10 rounded-xl border border-zinc-200 bg-white p-6">
      <div className="flex items-baseline justify-between">
        <h3 className="text-lg font-semibold text-zinc-900">
          Cross-document verification
        </h3>
        <span className="font-mono text-xs text-zinc-500">
          pages analyzed · {crossDoc.pages_analyzed ?? 1}
        </span>
      </div>

      {discrepancies.length > 0 && (
        <div className="mt-6 space-y-3">
          <h4 className="text-xs uppercase tracking-wider text-rose-600">
            Page-level discrepancies
          </h4>
          {discrepancies.map((d, i) => (
            <PageDiscrepancyCard
              key={`${d.field}-${d.page}-${i}`}
              discrepancy={d}
              flags={crossDoc.flags ?? []}
            />
          ))}
        </div>
      )}

      {regularFields.length > 0 && (
        <div className="mt-6">
          <h4 className="mb-3 text-xs uppercase tracking-wider text-zinc-500">
            Field comparison
          </h4>
          <div className="overflow-hidden rounded-lg border border-zinc-200">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-zinc-200 bg-zinc-50">
                  <th className="px-4 py-2.5 text-left text-xs font-semibold uppercase tracking-wider text-zinc-600">
                    Field
                  </th>
                  <th className="px-4 py-2.5 text-left text-xs font-semibold uppercase tracking-wider text-zinc-600">
                    ID value
                  </th>
                  <th className="px-4 py-2.5 text-left text-xs font-semibold uppercase tracking-wider text-zinc-600">
                    Doc value
                  </th>
                  <th className="px-4 py-2.5 text-center text-xs font-semibold uppercase tracking-wider text-zinc-600">
                    Match
                  </th>
                </tr>
              </thead>
              <tbody>
                {regularFields.map((f, i) => (
                  <tr
                    key={f.field}
                    className={`border-b border-zinc-100 ${
                      !f.match ? "bg-rose-50/50" : i % 2 === 1 ? "bg-zinc-50/50" : ""
                    }`}
                  >
                    <td className="px-4 py-3 font-mono text-xs text-zinc-700">
                      {f.field}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-zinc-600">
                      {f.id_value ?? "—"}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-zinc-600">
                      {f.doc_value ?? "—"}
                    </td>
                    <td className="px-4 py-3 text-center">
                      {f.match ? (
                        <Check className="mx-auto h-4 w-4 text-emerald-600" />
                      ) : (
                        <X className="mx-auto h-4 w-4 text-rose-500" />
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
