"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Camera, RotateCcw } from "lucide-react";
import { Dropzone } from "./Dropzone";

/* ── Alignment detection (canvas heuristics, no ML) ───────────── */

function checkRectangleAlignment(
  video: HTMLVideoElement,
  canvas: OffscreenCanvas | HTMLCanvasElement,
  ctx: CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D,
): boolean {
  const w = 160;
  const h = 100;
  canvas.width = w;
  canvas.height = h;
  ctx.drawImage(video, 0, 0, w, h);
  const data = ctx.getImageData(0, 0, w, h).data;

  // Guide rect occupies 75% width, 60% height centered
  const rx = Math.floor(w * 0.125);
  const ry = Math.floor(h * 0.2);
  const rw = Math.floor(w * 0.75);
  const rh = Math.floor(h * 0.6);

  // Sample border: check contrast between inside and outside along edges
  let strongEdges = 0;
  let samples = 0;

  const brightness = (i: number) =>
    (data[i] * 299 + data[i + 1] * 587 + data[i + 2] * 114) / 1000;

  // Top and bottom edges
  for (let x = rx; x < rx + rw; x += 4) {
    const inside = brightness((ry + 2) * w * 4 + x * 4);
    const outside = brightness(Math.max(0, ry - 3) * w * 4 + x * 4);
    if (Math.abs(inside - outside) > 25) strongEdges++;
    samples++;

    const insideB = brightness((ry + rh - 3) * w * 4 + x * 4);
    const outsideB = brightness(Math.min(h - 1, ry + rh + 2) * w * 4 + x * 4);
    if (Math.abs(insideB - outsideB) > 25) strongEdges++;
    samples++;
  }

  // Left and right edges
  for (let y = ry; y < ry + rh; y += 4) {
    const inside = brightness(y * w * 4 + (rx + 2) * 4);
    const outside = brightness(y * w * 4 + Math.max(0, rx - 3) * 4);
    if (Math.abs(inside - outside) > 25) strongEdges++;
    samples++;

    const insideR = brightness(y * w * 4 + (rx + rw - 3) * 4);
    const outsideR = brightness(y * w * 4 + Math.min(w - 1, rx + rw + 2) * 4);
    if (Math.abs(insideR - outsideR) > 25) strongEdges++;
    samples++;
  }

  return samples > 0 && strongEdges / samples > 0.55;
}

function checkOvalAlignment(
  video: HTMLVideoElement,
  canvas: OffscreenCanvas | HTMLCanvasElement,
  ctx: CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D,
): boolean {
  const w = 120;
  const h = 120;
  canvas.width = w;
  canvas.height = h;
  ctx.drawImage(video, 0, 0, w, h);
  const data = ctx.getImageData(0, 0, w, h).data;

  // Center region of oval (40% area)
  const cx = w / 2;
  const cy = h / 2;
  const rx = w * 0.2;
  const ry = h * 0.25;

  let skinPixels = 0;
  let totalPixels = 0;

  for (let y = Math.floor(cy - ry); y < Math.floor(cy + ry); y += 2) {
    for (let x = Math.floor(cx - rx); x < Math.floor(cx + rx); x += 2) {
      const i = (y * w + x) * 4;
      const r = data[i], g = data[i + 1], b = data[i + 2];

      // Skin-tone heuristic (works across skin tones via ratio-based check)
      const isSkin =
        r > 60 && g > 40 && b > 20 &&
        r > g && r > b &&
        (r - g) > 10 &&
        Math.abs(r - g) < 130 &&
        r - b > 15;

      if (isSkin) skinPixels++;
      totalPixels++;
    }
  }

  return totalPixels > 0 && skinPixels / totalPixels > 0.3;
}

/* ── Component ────────────────────────────────────────────────── */

interface WebcamCaptureProps {
  facingMode: "user" | "environment";
  onCapture: (file: File) => void;
  onClear?: () => void;
  aspect?: number;
  guideShape?: "rectangle" | "oval";
  guideCopy?: string;
  currentFile?: File | null;
}

