"use client";

import { use, useMemo } from "react";
import type { VerificationResult } from "@/types/api";
import { ResultDashboard } from "@/components/result/ResultDashboard";
import { Navbar } from "@/components/landing/Navbar";
import { ShieldScanner } from "@/components/processing/ShieldScanner";
import Link from "next/link";

function useVerificationResult(requestId: string) {
  return useMemo(() => {
    if (typeof window === "undefined") return null;
    const raw = sessionStorage.getItem(`verification:${requestId}`);
    if (!raw) return null;
    try {
      return JSON.parse(raw) as VerificationResult;
    } catch {
      return null;
    }
  }, [requestId]);
}

export default function ResultPage({
  params,
}: {
  params: Promise<{ requestId: string }>;
}) {
  const { requestId } = use(params);
  const result = useVerificationResult(requestId);

  if (!result) {
    return (
      <>
        <Navbar />
        <div className="flex min-h-[calc(100vh-64px)] flex-col items-center justify-center gap-6 px-6 text-center">
          <ShieldScanner state="failure" />
          <div className="mt-4">
            <h1 className="text-xl font-semibold text-zinc-900">
              Result not available
            </h1>
            <p className="mt-2 max-w-sm text-sm text-zinc-500">
              This result has expired or was opened in a different session.
              Run a new verification to see results.
            </p>
          </div>
          <Link
            href="/verify"
            className="rounded-lg bg-emerald-600 px-5 py-3 font-medium text-white transition hover:bg-emerald-700"
          >
            Start a verification
          </Link>
        </div>
      </>
    );
  }

  return (
    <>
      <Navbar />
      <ResultDashboard verification={result} />
    </>
  );
}
