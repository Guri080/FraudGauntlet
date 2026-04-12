import { CountUpNumber } from "./CountUpNumber";

const stats = [
  { value: 1.2, prefix: "<", suffix: "s", decimals: 1, label: "AVERAGE VERIFICATION TIME" },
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
            <div className="font-mono text-4xl font-bold tabular-nums tracking-tight text-zinc-900 md:text-5xl">
              <CountUpNumber
                value={s.value}
                prefix={s.prefix}
                suffix={s.suffix}
                decimals={s.decimals}
              />
            </div>
            <p className="mx-auto mt-2 max-w-[140px] text-xs uppercase tracking-wider text-zinc-500">
              {s.label}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}
