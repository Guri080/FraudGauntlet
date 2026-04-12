"use client";

import { useState } from "react";
import { Dropzone } from "./Dropzone";
import { WebcamCapture } from "./WebcamCapture";
import { MobileHandoff } from "./MobileHandoff";

type Mode = "file" | "webcam" | "phone";

interface CaptureModeTabsProps {
  onCapture: (file: File) => void;
  onClear?: () => void;
  accept?: string;
  facingMode?: "user" | "environment";
  aspect?: number;
  currentFile?: File | null;
  guideShape?: "rectangle" | "oval";
  guideCopy?: string;
  defaultMode?: Mode;
}

const tabs: { key: Mode; label: string }[] = [
  { key: "file", label: "File" },
  { key: "webcam", label: "Webcam" },
  { key: "phone", label: "Phone" },
];

export function CaptureModeTabs({
  onCapture,
  onClear,
  accept = "image/*",
  facingMode = "environment",
  aspect = 1.6,
  currentFile,
  guideShape,
  guideCopy,
  defaultMode = "file",
}: CaptureModeTabsProps) {
  const [active, setActive] = useState<Mode>(defaultMode);

  return (
    <div className="flex flex-col gap-5">
      <div className="flex gap-2">
        {tabs.map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActive(tab.key)}
            className={`rounded-lg px-4 py-2 text-sm font-medium transition ${
              active === tab.key
                ? "bg-zinc-900 text-white"
                : "bg-zinc-50 text-zinc-700 hover:bg-zinc-100"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {active === "file" && (
        <Dropzone
          accept={accept}
          onFileSelected={onCapture}
          currentFile={currentFile}
        />
      )}
      {active === "webcam" && (
        <WebcamCapture
          facingMode={facingMode}
          onCapture={onCapture}
          onClear={onClear}
          aspect={aspect}
          guideShape={guideShape}
          guideCopy={guideCopy}
          currentFile={currentFile}
        />
      )}
      {active === "phone" && <MobileHandoff />}
    </div>
  );
}
