"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useCapture } from "@/components/capture/CaptureProvider";
import { WebcamCapture } from "@/components/capture/WebcamCapture";
import { Dropzone } from "@/components/capture/Dropzone";

export default function SelfiePage() {
  const { state, dispatch } = useCapture();
  const router = useRouter();
  const [showUpload, setShowUpload] = useState(false);

  const handleCapture = (file: File) => {
    dispatch({ type: "SET_SELFIE", file });
    setTimeout(() => router.push("/verify/secondary"), 0);
  };

  return (
    <div>
      <h1 className="text-2xl font-semibold text-zinc-900">
        Take a quick selfie
      </h1>
      <p className="mt-2 text-sm text-zinc-500">
        We&apos;ll match this against the photo on your ID.
      </p>

      <div className="mt-8">
        {state.selfie ? (
          <div className="flex flex-col gap-4">
            <div className="mx-auto aspect-square w-64 overflow-hidden rounded-xl border-2 border-zinc-200">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={URL.createObjectURL(state.selfie)}
                alt="Selfie preview"
                className="h-full w-full object-cover"
              />
            </div>
            <div className="flex justify-end">
              <button
                onClick={() => router.push("/verify/secondary")}
                className="rounded-lg bg-emerald-600 px-6 py-3 font-medium text-white transition hover:bg-emerald-700"
              >
                Continue
              </button>
            </div>
          </div>
        ) : (
          <>
            <WebcamCapture
              facingMode="user"
              onCapture={handleCapture}
              aspect={1}
            />
            <div className="mt-6 text-center">
              <button
                onClick={() => setShowUpload(!showUpload)}
                className="text-sm font-medium text-zinc-600 underline-offset-4 hover:text-zinc-900 hover:underline"
              >
                {showUpload ? "Use webcam instead" : "Upload a photo instead"}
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
