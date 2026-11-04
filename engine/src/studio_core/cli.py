"""Typer CLI — `studio` entry point with all commands."""

from pathlib import Path
from typing import Annotated, Optional

import typer

from studio_core.doctor import format_report, run_doctor
from studio_core.logging import setup_logging
from studio_core.remix.cli import app as remix_app

app = typer.Typer(
    name="studio",
    help="studio-core — local-first music studio toolkit",
    no_args_is_help=True,
)

app.add_typer(remix_app, name="remix")


@app.callback()
def main() -> None:
    """studio-core CLI."""
    setup_logging()


# ---------------------------------------------------------------------------
# Phase 0 — doctor
# ---------------------------------------------------------------------------

@app.command("doctor")
def doctor_cmd() -> None:
    """Check environment readiness. Reports pass/fail; does not auto-fix."""
    results = run_doctor()
    typer.echo(format_report(results))
    if not all(r.passed for r in results):
        raise typer.Exit(code=1)


# ---------------------------------------------------------------------------
# Phase 1 — ingest
# ---------------------------------------------------------------------------

@app.command("download")
def download_cmd(
    url: Annotated[str, typer.Argument(help="YouTube URL to download as MP3")],
    force: bool = typer.Option(False, "--force", help="Re-download even if file exists"),
) -> None:
    """Download YouTube audio as MP3 into studio-shared/sources/."""
    from studio_core.youtube.download import download_youtube_audio

    path = download_youtube_audio(url, force=force)
    typer.echo(f"Downloaded → {path}")


@app.command("fetch")
def fetch_cmd(
    url: Annotated[str, typer.Argument(help="YouTube URL")],
    force: bool = typer.Option(False, "--force", help="Re-run all pipeline steps"),
    no_separate: bool = typer.Option(False, "--no-separate", help="Skip stem separation"),
    no_analyze: bool = typer.Option(False, "--no-analyze", help="Skip BPM/key analysis"),
    no_identify: bool = typer.Option(False, "--no-identify", help="Skip stem layer identification"),
    model: Optional[str] = typer.Option(None, "--model", help="Override separator model"),
) -> None:
    """YouTube → MP3 → ingest → separate → analyze → identify (one shot)."""
    from studio_core.models import AssetKind
    from studio_core.youtube.fetch import fetch_from_youtube

    result = fetch_from_youtube(
        url,
        force=force,
        separate_stems=not no_separate,
        analyze_tempo=not no_analyze,
        identify_stems=not no_identify,
        model_name=model,
    )
    stems = result.manifest.find_assets(AssetKind.STEM)
    typer.echo(f"Source ID: {result.source_id}")
    typer.echo(f"MP3:       {result.mp3_path}")
    typer.echo(f"Steps:     download ingest separate={result.separated} analyze={result.analyzed} identify={result.identified}")
    typer.echo(f"Stems:     {len(stems)}")
    for s in stems:
        typer.echo(f"  [{s.meta.get('stem', '?')}] {s.path}")


@app.command("ingest")
def ingest_cmd(
    path: Annotated[Path, typer.Argument(help="Path to audio/video file")],
    force: bool = typer.Option(False, "--force", help="Re-ingest even if already done"),
    source_id: Optional[str] = typer.Option(None, "--id", help="Override source ID"),
) -> None:
    """Ingest audio/video → normalized WAV + manifest."""
    from studio_core.ingest import ingest

    manifest = ingest(path, force=force, source_id=source_id)
    typer.echo(f"Source ID: {manifest.source_id}")
    typer.echo(f"Assets: {len(manifest.assets)}")
    for a in manifest.assets:
        typer.echo(f"  [{a.kind.value}] {a.path}")


# ---------------------------------------------------------------------------
# Phase 1 — separate
# ---------------------------------------------------------------------------

