import type { VerificationResult } from "@/types/api";

const BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";

export class ApiError extends Error {
  constructor(
    public status: number,
    public problem: Record<string, unknown>,
  ) {
    super(
      (problem?.detail as string) ??
        (problem?.title as string) ??
        `HTTP ${status}`,
    );
  }
}

export async function verifyUpload(
  formData: FormData,
): Promise<VerificationResult> {
  const res = await fetch(`${BASE}/verify`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    let problem: Record<string, unknown> = {};
    try {
      problem = await res.json();
    } catch {
      /* empty */
    }
    throw new ApiError(res.status, problem);
  }
  return res.json() as Promise<VerificationResult>;
}

export async function checkHealth(): Promise<{
  status: string;
  version: string;
  env: string;
}> {
  const res = await fetch(`${BASE}/health`);
  if (!res.ok)
    throw new ApiError(
      res.status,
      await res.json().catch(() => ({})),
    );
  return res.json();
}
