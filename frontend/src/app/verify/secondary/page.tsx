"use client";

import { useRouter } from "next/navigation";
import { useCapture } from "@/components/capture/CaptureProvider";
import { Dropzone } from "@/components/capture/Dropzone";

export default function SecondaryPage() {
  const { state, dispatch } = useCapture();
  const router = useRouter();

  const handleFile = (file: File) => {
    dispatch({ type: "SET_SECONDARY", file });
  };

  return (
    <div>
      <h1 className="text-2xl font-semibold text-zinc-900">
        Add a secondary document{" "}
        <span className="text-zinc-400">(optional)</span>
      </h1>
      <p className="mt-2 text-sm text-zinc-500">
        Have a deed, loan application, or other document? Add it to unlock
        cross-document fraud detection with page-level discrepancy analysis.
      </p>

      <div className="mt-8">
        <Dropzone
          accept="image/*,application/pdf"
          onFileSelected={handleFile}
          label="Drag and drop a document (image or PDF)"
          currentFile={state.secondaryDoc}
        />
      </div>

      <div className="mt-8 flex items-center justify-between">
        <button
          onClick={() => router.push("/verify/review")}
          className="text-sm font-medium text-zinc-500 transition-colors hover:text-zinc-700"
        >
          Skip this step
        </button>
        {state.secondaryDoc && (
          <button
            onClick={() => router.push("/verify/review")}
            className="rounded-lg bg-emerald-600 px-6 py-3 font-medium text-white transition hover:bg-emerald-700"
          >
            Continue
          </button>
        )}
      </div>
    </div>
  );
}
