"use client";

import { InfiniteMovingCards } from "@/components/ui/infinite-moving-cards";

const cases = [
  {
    quote:
      "Fraudulent deed transfer using a forged notarization — the case that defined cross-document integrity checks.",
    name: "Salone v. Stovall",
    title: "2022 · Ohio · cross-doc failure",
  },
  {
    quote:
      "Attempted fraudulent sale of Elvis Presley's estate using fabricated identity documents and forged signatures.",
    name: "Graceland Attempt",
    title: "2024 · Tennessee · forged notary seal",
  },
  {
    quote:
      "A homeowner discovered their property had been sold without their knowledge using a stolen identity at closing.",
    name: "Queens, NY — $1.5M",
    title: "2025 · Queens NY · identity theft",
  },
  {
    quote:
      "$173.5 million in real-estate fraud losses reported in a single year. Title fraud is the fastest-growing category.",
    name: "FBI IC3 2024 Report",
    title: "2024 · Federal · $173.5M in losses",
  },
  {
    quote:
      "A notary unknowingly certified a forged power of attorney, enabling the fraudulent sale of a $2.3M commercial property.",
    name: "Miami-Dade POA Fraud",
    title: "2023 · Florida · forged POA",
  },
  {
    quote:
      "Stolen identity used to refinance a property, diverting $890K in equity before the real owner discovered the lien.",
    name: "Chicago Equity Strip",
    title: "2024 · Illinois · equity fraud",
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
        <p className="mt-4 max-w-lg text-base leading-relaxed text-zinc-600">
          Every check in the pipeline is traced to a real-world failure. These
          cases shaped the rules our engine enforces.
        </p>
      </div>

      <div className="mt-14">
        <InfiniteMovingCards items={cases} direction="left" speed="slow" />
      </div>
    </section>
  );
}
