from collections.abc import Sequence
from dataclasses import dataclass
from typing import TypeAlias, cast

from treegen.constants import FLAT_NORMAL_COLOUR, RGB_CHANNELS, RGBA_CHANNELS
from treegen.services.atlas.atlas_layout import AtlasLayout
from treegen.services.imaging.capture_image import CaptureDownsampler, CaptureImage, ComposedTexture, TextureRow
from treegen.services.imaging.colour_encoding import linear_to_srgb, to_byte
from treegen.services.imaging.tangent_normal_encoder import TangentNormalEncoder
from treegen.services.meshing.card_placer import AtlasCell

Colour: TypeAlias = tuple[float, ...]


@dataclass(frozen=True)
class CardSample:
    alpha: float
    colour: Colour | None
    normal: tuple[float, ...] | None

    @property
    def covered(self) -> bool:
        return self.alpha > 0.0


@dataclass(frozen=True)
class CardSamples:
    size: int
    samples: tuple[CardSample, ...]

    def at(self, x: int, y: int) -> CardSample:
        return self.samples[y * self.size + x]


@dataclass(frozen=True)
class CardAtlasTextures:
    colour: ComposedTexture
    normal: ComposedTexture
    edge_coverage: dict[AtlasCell, int]


class CoverageSampler:
    def __init__(self, downsampler: CaptureDownsampler, max_depth: float) -> None:
        self._downsampler = downsampler
        self._max_depth = max_depth

    def sample(self, base_colour: CaptureImage, normal: CaptureImage, depth: CaptureImage) -> CardSamples:
        size = self._downsampler.output_size(base_colour, normal, depth)
        samples: list[CardSample] = []
        for y in range(size):
            for x in range(size):
                indices = self._downsampler.block_indices(base_colour, x, y)
                covered = [index for index in indices if depth.pixels[index][0] < self._max_depth]
                samples.append(self._sample(base_colour, normal, covered, len(indices)))
        return CardSamples(size, tuple(samples))

    def _sample(
        self,
        base_colour: CaptureImage,
        normal: CaptureImage,
        covered: Sequence[int],
        total: int,
    ) -> CardSample:
        if not covered:
            return CardSample(0.0, None, None)
        return CardSample(
            alpha=len(covered) / total,
            colour=self._downsampler.mean(base_colour, covered, RGB_CHANNELS),
            normal=tuple(sum(normal.pixels[index][channel] for index in covered) for channel in range(RGB_CHANNELS)),
        )


class CellFillColours:
    def __init__(self, layout: AtlasLayout) -> None:
        self._layout = layout

    def compute(self, card_samples: CardSamples) -> dict[AtlasCell, Colour]:
        sums: dict[AtlasCell, list[float]] = {cell: [0.0, 0.0, 0.0, 0] for cell in self._layout.cells()}
        for y in range(card_samples.size):
            for x in range(card_samples.size):
                sample = card_samples.at(x, y)
                if not sample.covered:
                    continue
                total = sums[self._layout.cell_at(x, y, card_samples.size)]
                for channel in range(RGB_CHANNELS):
                    total[channel] += cast(Colour, sample.colour)[channel]
                total[RGB_CHANNELS] += 1
        return {cell: self._mean(total) for cell, total in sums.items()}

    @staticmethod
    def _mean(total: list[float]) -> Colour:
        count = max(1, total[RGB_CHANNELS])
        return tuple(total[channel] / count for channel in range(RGB_CHANNELS))


class CellEdgeCoverage:
    def __init__(self, layout: AtlasLayout) -> None:
        self._layout = layout

    def count(self, card_samples: CardSamples) -> dict[AtlasCell, int]:
        cell_pixels = card_samples.size // self._layout.grid
        counts = dict.fromkeys(self._layout.cells(), 0)
        for y in range(card_samples.size):
            for x in range(card_samples.size):
                if self._on_edge(x, y, cell_pixels) and card_samples.at(x, y).covered:
                    counts[self._layout.cell_at(x, y, card_samples.size)] += 1
        return counts

    @staticmethod
    def _on_edge(x: int, y: int, cell_pixels: int) -> bool:
        return x % cell_pixels in (0, cell_pixels - 1) or y % cell_pixels in (0, cell_pixels - 1)


class CardAtlasComposer:
    def __init__(self, layout: AtlasLayout, sampler: CoverageSampler, normal_encoder: TangentNormalEncoder) -> None:
        self._layout = layout
        self._sampler = sampler
        self._normal_encoder = normal_encoder

    def compose(self, base_colour: CaptureImage, normal: CaptureImage, depth: CaptureImage) -> CardAtlasTextures:
        card_samples = self._sampler.sample(base_colour, normal, depth)
        fills = CellFillColours(self._layout).compute(card_samples)
        colour_rows: list[TextureRow] = []
        normal_rows: list[TextureRow] = []
        for y in range(card_samples.size):
            colour_row = bytearray()
            normal_row = bytearray()
            for x in range(card_samples.size):
                sample = card_samples.at(x, y)
                colour = (
                    cast(Colour, sample.colour)
                    if sample.covered
                    else fills[self._layout.cell_at(x, y, card_samples.size)]
                )
                colour_row.extend(to_byte(linear_to_srgb(value)) for value in colour)
                colour_row.append(to_byte(sample.alpha))
                normal_row.extend(to_byte(value) for value in self._encoded_normal(sample))
            colour_rows.append(colour_row)
            normal_rows.append(normal_row)
        return CardAtlasTextures(
            colour=ComposedTexture(card_samples.size, RGBA_CHANNELS, tuple(colour_rows)),
            normal=ComposedTexture(card_samples.size, RGB_CHANNELS, tuple(normal_rows)),
            edge_coverage=CellEdgeCoverage(self._layout).count(card_samples),
        )

    def _encoded_normal(self, sample: CardSample) -> Sequence[float]:
        if not sample.covered:
            return FLAT_NORMAL_COLOUR[:RGB_CHANNELS]
        return self._normal_encoder.encode(cast("tuple[float, ...]", sample.normal))
