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

type JobStart = { job_id: string; status: string };

type JobStatus =
  | { job_id: string; status: "pending" }
  | { job_id: string; status: "done"; result: VerificationResult }
  | {
      job_id: string;
      status: "error";
      error: { status: number; code: string; detail: string };
    };

// Poll cadence: vision calls can take 30–60s, so polling too often just
// burns requests. Start at 1s and back off gently up to 3s.
const POLL_INITIAL_MS = 1000;
const POLL_MAX_MS = 3000;
// Hard ceiling so a wedged job doesn't leave the UI spinning forever.
const POLL_TIMEOUT_MS = 5 * 60 * 1000;

async function throwApiError(res: Response): Promise<never> {
  let problem: Record<string, unknown> = {};
  try {
    problem = await res.json();
  } catch {
    /* empty */
  }
  throw new ApiError(res.status, problem);
}

export async function verifyUpload(
  formData: FormData,
  opts?: { signal?: AbortSignal },
): Promise<VerificationResult> {
  // Start the job.
  const startRes = await fetch(`${BASE}/verify/async`, {
    method: "POST",
    body: formData,
    signal: opts?.signal,
  });
  if (!startRes.ok) await throwApiError(startRes);
  const { job_id } = (await startRes.json()) as JobStart;

  // Poll until done / error / timeout.
  const started = Date.now();
  let delay = POLL_INITIAL_MS;

  while (true) {
    if (Date.now() - started > POLL_TIMEOUT_MS) {
      throw new ApiError(504, {
        detail: "Verification timed out — please try again.",
      });
    }

    await new Promise((r) => setTimeout(r, delay));
    delay = Math.min(Math.round(delay * 1.3), POLL_MAX_MS);

    const pollRes = await fetch(`${BASE}/verify/jobs/${job_id}`, {
      signal: opts?.signal,
    });
    if (!pollRes.ok) {
      // 404 means the job was swept (TTL) or never existed — treat as fatal.
      await throwApiError(pollRes);
    }
    const body = (await pollRes.json()) as JobStatus;

    if (body.status === "done") return body.result;
    if (body.status === "error") {
      throw new ApiError(body.error.status, {
        detail: body.error.detail,
        code: body.error.code,
      });
    }
    // else pending — loop.
  }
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