@app.command("separate")
def separate_cmd(
    source_id: Annotated[str, typer.Argument(help="Source ID from ingest")],
    force: bool = typer.Option(False, "--force", help="Re-separate even if stems exist"),
    model: Optional[str] = typer.Option(None, "--model", help="Override separator model"),
    optimal: bool = typer.Option(False, "--optimal", help="Multi-pass: Demucs 4-stem + Kim on other"),
    fine: bool = typer.Option(False, "--fine", help="Fine pass only: extract backing vocals from other"),
    fine_stem: str = typer.Option("other", "--fine-stem", help="Stem to refine when --fine"),
    fine_mode: str = typer.Option("vocals", "--fine-mode", help="vocals | 6stem"),
) -> None:
    """Separate an ingested source into stems (4-stem, --optimal multi-pass, or --fine)."""
    from studio_core.models import AssetKind

    if optimal:
        from studio_core.separate_pipeline import separate_optimal

        manifest = separate_optimal(source_id, force=force)
    elif fine:
        from studio_core.separate_fine import separate_fine

        manifest = separate_fine(
            source_id, stem=fine_stem, mode=fine_mode, model_name=model, force=force,
        )
    else:
        from studio_core.separate import separate

        manifest = separate(source_id, force=force, model_name=model)

    stems = manifest.find_assets(AssetKind.STEM)
    typer.echo(f"Source: {source_id}")
    typer.echo(f"Stems: {len(stems)}")
    for s in stems:
        tag = s.meta.get("pass", "coarse")
        typer.echo(f"  [{s.meta.get('stem', '?')}] ({tag}) {s.path}")


# ---------------------------------------------------------------------------
# Phase 2 — transcribe
# ---------------------------------------------------------------------------

@app.command("transcribe")
def transcribe_cmd(
    source_id: Annotated[str, typer.Argument(help="Source ID from ingest")],
    stem: Optional[str] = typer.Option(None, "--stem", help="Stem name (vocals/drums/bass/other)"),
    file: Optional[Path] = typer.Option(None, "--file", help="Arbitrary audio file to transcribe"),
    force: bool = typer.Option(False, "--force", help="Re-transcribe even if MIDI exists"),
) -> None:
    """Transcribe audio or stem to MIDI."""
    from studio_core.transcribe import transcribe

    manifest = transcribe(source_id, stem=stem, file_path=file, force=force)
    from studio_core.models import AssetKind
    midis = manifest.find_assets(AssetKind.MIDI)
    typer.echo(f"Source: {source_id}")
    for m in midis:
        typer.echo(f"  [midi] {m.path} ({m.meta.get('note_count', '?')} notes)")


# ---------------------------------------------------------------------------
# Phase 3 — analyze
# ---------------------------------------------------------------------------

@app.command("analyze")
def analyze_cmd(
    source_id: Annotated[str, typer.Argument(help="Source ID")],
    stem: Optional[str] = typer.Option(None, "--stem", help="Analyze a specific stem"),
    file: Optional[Path] = typer.Option(None, "--file", help="Analyze an arbitrary file"),
) -> None:
    """Analyze tempo/beats of a source or stem."""
    from studio_core.analyze import analyze

    result = analyze(source_id, stem=stem, file_path=file)
    typer.echo(f"Source:   {result.source_id}")
    typer.echo(f"BPM:      {result.bpm}")
    if result.key:
        typer.echo(f"Key:      {result.key} {result.mode} (conf {result.key_confidence})")
    else:
        typer.echo("Key:      (undetected)")
    typer.echo(f"Beats:    {len(result.beat_times)}")
    typer.echo(f"Duration: {result.duration_seconds}s")


# ---------------------------------------------------------------------------
# Harvest — sections
# ---------------------------------------------------------------------------

@app.command("sections")
def sections_cmd(
    source_id: Annotated[str, typer.Argument(help="Source ID")],
    stem: Optional[str] = typer.Option(None, "--stem", help="Segment a specific stem"),
    file: Optional[Path] = typer.Option(None, "--file", help="Segment an arbitrary file"),
    min_seconds: float = typer.Option(8.0, "--min-seconds", help="Minimum section length"),
    force: bool = typer.Option(False, "--force", help="Re-run and overwrite"),
) -> None:
    """Split a song/stem into structural sections (each exported as WAV)."""
    from studio_core.sections import sections

    _, secs = sections(source_id, stem=stem, file_path=file, min_seconds=min_seconds, force=force)
    typer.echo(f"Source: {source_id}")
    typer.echo(f"Sections: {len(secs)}")
    for s in secs:
        typer.echo(f"  [{s.index:02d}] {s.start:.1f}-{s.end:.1f}s ({s.duration:.1f}s) {s.energy} → {s.path.name}")


