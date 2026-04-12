"use client";

import { Shield, Check } from "lucide-react";

interface ShieldScannerProps {
  state: "scanning" | "success" | "failure";
}

export function ShieldScanner({ state }: ShieldScannerProps) {
  const ringColor =
    state === "success"
      ? "stroke-emerald-500"
      : state === "failure"
        ? "stroke-rose-500"
        : "stroke-zinc-300";

  const arcColor =
    state === "success"
      ? "stroke-emerald-500"
      : state === "failure"
        ? "stroke-rose-500"
        : "stroke-zinc-900";

  const arcDash =
    state === "success" ? "300 0" : "60 240";

  return (
    <div className="relative flex items-center justify-center">
      {/* SVG ring */}
      <svg
        className="absolute h-32 w-32"
        viewBox="0 0 128 128"
        fill="none"
      >
        {/* Background ring */}
        <circle
          cx="64"
          cy="64"
          r="56"
          strokeWidth="2"
          className={`${ringColor} transition-colors duration-500`}
          fill="none"
        />
        {/* Animated arc */}
        <circle
          cx="64"
          cy="64"
          r="56"
          strokeWidth="2"
          className={`${arcColor} transition-all duration-500 ${
            state === "scanning" ? "animate-scan-rotate" : ""
          }`}
          fill="none"
          strokeDasharray={arcDash}
          strokeLinecap="round"
          style={{ transformOrigin: "center" }}
        />
      </svg>

      {/* Shield icon */}
      <div
        className={`relative z-10 ${
          state === "scanning"
            ? "animate-breathe"
            : state === "success"
              ? "animate-pop-in"
              : "animate-shake-x"
        }`}
      >
        {state === "success" ? (
          <div className="relative">
            <Shield className="h-24 w-24 text-emerald-500 transition-colors duration-500" />
            <Check className="absolute left-1/2 top-1/2 h-10 w-10 -translate-x-1/2 -translate-y-1/2 text-emerald-600" />
          </div>
        ) : (
          <Shield
            className={`h-24 w-24 transition-colors duration-500 ${
              state === "failure" ? "text-rose-400" : "text-zinc-300"
            }`}
          />
        )}
      </div>
    </div>
  );
}
