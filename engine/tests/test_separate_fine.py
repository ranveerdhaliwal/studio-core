"""Tests for fine-pass stem label mapping and model constants."""

from studio_core.separate_fine import _map_fine_stem
from studio_core.separation_models import COARSE_4STEM, FULL_6STEM, VOCAL_2WAY


def test_model_constants():
    assert COARSE_4STEM == "htdemucs_ft.yaml"
    assert VOCAL_2WAY == "Kim_Vocal_2.onnx"
    assert FULL_6STEM == "htdemucs_6s.yaml"


def test_kim_instrumental_not_classified_as_vocals():
    label = _map_fine_stem(
        "track_(Instrumental)_Kim_Vocal_2",
        parent="other",
        mode="vocals",
    )
    assert label == "other_instrumental"


def test_kim_vocals_on_other_is_backing():
    label = _map_fine_stem(
        "track_(Vocals)_Kim_Vocal_2",
        parent="other",
        mode="vocals",
    )
    assert label == "backing_vocals"


def test_demucs_other_on_other_is_instrumental():
    label = _map_fine_stem(
        "track_(Other)_htdemucs_ft",
        parent="other",
        mode="vocals",
    )
    assert label == "other_instrumental"


def test_6stem_maps_guitar_piano():
    assert _map_fine_stem("mix_(Guitar)_htdemucs_6s", parent=None, mode="6stem") == "guitar"
    assert _map_fine_stem("mix_(Piano)_htdemucs_6s", parent=None, mode="6stem") == "piano"
