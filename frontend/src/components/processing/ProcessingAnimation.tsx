"use client";

import { useEffect, useRef, useState } from "react";
import {
  Upload,
  FileText,
  FileCheck2,
  QrCode,
  ScanFace,
  SearchX,
  GitCompare,
  Scale,
} from "lucide-react";
import { ProcessingCheckItem } from "./ProcessingCheckItem";
import type { LucideIcon } from "lucide-react";

const checks: { icon: LucideIcon; label: string }[] = [
  { icon: Upload, label: "Validating upload" },
  { icon: FileText, label: "Extracting ID fields (OCR)" },
  { icon: FileCheck2, label: "Checking document authenticity" },
  { icon: QrCode, label: "Decoding PDF417 barcode" },
  { icon: ScanFace, label: "Matching face to ID portrait" },
  { icon: SearchX, label: "Scanning for tampering signals" },
  { icon: GitCompare, label: "Cross-referencing documents" },
  { icon: Scale, label: "Applying compliance rules" },
];

interface ProcessingAnimationProps {
  onComplete: () => void;
}

export function ProcessingAnimation({ onComplete }: ProcessingAnimationProps) {
  // Each step tracks: "pending" | "running" | "done"
  const [statuses, setStatuses] = useState<
    ("pending" | "running" | "done")[]
  >(checks.map(() => "pending"));

  const initialized = useRef(false);
  const timers = useRef<ReturnType<typeof setTimeout>[]>([]);

  useEffect(() => {
    if (initialized.current) return;
    initialized.current = true;

    let t = 0;
    const schedule = (fn: () => void, delay: number) => {
      t += delay;
      timers.current.push(setTimeout(fn, t));
    };

    // Cascade: each row goes pending → running → done
    // Stagger: 500ms between row activations
    // Running hold: 400ms before transitioning to done
    for (let i = 0; i < checks.length; i++) {
      const idx = i;

      // Start running
      schedule(() => {
        setStatuses((prev) => {
          const next = [...prev];
          next[idx] = "running";
          return next;
        });
      }, i === 0 ? 250 : 500);

      // Transition to done
      schedule(() => {
        setStatuses((prev) => {
          const next = [...prev];
          next[idx] = "done";
          return next;
        });
      }, 400);
    }

    // Fire onComplete after minimum 4.5s floor
    const cascadeEnd = t;
    const minFloor = 4500;
    const waitAfter = Math.max(0, minFloor - cascadeEnd);

    timers.current.push(
      setTimeout(() => {
        onComplete();
      }, cascadeEnd + waitAfter),
    );

    const activeTimers = timers.current;
    return () => {
      activeTimers.forEach(clearTimeout);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="mt-10 space-y-2.5">
      {checks.map((check, i) => (
        <ProcessingCheckItem
          key={check.label}
          icon={check.icon}
          label={check.label}
          status={statuses[i]}
        />
      ))}
    </div>
  );
}
