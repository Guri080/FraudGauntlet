"use client";

import { useRouter } from "next/navigation";
import { useCapture } from "@/components/capture/CaptureProvider";
import { CaptureModeTabs } from "@/components/capture/CaptureModeTabs";

export default function IdBackPage() {
  const { state, dispatch } = useCapture();
  const router = useRouter();

  const handleCapture = (file: File) => {
    dispatch({ type: "SET_ID_BACK", file });
    setTimeout(() => router.push("/verify/selfie"), 0);
  };

  return (
    <div>
      <h1 className="text-2xl font-semibold text-zinc-900">
        Capture the back of your ID
      </h1>
      <p className="mt-2 text-sm text-zinc-500">
        The barcode on the back is how we cross-check the data on the front.
      </p>

      <div className="mt-8">
        <CaptureModeTabs
          onCapture={handleCapture}
          accept="image/*"
          facingMode="environment"
          currentFile={state.idBack}
        />
      </div>

      {state.idBack && (
        <div className="mt-6 flex justify-end">
          <button
            onClick={() => router.push("/verify/selfie")}
            className="rounded-lg bg-emerald-600 px-6 py-3 font-medium text-white transition hover:bg-emerald-700"
          >
            Continue
          </button>
        </div>
      )}
    </div>
  );
}
