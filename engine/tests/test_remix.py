"""Exercise actual audio, protected entrances, cache invalidation and safe publication."""

import ctypes.util
import json
import shutil

import numpy as np
import pytest
import soundfile as sf
from pydantic import ValidationError
from typer.testing import CliRunner

from studio_core.cli import app
from studio_core.remix.recipe import Clip, Recipe, timing
from studio_core.remix.render import load, render_clip, render_recipe

SR = 44100


@pytest.fixture
def project(tmp_path):
    engine = tmp_path / "engine"
    engine.mkdir()
    t = np.arange(SR) / SR
    tone = np.repeat((0.12 * np.sin(2 * np.pi * 220 * t))[:, None], 2, axis=1).astype("float32")
    sf.write(engine / "source.wav", tone, SR, subtype="FLOAT")
    data = {
        "version": 1,
        "name": "example",
        "base_dir": ".",
        "review_name": "Example.mp3",
        "duration": 1.5,
        "tracks": [
            {
                "name": "voice",
                "clips": [{"source": "source.wav", "at": 0.2, "anchors": [[0, 0], [1, 1]]}],
            }
        ],
    }
    path = engine / "recipe.json"
    path.write_text(json.dumps(data))
    return path, data, tone


@pytest.fixture(autouse=True)
def audio_dependencies():
    if not shutil.which("ffmpeg"):
        pytest.skip("FFmpeg not installed")


def test_protected_timing_and_earlier_music_fade():
    clip = Clip(
        source="v.wav",
        at=3,
        anchors=[(2, 0), (6, 4)],
        speed="v",
        preserve_entry_seconds=0.5,
        preroll={"source_start": 1, "seconds": 1},
    )
    anchors, start = timing(clip, {"v": 2})
    assert start == 2
    assert anchors == [(1, 0), (2, 1), (2.5, 1.5), (6, 3.25)]
    # Original first source point still lands at exactly t=3; later words accelerate.
    assert start + anchors[1][1] == 3


@pytest.mark.parametrize(
    "change",
    [
        {"gain_dB": 1},
        {"at": float("nan")},
        {"anchors": [(0, 0), (1, 0)]},
        {"preroll": {"source_start": 0, "seconds": 1}},
        {"entry_reference": {"source": "old.wav", "exact_seconds": 1}},
    ],
)
def test_invalid_or_ambiguous_clip_fields_rejected(change):
    with pytest.raises(ValidationError):
        Clip.model_validate({"source": "a.wav", "anchors": [(0, 0), (1, 1)], **change})


def test_bounds_and_unknown_speeds(project):
    path, data, _ = project
    data["tracks"][0]["clips"][0]["speed"] = "unknown"
    with pytest.raises(ValidationError):
        Recipe.model_validate(data)
    data["tracks"][0]["clips"][0].pop("speed")
    data["duration"] = 0.5
    with pytest.raises(ValidationError):
        Recipe.model_validate(data)
    data["duration"] = 2
    data["tracks"][0]["clips"][0]["anchors"] = [[0, 0], [1.2, 1.2]]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="past the file"):
        load(path)


def test_actual_pitch_preserving_speed():
    if not ctypes.util.find_library("rubberband"):
        pytest.skip("Rubber Band not installed")
    from studio_core.audio_warp import warp

    t = np.arange(2 * SR) / SR
    audio = np.repeat((0.1 * np.sin(2 * np.pi * 220 * t))[:, None], 2, axis=1)
    result = warp(audio, SR, np.array([[0, 0], [2 * SR, SR]], dtype="uint32"))
    assert len(result) == SR
    spectrum = np.abs(np.fft.rfft(result[SR // 5 : -SR // 5, 0]))
    frequency = np.fft.rfftfreq(len(result[SR // 5 : -SR // 5]), 1 / SR)[np.argmax(spectrum)]
    assert abs(frequency - 220) < 3
    with pytest.raises(ValueError, match="increase"):
        warp(audio, SR, np.array([[0, 0], [SR, SR], [SR // 2, 2 * SR]], dtype="uint32"))


def test_protected_entry_samples_and_fades(project):
    path, data, tone = project
    spec = Recipe.model_validate(data)
    clip = Clip(
        source="source.wav",
        anchors=[(0, 0), (1, 1)],
        preserve_entry_seconds=0.3,
        gain=0.5,
        fade_in=0.1,
        fade_out=0.2,
        entry_reference={"source": "source.wav", "exact_seconds": 0.2, "crossfade_seconds": 0.05},
    )
    result = render_clip(clip, spec, path.parent)
    assert np.array_equal(result[: round(0.2 * SR)], tone[: round(0.2 * SR)])
    np.testing.assert_allclose(result[SR // 2], tone[SR // 2] * 0.5, atol=1e-7)
    assert np.max(np.abs(result[-10:])) < 1e-5


def test_render_publish_sum_and_idempotence(project):
    path, data, _ = project
    data["tracks"].append({"name": "backing", "gain_db": -6, "clips": data["tracks"][0]["clips"]})
    path.write_text(json.dumps(data))
    result = render_recipe(path, publish=True)
    receipt = json.loads((result / "verification.json").read_text())
    audio, sr = sf.read(result / "mix.wav")
    assert sr == SR and len(audio) == round(1.5 * SR)
    assert not np.any(audio[: round(0.2 * SR)])
    tracks = [sf.read(p)[0] for p in (result / "tracks").glob("*.wav")]
    np.testing.assert_allclose(sum(tracks), audio, atol=2**-23)
    assert receipt["cache_hits"] == 1
    review = path.parent.parent / "review/Example.mp3"
    assert review.read_bytes() == (result / "mix.mp3").read_bytes()
    modified = (result / "mix.wav").stat().st_mtime_ns
    assert render_recipe(path) == result
    assert (result / "mix.wav").stat().st_mtime_ns == modified
    assert CliRunner().invoke(app, ["remix", "validate", str(path)]).exit_code == 0


def test_level_change_reuses_clips_and_new_revision(project):
    path, data, _ = project
    first = render_recipe(path)
    data["tracks"][0]["gain_db"] = -6
    path.write_text(json.dumps(data))
    second = render_recipe(path)
    assert second != first and (first / "mix.wav").exists()
    receipt = json.loads((second / "verification.json").read_text())
    assert receipt["cache_hits"] == 1
    assert receipt["wav_peak"] < 0.061
    # Same path, new source content must invalidate both render and clip cache.
    sf.write(path.parent / "source.wav", np.zeros((SR, 2)), SR, subtype="FLOAT")
    third = render_recipe(path)
    assert third != second
    assert json.loads((third / "verification.json").read_text())["cache_hits"] == 0


def test_failed_render_never_replaces_review(project):
    path, data, _ = project
    render_recipe(path, publish=True)
    review = path.parent.parent / "review/Example.mp3"
    before = review.read_bytes()
    data["tracks"][0]["gain_db"] = 30
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="clips"):
        render_recipe(path, publish=True)
    assert review.read_bytes() == before


def test_corrupt_output_requires_force_and_cannot_be_published(project):
    path, _, _ = project
    result = render_recipe(path, publish=True)
    review = path.parent.parent / "review/Example.mp3"
    before = review.read_bytes()
    (result / "mix.mp3").write_bytes(b"broken")
    with pytest.raises(ValueError, match="changed"):
        render_recipe(path, publish=True)
    assert review.read_bytes() == before
    assert render_recipe(path, force=True, publish=True) == result
    assert review.read_bytes() == (result / "mix.mp3").read_bytes()
