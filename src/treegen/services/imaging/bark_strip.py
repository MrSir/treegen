import math
from dataclasses import dataclass

from treegen.services.imaging.capture_image import ComposedTexture


class BarkStripError(ValueError):
    pass


@dataclass(frozen=True)
class UvSpan:
    start: float
    end: float

    def __post_init__(self) -> None:
        if not 0.0 <= self.start < self.end <= 1.0:
            raise BarkStripError(f"U span {self.start}..{self.end} must lie within 0..1 and not be empty")


class BarkStripSplicer:
    def splice(
        self,
        trunk: ComposedTexture,
        branch: ComposedTexture,
        strip_start: float,
        source: UvSpan,
    ) -> ComposedTexture:
        self._check(trunk, branch, strip_start)
        split = round(trunk.size * strip_start)
        rows = tuple(
            bytes(self._trunk_row(trunk, y, split) + self._strip_row(branch, y, trunk.size - split, source))
            for y in range(trunk.size)
        )
        return ComposedTexture(trunk.size, trunk.channels, rows)

    @staticmethod
    def _check(trunk: ComposedTexture, branch: ComposedTexture, strip_start: float) -> None:
        if (trunk.size, trunk.channels) != (branch.size, branch.channels):
            raise BarkStripError(
                f"trunk {trunk.size}px x{trunk.channels} and branch {branch.size}px x{branch.channels} textures differ",
            )
        split = round(trunk.size * strip_start)
        if not 0 < split < trunk.size:
            raise BarkStripError(f"strip start {strip_start} leaves no trunk or no strip at {trunk.size}px")

    def _trunk_row(self, texture: ComposedTexture, y: int, width: int) -> list[int]:
        return [
            value
            for x in range(width)
            for value in self._sample(texture, y, (x + 0.5) * texture.size / width - 0.5, wrap=True)
        ]

    def _strip_row(self, texture: ComposedTexture, y: int, width: int, source: UvSpan) -> list[int]:
        return [
            value
            for x in range(width)
            for value in self._sample(
                texture,
                y,
                (source.start + (source.end - source.start) * (x + 0.5) / width) * texture.size - 0.5,
                wrap=False,
            )
        ]

    @staticmethod
    def _sample(texture: ComposedTexture, y: int, position: float, wrap: bool) -> list[int]:
        left = math.floor(position)
        fraction = position - left
        row = texture.rows[y]
        size = texture.size
        first = left % size if wrap else min(max(left, 0), size - 1)
        second = (left + 1) % size if wrap else min(max(left + 1, 0), size - 1)
        return [
            round(
                row[first * texture.channels + channel] * (1.0 - fraction)
                + row[second * texture.channels + channel] * fraction,
            )
            for channel in range(texture.channels)
        ]