export function WebcamCapture({
  facingMode,
  onCapture,
  onClear,
  aspect = 1.6,
  guideShape,
  guideCopy,
  currentFile,
}: WebcamCaptureProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [denied, setDenied] = useState(false);
  const [ready, setReady] = useState(false);
  const [capturing, setCapturing] = useState(false);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [aligned, setAligned] = useState(false);
  const alignedSinceRef = useRef<number | null>(null);
  const autoCaptureFiredRef = useRef(false);
  const displayUrl = previewUrl ?? (currentFile ? URL.createObjectURL(currentFile) : null);

  // Start webcam stream
  useEffect(() => {
    if (displayUrl) return;

    let cancelled = false;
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
      setReady(false);
      setAligned(false);
      alignedSinceRef.current = null;
      autoCaptureFiredRef.current = false;
    };
  }, [facingMode, displayUrl]);

  // Alignment detection loop
  useEffect(() => {
    if (!ready || !guideShape || displayUrl || autoCaptureFiredRef.current) return;

    const analysisCanvas = document.createElement("canvas");
    const analysisCtx = analysisCanvas.getContext("2d", { willReadFrequently: true });
    if (!analysisCtx) return;

    let rafId: number;
    let frameCount = 0;

    const tick = () => {
      frameCount++;
      // Analyze every 3rd frame to reduce CPU load
      if (frameCount % 3 === 0 && videoRef.current && !autoCaptureFiredRef.current) {
        const isAligned =
          guideShape === "rectangle"
            ? checkRectangleAlignment(videoRef.current, analysisCanvas, analysisCtx)
            : checkOvalAlignment(videoRef.current, analysisCanvas, analysisCtx);

        setAligned(isAligned);

        if (isAligned) {
          if (!alignedSinceRef.current) {
            alignedSinceRef.current = Date.now();
          } else if (Date.now() - alignedSinceRef.current > 1500) {
            // Aligned for 1.5s — auto-capture
            autoCaptureFiredRef.current = true;
            doCapture();
            return;
          }
        } else {
          alignedSinceRef.current = null;
        }
      }
      rafId = requestAnimationFrame(tick);
    };

    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, guideShape, displayUrl]);

  const doCapture = useCallback(() => {
    const video = videoRef.current;
    if (!video) return;

    setCapturing(true);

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
            const url = URL.createObjectURL(blob);
            setPreviewUrl(url);
            const file = new File([blob], "capture.jpg", { type: "image/jpeg" });
            streamRef.current?.getTracks().forEach((t) => t.stop());
            streamRef.current = null;
            onCapture(file);
          }
        },
        "image/jpeg",
        0.92,
      );
    }, 300);
  }, [onCapture]);

  const handleRetake = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setPreviewUrl(null);
    setReady(false);
    setAligned(false);
    alignedSinceRef.current = null;
    autoCaptureFiredRef.current = false;
    onClear?.();
  };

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

  // Preview state
  if (displayUrl) {
    return (
      <div className="flex flex-col gap-3">
        <div
          className="overflow-hidden rounded-xl border-2 border-emerald-200 bg-black"
          style={{ aspectRatio: aspect }}
        >
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={displayUrl}
            alt="Captured"
            className="h-full w-full object-cover"
            style={{ transform: facingMode === "user" ? "scaleX(-1)" : undefined }}
          />
        </div>
        <button
          onClick={handleRetake}
          className="mx-auto flex items-center gap-2 text-sm text-zinc-500 transition hover:text-zinc-700"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          Retake
        </button>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3">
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
          style={{ transform: facingMode === "user" ? "scaleX(-1)" : undefined }}
        />

        {/* Guide overlay */}
        {guideShape && ready && (
          <div className="pointer-events-none absolute inset-0 flex items-center justify-center">
            {guideShape === "rectangle" ? (
              <div
                className={`h-[60%] w-[75%] rounded-lg border-2 border-dashed transition-all duration-500 ${
                  aligned
                    ? "border-emerald-400 shadow-[inset_0_0_20px_rgba(16,185,129,0.1)]"
                    : capturing
                      ? "border-emerald-400"
                      : "border-white/60"
                }`}
              />
            ) : (
              <div
                className={`h-[70%] w-[55%] rounded-full border-2 border-dashed transition-all duration-500 ${
                  aligned
                    ? "border-emerald-400 shadow-[inset_0_0_30px_rgba(16,185,129,0.1)]"
                    : capturing
                      ? "border-emerald-400"
                      : "border-white/60"
                }`}
              />
            )}
            {/* Alignment status text */}
            <div className="absolute bottom-3 left-1/2 -translate-x-1/2">
              <span
                className={`rounded-full px-2.5 py-1 text-[10px] font-medium transition-all duration-300 ${
                  aligned
                    ? "bg-emerald-500/80 text-white"
                    : "bg-black/40 text-white/70"
                }`}
              >
                {aligned ? "Aligned — hold steady..." : guideShape === "rectangle" ? "Position ID in frame" : "Center your face"}
              </span>
            </div>
          </div>
        )}

        {capturing && (
          <div className="absolute inset-0 animate-pulse bg-white/20" />
        )}
      </div>

      <div className="flex items-center justify-center gap-3">
        <button
          onClick={doCapture}
          disabled={!ready || capturing}
          className="flex items-center gap-2 rounded-lg bg-emerald-600 px-6 py-2.5 text-sm font-medium text-white transition hover:bg-emerald-700 disabled:opacity-50"
        >
          <Camera className="h-4 w-4" />
          {capturing ? "Capturing..." : "Take photo"}
        </button>
        {guideShape && ready && (
          <span className="text-[10px] text-zinc-400">
            or hold still to auto-capture
          </span>
        )}
      </div>
    </div>
  );
}
