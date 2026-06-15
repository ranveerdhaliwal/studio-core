"""Typer CLI — `studio` entry point with all commands."""

from pathlib import Path
from typing import Annotated, Optional

import typer

from studio_core.doctor import format_report, run_doctor
from studio_core.logging import setup_logging

app = typer.Typer(
    name="studio",
    help="studio-core — local-first music studio toolkit",
    no_args_is_help=True,
)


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
) -> None:
    """Separate an ingested source into 4 stems."""
    from studio_core.separate import separate

    manifest = separate(source_id, force=force, model_name=model)
    stems = manifest.find_assets(kind=__import__("studio_core.models", fromlist=["AssetKind"]).AssetKind.STEM)
    typer.echo(f"Source: {source_id}")
    typer.echo(f"Stems: {len(stems)}")
    for s in stems:
        typer.echo(f"  [{s.meta.get('stem', '?')}] {s.path}")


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
    typer.echo(f"BPM:     {result.bpm}")
    typer.echo(f"Beats:   {len(result.beat_times)}")
    typer.echo(f"Duration: {result.duration_seconds}s")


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
    prompt: Annotated[str, typer.Argument(help="Text prompt for loop generation")],
    duration: float = typer.Option(8.0, "--duration", help="Duration in seconds"),
    seed: Optional[int] = typer.Option(None, "--seed", help="Random seed"),
    source_id: Optional[str] = typer.Option(None, "--id", help="Attach to a source manifest"),
) -> None:
    """Generate an audio loop via ACE-Step (ComfyUI)."""
    from studio_core.generate import generate
    from studio_core.models import GenerateRequest

    req = GenerateRequest(prompt=prompt, duration=duration, seed=seed, source_id=source_id)
    path = generate(req)
    typer.echo(f"Generated → {path}")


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
# Phase 6 — serve
# ---------------------------------------------------------------------------

@app.command("serve")
def serve_cmd(
    host: str = typer.Option("0.0.0.0", "--host"),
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
