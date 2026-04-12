"use client";

import type { VerificationResult } from "@/types/api";
import Link from "next/link";
import { Download } from "lucide-react";
import { VerdictHeader } from "./VerdictHeader";
import { CheckCardGrid } from "./CheckCardGrid";
import { CrossDocPanel } from "./CrossDocPanel";
import { ExtractedFieldsTable } from "./ExtractedFieldsTable";
import { FlagList } from "./FlagList";
import { RetakeBanner } from "./RetakeBanner";

interface ResultDashboardProps {
  verification: VerificationResult;
}

export function ResultDashboard({ verification }: ResultDashboardProps) {
  const handleDownloadPdf = () => {
    window.print();
  };

  return (
    <div className="mx-auto max-w-5xl px-6 py-12 print:px-0 print:py-0">
      <VerdictHeader result={verification} />
      {verification.retake_required && verification.retake_required.length > 0 && (
        <RetakeBanner hints={verification.retake_required} />
      )}
      <CheckCardGrid checks={verification.checks} />

      {verification.checks.cross_doc && (
        <CrossDocPanel crossDoc={verification.checks.cross_doc} />
      )}

      <ExtractedFieldsTable
        extracted={verification.checks.id_verification.extracted}
        barcode={verification.checks.id_verification.barcode}
        compliance={verification.checks.compliance}
      />

      <FlagList checks={verification.checks} />

      {/* Actions */}
      <div className="no-print mt-12 rounded-xl border border-zinc-200 bg-zinc-50/50 p-6">
        <div className="flex flex-col items-center justify-between gap-4 sm:flex-row">
          <Link
            href="/verify"
            className="flex items-center gap-2 rounded-lg border border-zinc-200 bg-white px-5 py-2.5 text-sm font-medium text-zinc-700 transition hover:bg-zinc-50"
          >
            ← Start a new verification
          </Link>
          <button
            onClick={handleDownloadPdf}
            className="flex items-center gap-2 rounded-lg bg-emerald-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-emerald-700"
          >
            <Download className="h-4 w-4" />
            Download Report (PDF)
          </button>
        </div>
        <p className="mt-4 text-center text-xs text-zinc-500">
          Try uploading different documents to see PASS, REVIEW, and FAIL verdicts with distinct flag patterns.
        </p>
      </div>
    </div>
  );
}
