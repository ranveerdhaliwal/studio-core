"""Audio → MIDI transcription via basic-pitch."""

from pathlib import Path

from studio_core.config import get_settings
from studio_core.library import (
    add_asset,
    load_manifest,
    shared_path,
)
from studio_core.logging import get_logger
from studio_core.models import AssetKind, SourceManifest

logger = get_logger("transcribe")


def transcribe(
    source_id: str,
    *,
    stem: str | None = None,
    file_path: Path | None = None,
    force: bool = False,
    min_note_length: float = 0.05,
) -> SourceManifest:
    """Transcribe an audio file (or stem) to MIDI.

    Specify --stem (vocals/drums/bass/other) to pick from separated stems,
    or --file for an arbitrary audio file.
    """
    settings = get_settings()
    manifest = load_manifest(source_id, settings)
    if manifest is None:
        raise ValueError(f"No manifest for source '{source_id}' — run ingest first")

    # Resolve input audio
    if file_path is not None:
        audio_path = Path(file_path).resolve()
        label = audio_path.stem
    elif stem is not None:
        stem_assets = manifest.find_assets(AssetKind.STEM, stem=stem)
        if not stem_assets:
            raise ValueError(
                f"No '{stem}' stem for '{source_id}' — run separate first"
            )
        audio_path = Path(stem_assets[0].path)
        label = stem
    else:
        audio_assets = manifest.find_assets(AssetKind.AUDIO)
        if not audio_assets:
            raise ValueError(f"No audio for '{source_id}' — run ingest first")
        audio_path = Path(audio_assets[0].path)
        label = "full"

    if not audio_path.is_file():
        raise FileNotFoundError(f"Audio file missing: {audio_path}")

    midi_name = f"{source_id}_{label}.mid"
    if not force and manifest.has_asset(AssetKind.MIDI, label=label):
        logger.info("MIDI already exists for %s/%s — skipping", source_id, label)
        return manifest

    from basic_pitch.inference import predict  # type: ignore[import-untyped]

    logger.info("Transcribing %s → MIDI", audio_path)
    model_output, midi_data, note_events = predict(str(audio_path))

    midi_path = shared_path("midi", midi_name, settings)
    midi_data.write(str(midi_path))

    note_count = sum(len(inst.notes) for inst in midi_data.instruments)
    logger.info("Wrote %d notes → %s", note_count, midi_path)

    if force:
        manifest.assets = [
            a for a in manifest.assets
            if not (a.kind == AssetKind.MIDI and a.meta.get("label") == label)
        ]

    manifest = add_asset(
        manifest,
        AssetKind.MIDI,
        midi_path,
        meta={"label": label, "note_count": note_count, "source_audio": str(audio_path)},
        settings=settings,
    )

    return manifest
