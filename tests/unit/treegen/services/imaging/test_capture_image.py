import pytest

from treegen.services.imaging.capture_image import CaptureDownsampler, CaptureImage, CaptureImageError


def test_capture_image_post_init_accepts_matching_pixels() -> None:
    image = CaptureImage(2, 1, ((0.0,), (1.0,)))

    assert ((0.0,), (1.0,)) == image.pixels


@pytest.mark.parametrize(
    ("width", "height"),
    [(2, 2), (1, 1), (3, 1)],
)
def test_capture_image_post_init_rejects_mismatched_pixels(width: int, height: int) -> None:
    with pytest.raises(CaptureImageError, match=f"2 pixels do not fill {width} x {height}"):
        CaptureImage(width, height, ((0.0,), (1.0,)))


@pytest.mark.parametrize("factor", [0, -1])
def test_capture_downsampler_init_rejects_factor_below_one(factor: int) -> None:
    with pytest.raises(CaptureImageError, match=f"supersample factor {factor} is below 1"):
        CaptureDownsampler(factor)


@pytest.mark.parametrize("factor", [1, 4])
def test_capture_downsampler_factor(factor: int) -> None:
    assert factor == CaptureDownsampler(factor).factor


def test_capture_downsampler_output_size() -> None:
    images = [CaptureImage(4, 4, ((0.0,),) * 16) for _ in range(3)]

    assert 2 == CaptureDownsampler(2).output_size(*images)


@pytest.mark.parametrize(
    ("width", "height"),
    [(4, 2), (3, 3)],
)
def test_capture_downsampler_output_size_rejects_bad_first_capture(width: int, height: int) -> None:
    image = CaptureImage(width, height, ((0.0,),) * (width * height))

    with pytest.raises(CaptureImageError, match="is not square or not a multiple of 2"):
        CaptureDownsampler(2).output_size(image)


def test_capture_downsampler_output_size_rejects_different_sizes() -> None:
    first = CaptureImage(4, 4, ((0.0,),) * 16)
    second = CaptureImage(2, 2, ((0.0,),) * 4)

    with pytest.raises(CaptureImageError, match="captures have different sizes"):
        CaptureDownsampler(2).output_size(first, second)


@pytest.mark.parametrize(
    ("x", "y", "expected"),
    [(0, 0, [0, 1, 4, 5]), (1, 0, [2, 3, 6, 7]), (1, 1, [10, 11, 14, 15])],
)
def test_capture_downsampler_block_indices(x: int, y: int, expected: list[int]) -> None:
    image = CaptureImage(4, 4, ((0.0,),) * 16)

    assert expected == CaptureDownsampler(2).block_indices(image, x, y)


@pytest.mark.parametrize(
    ("channels", "expected"),
    [(1, (0.5,)), (3, (0.5, 0.25, 2.0))],
)
def test_capture_downsampler_mean(channels: int, expected: tuple[float, ...]) -> None:
    image = CaptureImage(3, 1, ((0.0, 0.5, 1.0), (1.0, 0.0, 3.0), (9.0, 9.0, 9.0)))

    assert pytest.approx(expected) == CaptureDownsampler.mean(image, [0, 1], channels)
