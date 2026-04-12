"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Camera } from "lucide-react";
import { Dropzone } from "./Dropzone";

interface WebcamCaptureProps {
  facingMode: "user" | "environment";
  onCapture: (file: File) => void;
  aspect?: number; // width/height ratio, default 1.6 for IDs, 1 for selfie
}

export function WebcamCapture({
  facingMode,
  onCapture,
  aspect = 1.6,
}: WebcamCaptureProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [denied, setDenied] = useState(false);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let cancelled = false;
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

    return () => {
      cancelled = true;
      streamRef.current?.getTracks().forEach((t) => t.stop());
    };
  }, [facingMode]);

  const capture = useCallback(() => {
    const video = videoRef.current;
    if (!video) return;

    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.drawImage(video, 0, 0);
    canvas.toBlob(
      (blob) => {
        if (blob) {
          const file = new File([blob], "capture.jpg", { type: "image/jpeg" });
          onCapture(file);
        }
      },
      "image/jpeg",
      0.92,
    );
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
      <div
        className="overflow-hidden rounded-xl border-2 border-zinc-200 bg-black"
        style={{ aspectRatio: aspect }}
      >
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          className="h-full w-full object-cover"
          style={{ transform: facingMode === "user" ? "scaleX(-1)" : undefined }}
        />
      </div>
      <button
        onClick={capture}
        disabled={!ready}
        className="mx-auto flex items-center gap-2 rounded-lg bg-emerald-600 px-6 py-3 font-medium text-white transition hover:bg-emerald-700 disabled:opacity-50"
      >
        <Camera className="h-4 w-4" />
        Take photo
      </button>
    </div>
  );
}
