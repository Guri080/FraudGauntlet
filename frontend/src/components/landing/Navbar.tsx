"use client";

import { useEffect, useState } from "react";
import { Shield } from "lucide-react";
import Link from "next/link";

export function Navbar() {
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const sentinel = document.getElementById("hero-sentinel");
    if (!sentinel) return;

    const observer = new IntersectionObserver(
      ([entry]) => {
        setScrolled(!entry.isIntersecting);
      },
      { threshold: 0 },
    );

    observer.observe(sentinel);
    return () => observer.disconnect();
  }, []);

  return (
    <nav
      className={`sticky top-0 z-50 w-full border-b border-zinc-200 transition-colors duration-200 ${
        scrolled ? "bg-white/80 backdrop-blur-sm" : "bg-white"
      }`}
    >
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6 md:px-8">
        <Link href="/" className="flex items-center gap-2">
          <Shield className="h-5 w-5 stroke-[1.5] text-zinc-900" />
          <span className="text-[15px] font-semibold text-zinc-900">
            Fraud Gauntlet
          </span>
        </Link>
        <div className="flex items-center gap-6">
          <a
            href="#"
            className="text-sm text-zinc-700 transition-colors hover:text-zinc-900"
          >
            Docs
          </a>
          <a
            href="#"
            className="text-sm text-zinc-700 transition-colors hover:text-zinc-900"
          >
            Sign in
          </a>
        </div>
      </div>
    </nav>
  );
}
