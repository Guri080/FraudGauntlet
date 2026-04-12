"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useCapture } from "@/components/capture/CaptureProvider";
import { useWizardFooter } from "@/components/capture/CaptureWizard";
import { verifyUpload, ApiError } from "@/lib/api";
import { AlertCircle, Pencil } from "lucide-react";

function isImageFile(file: File): boolean {
  if (file.type.startsWith("image/")) return true;
  return /\.(jpg|jpeg|png|gif|webp|bmp)$/i.test(file.name);
}

const STEP_ROUTES: Record<string, string> = {
  "ID Front": "/verify/id-front",
  "ID Back": "/verify/id-back",
  Selfie: "/verify/selfie",
  "Secondary Doc": "/verify/secondary",
};

function Thumbnail({
  file,
  label,
  onEdit,
  mirror,
}: {
  file: File | null;
  label: string;
  onEdit?: () => void;
  mirror?: boolean;
}) {
  if (!file) return null;

  return (
    <div className="group flex flex-col gap-2">
      <div className="relative aspect-[1.4/1] overflow-hidden rounded-lg border border-zinc-200 bg-zinc-50">
        {isImageFile(file) ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={URL.createObjectURL(file)}
            alt={label}
            className="h-full w-full object-cover"
            style={mirror ? { transform: "scaleX(-1)" } : undefined}
          />
        ) : (
          <div className="flex h-full items-center justify-center text-xs text-zinc-500">
            {file.name}
          </div>
        )}
        {onEdit && (
          <button
            onClick={onEdit}
            className="absolute right-1.5 top-1.5 rounded-full bg-white/90 p-1 text-zinc-500 opacity-0 shadow-sm transition group-hover:opacity-100 hover:text-zinc-900"
          >
            <Pencil className="h-3 w-3" />
          </button>
        )}
      </div>
      <span className="text-center text-[11px] font-medium text-zinc-500">
        {label}
      </span>
    </div>
  );
}

export default function ReviewPage() {
  const { state } = useCapture();
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canSubmit = state.idFront && state.idBack && state.selfie;

  const handleSubmit = async () => {
    if (!state.idFront || !state.idBack || !state.selfie) return;

    setLoading(true);
    setError(null);

    const fd = new FormData();
    fd.append("selfie", state.selfie);
    fd.append("id_front", state.idFront);
    fd.append("id_back", state.idBack);
    if (state.secondaryDoc) fd.append("secondary_doc", state.secondaryDoc);
    if (state.transactionState)
      fd.append("transaction_state", state.transactionState);
    if (state.notaryCommissionState)
      fd.append("notary_commission_state", state.notaryCommissionState);
    if (state.notaryCommissionExpires)
      fd.append("notary_commission_expires", state.notaryCommissionExpires);

    try {
      const result = await verifyUpload(fd);
      sessionStorage.setItem(
        `verification:${result.request_id}`,
        JSON.stringify(result),
      );
      router.push(`/verify/processing?requestId=${result.request_id}`);
    } catch (e) {
      setLoading(false);
      if (e instanceof ApiError) {
        if (e.status === 422) {
          setError(`Upload validation failed: ${e.message}`);
        } else if (e.status === 503) {
          setError("Verification service unavailable — try again shortly.");
        } else {
          setError(`Something went wrong: ${e.message}`);
        }
      } else {
        setError("Network error — check your connection and try again.");
      }
    }
  };

  useWizardFooter({
    label: loading ? "Verifying..." : "Run Verification →",
    onClick: handleSubmit,
    disabled: !canSubmit,
    loading,
  });

  return (
    <div>
      <h2 className="text-lg font-semibold text-zinc-900">
        Review and submit
      </h2>
      <p className="mt-1 text-sm text-zinc-500">
        Confirm your captures look correct, then run the verification.
      </p>

      {error && (
        <div className="mt-4 flex items-start gap-3 rounded-lg border border-rose-200 bg-rose-50 p-3">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <div>
            <p className="text-sm text-rose-700">{error}</p>
            <button
              onClick={() => setError(null)}
              className="mt-1 text-xs text-rose-600 hover:underline"
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-3">
        <Thumbnail
          file={state.idFront}
          label="ID Front"
          onEdit={() => router.push(STEP_ROUTES["ID Front"])}
        />
        <Thumbnail
          file={state.idBack}
          label="ID Back"
          onEdit={() => router.push(STEP_ROUTES["ID Back"])}
        />
        <Thumbnail
          file={state.selfie}
          label="Selfie"
          mirror
          onEdit={() => router.push(STEP_ROUTES["Selfie"])}
        />
        {state.secondaryDoc && (
          <Thumbnail
            file={state.secondaryDoc}
            label="Secondary Doc"
            onEdit={() => router.push(STEP_ROUTES["Secondary Doc"])}
          />
        )}
      </div>

      {!canSubmit && (
        <p className="mt-4 text-xs text-amber-600">
          Missing required captures — go back to complete them.
        </p>
      )}
    </div>
  );
}
