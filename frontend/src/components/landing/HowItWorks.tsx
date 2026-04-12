"use client";

import { useEffect, useRef, useState } from "react";
import { Upload, Cpu, ClipboardCheck, Check } from "lucide-react";
import type { LucideIcon } from "lucide-react";

/* ── Step 1 mock: phone with ID outline ─────────────────────── */
function CaptureMock() {
  return (
    <div className="flex h-full items-center justify-center">
      <div className="relative flex h-44 w-[120px] items-center justify-center rounded-2xl border-2 border-zinc-300 bg-white shadow-sm">
        <div className="h-14 w-[72px] rounded border border-dashed border-zinc-400 bg-zinc-50" />
        <div className="absolute bottom-3 left-1/2 h-5 w-5 -translate-x-1/2 rounded-full border-2 border-zinc-300" />
      </div>
    </div>
  );
}

/* ── Step 2 mock: animated check rows ───────────────────────── */
function AnalyzeMock() {
  const ref = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState([false, false, false]);
  const hasAnimated = useRef(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting && !hasAnimated.current) {
          hasAnimated.current = true;
          observer.unobserve(el);
          [0, 1, 2].forEach((i) => {
            setTimeout(
              () =>
                setVisible((prev) => {
                  const next = [...prev];
                  next[i] = true;
                  return next;
                }),
              i * 300,
            );
          });
        }
      },
      { threshold: 0.3 },
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  const labels = ["Face match", "Barcode sync", "Compliance"];

  return (
    <div
      ref={ref}
      className="flex h-full flex-col items-center justify-center gap-3"
    >
      {labels.map((label, i) => (
        <div
          key={label}
          className={`flex items-center gap-2.5 transition-all duration-500 ${
            visible[i]
              ? "translate-y-0 opacity-100"
              : "translate-y-2 opacity-0"
          }`}
        >
          <div className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-50">
            <Check className="h-3 w-3 text-emerald-600" />
          </div>
          <span className="text-sm font-medium text-zinc-700">{label}</span>
        </div>
      ))}
    </div>
  );
}

/* ── Step 3 mock: mini verdict card ─────────────────────────── */
function DecideMock() {
  return (
    <div className="flex h-full items-center justify-center">
      <div className="w-32 rounded-xl border border-zinc-200 bg-white p-4 text-center shadow-sm">
        <span className="inline-block rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
          PASS
        </span>
        <p className="mt-2 font-mono text-xs text-zinc-500">score: 0.94</p>
      </div>
    </div>
  );
}

/* ── Step card ──────────────────────────────────────────────── */
function StepCard({
  num,
  icon: Icon,
  title,
  description,
  mock,
}: {
  num: string;
  icon: LucideIcon;
  title: string;
  description: string;
  mock: React.ReactNode;
}) {
  return (
    <div className="group flex flex-col">
      {/* Text block — fixed height so all three align */}
      <div className="flex min-h-[140px] flex-col">
        <div className="flex items-center gap-2.5">
          <span className="font-mono text-sm font-medium text-zinc-400">
            {num}
          </span>
          <Icon className="h-4 w-4 text-zinc-400 transition-colors duration-300 group-hover:text-emerald-500" />
        </div>
        <h3 className="mt-3 text-lg font-semibold text-zinc-900">{title}</h3>
        <p className="mt-2 text-sm leading-relaxed text-zinc-600">
          {description}
        </p>
      </div>

      {/* Mock visual — equal height, centered */}
      <div className="mt-4 flex h-[200px] items-center justify-center rounded-xl border border-zinc-200 bg-zinc-50/80 p-5 transition-all duration-300 group-hover:border-zinc-300 group-hover:bg-zinc-50 group-hover:shadow-sm">
        {mock}
      </div>
    </div>
  );
}

/* ── Section ──────────────────────────────────────────────────── */
const steps = [
  {
    num: "01",
    icon: Upload,
    title: "Capture",
    description:
      "Notary captures the front and back of the ID plus a live selfie. No special hardware required.",
    mock: <CaptureMock />,
  },
  {
    num: "02",
    icon: Cpu,
    title: "Analyze",
    description:
      "All eight checks run in parallel. Each produces a pass/fail with a cited regulatory authority.",
    mock: <AnalyzeMock />,
  },
  {
    num: "03",
    icon: ClipboardCheck,
    title: "Decide",
    description:
      "A single verdict is returned with a detailed compliance report — ready for the notary journal.",
    mock: <DecideMock />,
  },
];

export function HowItWorks() {
  return (
    <section className="bg-white py-28">
      <div className="mx-auto max-w-6xl px-6 md:px-8">
        <p className="text-xs uppercase tracking-wider text-zinc-500">
          <span className="text-emerald-500">•</span> HOW IT WORKS
        </p>
        <h2 className="mt-4 text-4xl font-bold tracking-tight text-zinc-900">
          Three steps to a verified identity.
        </h2>

        <div className="mt-14 grid grid-cols-1 gap-8 md:grid-cols-3">
          {steps.map((step) => (
            <StepCard key={step.num} {...step} />
          ))}
        </div>
      </div>
    </section>
  );
}
