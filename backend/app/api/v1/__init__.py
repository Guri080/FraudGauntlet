"""v1 router assembly. New endpoint modules register themselves here."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import health, verifications, verify

router = APIRouter()
router.include_router(health.router, tags=["health"])
router.include_router(verify.router, tags=["verify"])
router.include_router(verifications.router, tags=["verifications"])
