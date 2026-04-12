"use client";

import { useRouter } from "next/navigation";
import { useCapture } from "@/components/capture/CaptureProvider";
import { useWizardFooter } from "@/components/capture/CaptureWizard";
import { CaptureModeTabs } from "@/components/capture/CaptureModeTabs";

export default function IdBackPage() {
  const { state, dispatch } = useCapture();
  const router = useRouter();

  const handleCapture = (file: File) => {
    dispatch({ type: "SET_ID_BACK", file });
  };

  useWizardFooter({
    label: "Continue",
    onClick: () => setTimeout(() => router.push("/verify/selfie"), 0),
    disabled: !state.idBack,
  });

  return (
    <div>
      <h2 className="text-lg font-semibold text-zinc-900">
        Capture the back of your ID
      </h2>
      <p className="mt-1 text-sm text-zinc-500">
        The barcode on the back is how we cross-check the data on the front.
      </p>

      <div className="mt-5">
        <CaptureModeTabs
          onCapture={handleCapture}
          onClear={() => dispatch({ type: "CLEAR_ID_BACK" })}
          accept="image/*"
          facingMode="environment"
          currentFile={state.idBack}
          guideShape="rectangle"
          guideCopy="Position the back of your ID — barcode must be visible"
          defaultMode={state.idFront ? "webcam" : "file"}
        />
      </div>
    </div>
  );
}
