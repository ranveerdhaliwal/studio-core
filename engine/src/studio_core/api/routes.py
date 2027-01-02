"""API route handlers — all engine verbs + job management."""

from __future__ import annotations

from math import isfinite
from pathlib import Path
from typing import Any

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from studio_core import __version__
from studio_core.config import get_settings
from studio_core.jobs import JobStore
from studio_core.library import load_manifest, resolve_asset_path, validate_path_component
from studio_core.logging import get_logger
from studio_core.models import (
    AnalysisResult,
    GenerateRequest,
    HealthResponse,
    IdentifyReport,
    JobRecord,
    JobStatus,
    PatternSpec,
    SourceInfo,
    TimbreRequest,
    VocalReport,
)

logger = get_logger("api")
router = APIRouter()


def _job_store() -> JobStore:
    """Return a store for the current settings, without caching across tests."""
    return JobStore(get_settings())


def _make_job(command: str, args: dict[str, Any]) -> JobRecord:
    return _job_store().create(command, args)


def _start_job(job_id: str) -> None:
    _job_store().transition(job_id, JobStatus.RUNNING)


def _finish_job(job_id: str, result: dict | None = None, error: str | None = None) -> None:
    store = _job_store()
    if store.get(job_id) is None:
        return
    if error is not None:
        store.transition(job_id, JobStatus.FAILED, error=error)
    else:
        store.transition(job_id, JobStatus.COMPLETED, result=result)


def _validate_source_id(source_id: str) -> None:
    """Translate invalid path components into a client-facing API error."""
    try:
        validate_path_component(source_id, label="source ID")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid source ID") from exc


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
    _validate_source_id(source_id)
    manifest = load_manifest(source_id)
    if manifest is None:
        raise HTTPException(404, detail=f"Source '{source_id}' not found")
    return SourceInfo(
        source_id=manifest.source_id,
        original_path=str(manifest.original_path) if manifest.original_path else None,
        asset_count=len(manifest.assets),
        assets=manifest.assets,
    )


@router.get("/extractor", include_in_schema=False)
def extractor() -> FileResponse:
    return FileResponse(Path(__file__).with_name("extractor.html"), media_type="text/html")


@router.get("/sources/{source_id}/media")
def source_media(source_id: str, asset: str, download: bool = False) -> FileResponse:
    path = source_audio_path(source_id, asset)
    return FileResponse(path, filename=path.name, content_disposition_type=(
        "attachment" if download else "inline"
    ))


def source_audio_path(source_id: str, asset: str) -> Path:
    source = get_source(source_id)
    record = next((item for item in source.assets if str(item.path) == asset), None)
    if record is None or record.kind not in {"source", "audio", "stem"}:
        raise HTTPException(404, detail="Audio file not found")
    settings = get_settings()
    path = resolve_asset_path(record.path, settings).resolve()
    if (
        not path.is_relative_to(settings.studio_shared_root.resolve())
        or path.suffix.lower() not in {".mp3", ".wav", ".m4a", ".webm", ".flac", ".ogg"}
        or not path.is_file()
    ):
        raise HTTPException(404, detail="Audio file not found")
    return path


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
def ingest_upload(
    file: UploadFile,
    background_tasks: BackgroundTasks,
    force: bool = False,
) -> IngestResponse:
    from studio_core.api.uploads import save_upload
    from studio_core.library import source_id_from_path

    upload_path = save_upload(file)

    sid = source_id_from_path(upload_path)
    job = _make_job("ingest", {"path": str(upload_path), "source_id": sid, "force": force})

    def _run() -> None:
        try:
            _start_job(job.job_id)
            from studio_core.ingest import ingest
            ingest(upload_path, force=force, source_id=sid)
            _finish_job(job.job_id, result={"source_id": sid})
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return IngestResponse(job_id=job.job_id, source_id=sid)


# ---------------------------------------------------------------------------
# YouTube fetch (download + pipeline)
# ---------------------------------------------------------------------------

class FetchRequest(BaseModel):
    url: str
    force: bool = False
    separate_stems: bool = True
    analyze_tempo: bool = True
    identify_stems: bool = True
    model: str | None = None


class FetchResponse(BaseModel):
    job_id: str


