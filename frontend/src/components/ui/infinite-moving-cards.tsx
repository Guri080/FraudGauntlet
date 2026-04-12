"use client";

import { cn } from "@/lib/utils";
import React, { useEffect, useRef } from "react";
import { AlertTriangle } from "lucide-react";

export const InfiniteMovingCards = ({
  items,
  direction = "left",
  speed = "fast",
  pauseOnHover = true,
  className,
}: {
  items: {
    quote: string;
    name: string;
    title: string;
  }[];
  direction?: "left" | "right";
  speed?: "fast" | "normal" | "slow";
  pauseOnHover?: boolean;
  className?: string;
}) => {
  const scrollerRef = useRef<HTMLUListElement>(null);
  const initialized = useRef(false);

  const dur = speed === "fast" ? "20s" : speed === "normal" ? "40s" : "80s";
  const dir = direction === "left" ? "normal" : "reverse";

  useEffect(() => {
    const scroller = scrollerRef.current;
    if (!scroller || initialized.current) return;
    initialized.current = true;

    // Clone all children for seamless infinite loop
    Array.from(scroller.children).forEach((child) => {
      scroller.appendChild(child.cloneNode(true));
    });

    // Apply animation directly via style — bypasses Tailwind layer purging
    scroller.style.animation = `marquee-scroll ${dur} ${dir} linear infinite`;
  }, [dur, dir]);

  return (
    <div
      className={cn(
        "relative w-full overflow-hidden",
        "[mask-image:linear-gradient(to_right,transparent,white_10%,white_90%,transparent)]",
        className,
      )}
    >
      <ul
        ref={scrollerRef}
        className={cn(
          "flex w-max shrink-0 flex-nowrap gap-4 py-4",
          pauseOnHover && "hover:[animation-play-state:paused]",
        )}
      >
        {items.map((item, idx) => (
          <li
            className="relative w-[calc((100vw-80px-32px)/3)] max-w-[360px] shrink-0 rounded-xl border border-zinc-200 bg-white px-6 py-5"
            key={`${item.name}-${idx}`}
          >
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-3.5 w-3.5 text-zinc-400" />
              <span className="text-sm font-semibold text-zinc-900">
                {item.name}
              </span>
            </div>
            <p className="mt-1 font-mono text-[11px] text-zinc-500">
              {item.title}
            </p>
            <p className="mt-3 text-sm leading-relaxed text-zinc-600">
              {item.quote}
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
};
