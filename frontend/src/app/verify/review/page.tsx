"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useCapture } from "@/components/capture/CaptureProvider";
import { verifyUpload, ApiError } from "@/lib/api";
import { Loader2, AlertCircle } from "lucide-react";

function isImageFile(file: File): boolean {
  if (file.type.startsWith("image/")) return true;
  return /\.(jpg|jpeg|png|gif|webp|bmp)$/i.test(file.name);
}

function Thumbnail({
  file,
  label,
}: {
  file: File | null;
  label: string;
}) {
  if (!file) return null;

  return (
    <div className="relative aspect-[1.6/1] overflow-hidden rounded-lg border border-zinc-200 bg-zinc-50">
      {isImageFile(file) ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={URL.createObjectURL(file)}
          alt={label}
          className="h-full w-full object-cover"
        />
      ) : (
        <div className="flex h-full items-center justify-center text-sm text-zinc-500">
          {file.name}
        </div>
      )}
      <span className="absolute bottom-1.5 left-1.5 rounded bg-black/60 px-1.5 py-0.5 text-[10px] font-medium text-white">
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
          setError(
            "Verification service unavailable — please try again in a moment.",
          );
        } else {
          setError(`Something went wrong: ${e.message}`);
        }
      } else {
        setError("Network error — check your connection and try again.");
      }
    }
  };

  return (
    <div>
      <h1 className="text-2xl font-semibold text-zinc-900">
        Review and submit
      </h1>
      <p className="mt-2 text-sm text-zinc-500">
        Confirm your captures look correct, then run the verification.
      </p>

      {error && (
        <div className="mt-6 flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
          <div>
            <p className="text-sm font-medium text-rose-700">{error}</p>
            <button
              onClick={() => setError(null)}
              className="mt-1 text-xs text-rose-600 underline-offset-2 hover:underline"
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      <div className="mt-8 grid grid-cols-2 gap-3 md:grid-cols-4">
        <Thumbnail file={state.idFront} label="ID Front" />
        <Thumbnail file={state.idBack} label="ID Back" />
        <Thumbnail file={state.selfie} label="Selfie" />
        {state.secondaryDoc && (
          <Thumbnail file={state.secondaryDoc} label="Secondary Doc" />
        )}
      </div>

      {!canSubmit && (
        <p className="mt-6 text-sm text-amber-600">
          Missing captures — go back and complete all required steps.
        </p>
      )}

      <div className="mt-10 flex justify-end">
        <button
          disabled={!canSubmit || loading}
          onClick={handleSubmit}
          className="flex items-center gap-2 rounded-lg bg-emerald-600 px-6 py-3 font-medium text-white transition hover:bg-emerald-700 disabled:opacity-50"
        >
          {loading && <Loader2 className="h-4 w-4 animate-spin" />}
          {loading ? "Verifying..." : "Run Verification →"}
        </button>
      </div>
    </div>
  );
}