# ---------------------------------------------------------------------------
# Harvest — one-shots + loops
# ---------------------------------------------------------------------------

@app.command("harvest")
def harvest_cmd(
    source_id: Annotated[str, typer.Argument(help="Source ID")],
    stem: Optional[str] = typer.Option(None, "--stem", help="Harvest from a specific stem"),
    file: Optional[Path] = typer.Option(None, "--file", help="Harvest from an arbitrary file"),
    kind: str = typer.Option("both", "--kind", help="oneshots | loops | both"),
    bars: int = typer.Option(2, "--bars", help="Loop length in bars"),
    max_shots: int = typer.Option(16, "--max-shots", help="Max one-shots to keep"),
    max_loops: int = typer.Option(8, "--max-loops", help="Max loops to keep"),
    force: bool = typer.Option(False, "--force", help="Re-run and overwrite"),
) -> None:
    """Harvest one-shots (transient hits) and/or tempo-locked loops."""
    from studio_core.harvest import harvest

    _, clips = harvest(
        source_id, stem=stem, file_path=file, kind=kind, bars=bars,
        max_shots=max_shots, max_loops=max_loops, force=force,
    )
    typer.echo(f"Source: {source_id}")
    typer.echo(f"Clips: {len(clips)}")
    for c in clips:
        typer.echo(f"  [{c.kind}] {c.start:.2f}s ({c.duration:.2f}s) → {c.path.name}")


# ---------------------------------------------------------------------------
# Play — multisample kit
# ---------------------------------------------------------------------------

@app.command("multisample")
def multisample_cmd(
    from_path: Annotated[Path, typer.Option("--from", help="Chop/one-shot WAV to turn into a kit")],
    source_id: Optional[str] = typer.Option(None, "--id", help="Attach kit to a source manifest"),
    root: Optional[str] = typer.Option(None, "--root", help="Force root note (e.g. C3); else auto-detect"),
    low: str = typer.Option("C2", "--low", help="Lowest mapped note"),
    high: str = typer.Option("C5", "--high", help="Highest mapped note"),
    name: Optional[str] = typer.Option(None, "--name", help="Kit name"),
    force: bool = typer.Option(False, "--force", help="Re-build and overwrite"),
) -> None:
    """Build a tuned, playable keyboard kit from a single chop."""
    from studio_core.multisample import multisample

    kit = multisample(
        from_path, source_id=source_id, root_note=root, low=low, high=high,
        name=name, force=force,
    )
    typer.echo(f"Kit: {kit.name}")
    typer.echo(f"Root: {kit.root_note} (MIDI {kit.root_midi}){'' if kit.detected else ' [assumed]'}")
    typer.echo(f"Zones: {len(kit.zones)}")
    typer.echo(f"Folder: {kit.directory}")
    if kit.sfz_path:
        typer.echo(f"SFZ: {kit.sfz_path.name}")


# ---------------------------------------------------------------------------
# Produce — Ableton export
# ---------------------------------------------------------------------------

@app.command("export-ableton")
def export_ableton_cmd(
    source_id: Annotated[str, typer.Argument(help="Source ID")],
    no_analysis: bool = typer.Option(False, "--no-analysis", help="Skip BPM/key in README"),
    force: bool = typer.Option(False, "--force", help="Rebuild the export folder"),
) -> None:
    """Gather a source's assets into one drag-ready folder for Ableton."""
    from studio_core.export import export_ableton

    result = export_ableton(source_id, with_analysis=not no_analysis, force=force)
    typer.echo(f"Source: {source_id}")
    typer.echo(f"Export: {result.directory}")
    if result.bpm:
        typer.echo(f"Tempo: {result.bpm} BPM   Key: {result.key or '?'}")
    for sub, n in sorted(result.copied.items()):
        typer.echo(f"  {sub}: {n}")
    if not result.copied:
        typer.echo("  (nothing to export yet — run separate / sections / harvest first)")


