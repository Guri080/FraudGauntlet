"use client";

import { useRouter } from "next/navigation";
import { useCapture } from "@/components/capture/CaptureProvider";
import { useWizardFooter } from "@/components/capture/CaptureWizard";
import { Dropzone } from "@/components/capture/Dropzone";

export default function SecondaryPage() {
  const { state, dispatch } = useCapture();
  const router = useRouter();

  const handleFile = (file: File) => {
    dispatch({ type: "SET_SECONDARY", file });
  };

  useWizardFooter({
    label: state.secondaryDoc ? "Continue" : "Skip",
    onClick: () => router.push("/verify/review"),
    secondaryLabel: state.secondaryDoc ? "Skip instead" : undefined,
    secondaryOnClick: () => router.push("/verify/review"),
  });

  return (
    <div>
      <h2 className="text-lg font-semibold text-zinc-900">
        Upload the document to notarize
      </h2>
      <p className="mt-1 text-sm text-zinc-500">
        Upload the deed, loan application, or other document being notarized.
        We&apos;ll cross-reference it against the ID to detect discrepancies
        across pages — like the Salone v. Stovall pattern.
      </p>

      <div className="mt-5">
        <Dropzone
          accept="image/*,application/pdf"
          onFileSelected={handleFile}
          label="Drop a document here, or click to browse"
          hint="PDF, JPG, or PNG up to 10 MB"
          currentFile={state.secondaryDoc}
          compact
        />
      </div>
    </div>
  );
}
