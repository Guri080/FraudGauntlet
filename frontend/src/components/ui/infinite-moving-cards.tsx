"use client";

import { cn } from "@/lib/utils";
import React, { useRef } from "react";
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
  const containerRef = React.useRef<HTMLDivElement>(null);
  const scrollerRef = React.useRef<HTMLUListElement>(null);
  const initialized = useRef(false);

  // Ref callback runs once after mount — clones items and starts animation
  const initRef = React.useCallback(
    (node: HTMLDivElement | null) => {
      if (!node || initialized.current) return;
      initialized.current = true;
      containerRef.current = node;

      const scroller = scrollerRef.current;
      if (!scroller) return;

      Array.from(scroller.children).forEach((child) => {
        scroller.appendChild(child.cloneNode(true));
      });

      node.style.setProperty(
        "--animation-direction",
        direction === "left" ? "forwards" : "reverse",
      );
      const dur = speed === "fast" ? "20s" : speed === "normal" ? "40s" : "80s";
      node.style.setProperty("--animation-duration", dur);

      // Force a re-render by toggling the data attribute
      scroller.setAttribute("data-animated", "true");
    },
    [direction, speed],
  );

  return (
    <div
      ref={initRef}
      className={cn(
        "scroller relative z-20 mx-auto max-w-7xl overflow-hidden [mask-image:linear-gradient(to_right,transparent,white_20%,white_80%,transparent)]",
        className,
      )}
    >
      <ul
        ref={scrollerRef}
        className={cn(
          "flex w-max min-w-full shrink-0 flex-nowrap gap-4 py-4 [&[data-animated=true]]:animate-scroll",
          pauseOnHover && "hover:[animation-play-state:paused]",
        )}
      >
        {items.map((item) => (
          <li
            className="relative w-[350px] max-w-full shrink-0 rounded-xl border border-zinc-200 bg-white px-6 py-5 md:w-[400px]"
            key={item.name}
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