# ---------------------------------------------------------------------------
# Phase 3 — pattern
# ---------------------------------------------------------------------------

@app.command("pattern")
def pattern_cmd(
    bpm: float = typer.Option(120.0, help="Tempo in BPM"),
    bars: int = typer.Option(2, help="Number of bars"),
    kick: Optional[str] = typer.Option(None, help="Kick steps, e.g. '1,5,9,13'"),
    snare: Optional[str] = typer.Option(None, help="Snare steps"),
    hihat: Optional[str] = typer.Option(None, help="Hi-hat steps or subdivision (8th/16th)"),
    hihat_open: Optional[str] = typer.Option(None, "--hihat-open", help="Open hi-hat steps"),
    bass_note: str = typer.Option("E1", "--bass-note", help="Bass note pitch"),
    bass_sub: Optional[str] = typer.Option(None, "--bass-sub", help="Bass subdivision (8th/16th)"),
    bass_steps: Optional[str] = typer.Option(None, "--bass-steps", help="Bass steps"),
    name: Optional[str] = typer.Option(None, "--name", help="Output filename"),
) -> None:
    """Generate a MIDI drum/bass pattern from a spec."""
    from studio_core.models import PatternSpec, TrackPattern
    from studio_core.patterns import generate_pattern

    tracks: list[TrackPattern] = []

    def _parse_steps(s: str) -> list[int]:
        return [int(x.strip()) for x in s.split(",") if x.strip()]

    if kick:
        tracks.append(TrackPattern(instrument="kick", steps=_parse_steps(kick)))
    if snare:
        tracks.append(TrackPattern(instrument="snare", steps=_parse_steps(snare)))
    if hihat:
        if any(c.isalpha() for c in hihat):
            tracks.append(TrackPattern(instrument="hihat", subdivision=hihat))
        else:
            tracks.append(TrackPattern(instrument="hihat", steps=_parse_steps(hihat)))
    if hihat_open:
        tracks.append(TrackPattern(instrument="hihat_open", steps=_parse_steps(hihat_open)))
    if bass_sub:
        tracks.append(TrackPattern(instrument="bass", subdivision=bass_sub, note=bass_note))
    elif bass_steps:
        tracks.append(TrackPattern(instrument="bass", steps=_parse_steps(bass_steps), note=bass_note))

    if not tracks:
        typer.echo("No tracks specified. Use --kick, --snare, --hihat, --bass-sub, etc.")
        raise typer.Exit(code=1)

    spec = PatternSpec(bpm=bpm, bars=bars, tracks=tracks)
    midi_path = generate_pattern(spec, output_name=name)
    typer.echo(f"Pattern → {midi_path}")


# ---------------------------------------------------------------------------
# Phase 4 — generate
# ---------------------------------------------------------------------------

@app.command("generate")
def generate_cmd(
    prompt: Annotated[str, typer.Argument(help="Style prompt (ACE-Step) or Music 3 caption")],
    duration: float = typer.Option(8.0, "--duration", help="Duration in seconds"),
    seed: Optional[int] = typer.Option(None, "--seed", help="Random seed"),
    source_id: Optional[str] = typer.Option(None, "--id", help="Attach to a source manifest"),
    backend: str = typer.Option("acestep", "--backend", help="acestep (ComfyUI) or music3"),
    lyrics: Optional[str] = typer.Option(None, "--lyrics", help="Music 3 lyrics with [Verse]/[Chorus] tags"),
    lyrics_file: Optional[Path] = typer.Option(
        None, "--lyrics-file", help="Read Music 3 lyrics from a text file"
    ),
    instrumental: bool = typer.Option(False, "--instrumental", help="Music 3 with [Instrumental] lyrics"),
    ingest: bool = typer.Option(
        False, "--ingest", help="Normalize the WAV into the library (new source_id)"
    ),
    force: bool = typer.Option(False, "--force", help="Redo even if output already exists"),
) -> None:
    """Generate audio: ACE-Step loop (ComfyUI) or MiniMax Music 3 song."""
    from studio_core.generate import generate
    from studio_core.library import source_id_from_path
    from studio_core.models import GenerateRequest

    lyric_text = lyrics or ""
    if lyrics_file is not None:
        lyric_text = lyrics_file.read_text(encoding="utf-8")
    if instrumental and not lyric_text.strip():
        lyric_text = "[Instrumental]\n"
    if backend.strip().lower() == "music3" and not lyric_text.strip():
        raise typer.BadParameter(
            "music3 needs --lyrics, --lyrics-file, or --instrumental",
            param_hint="--lyrics",
        )

    req = GenerateRequest(
        prompt=prompt,
        duration=duration,
        seed=seed,
        source_id=source_id,
        backend=backend,
        lyrics=lyric_text,
        ingest=ingest,
    )
    path = generate(req, force=force)
    typer.echo(f"Generated → {path}")
    if ingest:
        sid = source_id_from_path(path)
        typer.echo(f"Ingested source_id={sid}")
        typer.echo(f"Next: uv run studio separate {sid} --optimal")
        typer.echo(f"      uv run studio export-ableton {sid} --force")


