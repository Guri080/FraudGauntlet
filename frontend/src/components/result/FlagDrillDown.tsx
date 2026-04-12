"use client";

import { useState } from "react";
import type { Flag } from "@/types/api";
import { severityClasses } from "@/lib/verdict";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Copy, Check } from "lucide-react";

interface FlagDrillDownProps {
  flag: Flag | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function FlagDrillDown({ flag, open, onOpenChange }: FlagDrillDownProps) {
  const [copied, setCopied] = useState(false);

  if (!flag) return null;

  const borderColor =
    flag.severity === "HARD_FAIL" ? "border-l-rose-500" : "border-l-amber-400";

  const handleCopy = async () => {
    const text = [
      flag.code,
      flag.rule?.authority,
      flag.rule?.section,
      new Date().toISOString(),
    ]
      .filter(Boolean)
      .join(" · ");

    if (typeof window !== "undefined" && navigator.clipboard) {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className={`max-w-lg border-l-4 ${borderColor}`}>
        <DialogHeader>
          <div className="flex items-center gap-3">
            <span className="font-mono text-xl font-semibold">{flag.code}</span>
            <span
              className={`rounded-md px-2 py-0.5 text-xs font-medium ${severityClasses(flag.severity)}`}
            >
              {flag.severity}
            </span>
          </div>
          <DialogTitle className="sr-only">{flag.code} details</DialogTitle>
        </DialogHeader>

        <div className="animate-fade-up mt-4 space-y-4">
          {flag.rule?.authority && (
            <div>
              <h4 className="text-xs uppercase tracking-wider text-zinc-500">
                Regulatory authority
              </h4>
              <p className="mt-1 font-semibold text-zinc-900">
                {flag.rule.authority}
              </p>
            </div>
          )}

          {flag.rule?.section && (
            <div>
              <h4 className="text-xs uppercase tracking-wider text-zinc-500">
                Section
              </h4>
              <p className="mt-1 italic text-zinc-700">{flag.rule.section}</p>
            </div>
          )}

          {flag.rule?.description && (
            <div>
              <h4 className="text-xs uppercase tracking-wider text-zinc-500">
                What this means
              </h4>
              <p className="mt-1 leading-relaxed text-zinc-700">
                {flag.rule.description}
              </p>
            </div>
          )}

          {flag.rule?.refs && flag.rule.refs.length > 0 && (
            <div>
              <h4 className="text-xs uppercase tracking-wider text-zinc-500">
                References
              </h4>
              <ul className="mt-1 list-inside list-disc space-y-1">
                {flag.rule.refs.map((ref) => (
                  <li key={ref} className="font-mono text-xs text-zinc-600">
                    {ref}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>

        <div className="mt-6 border-t border-zinc-100 pt-4">
          <button
            onClick={handleCopy}
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-zinc-200 px-4 py-2.5 text-sm font-medium text-zinc-700 transition hover:bg-zinc-50"
          >
            {copied ? (
              <Check className="h-4 w-4 text-emerald-600" />
            ) : (
              <Copy className="h-4 w-4" />
            )}
            {copied ? "Copied to clipboard" : "Cite in notary journal"}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
