"""Tests for optimal multi-pass separation orchestration."""

from unittest.mock import MagicMock, patch

from studio_core.separate_pipeline import separate_optimal
from studio_core.separation_models import COARSE_4STEM, VOCAL_2WAY


def test_separate_optimal_calls_coarse_then_kim_fine():
    manifest = MagicMock()
    with (
        patch("studio_core.separate_pipeline.separate", return_value=manifest) as coarse,
        patch("studio_core.separate_pipeline.separate_fine", return_value=manifest) as fine,
    ):
        result = separate_optimal("src_abc", force=True)

    coarse.assert_called_once_with("src_abc", force=True, model_name=COARSE_4STEM)
    fine.assert_called_once_with(
        "src_abc",
        stem="other",
        mode="vocals",
        model_name=VOCAL_2WAY,
        force=True,
    )
    assert result is manifest
