"use client";

import { use, useMemo } from "react";
import type { VerificationResult } from "@/types/api";
import { ResultDashboard } from "@/components/result/ResultDashboard";
import { Shield } from "lucide-react";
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
      <div className="flex min-h-screen flex-col items-center justify-center gap-6 px-6 text-center">
        <Shield className="h-16 w-16 text-zinc-300" />
        <div>
          <h1 className="text-xl font-semibold text-zinc-900">
            Result expired
          </h1>
          <p className="mt-2 text-sm text-zinc-500">
            This verification result is no longer available. Start a new
            verification to see results.
          </p>
        </div>
        <Link
          href="/"
          className="rounded-lg bg-emerald-600 px-5 py-3 font-medium text-white transition hover:bg-emerald-700"
        >
          Start a verification
        </Link>
      </div>
    );
  }

  return <ResultDashboard verification={result} />;
}
