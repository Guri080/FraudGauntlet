"use client";

import { useState } from "react";
import type { Checks, Flag } from "@/types/api";
import { FlagChip } from "./FlagChip";
import { FlagDrillDown } from "./FlagDrillDown";

interface FlagListProps {
  checks: Checks;
}

function collectFlags(checks: Checks): Flag[] {
  const map = new Map<string, Flag>();

  const add = (flags?: Flag[]) => {
    (flags ?? []).forEach((f) => map.set(f.code, f));
  };

  add(checks.face_match.flags);
  add(checks.id_verification.flags);
  add(checks.id_verification.barcode.flags);
  add(checks.id_verification.authenticity.flags);
  add(checks.cross_doc?.flags);
  add(checks.tampering.flags);
  add(checks.compliance.flags);

  // Also collect inline flags from cross-doc field matches
  checks.cross_doc?.fields.forEach((f) => {
    if (f.flag) map.set(f.flag.code, f.flag);
  });

  return Array.from(map.values());
}

export function FlagList({ checks }: FlagListProps) {
  const [selectedFlag, setSelectedFlag] = useState<Flag | null>(null);
  const flags = collectFlags(checks);

  if (flags.length === 0) return null;

  return (
    <div className="mt-8 rounded-xl border border-zinc-200 bg-white p-6">
      <h3 className="text-lg font-semibold text-zinc-900">
        All flags ({flags.length})
      </h3>
      <div className="mt-4 flex flex-wrap gap-2">
        {flags.map((f) => (
          <FlagChip
            key={f.code}
            flag={f}
            onClick={() => setSelectedFlag(f)}
          />
        ))}
      </div>
      <FlagDrillDown
        flag={selectedFlag}
        open={selectedFlag !== null}
        onOpenChange={(open) => !open && setSelectedFlag(null)}
      />
    </div>
  );
}
