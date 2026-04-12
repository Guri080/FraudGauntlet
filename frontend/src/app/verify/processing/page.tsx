"use client";

import { Suspense } from "react";
import { useSearchParams } from "next/navigation";
import { Shield } from "lucide-react";

function ProcessingContent() {
  const searchParams = useSearchParams();
  const requestId = searchParams.get("requestId");

  return (
    <div className="flex min-h-[calc(100vh-64px)] items-center justify-center px-6">
      <div className="flex flex-col items-center gap-6 text-center">
        <Shield className="h-16 w-16 animate-pulse text-zinc-300" />
        <p className="text-lg font-semibold text-zinc-700">
          Processing verification...
        </p>
        {requestId && (
          <p className="font-mono text-xs text-zinc-400">{requestId}</p>
        )}
        <p className="text-sm text-zinc-400">
          Full processing animation coming in Step 5.
        </p>
      </div>
    </div>
  );
}

export default function ProcessingPage() {
  return (
    <Suspense>
      <ProcessingContent />
    </Suspense>
  );
}
