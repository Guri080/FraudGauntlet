"use client";

import { useRouter } from "next/navigation";
import { useCapture } from "@/components/capture/CaptureProvider";
import { useWizardFooter } from "@/components/capture/CaptureWizard";
import { CaptureModeTabs } from "@/components/capture/CaptureModeTabs";

export default function IdFrontPage() {
  const { state, dispatch } = useCapture();
  const router = useRouter();

  const handleCapture = (file: File) => {
    dispatch({ type: "SET_ID_FRONT", file });
  };

  useWizardFooter({
    label: "Continue",
    onClick: () => setTimeout(() => router.push("/verify/id-back"), 0),
    disabled: !state.idFront,
  });

  return (
    <div>
      <h2 className="text-lg font-semibold text-zinc-900">
        Capture the front of your ID
      </h2>
      <p className="mt-1 text-sm text-zinc-500">
        Make sure all text and the photo are clearly visible.
      </p>

      <div className="mt-5">
        <CaptureModeTabs
          onCapture={handleCapture}
          onClear={() => dispatch({ type: "CLEAR_ID_FRONT" })}
          accept="image/*"
          facingMode="environment"
          currentFile={state.idFront}
          guideShape="rectangle"
          guideCopy="Position the front of your ID within the frame"
        />
      </div>
    </div>
  );
}
