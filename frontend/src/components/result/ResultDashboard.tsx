"use client";

import type { VerificationResult } from "@/types/api";
import Link from "next/link";
import { Download } from "lucide-react";
import { VerdictHeader } from "./VerdictHeader";
import { CheckCardGrid } from "./CheckCardGrid";
import { CrossDocPanel } from "./CrossDocPanel";
import { ExtractedFieldsTable } from "./ExtractedFieldsTable";
import { FlagList } from "./FlagList";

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
      <CheckCardGrid checks={verification.checks} />

      {verification.checks.cross_doc && (
        <CrossDocPanel crossDoc={verification.checks.cross_doc} />
      )}

      <ExtractedFieldsTable
        extracted={verification.checks.id_verification.extracted}
      />

      <FlagList checks={verification.checks} />

      {/* Actions */}
      <div className="mt-10 flex items-center justify-between print:hidden">
        <Link
          href="/"
          className="text-sm font-medium text-zinc-600 transition hover:text-zinc-900"
        >
          ← Run another verification
        </Link>
        <button
          onClick={handleDownloadPdf}
          className="flex items-center gap-2 rounded-lg border border-zinc-200 px-4 py-2.5 text-sm font-medium text-zinc-700 transition hover:bg-zinc-50"
        >
          <Download className="h-4 w-4" />
          Download Report (PDF)
        </button>
      </div>
    </div>
  );
}
