"use client";

import { CaptureProvider } from "@/components/capture/CaptureProvider";
import { CaptureWizard } from "@/components/capture/CaptureWizard";
import type { ReactNode } from "react";

export default function VerifyLayout({ children }: { children: ReactNode }) {
  return (
    <CaptureProvider>
      <CaptureWizard>{children}</CaptureWizard>
    </CaptureProvider>
  );
}
