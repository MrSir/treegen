from collections.abc import Sequence
from dataclasses import dataclass
from typing import TypeAlias

Pixel: TypeAlias = tuple[float, ...]
TextureRow: TypeAlias = bytes | bytearray


class CaptureImageError(ValueError):
    pass


@dataclass(frozen=True)
class CaptureImage:
    width: int
    height: int
    pixels: tuple[Pixel, ...]

    def __post_init__(self) -> None:
        if len(self.pixels) != self.width * self.height:
            raise CaptureImageError(f"{len(self.pixels)} pixels do not fill {self.width} x {self.height}")


@dataclass(frozen=True)
class ComposedTexture:
    size: int
    channels: int
    rows: tuple[TextureRow, ...]


class CaptureDownsampler:
    def __init__(self, factor: int) -> None:
        if factor < 1:
            raise CaptureImageError(f"supersample factor {factor} is below 1")
        self._factor = factor

    @property
    def factor(self) -> int:
        return self._factor

    def output_size(self, *images: CaptureImage) -> int:
        first = images[0]
        if first.width != first.height or first.width % self._factor:
            raise CaptureImageError(
                f"capture {first.width} x {first.height} is not square or not a multiple of {self._factor}",
            )
        if any((image.width, image.height) != (first.width, first.height) for image in images):
            raise CaptureImageError("captures have different sizes")
        return first.width // self._factor

    def block_indices(self, image: CaptureImage, x: int, y: int) -> list[int]:
        left = x * self._factor
        top = y * self._factor
        return [
            (top + row) * image.width + left + column for row in range(self._factor) for column in range(self._factor)
        ]

    @staticmethod
    def mean(image: CaptureImage, indices: Sequence[int], channels: int) -> tuple[float, ...]:
        pixels = [image.pixels[index] for index in indices]
        return tuple(sum(pixel[channel] for pixel in pixels) / len(pixels) for channel in range(channels))
