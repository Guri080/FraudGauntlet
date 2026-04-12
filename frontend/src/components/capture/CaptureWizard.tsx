"use client";

import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { usePathname, useRouter } from "next/navigation";
import { Shield, ArrowLeft } from "lucide-react";
import Link from "next/link";
import { StepIndicator } from "./StepIndicator";

/* ── Footer config context ────────────────────────────────────── */

interface FooterConfig {
  label: string;
  onClick: () => void;
  disabled?: boolean;
  loading?: boolean;
  secondaryLabel?: string;
  secondaryOnClick?: () => void;
}

const FooterContext = createContext<{
  setFooter: (config: FooterConfig | null) => void;
} | null>(null);

export function useWizardFooter(config: FooterConfig) {
  const ctx = useContext(FooterContext);

  useEffect(() => {
    ctx?.setFooter(config);
    return () => ctx?.setFooter(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ctx, config.label, config.disabled, config.loading]);
}

/* ── Step routes ──────────────────────────────────────────────── */

const STEP_ROUTES = [
  "/verify/doc-type",
  "/verify/id-front",
  "/verify/id-back",
  "/verify/selfie",
  "/verify/secondary",
  "/verify/review",
];

/* ── Wizard component ─────────────────────────────────────────── */

interface CaptureWizardProps {
  children: ReactNode;
}

export function CaptureWizard({ children }: CaptureWizardProps) {
  const pathname = usePathname();
  const router = useRouter();
  const [footer, setFooter] = useState<FooterConfig | null>(null);

  const currentStepIndex = STEP_ROUTES.indexOf(pathname);
  const currentStep = currentStepIndex >= 0 ? currentStepIndex + 1 : 1;
  const isFirstStep = currentStepIndex <= 0;
  const footerCtx = useMemo(() => ({ setFooter }), [setFooter]);

  // Processing page renders without wizard chrome
  if (pathname === "/verify/processing") {
    return <>{children}</>;
  }

  return (
    <FooterContext.Provider value={footerCtx}>
      <div className="flex min-h-screen flex-col items-center justify-center bg-zinc-50 px-4 py-8">
        {/* Wizard card */}
        <div className="flex w-full max-w-lg flex-col overflow-hidden rounded-2xl border border-zinc-200 bg-white shadow-sm">
          {/* Card header: logo + step indicator */}
          <div className="border-b border-zinc-100 px-6 pt-5 pb-4">
            <div className="flex items-center justify-between">
              <Link href="/" className="flex items-center gap-2">
                <Shield className="h-4 w-4 stroke-[1.5] text-zinc-400" />
                <span className="text-xs font-medium text-zinc-400">
                  Fraud Gauntlet
                </span>
              </Link>
              <span className="text-xs text-zinc-400">
                Step {currentStep} of 6
              </span>
            </div>
            <div className="mt-3">
              <StepIndicator currentStep={currentStep} />
            </div>
          </div>

          {/* Card body — scrollable if content overflows */}
          <div
            key={pathname}
            className="flex-1 overflow-y-auto px-6 py-6"
            style={{
              animation: "fade-up 200ms ease-out both",
              maxHeight: "calc(100vh - 240px)",
            }}
          >
            {children}
          </div>

          {/* Card footer: back + primary action */}
          <div className="flex items-center justify-between border-t border-zinc-100 px-6 py-4">
            {isFirstStep ? (
              <Link
                href="/"
                className="flex items-center gap-1.5 text-sm text-zinc-500 transition hover:text-zinc-700"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Exit
              </Link>
            ) : (
              <button
                onClick={() => router.back()}
                className="flex items-center gap-1.5 text-sm text-zinc-500 transition hover:text-zinc-700"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                Back
              </button>
            )}

            <div className="flex items-center gap-3">
              {footer?.secondaryLabel && (
                <button
                  onClick={footer.secondaryOnClick}
                  className="rounded-lg px-4 py-2 text-sm font-medium text-zinc-500 transition hover:bg-zinc-50 hover:text-zinc-700"
                >
                  {footer.secondaryLabel}
                </button>
              )}
              {footer && (
                <button
                  onClick={footer.onClick}
                  disabled={footer.disabled || footer.loading}
                  className="flex items-center gap-2 rounded-lg bg-emerald-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-emerald-700 disabled:opacity-50"
                >
                  {footer.loading && (
                    <div className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white/30 border-t-white" />
                  )}
                  {footer.label}
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </FooterContext.Provider>
  );
}
