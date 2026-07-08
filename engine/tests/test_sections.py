"""Tests for section detection."""

import numpy as np

from studio_core.sections import foote_novelty


def _block_ssm(block: int = 10) -> np.ndarray:
    """Two internally-similar, mutually-dissimilar blocks → clear boundary."""
    feats = np.zeros((2, 2 * block))
    feats[0, :block] = 1.0   # first half in dimension 0
    feats[1, block:] = 1.0   # second half in dimension 1
    norm = feats / (np.linalg.norm(feats, axis=0, keepdims=True) + 1e-9)
    ssm = norm.T @ norm
    return (ssm + 1.0) / 2.0


def test_foote_novelty_peaks_at_block_boundary():
    block = 10
    ssm = _block_ssm(block)
    novelty = foote_novelty(ssm, half=4)
    peak_idx = int(np.argmax(novelty))
    # The boundary is at index `block`; peak should land within a few frames.
    assert abs(peak_idx - block) <= 2
    assert novelty.max() > 0.0


def test_foote_novelty_flat_for_uniform_ssm():
    ssm = np.ones((30, 30))
    novelty = foote_novelty(ssm, half=4)
    # A uniform matrix has no structural change → negligible novelty.
    assert novelty.max() == 0.0
