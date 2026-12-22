import pytest

from tests.constants import (
    SILHOUETTE_BACKGROUND,
    SILHOUETTE_BLACK,
    SILHOUETTE_COVERAGE_DEPTH,
    SILHOUETTE_INVALID_BACKGROUNDS,
    SILHOUETTE_INVALID_DEPTHS,
    SILHOUETTE_UNCOVERED_DEPTHS,
    SILHOUETTE_WHITE,
)
from treegen.services.imaging.capture_image import CaptureImage
from treegen.services.imaging.png_reader import PngImage
from treegen.services.imaging.silhouette_mask import SilhouetteMask, SilhouetteMaskError


def depth_image(width: int, *depths: float) -> CaptureImage:
    return CaptureImage(width, len(depths) // width, tuple((depth, 0.0, 0.0, 0.0) for depth in depths))


def test_mask_is_black_where_covered_and_white_elsewhere() -> None:
    mask = SilhouetteMask(SILHOUETTE_COVERAGE_DEPTH).mask(depth_image(2, 1.0, 100.0, 500.0, 99.9))

    assert PngImage(2, 2, 3, (SILHOUETTE_BLACK + SILHOUETTE_WHITE, SILHOUETTE_WHITE + SILHOUETTE_BLACK)) == mask


@pytest.mark.parametrize("depth", SILHOUETTE_UNCOVERED_DEPTHS)
def test_mask_leaves_a_depth_at_or_past_the_limit_uncovered(depth: float) -> None:
    assert (SILHOUETTE_WHITE,) == SilhouetteMask(SILHOUETTE_COVERAGE_DEPTH).mask(depth_image(1, depth)).rows


@pytest.mark.parametrize("coverage_max_depth", SILHOUETTE_INVALID_DEPTHS)
def test_a_coverage_depth_that_is_not_positive_is_rejected(coverage_max_depth: float) -> None:
    with pytest.raises(SilhouetteMaskError, match="coverage depth"):
        SilhouetteMask(coverage_max_depth)


@pytest.mark.parametrize(
    ("channels", "lit_row", "covered"),
    [(3, bytes((1, 2, 3, 4, 5, 6)), bytes((4, 5, 6))), (4, bytes((1, 2, 3, 9, 4, 5, 6, 9)), bytes((4, 5, 6)))],
)
def test_composite_keeps_covered_lit_pixels_over_the_background(channels: int, lit_row: bytes, covered: bytes) -> None:
    lit = PngImage(2, 1, channels, (lit_row,))

    image = SilhouetteMask(SILHOUETTE_COVERAGE_DEPTH).composite(lit, depth_image(2, 500.0, 1.0), SILHOUETTE_BACKGROUND)

    assert PngImage(2, 1, 3, (bytes(SILHOUETTE_BACKGROUND) + covered,)) == image


@pytest.mark.parametrize(("width", "height"), [(1, 1), (3, 1), (2, 2)])
def test_composite_rejects_a_lit_image_of_another_size(width: int, height: int) -> None:
    lit = PngImage(width, height, 3, (bytes(width * 3),) * height)

    with pytest.raises(SilhouetteMaskError, match="differ"):
        SilhouetteMask(SILHOUETTE_COVERAGE_DEPTH).composite(lit, depth_image(2, 1.0, 1.0), SILHOUETTE_BACKGROUND)


def test_composite_rejects_a_grey_lit_image() -> None:
    with pytest.raises(SilhouetteMaskError, match="colour channels"):
        SilhouetteMask(SILHOUETTE_COVERAGE_DEPTH).composite(
            PngImage(1, 1, 1, (bytes(1),)), depth_image(1, 1.0), SILHOUETTE_BACKGROUND
        )


@pytest.mark.parametrize("background", SILHOUETTE_INVALID_BACKGROUNDS)
def test_composite_rejects_a_background_that_is_not_an_rgb_colour(background: tuple[int, ...]) -> None:
    with pytest.raises(SilhouetteMaskError, match="RGB colour"):
        SilhouetteMask(SILHOUETTE_COVERAGE_DEPTH).composite(
            PngImage(1, 1, 3, (bytes(3),)), depth_image(1, 1.0), background
        )
