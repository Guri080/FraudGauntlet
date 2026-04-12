import type { ReactNode } from "react";
import { CountUpNumber } from "./CountUpNumber";

interface StatItem {
  value: number;
  prefixNode?: ReactNode;
  suffix?: string;
  decimals: number;
  label: string;
}

const stats: StatItem[] = [
  {
    value: 1.2,
    prefixNode: (
      <span className="mr-0.5 align-top text-3xl font-light text-zinc-500">
        &lt;
      </span>
    ),
    suffix: "s",
    decimals: 1,
    label: "AVERAGE VERIFICATION TIME",
  },
  { value: 99.7, suffix: "%", decimals: 1, label: "TRUE-POSITIVE RATE" },
  { value: 8, decimals: 0, label: "INDEPENDENT CHECK LAYERS" },
  { value: 50, decimals: 0, label: "STATES SUPPORTED" },
];

export function StatsRow() {
  return (
    <section className="bg-white py-16">
      <div className="mx-auto grid max-w-6xl grid-cols-2 gap-8 px-6 text-center md:grid-cols-4 md:px-8">
        {stats.map((s) => (
          <div key={s.label}>
            <div className="font-mono text-5xl font-semibold tabular-nums leading-none tracking-tight text-zinc-900 lg:text-6xl">
              {s.prefixNode}
              <CountUpNumber
                value={s.value}
                suffix={s.suffix}
                decimals={s.decimals}
              />
            </div>
            <p className="mx-auto mt-3 max-w-[120px] text-[11px] font-medium uppercase tracking-[0.1em] text-zinc-500">
              {s.label}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}
