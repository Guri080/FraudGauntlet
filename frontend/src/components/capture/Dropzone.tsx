"use client";

import { useCallback, useRef, useState } from "react";
import { Upload, FileIcon, X } from "lucide-react";

interface DropzoneProps {
  accept: string;
  onFileSelected: (file: File) => void;
  label?: string;
  hint?: string;
  currentFile?: File | null;
  compact?: boolean;
}

function isImageFile(file: File): boolean {
  if (file.type.startsWith("image/")) return true;
  return /\.(jpg|jpeg|png|gif|webp|bmp)$/i.test(file.name);
}

export function Dropzone({
  accept,
  onFileSelected,
  label = "Drag and drop a file, or click to browse",
  hint,
  currentFile,
  compact = false,
}: DropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [preview, setPreview] = useState<string | null>(null);
  const [fileName, setFileName] = useState<string | null>(null);

  const handleFile = useCallback(
    (file: File) => {
      setFileName(file.name);
      if (isImageFile(file)) {
        setPreview(URL.createObjectURL(file));
      } else {
        setPreview(null);
      }
      onFileSelected(file);
    },
    [onFileSelected],
  );

  // Show current file if provided and no local preview yet
  const displayPreview =
    preview ??
    (currentFile && isImageFile(currentFile)
      ? URL.createObjectURL(currentFile)
      : null);
  const displayName = fileName ?? currentFile?.name ?? null;
  const hasFile = displayPreview || displayName;

  const clear = () => {
    setPreview(null);
    setFileName(null);
    if (inputRef.current) inputRef.current.value = "";
  };

  if (hasFile) {
    return (
      <div className="relative flex aspect-[1.6/1] items-center justify-center overflow-hidden rounded-xl border-2 border-zinc-200 bg-zinc-50">
        {displayPreview ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={displayPreview}
            alt="Preview"
            className="h-full w-full object-contain"
          />
        ) : (
          <div className="flex flex-col items-center gap-2 text-zinc-500">
            <FileIcon className="h-8 w-8" />
            <span className="max-w-[200px] truncate text-sm">{displayName}</span>
          </div>
        )}
        <button
          onClick={clear}
          className="absolute right-2 top-2 rounded-full bg-white/80 p-1.5 text-zinc-600 shadow-sm backdrop-blur-sm transition hover:bg-white hover:text-zinc-900"
        >
          <X className="h-4 w-4" />
        </button>
      </div>
    );
  }

  return (
    <div
      onClick={() => inputRef.current?.click()}
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragging(false);
        const file = e.dataTransfer.files[0];
        if (file) handleFile(file);
      }}
      className={`flex cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed transition ${
        compact ? "py-8" : "aspect-[1.6/1]"
      } ${
        dragging
          ? "border-zinc-900 bg-zinc-50"
          : "border-zinc-200 bg-zinc-50/50 hover:border-zinc-300 hover:bg-zinc-50"
      }`}
    >
      <Upload className="h-5 w-5 text-zinc-400" />
      <p className="max-w-[240px] text-center text-sm text-zinc-500">{label}</p>
      {hint && (
        <p className="text-[11px] text-zinc-400">{hint}</p>
      )}
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="hidden"
        onChange={(e) => {
          const file = e.target.files?.[0];
          if (file) handleFile(file);
        }}
      />
    </div>
  );
}
