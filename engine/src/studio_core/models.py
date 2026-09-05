"""Pydantic models for manifests, job specs, and API payloads."""

from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Asset / manifest
# ---------------------------------------------------------------------------

class AssetKind(str, Enum):
    SOURCE = "source"
    AUDIO = "audio"
    STEM = "stem"
    SECTION = "section"
    ONESHOT = "oneshot"
    LOOP = "loop"
    MIDI = "midi"
    KIT = "kit"
    INSTRUMENT = "instrument"


class AssetRecord(BaseModel):
    kind: AssetKind
    path: Path
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    meta: dict[str, Any] = Field(default_factory=dict)


class SourceManifest(BaseModel):
    source_id: str
    original_path: Path | None = None
    assets: list[AssetRecord] = Field(default_factory=list)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def find_assets(self, kind: AssetKind, **meta_match: Any) -> list[AssetRecord]:
        """Return assets matching a kind and optional meta key-value pairs."""
        results: list[AssetRecord] = []
        for a in self.assets:
            if a.kind != kind:
                continue
            if all(a.meta.get(k) == v for k, v in meta_match.items()):
                results.append(a)
        return results

    def has_asset(self, kind: AssetKind, **meta_match: Any) -> bool:
        return len(self.find_assets(kind, **meta_match)) > 0


# ---------------------------------------------------------------------------
# Analysis
# ---------------------------------------------------------------------------

class AnalysisResult(BaseModel):
    source_id: str
    bpm: float
    beat_times: list[float] = Field(default_factory=list)
    duration_seconds: float = 0.0
    key: str | None = None
    mode: str | None = None
    key_confidence: float = 0.0


class VocalReport(BaseModel):
    source_id: str
    stem: str
    duration_seconds: float = 0.0
    median_f0_hz: float = 0.0
    key: str | None = None
    mode: str | None = None
    key_confidence: float = 0.0
    pitch_snap_ratio: float = 0.0
    vibrato_depth_cents: float = 0.0
    autotune_likelihood: float = 0.0
    pitch_contour: list[dict[str, float]] = Field(default_factory=list)
    report_path: Path | None = None
    notes: str = ""


class LayerLabel(BaseModel):
    stem: str
    path: str
    label: str
    confidence: float
    traits: dict[str, Any] = Field(default_factory=dict)
    pass_name: str | None = None
    parent_stem: str | None = None


class IdentifyReport(BaseModel):
    source_id: str
    layers: list[LayerLabel] = Field(default_factory=list)
    report_path: Path | None = None


# ---------------------------------------------------------------------------
# Pattern generation
# ---------------------------------------------------------------------------

class TrackPattern(BaseModel):
    """Single instrument pattern — steps are 1-indexed within the grid."""
    instrument: str
    steps: list[int] = Field(default_factory=list)
    subdivision: str | None = None
    note: str = "C3"
    velocity: int = 100


class PatternSpec(BaseModel):
    bpm: float = 120.0
    bars: int = 2
    beats_per_bar: int = 4
    steps_per_beat: int = 4
    tracks: list[TrackPattern] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Generate (ACE-Step via ComfyUI, or MiniMax Music 3)
# ---------------------------------------------------------------------------

class GenerateRequest(BaseModel):
    prompt: str
    duration: float = 8.0
    seed: int | None = None
    source_id: str | None = None
    backend: str = "acestep"  # acestep | music3
    lyrics: str = ""
    ingest: bool = False


# ---------------------------------------------------------------------------
# Timbre transfer
# ---------------------------------------------------------------------------

class TimbreRequest(BaseModel):
    input_path: Path
    model_name: str
    source_id: str | None = None


# ---------------------------------------------------------------------------
# Jobs (API layer)
# ---------------------------------------------------------------------------

class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class JobRecord(BaseModel):
    job_id: str
    status: JobStatus = JobStatus.PENDING
    command: str = ""
    args: dict[str, Any] = Field(default_factory=dict)
    result: dict[str, Any] | None = None
    error: str | None = None
    progress: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ---------------------------------------------------------------------------
# API response wrappers
# ---------------------------------------------------------------------------

class SourceInfo(BaseModel):
    source_id: str
    original_path: str | None = None
    asset_count: int = 0
    assets: list[AssetRecord] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = ""
    shared_root: str = ""
