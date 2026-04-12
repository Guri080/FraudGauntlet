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
      <div className="rounded-xl border border-dashed border-zinc-200 bg-white p-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Icon className="h-5 w-5 text-zinc-300" />
            <span className="font-semibold text-zinc-400">{title}</span>
          </div>
        </div>
        <p className="mt-3 text-sm text-zinc-400">
          Not applicable — no secondary document provided
        </p>
      </div>
    );
  }

  return (
    <>
      <div className="rounded-xl border border-zinc-200 bg-white p-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Icon className="h-5 w-5 text-zinc-700" />
            <span className="font-semibold text-zinc-900">{title}</span>
          </div>
          <span
            className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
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
