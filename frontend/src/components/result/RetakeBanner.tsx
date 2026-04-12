"use client";

import type { RetakeHint } from "@/types/api";
import Link from "next/link";
import { Camera, AlertTriangle } from "lucide-react";

// Map the upload-field name the backend uses onto the wizard step that
// captures it. Keeps the "retake" button one click away from the prompt.
const FIELD_ROUTES: Record<RetakeHint["field"], string> = {
  selfie: "/verify/selfie",
  id_front: "/verify/id-front",
  id_back: "/verify/id-back",
  secondary_doc: "/verify/secondary",
};

const FIELD_LABELS: Record<RetakeHint["field"], string> = {
  selfie: "selfie",
  id_front: "front of ID",
  id_back: "back of ID",
  secondary_doc: "secondary document",
};

interface RetakeBannerProps {
  hints: RetakeHint[];
}

export function RetakeBanner({ hints }: RetakeBannerProps) {
  if (!hints.length) return null;

  return (
    <div className="no-print mt-6 rounded-xl border border-amber-200 bg-amber-50 p-5">
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
        <div className="flex-1">
          <h3 className="text-sm font-semibold text-amber-900">
            Retake needed to complete verification
          </h3>
          <ul className="mt-3 space-y-3">
            {hints.map((h) => (
              <li
                key={`${h.field}:${h.code}`}
                className="flex flex-col gap-2 rounded-lg border border-amber-200 bg-white p-3 sm:flex-row sm:items-center sm:justify-between"
              >
                <div>
                  <p className="text-sm font-medium text-zinc-900">
                    {h.message}
                  </p>
                  <p className="mt-1 text-xs text-zinc-600">{h.hint}</p>
                </div>
                <Link
                  href={FIELD_ROUTES[h.field]}
                  className="inline-flex shrink-0 items-center gap-2 rounded-lg bg-amber-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-amber-700"
                >
                  <Camera className="h-4 w-4" />
                  Retake {FIELD_LABELS[h.field]}
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
