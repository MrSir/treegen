import pytest

from treegen.services.imaging.png_reader import PngImage
from treegen.services.imaging.side_by_side import SideBySideComposer, SideBySideError


def test_side_by_side_composer_compose_uses_default_gap() -> None:
    left = PngImage(1, 1, 3, (bytes([1, 2, 3]),))
    right = PngImage(1, 1, 3, (bytes([4, 5, 6]),))

    actual = SideBySideComposer().compose(left, right)

    assert PngImage(10, 1, 3, (bytes([1, 2, 3]) + bytes([255, 255, 255]) * 8 + bytes([4, 5, 6]),)) == actual


def test_side_by_side_composer_compose_drops_alpha_and_uses_custom_gap() -> None:
    left = PngImage(2, 2, 4, (bytes([1, 2, 3, 99, 4, 5, 6, 99]), bytes([7, 8, 9, 99, 10, 11, 12, 99])))
    right = PngImage(1, 2, 3, (bytes([20, 21, 22]), bytes([23, 24, 25])))

    actual = SideBySideComposer(gap=1, gap_colour=(0, 0, 9)).compose(left, right)

    expected = PngImage(
        4,
        2,
        3,
        (bytes([1, 2, 3, 4, 5, 6, 0, 0, 9, 20, 21, 22]), bytes([7, 8, 9, 10, 11, 12, 0, 0, 9, 23, 24, 25])),
    )
    assert expected == actual


def test_side_by_side_composer_compose_rejects_different_heights() -> None:
    left = PngImage(1, 1, 3, (bytes(3),))
    right = PngImage(1, 2, 3, (bytes(3), bytes(3)))

    with pytest.raises(SideBySideError, match="images have different heights: 1 and 2"):
        SideBySideComposer().compose(left, right)


@pytest.mark.parametrize(
    ("left_channels", "right_channels"),
    [(1, 3), (3, 1), (1, 1)],
)
def test_side_by_side_composer_compose_rejects_images_without_colour(left_channels: int, right_channels: int) -> None:
    left = PngImage(1, 1, left_channels, (bytes(left_channels),))
    right = PngImage(1, 1, right_channels, (bytes(right_channels),))

    with pytest.raises(SideBySideError, match="both images need colour channels"):
        SideBySideComposer().compose(left, right)
