import { AlertTriangle } from "lucide-react";
import { Reveal } from "@/components/common/Reveal";

const cases = [
  {
    id: "01",
    title: "Ohio — Salone v. Stovall",
    meta: "2022 · Ohio · cross-doc failure",
    description:
      "Fraudulent deed transfer using a forged notarization — the case that defined cross-document integrity checks.",
  },
  {
    id: "02",
    title: "Graceland Attempt, 2024",
    meta: "2024 · Tennessee · forged notary seal",
    description:
      "Attempted fraudulent sale of Elvis Presley's estate using fabricated identity documents and forged signatures.",
  },
  {
    id: "03",
    title: "Queens, NY — $1.5M",
    meta: (
      <>
        2025 · Queens NY ·{" "}
        <span className="font-semibold text-zinc-900">$1.5M</span>
      </>
    ),
    description:
      "A homeowner discovered their property had been sold without their knowledge using a stolen identity at closing.",
  },
  {
    id: "04",
    title: "FBI IC3 2024 Report",
    meta: (
      <>
        2024 · Federal ·{" "}
        <span className="font-semibold text-zinc-900">$173.5M in losses</span>
      </>
    ),
    description:
      "$173.5 million in real-estate fraud losses reported in a single year. Title fraud is the fastest-growing category.",
  },
];

export function FraudCasesSection() {
  return (
    <section className="bg-zinc-50/50 py-28">
      <div className="mx-auto max-w-6xl px-6 md:px-8">
        <p className="text-xs uppercase tracking-wider text-zinc-500">
          <span className="text-emerald-500">•</span> WHY THIS MATTERS
        </p>
        <h2 className="mt-4 text-4xl font-bold tracking-tight text-zinc-900">
          Grounded in real fraud cases.
        </h2>

        <div className="mt-14 grid grid-cols-1 gap-5 md:grid-cols-2">
          {cases.map((c, i) => (
            <Reveal key={c.id} delay={i * 100}>
              <div className="relative rounded-xl border border-zinc-200 border-l-2 bg-white p-6 transition-all duration-200 [border-left-color:theme(colors.zinc.300)] hover:shadow-sm hover:[border-left-color:theme(colors.emerald.500)]">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 text-zinc-500" />
                  <span className="font-mono text-xs text-zinc-500">
                    CASE {c.id}
                  </span>
                </div>
                <h3 className="mt-2 text-base font-semibold text-zinc-900">
                  {c.title}
                </h3>
                <p className="mt-1 font-mono text-[11px] text-zinc-500">
                  {c.meta}
                </p>
                <p className="mt-3 text-sm leading-relaxed text-zinc-600">
                  {c.description}
                </p>
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}
