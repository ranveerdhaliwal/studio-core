"""Tests for pydantic models."""

from pathlib import Path

from studio_core.models import (
    AnalysisResult,
    AssetKind,
    AssetRecord,
    GenerateRequest,
    JobRecord,
    JobStatus,
    PatternSpec,
    SourceManifest,
    TrackPattern,
)


def test_source_manifest_find_assets():
    m = SourceManifest(
        source_id="test",
        assets=[
            AssetRecord(kind=AssetKind.STEM, path=Path("/a/vocals.wav"), meta={"stem": "vocals"}),
            AssetRecord(kind=AssetKind.STEM, path=Path("/a/drums.wav"), meta={"stem": "drums"}),
            AssetRecord(kind=AssetKind.AUDIO, path=Path("/a/full.wav")),
        ],
    )
    assert len(m.find_assets(AssetKind.STEM)) == 2
    assert len(m.find_assets(AssetKind.STEM, stem="vocals")) == 1
    assert m.has_asset(AssetKind.AUDIO)
    assert not m.has_asset(AssetKind.MIDI)


def test_pattern_spec_roundtrip():
    spec = PatternSpec(
        bpm=100,
        bars=2,
        tracks=[
            TrackPattern(instrument="kick", steps=[1, 5, 9, 13]),
            TrackPattern(instrument="hihat", subdivision="8th"),
        ],
    )
    d = spec.model_dump()
    assert d["bpm"] == 100
    assert len(d["tracks"]) == 2
    spec2 = PatternSpec.model_validate(d)
    assert spec2.tracks[0].steps == [1, 5, 9, 13]


def test_job_record_defaults():
    job = JobRecord(job_id="abc")
    assert job.status == JobStatus.PENDING
    assert job.error is None
    assert job.result is None


def test_generate_request():
    req = GenerateRequest(prompt="lofi beat", duration=12.0, seed=42)
    assert req.prompt == "lofi beat"
    assert req.duration == 12.0
    assert req.backend == "acestep"
    assert req.lyrics == ""
    assert req.ingest is False


def test_analysis_result():
    a = AnalysisResult(source_id="x", bpm=120.0, beat_times=[0.5, 1.0], duration_seconds=30.0)
    assert a.bpm == 120.0
    assert len(a.beat_times) == 2