@router.post("/fetch", response_model=FetchResponse)
def fetch_endpoint(
    req: FetchRequest,
    background_tasks: BackgroundTasks,
) -> FetchResponse:
    job = _make_job("fetch", req.model_dump())

    def _run() -> None:
        try:
            _start_job(job.job_id)
            from studio_core.youtube.fetch import fetch_from_youtube

            result = fetch_from_youtube(
                req.url,
                force=req.force,
                separate_stems=req.separate_stems,
                analyze_tempo=req.analyze_tempo,
                identify_stems=req.identify_stems,
                model_name=req.model,
            )
            _finish_job(
                job.job_id,
                result={
                    "source_id": result.source_id,
                    "mp3_path": str(result.mp3_path),
                    "separated": result.separated,
                    "analyzed": result.analyzed,
                    "identified": result.identified,
                },
            )
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return FetchResponse(job_id=job.job_id)


# ---------------------------------------------------------------------------
# Separate
# ---------------------------------------------------------------------------

class SeparateRequest(BaseModel):
    source_id: str
    force: bool = False
    model: str | None = None
    optimal: bool = False
    fine: bool = False
    fine_stem: str = "other"
    fine_mode: str = "vocals"


@router.post("/separate", response_model=dict)
def separate_endpoint(
    req: SeparateRequest,
    background_tasks: BackgroundTasks,
) -> dict:
    job = _make_job("separate", req.model_dump())

    def _run() -> None:
        try:
            _start_job(job.job_id)
            if req.optimal:
                from studio_core.separate_pipeline import separate_optimal
                manifest = separate_optimal(req.source_id, force=req.force)
            elif req.fine:
                from studio_core.separate_fine import separate_fine
                manifest = separate_fine(
                    req.source_id,
                    stem=req.fine_stem,
                    mode=req.fine_mode,
                    model_name=req.model,
                    force=req.force,
                )
            else:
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
            _start_job(job.job_id)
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
    from studio_core.patterns import generate_pattern, validate_pattern

    try:
        validate_pattern(spec)
        path = generate_pattern(spec)
    except (ValueError, OverflowError, KeyError) as exc:
        raise HTTPException(422, "Invalid MIDI pattern") from exc
    return {"path": str(path)}


# ---------------------------------------------------------------------------
# Generate
# ---------------------------------------------------------------------------

@router.post("/generate", response_model=dict)
def generate_endpoint(
    req: GenerateRequest,
    background_tasks: BackgroundTasks,
) -> dict:
    if not req.prompt.strip() or not isfinite(req.duration) or req.duration <= 0:
        raise HTTPException(422, "Provide a prompt and a positive duration")
    job = _make_job("generate", req.model_dump())

    def _run() -> None:
        try:
            _start_job(job.job_id)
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
    try:
        validate_path_component(req.model_name.strip(), label="model name")
    except ValueError as exc:
        raise HTTPException(422, "Choose a model by name from instruments") from exc
    if not req.input_path.strip():
        raise HTTPException(422, "Choose input audio")
    job = _make_job("timbre", req.model_dump())

    def _run() -> None:
        try:
            _start_job(job.job_id)
            from studio_core.timbre import timbre_transfer
            tr = TimbreRequest(
                input_path=Path(req.input_path),
                model_name=req.model_name,
                source_id=req.source_id,
            )
            path = timbre_transfer(tr, force=req.force, library_only=True)
            _finish_job(job.job_id, result={"path": str(path)})
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return {"job_id": job.job_id}


# ---------------------------------------------------------------------------
# Sections
# ---------------------------------------------------------------------------

class SectionsRequest(BaseModel):
    source_id: str
    stem: str | None = None
    min_seconds: float = 8.0
    force: bool = False


@router.post("/sections", response_model=dict)
def sections_endpoint(req: SectionsRequest, background_tasks: BackgroundTasks) -> dict:
    job = _make_job("sections", req.model_dump())

    def _run() -> None:
        try:
            _start_job(job.job_id)
            from studio_core.sections import sections
            _, secs = sections(
                req.source_id, stem=req.stem, min_seconds=req.min_seconds, force=req.force,
            )
            _finish_job(job.job_id, result={"source_id": req.source_id, "sections": len(secs)})
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return {"job_id": job.job_id}


# ---------------------------------------------------------------------------
# Harvest
# ---------------------------------------------------------------------------

class HarvestRequest(BaseModel):
    source_id: str
    stem: str | None = None
    kind: str = "both"
    bars: int = 2
    max_shots: int = 16
    max_loops: int = 8
    force: bool = False


@router.post("/harvest", response_model=dict)
def harvest_endpoint(req: HarvestRequest, background_tasks: BackgroundTasks) -> dict:
    job = _make_job("harvest", req.model_dump())

    def _run() -> None:
        try:
            _start_job(job.job_id)
            from studio_core.harvest import harvest
            _, clips = harvest(
                req.source_id,
                stem=req.stem,
                kind=req.kind,
                bars=req.bars,
                max_shots=req.max_shots,
                max_loops=req.max_loops,
                force=req.force,
            )
            _finish_job(job.job_id, result={"source_id": req.source_id, "clips": len(clips)})
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return {"job_id": job.job_id}


