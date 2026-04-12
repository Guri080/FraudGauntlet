"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { IdCard, BookOpenCheck, FileText } from "lucide-react";
import { useCapture } from "@/components/capture/CaptureProvider";
import { useWizardFooter } from "@/components/capture/CaptureWizard";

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

  useEffect(() => {
    if (!state.docType) {
      dispatch({ type: "SET_DOC_TYPE", docType: "driver_license" });
    }
  }, [state.docType, dispatch]);

  useWizardFooter({
    label: "Continue",
    onClick: () => router.push("/verify/id-front"),
    disabled: !state.docType,
  });

  return (
    <div>
      <h2 className="text-lg font-semibold text-zinc-900">
        What document will you use?
      </h2>
      <p className="mt-1 text-sm text-zinc-500">
        We currently support US driver&apos;s licenses.
      </p>

      <div className="mt-6 space-y-2.5">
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
              className={`flex w-full items-center gap-4 rounded-xl border p-4 text-left transition ${
                selected
                  ? "border-emerald-500 bg-emerald-50/30"
                  : opt.enabled
                    ? "border-zinc-200 hover:border-zinc-300"
                    : "cursor-not-allowed border-zinc-100 opacity-50"
              }`}
            >
              <opt.icon
                className={`h-5 w-5 ${selected ? "text-emerald-600" : "text-zinc-400"}`}
              />
              <div className="flex-1">
                <p
                  className={`text-sm font-medium ${selected ? "text-zinc-900" : "text-zinc-700"}`}
                >
                  {opt.title}
                </p>
                <p className="text-xs text-zinc-500">{opt.subtitle}</p>
              </div>
              {!opt.enabled && (
                <span className="rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-[10px] font-medium text-amber-700">
                  Soon
                </span>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}
