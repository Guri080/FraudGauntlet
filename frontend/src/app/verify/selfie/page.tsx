"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useCapture } from "@/components/capture/CaptureProvider";
import { useWizardFooter } from "@/components/capture/CaptureWizard";
import { WebcamCapture } from "@/components/capture/WebcamCapture";
import { Dropzone } from "@/components/capture/Dropzone";

export default function SelfiePage() {
  const { state, dispatch } = useCapture();
  const router = useRouter();
  const [showUpload, setShowUpload] = useState(false);

  const handleCapture = (file: File) => {
    dispatch({ type: "SET_SELFIE", file });
  };

  useWizardFooter({
    label: "Continue",
    onClick: () => setTimeout(() => router.push("/verify/secondary"), 0),
    disabled: !state.selfie,
  });

  return (
    <div>
      <h2 className="text-lg font-semibold text-zinc-900">
        Take a quick selfie
      </h2>
      <p className="mt-1 text-sm text-zinc-500">
        We&apos;ll match this against the photo on your ID.
      </p>

      <div className="mt-5">
        {state.selfie ? (
          <div className="flex flex-col items-center gap-3">
            <div className="mx-auto aspect-square w-48 overflow-hidden rounded-xl border-2 border-zinc-200">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={URL.createObjectURL(state.selfie)}
                alt="Selfie preview"
                className="h-full w-full object-cover"
                style={{ transform: "scaleX(-1)" }}
              />
            </div>
            <button
              onClick={() => dispatch({ type: "CLEAR_SELFIE" })}
              className="text-sm text-zinc-500 transition hover:text-zinc-700"
            >
              Retake
            </button>
          </div>
        ) : (
          <>
            <WebcamCapture
              facingMode="user"
              onCapture={handleCapture}
              onClear={() => dispatch({ type: "CLEAR_SELFIE" })}
              aspect={1}
              guideShape="oval"
              guideCopy="Center your face in the circle"
              currentFile={state.selfie}
            />
            <div className="mt-4 text-center">
              <button
                onClick={() => setShowUpload(!showUpload)}
                className="rounded-lg border border-zinc-200 px-4 py-2 text-sm font-medium text-zinc-600 transition hover:bg-zinc-50"
              >
                {showUpload ? "Use webcam" : "Upload a photo instead"}
              </button>
              {showUpload && (
                <div className="mx-auto mt-4 max-w-xs">
                  <Dropzone accept="image/*" onFileSelected={handleCapture} />
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
