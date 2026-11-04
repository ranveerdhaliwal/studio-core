"""Small CLI surface; no ML imports are needed for a remix render."""

from pathlib import Path

import typer

app = typer.Typer(help="Render and verify editable remix recipes.", no_args_is_help=True)


@app.command("validate")
def validate(recipe: Path):
    """Check recipe fields, inputs, timing and sample rates without rendering."""
    from studio_core.remix.render import load

    try:
        spec, _, inputs = load(recipe)
    except (ValueError, OSError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    typer.echo(
        f"{spec.name}: {len(spec.tracks)} tracks, {len(inputs)} inputs, {spec.duration:.3f}s"
    )


@app.command("render")
def render(
    recipe: Path,
    force: bool = typer.Option(False, "--force"),
    publish: bool = typer.Option(
        False, "--publish", help="Update repo-root review after verification"
    ),
):
    """Build a versioned mix + aligned tracks; reuse unchanged processed clips."""
    from studio_core.remix.render import render_recipe

    try:
        output = render_recipe(recipe, force=force, publish=publish)
    except (ValueError, OSError, RuntimeError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    typer.echo(f"Render: {output}")
    if publish:
        typer.echo("Verified preview copied to repo-root review.")
