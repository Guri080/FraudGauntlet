"use client";

import { Check } from "lucide-react";

interface StepIndicatorProps {
  currentStep: number; // 1-indexed (1–6)
}

export function StepIndicator({ currentStep }: StepIndicatorProps) {
  return (
    <div className="flex items-center justify-center gap-0">
      {Array.from({ length: 6 }, (_, i) => {
        const step = i + 1;
        const isActive = step === currentStep;
        const isCompleted = step < currentStep;

        return (
          <div key={step} className="flex items-center">
            {i > 0 && (
              <div
                className={`h-px w-6 sm:w-8 transition-colors ${
                  isCompleted || isActive ? "bg-emerald-300" : "bg-zinc-200"
                }`}
              />
            )}
            <div
              className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[10px] font-medium transition-all ${
                isCompleted
                  ? "border border-emerald-200 bg-emerald-50 text-emerald-600"
                  : isActive
                    ? "bg-emerald-600 text-white"
                    : "border border-zinc-200 text-zinc-400"
              }`}
            >
              {isCompleted ? <Check className="h-3 w-3" /> : step}
            </div>
          </div>
        );
      })}
    </div>
  );
}
