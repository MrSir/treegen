from collections.abc import Sequence

from treegen.constants import RGB_CHANNELS, SIDE_BY_SIDE_GAP, SIDE_BY_SIDE_GAP_COLOUR
from treegen.services.imaging.png_reader import PngImage


class SideBySideError(ValueError):
    pass


class SideBySideComposer:
    def __init__(self, gap: int = SIDE_BY_SIDE_GAP, gap_colour: Sequence[int] = SIDE_BY_SIDE_GAP_COLOUR) -> None:
        self._gap = gap
        self._gap_colour = gap_colour

    def compose(self, left: PngImage, right: PngImage) -> PngImage:
        if left.height != right.height:
            raise SideBySideError(f"images have different heights: {left.height} and {right.height}")
        if min(left.channels, right.channels) < RGB_CHANNELS:
            raise SideBySideError("both images need colour channels")
        gap = bytes(self._gap_colour) * self._gap
        rows = tuple(
            self._rgb(left_row, left.channels) + gap + self._rgb(right_row, right.channels)
            for left_row, right_row in zip(left.rows, right.rows)
        )
        return PngImage(left.width + self._gap + right.width, left.height, RGB_CHANNELS, rows)

    @staticmethod
    def _rgb(row: bytes, channels: int) -> bytes:
        if channels == RGB_CHANNELS:
            return bytes(row)
        return bytes(value for index, value in enumerate(row) if index % channels < RGB_CHANNELS)
