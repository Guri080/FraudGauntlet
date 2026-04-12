"use client";

import { useState } from "react";
import type { LucideIcon } from "lucide-react";
import type { Flag } from "@/types/api";
import { FlagChip } from "./FlagChip";
import { FlagDrillDown } from "./FlagDrillDown";

interface CheckCardProps {
  icon: LucideIcon;
  title: string;
  passed: boolean;
  keyStat: React.ReactNode;
  flags: Flag[];
  dimmed?: boolean;
}

export function CheckCard({
  icon: Icon,
  title,
  passed,
  keyStat,
  flags,
  dimmed = false,
}: CheckCardProps) {
  const [selectedFlag, setSelectedFlag] = useState<Flag | null>(null);

  if (dimmed) {
    return (
      <div className="rounded-xl border border-dashed border-zinc-200 bg-zinc-50/50 p-5">
        <div className="flex items-center gap-2">
          <Icon className="h-5 w-5 text-emerald-400" />
          <span className="font-semibold text-zinc-500">{title}</span>
        </div>
        <p className="mt-3 text-sm text-zinc-500">
          Upload a secondary document to unlock cross-document verification.
        </p>
      </div>
    );
  }

  return (
    <>
      <div className="rounded-xl border border-zinc-200 bg-white p-5 transition-shadow duration-200 hover:shadow-sm">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Icon
              className={`h-5 w-5 ${passed ? "text-emerald-600" : "text-rose-500"}`}
            />
            <span className="font-semibold text-zinc-900">{title}</span>
          </div>
          <span
            className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
              passed
                ? "bg-emerald-50 text-emerald-700"
                : "bg-rose-50 text-rose-700"
            }`}
          >
            {passed ? "Passed" : "Failed"}
          </span>
        </div>
        <div className="mt-4 text-sm text-zinc-600">{keyStat}</div>
        {flags.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-1.5">
            {flags.map((f) => (
              <FlagChip
                key={f.code}
                flag={f}
                onClick={() => setSelectedFlag(f)}
              />
            ))}
          </div>
        )}
      </div>
      <FlagDrillDown
        flag={selectedFlag}
        open={selectedFlag !== null}
        onOpenChange={(open) => !open && setSelectedFlag(null)}
      />
    </>
  );
}