# ---------------------------------------------------------------------------
# Phase 5 — timbre
# ---------------------------------------------------------------------------

@app.command("timbre")
def timbre_cmd(
    input: Annotated[Path, typer.Option("--input", help="Input audio file (melody/performance)")],
    model: Annotated[str, typer.Option("--model", help="RAVE model name or path")],
    source_id: Optional[str] = typer.Option(None, "--id", help="Attach to source manifest"),
    force: bool = typer.Option(False, "--force", help="Re-render even if output exists"),
) -> None:
    """Render timbre transfer: input audio × instrument model → output."""
    from studio_core.models import TimbreRequest
    from studio_core.timbre import timbre_transfer

    req = TimbreRequest(input_path=input, model_name=model, source_id=source_id)
    path = timbre_transfer(req, force=force)
    typer.echo(f"Timbre → {path}")


# ---------------------------------------------------------------------------
# Analysis — vocals + identify
# ---------------------------------------------------------------------------

@app.command("vocals")
def vocals_cmd(
    source_id: Annotated[str, typer.Argument(help="Source ID")],
    stem: str = typer.Option("vocals", "--stem", help="Vocal stem to analyze"),
    force: bool = typer.Option(False, "--force", help="Re-analyze"),
) -> None:
    """Analyze vocal stem for pitch correction / autotune characteristics."""
    from studio_core.vocals import analyze_vocals

    report = analyze_vocals(source_id, stem=stem, force=force)
    typer.echo(f"Source: {report.source_id}")
    typer.echo(f"Stem:   {report.stem}")
    typer.echo(f"Key:    {report.key} {report.mode} (conf {report.key_confidence})")
    typer.echo(f"Autotune likelihood: {report.autotune_likelihood}")
    typer.echo(f"Pitch snap ratio:  {report.pitch_snap_ratio}")
    typer.echo(f"Vibrato (cents):   {report.vibrato_depth_cents}")
    typer.echo(f"Report: {report.report_path}")
    typer.echo(f"Notes: {report.notes}")


@app.command("identify")
def identify_cmd(
    source_id: Annotated[str, typer.Argument(help="Source ID")],
    force: bool = typer.Option(False, "--force", help="Re-run identification"),
) -> None:
    """Label each stem layer (vocals, drums, backing vox, …)."""
    from studio_core.identify import identify

    report = identify(source_id, force=force)
    typer.echo(f"Source: {report.source_id}")
    typer.echo(f"Layers: {len(report.layers)}")
    for layer in report.layers:
        typer.echo(
            f"  [{layer.stem}] {layer.label} (conf {layer.confidence})"
        )
    typer.echo(f"Report: {report.report_path}")


# ---------------------------------------------------------------------------
# Phase 6 — serve
# ---------------------------------------------------------------------------

@app.command("serve")
def serve_cmd(
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8000, "--port"),
    reload: bool = typer.Option(False, "--reload", help="Auto-reload on code changes"),
) -> None:
    """Start the engine HTTP API (+ serve panel if built)."""
    import uvicorn

    uvicorn.run(
        "studio_core.api.app:create_app",
        factory=True,
        host=host,
        port=port,
        reload=reload,
    )


def run() -> None:
    app()


if __name__ == "__main__":
    run()
