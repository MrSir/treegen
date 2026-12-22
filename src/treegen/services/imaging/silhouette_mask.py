import math
from collections.abc import Sequence

from treegen.constants import BYTE_MAX, RGB_CHANNELS
from treegen.services.imaging.capture_image import CaptureImage
from treegen.services.imaging.png_reader import PngImage


class SilhouetteMaskError(ValueError):
    pass


class SilhouetteMask:
    def __init__(self, coverage_max_depth: float) -> None:
        if not math.isfinite(coverage_max_depth) or coverage_max_depth <= 0.0:
            raise SilhouetteMaskError(f"coverage depth {coverage_max_depth} is not a positive number")
        self._coverage_max_depth = coverage_max_depth

    def mask(self, depth: CaptureImage) -> PngImage:
        covered = bytes(RGB_CHANNELS)
        background = bytes((BYTE_MAX,) * RGB_CHANNELS)
        rows = tuple(
            b"".join(covered if self._covers(pixel[0]) else background for pixel in self._depth_row(depth, y))
            for y in range(depth.height)
        )
        return PngImage(depth.width, depth.height, RGB_CHANNELS, rows)

    def composite(self, lit: PngImage, depth: CaptureImage, background: Sequence[int]) -> PngImage:
        if (lit.width, lit.height) != (depth.width, depth.height):
            raise SilhouetteMaskError(
                f"lit image {lit.width} x {lit.height} and depth {depth.width} x {depth.height} differ",
            )
        if lit.channels < RGB_CHANNELS:
            raise SilhouetteMaskError("the lit image needs colour channels")
        if len(background) != RGB_CHANNELS or any(not 0 <= value <= BYTE_MAX for value in background):
            raise SilhouetteMaskError(f"background {tuple(background)} is not an RGB colour")
        rows = tuple(self._composite_row(lit, depth, y, bytes(background)) for y in range(depth.height))
        return PngImage(depth.width, depth.height, RGB_CHANNELS, rows)

    def _composite_row(self, lit: PngImage, depth: CaptureImage, y: int, background: bytes) -> bytes:
        row = bytearray(background * depth.width)
        for x, pixel in enumerate(self._depth_row(depth, y)):
            if self._covers(pixel[0]):
                start = x * lit.channels
                row[x * RGB_CHANNELS : (x + 1) * RGB_CHANNELS] = lit.rows[y][start : start + RGB_CHANNELS]
        return bytes(row)

    def _covers(self, depth: float) -> bool:
        return depth < self._coverage_max_depth

    @staticmethod
    def _depth_row(depth: CaptureImage, y: int) -> tuple[tuple[float, ...], ...]:
        return depth.pixels[y * depth.width : (y + 1) * depth.width]
