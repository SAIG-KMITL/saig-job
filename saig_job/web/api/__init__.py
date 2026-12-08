from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends

from saig_job.web.api import admin, gpu, jobs
from saig_job.web.auth import current_session
from saig_job.web.errors import ApiError

# ============================
# Config
# ============================

DOCS_DIR = Path(__file__).resolve().parents[3] / "docs"
DOC_SUFFIX = ".md"
TITLE_PREFIX = "# "
NOT_FOUND_CODE = "not_found"

# ============================
# Helpers
# ============================


def doc_title(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(TITLE_PREFIX):
            return line[len(TITLE_PREFIX) :].strip()
    return path.stem


def doc_paths() -> list[Path]:
    return sorted(DOCS_DIR.glob(f"*{DOC_SUFFIX}"))


def find_doc(slug: str) -> Path:
    for path in doc_paths():
        if path.stem == slug:
            return path
    raise ApiError(404, NOT_FOUND_CODE, "There is no such doc.")


# ============================
# HTTP handlers
# ============================

router = APIRouter(prefix="/api", dependencies=[Depends(current_session)])
router.include_router(jobs.router)
router.include_router(gpu.router)
router.include_router(admin.router)


@router.get("/docs")
async def list_docs() -> dict[str, Any]:
    return {"pages": [{"slug": path.stem, "title": doc_title(path)} for path in doc_paths()]}


@router.get("/docs/{slug}")
async def read_doc(slug: str) -> dict[str, str]:
    return {"markdown": find_doc(slug).read_text(encoding="utf-8")}
