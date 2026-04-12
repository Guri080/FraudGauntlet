"use client";

import { usePathname, useRouter } from "next/navigation";
import { Shield } from "lucide-react";
import Link from "next/link";
import { StepIndicator } from "./StepIndicator";
import type { ReactNode } from "react";

const STEP_ROUTES = [
  "/verify/doc-type",
  "/verify/id-front",
  "/verify/id-back",
  "/verify/selfie",
  "/verify/secondary",
  "/verify/review",
];

interface CaptureWizardProps {
  children: ReactNode;
}

export function CaptureWizard({ children }: CaptureWizardProps) {
  const pathname = usePathname();
  const router = useRouter();

  const currentStepIndex = STEP_ROUTES.indexOf(pathname);
  const currentStep = currentStepIndex >= 0 ? currentStepIndex + 1 : 1;
  const isFirstStep = currentStepIndex <= 0;

  // Processing page renders outside the wizard chrome
  if (pathname === "/verify/processing") {
    return <>{children}</>;
  }

  return (
    <div className="flex min-h-screen flex-col bg-white">
      {/* Slim header */}
      <header className="flex h-14 shrink-0 items-center border-b border-zinc-200 bg-white px-6">
        <Link href="/" className="flex items-center gap-2">
          <Shield className="h-4 w-4 stroke-[1.5] text-zinc-900" />
          <span className="text-sm font-semibold text-zinc-900">
            Fraud Gauntlet
          </span>
        </Link>
      </header>

      {/* Step indicator */}
      <StepIndicator currentStep={currentStep} />

      {/* Page content */}
      <div className="mx-auto w-full max-w-2xl flex-1 px-6 py-12">
        {children}
      </div>

      {/* Footer nav */}
      <div className="mx-auto flex w-full max-w-2xl items-center justify-between border-t border-zinc-100 px-6 py-4">
        <button
          onClick={() => router.back()}
          disabled={isFirstStep}
          className="rounded-lg px-4 py-2 text-sm font-medium text-zinc-700 transition-colors hover:bg-zinc-50 disabled:invisible"
        >
          ← Back
        </button>
        <div id="wizard-next-slot" />
      </div>
    </div>
  );
}
