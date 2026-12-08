from __future__ import annotations

from fastapi import APIRouter

from saig_job.web.ws import logs

# ============================
# Entry point
# ============================

router = APIRouter()
router.include_router(logs.router)
