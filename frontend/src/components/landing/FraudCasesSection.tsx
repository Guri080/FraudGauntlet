"use client";

import { InfiniteMovingCards } from "@/components/ui/infinite-moving-cards";

const cases = [
  {
    quote:
      "Lisa Findley forged the signature of Florida notary Kimberly Philbrick on a fake deed of trust claiming Lisa Marie Presley owed $3.8M, then attempted to auction Graceland. Philbrick testified she had never met Presley. Findley was sentenced to 57 months in federal prison.",
    name: "Graceland — $3.8M foreclosure scam",
    title: "2024 · Tennessee · forged notary signature",
  },
  {
    quote:
      "While 88-year-old Renuka Bherwani lay bedridden in hospice, Deepa Roy and Victor Quimis forged her signature with a forged Nassau County notary stamp to transfer her home to themselves. They then took a $552K mortgage against it. First case prosecuted under New York's new deed theft law.",
    name: "Kew Gardens Hills — elderly widow targeted",
    title: "2024 · Queens NY · $552K mortgage on stolen home",
  },
  {
    quote:
      "Marcus Wilcher's ring targeted homes of elderly and deceased owners, created forged driver's licenses with real owner data, then used imposters to impersonate homeowners at contract signings. Wilcher got 3–9 years; co-conspirator Stacie Saunders (ex-mortgage broker) got 3–9 years.",
    name: "Queens deed theft ring — $1M in 5 homes",
    title: "2022–2025 · Queens NY · imposters at closings",
  },
  {
    quote:
      "Satwattie Martinez stole her 88-year-old neighbor's home and $790K in savings using forged documents notarized by Joseph Uwagba. The case is notable because the notary himself was indicted for the false notarizations — a class D felony carrying up to seven years.",
    name: "Martinez–Uwagba — complicit notary",
    title: "2024 · Queens NY · $1.5M · complicit notary charged",
  },
  {
    quote:
      "Jeffrey M. Young-Bey led a scheme targeting properties whose legitimate owners had died. Forged signatures of the deceased and fraudulent notary attestations were used to file deeds and sell the properties. Convicted on 12 federal charges; sentenced to 138 months (11.5 years).",
    name: "Young-Bey DC/Maryland federal scheme",
    title: "2019–2024 · DC + Maryland · $850K · targeted deceased owners",
  },
  {
    quote:
      "An impostor submitted a photo ID bearing Carl Avinger's name and birth date, successfully renewed Avinger's driver's license through the state DMV, and used it to file fraudulent deeds. The case exposed how DMV-issued IDs can be weaponized when upstream identity proofing fails.",
    name: "Avinger identity theft at DMV",
    title: "2024 · Queens NY · imposter obtained real DMV license",
  },
  {
    quote:
      "A Maryland man forged both the homeowner's and the notary's signatures on a deed and settlement documents for a vacant DC residence, transferring the property to a shell company, reselling it, and pocketing the proceeds. Sentenced to 40 months plus $111K criminal forfeiture.",
    name: "Washington DC seller impersonation",
    title: "2024 · Washington DC · $580K restitution",
  },
  {
    quote:
      "Jefferson, El Paso, and Douglas counties reported coordinated deed fraud attempts against vacant lots and rental properties. In one Denver case, a scammer forged an elderly homeowner's signature and sold to an unsuspecting buyer who had already begun renovations when the fraud surfaced.",
    name: "Colorado vacant lot fraud wave",
    title: "2024 · CO (Jefferson, El Paso, Douglas) · multiple counties",
  },
  {
    quote:
      "Justin Joseph pleaded guilty to stealing five Southeast Queens homes via forged deeds, sentenced to 1–3 years and $335K restitution. The Queens DA used a state statute allowing courts to void deeds after criminal conviction — avoiding costly civil litigation for the victims.",
    name: "Joseph South Ozone Park scheme",
    title: "2024 · Queens NY · 5 properties · $335K restitution",
  },
  {
    quote:
      "The FBI's Internet Crime Complaint Center reported $174M in real-estate-related losses in 2024 alone, part of a record $16.6B in total cybercrime losses — up 33% year-over-year. 62% of title fraud cases involve vacant land, and business email compromise remains the second-most-profitable scam at $2.77B.",
    name: "FBI IC3 2024 — real estate cybercrime",
    title: "2024 · nationwide · $174M losses · $16.6B total cybercrime",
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

      <div className="mx-auto mt-14 max-w-6xl px-6 md:px-8">
        <InfiniteMovingCards items={cases} direction="left" speed="normal" />
      </div>
    </section>
  );
}
