"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { IdCard, BookOpenCheck, FileText } from "lucide-react";
import { useCapture } from "@/components/capture/CaptureProvider";

const options = [
  {
    id: "driver_license" as const,
    icon: IdCard,
    title: "Driver's License",
    subtitle: "Front, back, and barcode verified",
    enabled: true,
  },
  {
    id: "passport" as const,
    icon: BookOpenCheck,
    title: "Passport",
    subtitle: "Coming soon",
    enabled: false,
  },
  {
    id: "other" as const,
    icon: FileText,
    title: "Other government ID",
    subtitle: "Coming soon",
    enabled: false,
  },
];

export default function DocTypePage() {
  const { state, dispatch } = useCapture();
  const router = useRouter();

  // Default-select driver's license on mount
  useEffect(() => {
    if (!state.docType) {
      dispatch({ type: "SET_DOC_TYPE", docType: "driver_license" });
    }
  }, [state.docType, dispatch]);

  return (
    <div>
      <h1 className="text-2xl font-semibold text-zinc-900">
        What document will you use?
      </h1>
      <p className="mt-2 text-sm text-zinc-500">
        We currently support US driver&apos;s licenses.
      </p>

      <div className="mt-8 space-y-3">
        {options.map((opt) => {
          const selected = state.docType === opt.id;
          return (
            <button
              key={opt.id}
              disabled={!opt.enabled}
              onClick={() => {
                if (opt.enabled && opt.id === "driver_license") {
                  dispatch({ type: "SET_DOC_TYPE", docType: opt.id });
                }
              }}
              className={`flex w-full items-center gap-4 rounded-xl border p-5 text-left transition ${
                selected
                  ? "border-emerald-500 bg-emerald-50/30"
                  : opt.enabled
                    ? "border-zinc-200 hover:border-zinc-300"
                    : "cursor-not-allowed border-zinc-100 opacity-50"
              }`}
            >
              <opt.icon className={`h-6 w-6 ${selected ? "text-emerald-600" : "text-zinc-400"}`} />
              <div className="flex-1">
                <p className={`font-medium ${selected ? "text-zinc-900" : "text-zinc-700"}`}>
                  {opt.title}
                </p>
                <p className="text-sm text-zinc-500">{opt.subtitle}</p>
              </div>
              {!opt.enabled && (
                <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-medium text-amber-700 border border-amber-200">
                  Coming soon
                </span>
              )}
            </button>
          );
        })}
      </div>

      <div className="mt-10 flex justify-end">
        <button
          disabled={!state.docType}
          onClick={() => router.push("/verify/id-front")}
          className="rounded-lg bg-emerald-600 px-6 py-3 font-medium text-white transition hover:bg-emerald-700 disabled:opacity-50"
        >
          Continue
        </button>
      </div>
    </div>
  );
}
