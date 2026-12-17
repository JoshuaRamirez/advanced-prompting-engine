"""Axis confidence is measured from each axis's neutral point, not from 0.5."""

import numpy as np

from advanced_prompting_engine import read_lean
from advanced_prompting_engine.math.semantic import GeometricBridge


def test_neutral_centre_is_the_idf_weighted_vocabulary_mean():
    proj = np.array([[0.2, 0.9], [0.6, 0.5], [1.0, 0.1]])
    idf = np.array([1.0, 2.0, 1.0])
    centre = GeometricBridge._neutral_axis_centre(proj, idf)
    assert np.allclose(centre, [0.6, 0.5])


def test_neutral_centre_falls_back_to_half_without_weights():
    centre = GeometricBridge._neutral_axis_centre(np.ones((2, 3)), np.zeros(2))
    assert np.allclose(centre, [0.5, 0.5, 0.5])


def test_loaded_axes_have_their_own_neutral_points():
    bridge = GeometricBridge()
    bridge.load()
    assert bridge._axis_centre is not None
    assert bridge._axis_centre.shape == (24,)
    # The shipped vocabulary sits off 0.5 on most axes, by different amounts.
    assert np.abs(bridge._axis_centre - 0.5).max() > 0.1


def test_methodology_is_placed_for_a_plain_request_about_a_failed_release():
    # Before 0.26.0 methodology's confidence was measured from 0.5, where its
    # vocabulary nearly sits, so this request left it unplaced.
    reading = read_lean("Check the build log and tell me why the release failed.")
    methodology = reading["raw"]["faces"]["methodology"]
    assert methodology["confidence"] is not None
