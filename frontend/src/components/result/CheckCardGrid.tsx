"use client";

import type { Checks } from "@/types/api";
import {
  ScanFace,
  FileCheck2,
  QrCode,
  GitCompare,
  Scale,
} from "lucide-react";
import { CheckCard } from "./CheckCard";

interface CheckCardGridProps {
  checks: Checks;
}

export function CheckCardGrid({ checks }: CheckCardGridProps) {
  const { face_match, id_verification, cross_doc, compliance } = checks;

  // Collect barcode desync flag
  const hasBarcodeDesync = (id_verification.barcode.flags ?? []).some(
    (f) => f.code === "BARCODE_DESYNC",
  );

  return (
    <div className="mt-8 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
      {/* Face Match */}
      <CheckCard
        icon={ScanFace}
        title="Face Match"
        passed={face_match.passed}
        flags={face_match.flags ?? []}
        keyStat={
          <div className="space-y-1">
            <p>
              similarity{" "}
              <span className="font-mono font-semibold">
                {face_match.similarity.toFixed(2)}
              </span>
            </p>
            <p className="text-xs text-zinc-500">
              threshold{" "}
              <span className="font-mono">
                {face_match.threshold.toFixed(2)}
              </span>
            </p>
          </div>
        }
      />

      {/* ID Authenticity */}
      <CheckCard
        icon={FileCheck2}
        title="ID Authenticity"
        passed={id_verification.passed}
        flags={[
          ...(id_verification.flags ?? []),
          ...(id_verification.authenticity.flags ?? []),
        ]}
        keyStat={
          <p>
            authenticity score{" "}
            <span className="font-mono font-semibold">
              {id_verification.authenticity.overall_score.toFixed(2)}
            </span>
          </p>
        }
      />

      {/* Barcode Sync */}
      <CheckCard
        icon={QrCode}
        title="Barcode Sync"
        passed={id_verification.barcode.decoded && !hasBarcodeDesync}
        flags={id_verification.barcode.flags ?? []}
        keyStat={
          hasBarcodeDesync ? (
            <p className="text-rose-600">Front / back mismatch detected</p>
          ) : id_verification.barcode.decoded ? (
            <p className="text-emerald-600">Front / back data matched</p>
          ) : (
            <p className="text-zinc-500">Barcode could not be decoded</p>
          )
        }
      />

      {/* Cross-Doc */}
      <CheckCard
        icon={GitCompare}
        title="Cross-Document"
        passed={cross_doc?.passed ?? false}
        flags={cross_doc?.flags ?? []}
        dimmed={cross_doc == null}
        keyStat={
          cross_doc ? (
            <p>
              <span className="font-mono font-semibold">
                {cross_doc.fields.length}
              </span>{" "}
              fields compared · pages analyzed:{" "}
              <span className="font-mono">{cross_doc.pages_analyzed ?? 1}</span>
            </p>
          ) : null
        }
      />

      {/* Compliance */}
      <CheckCard
        icon={Scale}
        title="Compliance"
        passed={compliance.passed}
        flags={compliance.flags ?? []}
        keyStat={
          compliance.days_to_expiration != null ? (
            compliance.days_to_expiration >= 0 ? (
              <p>
                ID valid for{" "}
                <span className="font-mono font-semibold">
                  {compliance.days_to_expiration}
                </span>{" "}
                more days
              </p>
            ) : (
              <p className="text-rose-600">
                ID expired{" "}
                <span className="font-mono font-semibold">
                  {Math.abs(compliance.days_to_expiration)}
                </span>{" "}
                days ago
              </p>
            )
          ) : (
            <p className="text-zinc-500">Expiration unknown</p>
          )
        }
      />
    </div>
  );
}
