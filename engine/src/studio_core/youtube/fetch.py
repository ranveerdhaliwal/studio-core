"""One-shot pipeline: YouTube URL → MP3 → ingest → separate → analyze → identify."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from studio_core.config import Settings, get_settings
from studio_core.ingest import ingest
from studio_core.logging import get_logger
from studio_core.models import SourceManifest
from studio_core.youtube.download import download_youtube_audio

logger = get_logger("youtube.fetch")


@dataclass
class FetchResult:
    source_id: str
    mp3_path: Path
    manifest: SourceManifest
    downloaded: bool
    ingested: bool
    separated: bool
    analyzed: bool
    identified: bool


def fetch_from_youtube(
    url: str,
    *,
    force: bool = False,
    separate_stems: bool = True,
    analyze_tempo: bool = True,
    identify_stems: bool = True,
    model_name: str | None = None,
    settings: Settings | None = None,
) -> FetchResult:
    """Download a YouTube track and run the core studio-core analysis pipeline.

    Steps:
      1. yt-dlp → MP3 in ``studio-shared/sources/``
      2. ``ingest`` → normalized WAV + manifest
      3. ``separate`` → 4 stems (vocals/drums/bass/other) when *separate_stems*
      4. ``analyze`` → BPM/key on full mix when *analyze_tempo*
      5. ``identify`` → per-stem layer labels when *identify_stems*
    """
    settings = settings or get_settings()

    if identify_stems and not separate_stems:
        raise ValueError("identify_stems requires separate_stems=True")

    mp3_path = download_youtube_audio(url, force=force, settings=settings)
    downloaded = True

    manifest = ingest(mp3_path, force=force)
    source_id = manifest.source_id
    logger.info("Ingested %s", source_id)

    separated = False
    if separate_stems:
        from studio_core.separate_pipeline import separate_optimal

        manifest = separate_optimal(source_id, force=force)
        separated = True
        logger.info("Optimal separation for %s", source_id)

    analyzed = False
    if analyze_tempo:
        from studio_core.analyze import analyze

        analyze(source_id)
        analyzed = True
        logger.info("Analyzed tempo/key for %s", source_id)

    identified = False
    if identify_stems:
        from studio_core.identify import identify

        identify(source_id, force=force)
        identified = True
        logger.info("Identified stem layers for %s", source_id)

    return FetchResult(
        source_id=source_id,
        mp3_path=mp3_path,
        manifest=manifest,
        downloaded=downloaded,
        ingested=True,
        separated=separated,
        analyzed=analyzed,
        identified=identified,
    )
