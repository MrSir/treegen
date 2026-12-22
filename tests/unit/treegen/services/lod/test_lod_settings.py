import pytest
import pytest_mock

from tests.constants import LOD_REFERENCE_RADIUS
from treegen.constants import TRUNK_LEVEL
from treegen.services.lod.lod_settings import LodSettings, TubeResolution, default_lod_settings
from treegen.services.skeleton.branch_skeleton import Branch


def test_default_lod_settings_builds_one_setting_per_lod() -> None:
    assert (
        LodSettings(0, 10, 1.5, 1.0),
        LodSettings(1, 7, 0.75, 0.7),
        LodSettings(2, 5, 0.4, 0.5),
        LodSettings(3, 4, 0.2, 0.35),
    ) == default_lod_settings()


@pytest.mark.parametrize(
    ("radius", "expected"),
    [(1.0, 10), (0.25, 5), (4.0, 10), (0.01, 3), (0.0, 3), (-1.0, 3)],
)
def test_ring_segments_scales_with_radius(radius: float, expected: int) -> None:
    resolution = TubeResolution(LodSettings(0, 10, 1.5, 1.0), LOD_REFERENCE_RADIUS)

    assert expected == resolution.ring_segments(radius)


@pytest.mark.parametrize(("length", "expected"), [(0.0, 1), (2.0, 3), (2.1, 4)])
def test_spans_scales_with_length(length: float, expected: int) -> None:
    resolution = TubeResolution(LodSettings(0, 10, 1.5, 1.0), LOD_REFERENCE_RADIUS)

    assert expected == resolution.spans(length)


def test_triangles_multiplies_rings_and_spans(mocker: pytest_mock.MockerFixture) -> None:
    ring_segments = mocker.patch(
        "treegen.services.lod.lod_settings.TubeResolution.ring_segments",
        return_value=5,
    )
    spans = mocker.patch("treegen.services.lod.lod_settings.TubeResolution.spans", return_value=3)
    resolution = TubeResolution(LodSettings(0, 10, 1.5, 1.0), LOD_REFERENCE_RADIUS)

    assert 30 == resolution.triangles(Branch(1, 1, (0, 1), 0, 2.0, 0.1))
    ring_segments.assert_called_once_with(0.1)
    spans.assert_called_once_with(2.0, 1)


def test_triangles_is_zero_for_degenerate_branch(mocker: pytest_mock.MockerFixture) -> None:
    ring_segments = mocker.patch("treegen.services.lod.lod_settings.TubeResolution.ring_segments")
    spans = mocker.patch("treegen.services.lod.lod_settings.TubeResolution.spans")
    resolution = TubeResolution(LodSettings(0, 10, 1.5, 1.0), LOD_REFERENCE_RADIUS)

    assert 0 == resolution.triangles(Branch(1, 1, (0,), 0, 0.0, 0.1))
    ring_segments.assert_not_called()
    spans.assert_not_called()


@pytest.mark.parametrize(
    ("trunk_density", "level", "expected"),
    [
        (6.0, TRUNK_LEVEL, 12),
        (0.1, TRUNK_LEVEL, 1),
        (20.0, TRUNK_LEVEL, 40),
        (6.0, 1, 3),
        (6.0, None, 3),
        (None, TRUNK_LEVEL, 3),
    ],
)
def test_spans_uses_the_trunk_density_for_the_trunk_only(
    trunk_density: float | None,
    level: int | None,
    expected: int,
) -> None:
    resolution = TubeResolution(LodSettings(0, 10, 1.5, 1.0), LOD_REFERENCE_RADIUS, trunk_density)

    assert expected == resolution.spans(2.0, level)
