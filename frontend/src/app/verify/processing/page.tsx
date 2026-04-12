"use client";

import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import Link from "next/link";
import { ShieldScanner } from "@/components/processing/ShieldScanner";
import { StatusText } from "@/components/processing/StatusText";
import { ProcessingAnimation } from "@/components/processing/ProcessingAnimation";

const STATUS_MESSAGES = [
  "Analyzing identity evidence...",
  "Cross-referencing AAMVA standards...",
  "Validating against NIST IAL2...",
  "Composing verdict...",
];

function ProcessingContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const requestId = searchParams.get("requestId");

  const [shieldState, setShieldState] = useState<
    "scanning" | "success" | "failure"
  >("scanning");
  const [statusMessage, setStatusMessage] = useState(STATUS_MESSAGES[0]);
  const [failed, setFailed] = useState(false);
  const navigated = useRef(false);

  // Check if we have a result in sessionStorage
  const hasResult =
    typeof window !== "undefined" && requestId
      ? sessionStorage.getItem(`verification:${requestId}`) !== null
      : false;

  // Cycle status messages at 1s intervals
  useEffect(() => {
    if (failed) return;
    const timers = STATUS_MESSAGES.map((msg, i) =>
      setTimeout(() => setStatusMessage(msg), (i + 1) * 1000),
    );
    return () => timers.forEach(clearTimeout);
  }, [failed]);

  // If no result, show failure after 1.5s
  useEffect(() => {
    if (hasResult || !requestId) return;
    const timer = setTimeout(() => {
      setFailed(true);
      setShieldState("failure");
      setStatusMessage("Something went wrong — try again?");
    }, 1500);
    return () => clearTimeout(timer);
  }, [hasResult, requestId]);

  const handleComplete = useCallback(() => {
    if (navigated.current || !requestId) return;
    navigated.current = true;

    setShieldState("success");
    setStatusMessage("Verification complete. Preparing results...");

    setTimeout(() => {
      router.push(`/result/${requestId}`);
    }, 600);
  }, [requestId, router]);

  return (
    <div className="relative flex min-h-[calc(100vh-64px)] items-center justify-center px-6">
      {/* Subtle radial background */}
      <div className="absolute inset-0 -z-10 bg-[radial-gradient(ellipse_at_center,var(--color-zinc-100)_0%,transparent_60%)] opacity-50" />

      <div className="flex w-full max-w-md flex-col items-center">
        <ShieldScanner state={shieldState} />
        <StatusText message={statusMessage} />

        {hasResult && !failed && (
          <ProcessingAnimation onComplete={handleComplete} />
        )}

        {failed && (
          <div className="mt-10 flex flex-col items-center gap-4">
            <Link
              href="/verify"
              className="rounded-lg bg-emerald-600 px-6 py-3 font-medium text-white transition hover:bg-emerald-700"
            >
              Start over
            </Link>
          </div>
        )}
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
