"""Versioned, strict remix recipes. All time values are seconds."""

from __future__ import annotations

from typing import Annotated, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

Nonnegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]
Finite = Annotated[float, Field(allow_inf_nan=False)]


def filename(value: str) -> str:
    if (
        not value
        or value in {".", ".."}
        or any(c in value for c in '/\\:*?"<>|')
        or any(ord(c) < 32 for c in value)
    ):
        raise ValueError(f"Expected a plain filename: {value!r}")
    return value


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Preroll(Strict):
    source_start: Nonnegative
    seconds: Positive


class EntryReference(Strict):
    source: str
    start: Nonnegative = 0
    exact_seconds: Positive
    crossfade_seconds: Positive = 0.05


class Clip(Strict):
    source: str
    at: Nonnegative = 0
    # Absolute source positions mapped to relative output times before speed changes.
    anchors: list[tuple[Nonnegative, Nonnegative]] = Field(min_length=2)
    speed: str | None = None
    preserve_entry_seconds: Nonnegative = 0
    preroll: Preroll | None = None
    filters: str = ""
    gain: Nonnegative = 1
    normalize_rms: Positive | None = None
    fade_in: Nonnegative = 0
    fade_out: Nonnegative = 0
    reverse: bool = False
    entry_reference: EntryReference | None = None
    note: str = ""

    @model_validator(mode="after")
    def coherent(self):
        a = np.array(self.anchors)
        if a[0, 1] != 0 or not np.all(np.diff(a, axis=0) > 0):
            raise ValueError("Anchors must increase in both axes and begin at target time zero")
        if self.preserve_entry_seconds >= a[-1, 1]:
            raise ValueError("Protected entry must be shorter than the clip")
        if self.preroll and (
            self.preroll.source_start >= a[0, 0] or self.preroll.seconds > self.at
        ):
            raise ValueError("Preroll must precede the source and fit before the timeline entrance")
        if self.entry_reference:
            r = self.entry_reference
            if r.exact_seconds + r.crossfade_seconds > self.preserve_entry_seconds + 1e-9:
                raise ValueError(
                    "Entry reference including its crossfade must fit the protected entry"
                )
            if self.preroll or self.reverse:
                raise ValueError("Entry reference cannot be combined with preroll or reverse")
        return self


class Track(Strict):
    name: str
    gain_db: Finite = 0
    clips: list[Clip] = Field(min_length=1)

    @model_validator(mode="after")
    def safe_name(self):
        filename(self.name)
        return self


class Recipe(Strict):
    version: Literal[1] = 1
    name: str
    base_dir: str = ".."
    review_name: str
    sample_rate: Literal[44100, 48000] = 44100
    duration: Positive
    speeds: dict[str, Positive] = Field(default_factory=dict)
    tracks: list[Track] = Field(min_length=1)
    notes: list[str] = Field(default_factory=list)
    source_urls: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def coherent(self):
        filename(self.name)
        filename(self.review_name)
        if not self.review_name.lower().endswith(".mp3"):
            raise ValueError("Review filename must end in .mp3")
        names = [t.name for t in self.tracks]
        if len(set(names)) != len(names):
            raise ValueError("Track names must be unique")
        for track in self.tracks:
            for clip in track.clips:
                if clip.speed and clip.speed not in self.speeds:
                    raise ValueError(f"Unknown speed control: {clip.speed}")
                mapping, start = timing(clip, self.speeds)
                length = mapping[-1][1]
                if start + length > self.duration + 1 / self.sample_rate:
                    raise ValueError(f"{track.name}: clip exceeds the mix duration")
                if clip.fade_in + clip.fade_out > length:
                    raise ValueError(f"{track.name}: fades overlap; shorten the fades")
        return self


def timing(clip: Clip, speeds: dict[str, float]) -> tuple[list[tuple[float, float]], float]:
    speed = speeds[clip.speed] if clip.speed else 1.0
    anchors = list(clip.anchors)
    hold = clip.preserve_entry_seconds
    if hold and not any(t == hold for _, t in anchors):
        source = float(np.interp(hold, [t for _, t in anchors], [s for s, _ in anchors]))
        anchors.append((source, hold))
        anchors.sort()
    anchors = [(s, t if t <= hold else hold + (t - hold) / speed) for s, t in anchors]
    start = clip.at
    if clip.preroll:
        p = clip.preroll
        anchors = [(p.source_start, 0)] + [(s, t + p.seconds) for s, t in anchors]
        start -= p.seconds
    return anchors, start