# ---------------------------------------------------------------------------
# Multisample
# ---------------------------------------------------------------------------

class MultisampleRequest(BaseModel):
    from_path: str
    source_id: str | None = None
    root: str | None = None
    low: str = "C2"
    high: str = "C5"
    name: str | None = None
    force: bool = False


@router.post("/multisample", response_model=dict)
def multisample_endpoint(req: MultisampleRequest, background_tasks: BackgroundTasks) -> dict:
    job = _make_job("multisample", req.model_dump())

    def _run() -> None:
        try:
            _start_job(job.job_id)
            from studio_core.multisample import multisample
            kit = multisample(
                Path(req.from_path),
                source_id=req.source_id,
                root_note=req.root,
                low=req.low,
                high=req.high,
                name=req.name,
                force=req.force,
            )
            _finish_job(job.job_id, result={"kit": kit.name, "zones": len(kit.zones), "path": str(kit.directory)})
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return {"job_id": job.job_id}


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------

class ExportRequest(BaseModel):
    source_id: str
    with_analysis: bool = True
    force: bool = False


@router.post("/export-ableton", response_model=dict)
def export_endpoint(req: ExportRequest, background_tasks: BackgroundTasks) -> dict:
    job = _make_job("export-ableton", req.model_dump())

    def _run() -> None:
        try:
            _start_job(job.job_id)
            from studio_core.export import export_ableton
            result = export_ableton(req.source_id, with_analysis=req.with_analysis, force=req.force)
            _finish_job(job.job_id, result={
                "source_id": result.source_id,
                "path": str(result.directory),
                "copied": result.copied,
            })
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return {"job_id": job.job_id}


# ---------------------------------------------------------------------------
# Vocals analysis
# ---------------------------------------------------------------------------

class VocalsRequest(BaseModel):
    source_id: str
    stem: str = "vocals"
    force: bool = False


@router.post("/vocals", response_model=dict)
def vocals_endpoint(req: VocalsRequest, background_tasks: BackgroundTasks) -> dict:
    job = _make_job("vocals", req.model_dump())

    def _run() -> None:
        try:
            _start_job(job.job_id)
            from studio_core.vocals import analyze_vocals
            report = analyze_vocals(req.source_id, stem=req.stem, force=req.force)
            _finish_job(job.job_id, result=report.model_dump(mode="json"))
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return {"job_id": job.job_id}


@router.get("/sources/{source_id}/vocals", response_model=VocalReport)
def get_vocals_report(source_id: str) -> VocalReport:
    _validate_source_id(source_id)
    settings = get_settings()
    path = settings.studio_shared_root / "reports" / f"{source_id}_vocals.json"
    if not path.is_file():
        raise HTTPException(404, detail="Vocal report not found — run POST /vocals first")
    import json
    return VocalReport.model_validate(json.loads(path.read_text(encoding="utf-8")))


# ---------------------------------------------------------------------------
# Identify
# ---------------------------------------------------------------------------

class IdentifyRequest(BaseModel):
    source_id: str
    force: bool = False


@router.post("/identify", response_model=dict)
def identify_endpoint(req: IdentifyRequest, background_tasks: BackgroundTasks) -> dict:
    job = _make_job("identify", req.model_dump())

    def _run() -> None:
        try:
            _start_job(job.job_id)
            from studio_core.identify import identify
            report = identify(req.source_id, force=req.force)
            _finish_job(job.job_id, result=report.model_dump(mode="json"))
        except Exception as exc:
            _finish_job(job.job_id, error=str(exc))

    background_tasks.add_task(_run)
    return {"job_id": job.job_id}


@router.get("/sources/{source_id}/identify", response_model=IdentifyReport)
def get_identify_report(source_id: str) -> IdentifyReport:
    _validate_source_id(source_id)
    settings = get_settings()
    path = settings.studio_shared_root / "reports" / f"{source_id}_identify.json"
    if not path.is_file():
        raise HTTPException(404, detail="Identify report not found — run POST /identify first")
    import json
    return IdentifyReport.model_validate(json.loads(path.read_text(encoding="utf-8")))


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------

@router.get("/jobs/{job_id}", response_model=JobRecord)
def get_job(job_id: str) -> JobRecord:
    job = _job_store().get(job_id)
    if not job:
        raise HTTPException(404, detail=f"Job '{job_id}' not found")
    return job


@router.get("/jobs", response_model=list[JobRecord])
def list_jobs() -> list[JobRecord]:
    return _job_store().list()
