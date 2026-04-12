"use client";

import { useEffect, useRef, useState } from "react";
import { Upload, Cpu, ClipboardCheck, Check } from "lucide-react";

/* ── Step 1 mock: phone with ID outline ─────────────────────── */
function CaptureMock() {
  return (
    <div className="flex items-center justify-center">
      <div className="relative flex h-40 w-32 items-center justify-center rounded-xl border-2 border-zinc-300">
        <div className="h-12 w-20 rounded border border-dashed border-zinc-400" />
        <div className="absolute bottom-2 left-1/2 h-4 w-4 -translate-x-1/2 rounded-full border-2 border-zinc-300" />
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
              () => setVisible((prev) => {
                const next = [...prev];
                next[i] = true;
                return next;
              }),
              i * 250,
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
    <div ref={ref} className="flex flex-col items-center justify-center gap-2 py-4">
      {labels.map((label, i) => (
        <div
          key={label}
          className={`flex items-center gap-2 text-sm transition-opacity duration-300 ${
            visible[i] ? "opacity-100" : "opacity-0"
          }`}
        >
          <Check className="h-4 w-4 text-emerald-600" />
          <span className="text-zinc-700">{label}</span>
          <span className="font-mono text-xs text-zinc-500">
            {i === 0 ? "0.91" : i === 1 ? "synced" : "valid"}
          </span>
        </div>
      ))}
    </div>
  );
}

/* ── Step 3 mock: mini verdict card ─────────────────────────── */
function DecideMock() {
  return (
    <div className="flex items-center justify-center">
      <div className="w-28 rounded-lg border border-zinc-200 bg-white p-3 text-center">
        <span className="inline-block rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
          PASS
        </span>
        <p className="mt-1.5 font-mono text-xs text-zinc-600">score: 0.94</p>
      </div>
    </div>
  );
}

/* ── Steps data ─────────────────────────────────────────────── */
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

/* ── Section ──────────────────────────────────────────────────── */
export function HowItWorks() {
  return (
    <section className="bg-white py-24">
      <div className="mx-auto max-w-6xl px-6 md:px-8">
        <p className="text-xs uppercase tracking-wider text-zinc-500">
          <span className="text-emerald-500">•</span> HOW IT WORKS
        </p>
        <h2 className="mt-4 text-4xl font-bold tracking-tight text-zinc-900">
          Three steps to a verified identity.
        </h2>

        <div className="mt-14 grid grid-cols-1 gap-10 md:grid-cols-3">
          {steps.map((step) => (
            <div key={step.num}>
              <div className="flex min-h-[160px] items-center justify-center rounded-xl border border-zinc-200 bg-zinc-50 p-5">
                {step.mock}
              </div>
              <div className="mt-6 flex items-center gap-2">
                <span className="font-mono text-sm text-zinc-500">
                  {step.num}
                </span>
                <step.icon className="h-4 w-4 text-zinc-600" />
              </div>
              <h3 className="mt-2 text-lg font-semibold text-zinc-900">
                {step.title}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-zinc-600">
                {step.description}
              </p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
