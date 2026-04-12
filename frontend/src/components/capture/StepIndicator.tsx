"use client";

import { Check } from "lucide-react";

const STEP_LABELS = [
  "Document",
  "ID Front",
  "ID Back",
  "Selfie",
  "Secondary",
  "Review",
];

interface StepIndicatorProps {
  currentStep: number; // 1-indexed (1–6)
}

export function StepIndicator({ currentStep }: StepIndicatorProps) {
  return (
    <div className="flex items-center justify-center gap-0 px-6 py-4">
      {STEP_LABELS.map((label, i) => {
        const step = i + 1;
        const isActive = step === currentStep;
        const isCompleted = step < currentStep;

        return (
          <div key={label} className="flex items-center">
            {/* Connector line (before every step except the first) */}
            {i > 0 && (
              <div
                className={`h-px w-8 sm:w-12 ${
                  isCompleted || isActive ? "bg-emerald-300" : "bg-zinc-200"
                }`}
              />
            )}

            {/* Circle */}
            <div
              className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-xs font-medium transition-colors ${
                isCompleted
                  ? "bg-emerald-50 text-emerald-600 border border-emerald-200"
                  : isActive
                    ? "bg-emerald-600 text-white"
                    : "border border-zinc-300 text-zinc-400"
              }`}
            >
              {isCompleted ? <Check className="h-4 w-4" /> : step}
            </div>
          </div>
        );
      })}
    </div>
  );
}
