"""API route handlers — all engine verbs + job management."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile
from pydantic import BaseModel

from studio_core import __version__
from studio_core.config import get_settings
from studio_core.library import load_manifest, shared_path
from studio_core.logging import get_logger
from studio_core.models import (
    AnalysisResult,
    GenerateRequest,
    HealthResponse,
    JobRecord,
    JobStatus,
    PatternSpec,
    SourceInfo,
    TimbreRequest,
)

logger = get_logger("api")
router = APIRouter()

# In-memory job store
_jobs: dict[str, JobRecord] = {}


def _make_job(command: str, args: dict[str, Any]) -> JobRecord:
    job = JobRecord(
        job_id=uuid.uuid4().hex[:12],
        status=JobStatus.PENDING,
        command=command,
        args=args,
    )
    _jobs[job.job_id] = job
    return job


def _finish_job(job_id: str, result: dict | None = None, error: str | None = None) -> None:
    job = _jobs.get(job_id)
    if not job:
        return
    if error:
        job.status = JobStatus.FAILED
        job.error = error
    else:
        job.status = JobStatus.COMPLETED
        job.result = result
    job.updated_at = datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        version=__version__,
        shared_root=str(settings.studio_shared_root.resolve()),
    )


# ---------------------------------------------------------------------------
# Sources
# ---------------------------------------------------------------------------

@router.get("/sources/{source_id}", response_model=SourceInfo)
def get_source(source_id: str) -> SourceInfo:
    manifest = load_manifest(source_id)
    if manifest is None:
        raise HTTPException(404, detail=f"Source '{source_id}' not found")
    return SourceInfo(
        source_id=manifest.source_id,
        original_path=str(manifest.original_path) if manifest.original_path else None,
        asset_count=len(manifest.assets),
        assets=manifest.assets,
    )


@router.get("/sources")
def list_sources() -> list[SourceInfo]:
    settings = get_settings()
    manifest_dir = settings.studio_shared_root / "manifests"
    if not manifest_dir.is_dir():
        return []
    results: list[SourceInfo] = []
    for f in manifest_dir.glob("*.json"):
        sid = f.stem
        m = load_manifest(sid, settings)
        if m:
            results.append(SourceInfo(
                source_id=m.source_id,
                original_path=str(m.original_path) if m.original_path else None,
                asset_count=len(m.assets),
                assets=m.assets,
            ))
    return results


# ---------------------------------------------------------------------------
# Upload (ingest)
# ---------------------------------------------------------------------------

class IngestResponse(BaseModel):
    job_id: str
    source_id: str


@router.post("/ingest", response_model=IngestResponse)
async def ingest_upload(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    force: bool = False,
) -> IngestResponse:
    settings = get_settings()
    from studio_core.library import source_id_from_path

    # Save upload to sources/
    filename = file.filename or "upload.wav"
    upload_path = shared_path("sources", filename, settings)
    content = await file.read()
    upload_path.write_bytes(content)

    sid = source_id_from_path(upload_path)
    job = _make_job("ingest", {"path": str(upload_path), "source_id": sid, "force": force})

    def _run() -> None:
        try:
            job.status = JobStatus.RUNNING
            from studio_core.ingest import ingest
            ingest(upload_path, force=force, source_id=sid)
            _finish_job(job.job_id, result={"source_id": sid})
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return IngestResponse(job_id=job.job_id, source_id=sid)


# ---------------------------------------------------------------------------
# Separate
# ---------------------------------------------------------------------------

class SeparateRequest(BaseModel):
    source_id: str
    force: bool = False
    model: str | None = None


@router.post("/separate", response_model=dict)
def separate_endpoint(
    req: SeparateRequest,
    background_tasks: BackgroundTasks,
) -> dict:
    job = _make_job("separate", req.model_dump())

    def _run() -> None:
        try:
            job.status = JobStatus.RUNNING
            from studio_core.separate import separate
            manifest = separate(req.source_id, force=req.force, model_name=req.model)
            _finish_job(job.job_id, result={"source_id": manifest.source_id, "asset_count": len(manifest.assets)})
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return {"job_id": job.job_id}


# ---------------------------------------------------------------------------
# Transcribe
# ---------------------------------------------------------------------------

class TranscribeRequest(BaseModel):
    source_id: str
    stem: str | None = None
    file_path: str | None = None
    force: bool = False


@router.post("/transcribe", response_model=dict)
def transcribe_endpoint(
    req: TranscribeRequest,
    background_tasks: BackgroundTasks,
) -> dict:
    job = _make_job("transcribe", req.model_dump())

    def _run() -> None:
        try:
            job.status = JobStatus.RUNNING
            from studio_core.transcribe import transcribe
            fp = Path(req.file_path) if req.file_path else None
            manifest = transcribe(req.source_id, stem=req.stem, file_path=fp, force=req.force)
            _finish_job(job.job_id, result={"source_id": manifest.source_id})
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return {"job_id": job.job_id}


# ---------------------------------------------------------------------------
# Analyze
# ---------------------------------------------------------------------------

@router.post("/analyze", response_model=AnalysisResult)
def analyze_endpoint(source_id: str, stem: str | None = None) -> AnalysisResult:
    from studio_core.analyze import analyze
    return analyze(source_id, stem=stem)


# ---------------------------------------------------------------------------
# Pattern
# ---------------------------------------------------------------------------

@router.post("/pattern", response_model=dict)
def pattern_endpoint(spec: PatternSpec) -> dict:
    from studio_core.patterns import generate_pattern
    path = generate_pattern(spec)
    return {"path": str(path)}


# ---------------------------------------------------------------------------
# Generate
# ---------------------------------------------------------------------------

@router.post("/generate", response_model=dict)
def generate_endpoint(
    req: GenerateRequest,
    background_tasks: BackgroundTasks,
) -> dict:
    job = _make_job("generate", req.model_dump())

    def _run() -> None:
        try:
            job.status = JobStatus.RUNNING
            from studio_core.generate import generate
            path = generate(req)
            _finish_job(job.job_id, result={"path": str(path)})
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return {"job_id": job.job_id}


# ---------------------------------------------------------------------------
# Timbre
# ---------------------------------------------------------------------------

class TimbreRequestAPI(BaseModel):
    input_path: str
    model_name: str
    source_id: str | None = None
    force: bool = False


@router.post("/timbre", response_model=dict)
def timbre_endpoint(
    req: TimbreRequestAPI,
    background_tasks: BackgroundTasks,
) -> dict:
    job = _make_job("timbre", req.model_dump())

    def _run() -> None:
        try:
            job.status = JobStatus.RUNNING
            from studio_core.timbre import timbre_transfer
            tr = TimbreRequest(
                input_path=Path(req.input_path),
                model_name=req.model_name,
                source_id=req.source_id,
            )
            path = timbre_transfer(tr, force=req.force)
            _finish_job(job.job_id, result={"path": str(path)})
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return {"job_id": job.job_id}


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------

@router.get("/jobs/{job_id}", response_model=JobRecord)
def get_job(job_id: str) -> JobRecord:
    job = _jobs.get(job_id)
    if not job:
        raise HTTPException(404, detail=f"Job '{job_id}' not found")
    return job


@router.get("/jobs", response_model=list[JobRecord])
def list_jobs() -> list[JobRecord]:
    return list(_jobs.values())
