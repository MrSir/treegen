import pytest

from treegen.services.imaging.bark_strip import BarkStripError, BarkStripSplicer, UvSpan
from treegen.services.imaging.capture_image import ComposedTexture


@pytest.mark.parametrize(
    ("start", "end"),
    [(0.0, 1.0), (0.25, 0.5)],
)
def test_uv_span_post_init_accepts_valid_span(start: float, end: float) -> None:
    span = UvSpan(start, end)

    assert (start, end) == (span.start, span.end)


@pytest.mark.parametrize(
    ("start", "end"),
    [(-0.1, 0.5), (0.5, 0.5), (0.6, 0.4), (0.5, 1.1)],
)
def test_uv_span_post_init_rejects_invalid_span(start: float, end: float) -> None:
    with pytest.raises(BarkStripError, match="must lie within 0..1 and not be empty"):
        UvSpan(start, end)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (UvSpan(0.0, 1.0), (bytes([15, 150]), bytes([35, 100]))),
        (UvSpan(0.5, 1.0), (bytes([15, 200]), bytes([35, 150]))),
        (UvSpan(0.0, 0.1), (bytes([15, 100]), bytes([35, 50]))),
    ],
)
def test_bark_strip_splicer_splice(source: UvSpan, expected: tuple[bytes, ...]) -> None:
    trunk = ComposedTexture(2, 1, (bytes([10, 20]), bytes([30, 40])))
    branch = ComposedTexture(2, 1, (bytes([100, 200]), bytes([50, 150])))

    assert ComposedTexture(2, 1, expected) == BarkStripSplicer().splice(trunk, branch, 0.5, source)


def test_bark_strip_splicer_splice_samples_every_channel() -> None:
    trunk = ComposedTexture(2, 2, (bytes([10, 0, 20, 100]), bytes([0, 0, 0, 0])))
    branch = ComposedTexture(2, 2, (bytes([100, 50, 200, 150]), bytes([0, 0, 0, 0])))

    actual = BarkStripSplicer().splice(trunk, branch, 0.5, UvSpan(0.0, 1.0))

    assert (bytes([15, 50, 150, 100]), bytes([0, 0, 0, 0])) == actual.rows


@pytest.mark.parametrize(
    ("branch_size", "branch_channels"),
    [(4, 1), (2, 3)],
)
def test_bark_strip_splicer_splice_rejects_different_textures(branch_size: int, branch_channels: int) -> None:
    trunk = ComposedTexture(2, 1, (bytes(2), bytes(2)))
    branch = ComposedTexture(branch_size, branch_channels, ())

    with pytest.raises(BarkStripError, match="textures differ"):
        BarkStripSplicer().splice(trunk, branch, 0.5, UvSpan(0.0, 1.0))


@pytest.mark.parametrize("strip_start", [0.0, 0.2, 0.8, 1.0])
def test_bark_strip_splicer_splice_rejects_strip_start_without_trunk_or_strip(strip_start: float) -> None:
    texture = ComposedTexture(2, 1, (bytes(2), bytes(2)))

    with pytest.raises(BarkStripError, match="leaves no trunk or no strip at 2px"):
        BarkStripSplicer().splice(texture, texture, strip_start, UvSpan(0.0, 1.0))
