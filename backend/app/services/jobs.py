"""In-memory async job store for long-running verifications.

The vision service can take 30+ seconds per call (OCR, face-match). Holding
a synchronous HTTP request open that long causes frontend/proxy timeouts
and gives the user no progress signal. Instead, `/verify/async` enqueues
the work and returns a `job_id` immediately; the frontend polls
`/verify/jobs/{job_id}` until `status == "done"`.

Scope: process-local, best-effort. Good enough for the hackathon demo;
swap for Redis/Celery if we ever horizontally scale.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Literal
from uuid import UUID, uuid4

from app.schemas import VerificationResult

JobStatus = Literal["pending", "done", "error"]

# TTL for completed jobs — long enough that the client can poll + fetch the
# result, short enough that we don't leak memory if the browser closes.
_JOB_TTL_SECONDS = 600


@dataclass
class Job:
    id: UUID
    status: JobStatus = "pending"
    result: VerificationResult | None = None
    error_status: int | None = None
    error_detail: str | None = None
    error_code: str | None = None
    created_at: float = field(default_factory=time.monotonic)
    finished_at: float | None = None
    task: asyncio.Task[None] | None = None


class JobStore:
    def __init__(self) -> None:
        self._jobs: dict[UUID, Job] = {}
        self._lock = asyncio.Lock()

    async def create(self) -> Job:
        job = Job(id=uuid4())
        async with self._lock:
            self._jobs[job.id] = job
        return job

    def get(self, job_id: UUID) -> Job | None:
        self._sweep()
        return self._jobs.get(job_id)

    def _sweep(self) -> None:
        now = time.monotonic()
        expired = [
            jid
            for jid, j in self._jobs.items()
            if j.finished_at is not None and (now - j.finished_at) > _JOB_TTL_SECONDS
        ]
        for jid in expired:
            self._jobs.pop(jid, None)

    def mark_done(self, job: Job, result: VerificationResult) -> None:
        job.status = "done"
        job.result = result
        job.finished_at = time.monotonic()

    def mark_error(self, job: Job, status: int, detail: str, code: str) -> None:
        job.status = "error"
        job.error_status = status
        job.error_detail = detail
        job.error_code = code
        job.finished_at = time.monotonic()
