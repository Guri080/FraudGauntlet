import Link from "next/link";
import { HeroResultCard } from "./HeroResultCard";

export function Hero() {
  return (
    <section className="bg-white pb-16 pt-12 lg:pb-20 lg:pt-16">
      <div className="mx-auto grid max-w-6xl items-center gap-12 px-6 md:px-8 lg:grid-cols-2">
        {/* Left column */}
        <div>
          <p className="text-xs uppercase tracking-wider text-zinc-500">
            <span className="text-emerald-500">•</span> IDENTITY VERIFICATION
            INFRASTRUCTURE
          </p>

          <h1 className="mt-6 text-5xl font-semibold leading-[1.02] tracking-tight text-zinc-900 lg:text-6xl">
            Notary-grade ID verification, in under thirty seconds.
          </h1>

          <p className="mt-5 max-w-[500px] text-base leading-relaxed text-zinc-600 lg:text-lg">
            Eight independent checks. Every flag cites its regulatory authority.
            Built for the moment a notary has to decide: is this person who they
            say they are?
          </p>

          <div className="mt-10 flex items-center gap-5">
            <Link
              href="/verify"
              className="rounded-lg bg-emerald-600 px-5 py-3 font-medium text-white transition hover:bg-emerald-700"
            >
              Start a verification →
            </Link>
            <a
              href="#how-it-works"
              className="text-sm font-medium text-zinc-700 transition-colors hover:text-zinc-900"
            >
              See how it works ↓
            </a>
          </div>
        </div>

        {/* Right column */}
        <div className="relative">
          <div className="absolute inset-0 -z-10 bg-[radial-gradient(ellipse_at_center,var(--color-zinc-100)_0%,transparent_70%)] opacity-60" />
          <HeroResultCard />
        </div>
      </div>

      {/* Sentinel for navbar scroll detection */}
      <div id="hero-sentinel" className="h-0" />
    </section>
  );
}
