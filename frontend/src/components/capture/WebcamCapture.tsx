"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Camera } from "lucide-react";
import { Dropzone } from "./Dropzone";

interface WebcamCaptureProps {
  facingMode: "user" | "environment";
  onCapture: (file: File) => void;
  aspect?: number;
  guideShape?: "rectangle" | "oval";
  guideCopy?: string;
}

export function WebcamCapture({
  facingMode,
  onCapture,
  aspect = 1.6,
  guideShape,
  guideCopy,
}: WebcamCaptureProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [denied, setDenied] = useState(false);
  const [ready, setReady] = useState(false);
  const [capturing, setCapturing] = useState(false);

  useEffect(() => {
    let cancelled = false;

    // Small delay lets previous page's stream fully release
    const delayTimer = setTimeout(() => {
      navigator.mediaDevices
        .getUserMedia({ video: { facingMode } })
        .then((stream) => {
          if (cancelled) {
            stream.getTracks().forEach((t) => t.stop());
            return;
          }
          streamRef.current = stream;
          if (videoRef.current) {
            videoRef.current.srcObject = stream;
            setReady(true);
          }
        })
        .catch(() => {
          if (!cancelled) setDenied(true);
        });
    }, 100);

    return () => {
      cancelled = true;
      clearTimeout(delayTimer);
      streamRef.current?.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    };
  }, [facingMode]);

  const capture = useCallback(() => {
    const video = videoRef.current;
    if (!video) return;

    setCapturing(true);

    // Brief stabilization pulse then capture
    setTimeout(() => {
      const canvas = document.createElement("canvas");
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const ctx = canvas.getContext("2d");
      if (!ctx) { setCapturing(false); return; }

      ctx.drawImage(video, 0, 0);
      canvas.toBlob(
        (blob) => {
          setCapturing(false);
          if (blob) {
            const file = new File([blob], "capture.jpg", { type: "image/jpeg" });
            onCapture(file);
          }
        },
        "image/jpeg",
        0.92,
      );
    }, 300);
  }, [onCapture]);

  if (denied) {
    return (
      <div className="flex flex-col gap-3">
        <p className="text-center text-sm text-zinc-500">
          Camera unavailable — upload a photo instead.
        </p>
        <Dropzone accept="image/*" onFileSelected={onCapture} />
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      {guideCopy && (
        <p className="text-center text-xs text-zinc-500">{guideCopy}</p>
      )}
      <div
        className="relative overflow-hidden rounded-xl border-2 border-zinc-200 bg-black"
        style={{ aspectRatio: aspect }}
      >
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          className="h-full w-full object-cover"
          style={{
            transform: facingMode === "user" ? "scaleX(-1)" : undefined,
          }}
        />

        {/* Guide overlay */}
        {guideShape && ready && (
          <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
            {guideShape === "rectangle" ? (
              <div
                className={`h-[60%] w-[75%] rounded-lg border-2 border-dashed transition-colors duration-300 ${
                  capturing ? "border-emerald-400" : "border-white/60"
                }`}
              />
            ) : (
              <div
                className={`h-[70%] w-[55%] rounded-full border-2 border-dashed transition-colors duration-300 ${
                  capturing ? "border-emerald-400" : "border-white/60"
                }`}
              />
            )}
          </div>
        )}

        {/* Capture flash overlay */}
        {capturing && (
          <div className="absolute inset-0 animate-pulse bg-white/20" />
        )}
      </div>

      <button
        onClick={capture}
        disabled={!ready || capturing}
        className="mx-auto flex items-center gap-2 rounded-lg bg-emerald-600 px-6 py-2.5 text-sm font-medium text-white transition hover:bg-emerald-700 disabled:opacity-50"
      >
        <Camera className="h-4 w-4" />
        {capturing ? "Capturing..." : "Take photo"}
      </button>
    </div>
  );
}
