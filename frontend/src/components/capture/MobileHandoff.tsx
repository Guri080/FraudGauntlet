"use client";

import { Smartphone } from "lucide-react";

export function MobileHandoff() {
  return (
    <div className="flex flex-col items-center gap-3 py-8 text-center">
      <Smartphone className="h-8 w-8 text-zinc-400" />
      <p className="text-sm text-zinc-500">
        Scan with phone camera — coming soon
      </p>
      <p className="text-xs text-zinc-400">
        Use file upload or webcam capture in the meantime.
      </p>
    </div>
  );
}
