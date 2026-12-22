from dataclasses import dataclass
from pathlib import Path

from treegen.constants import PNG_FILE_EXTENSION, SILHOUETTE_COVERED_BELOW, SILHOUETTE_MASK_SUFFIX
from treegen.services.imaging.png_reader import PngImage, PngReader
from treegen.services.species.species_folder import SpeciesFolder


class SilhouetteScoreError(ValueError):
    pass


@dataclass(frozen=True)
class SilhouetteScore:
    view: str
    iou: float


class SilhouetteScorer:
    def __init__(self, reader: PngReader) -> None:
        self._reader = reader
        self._covered = bytes(value < SILHOUETTE_COVERED_BELOW for value in range(256))

    def score(self, folder: SpeciesFolder, renders: Path) -> list[SilhouetteScore]:
        mask_ending = f"{SILHOUETTE_MASK_SUFFIX}{PNG_FILE_EXTENSION}"
        references = sorted(folder.reference_folder.glob(f"*{mask_ending}"))
        if not references:
            raise SilhouetteScoreError(f"no *{mask_ending} in {folder.reference_folder}")
        return [
            SilhouetteScore(
                reference.name.removesuffix(mask_ending), self.score_pair(reference, renders / reference.name)
            )
            for reference in references
        ]

    def score_pair(self, reference: Path, render: Path) -> float:
        if not render.is_file():
            raise SilhouetteScoreError(f"no render mask {render} for {reference}")
        first = self._reader.read(reference)
        second = self._reader.read(render)
        if (first.width, first.height) != (second.width, second.height):
            raise SilhouetteScoreError(
                f"{reference} is {first.width} x {first.height} but {render} is {second.width} x {second.height}",
            )
        intersection, union = self._overlap(first, second)
        if not union:
            raise SilhouetteScoreError(f"both masks are empty: {reference} and {render}")
        return intersection / union

    def _overlap(self, first: PngImage, second: PngImage) -> tuple[int, int]:
        intersection = 0
        union = 0
        for first_row, second_row in zip(first.rows, second.rows):
            left = self._coverage(first_row, first.channels)
            right = self._coverage(second_row, second.channels)
            intersection += (left & right).bit_count()
            union += (left | right).bit_count()
        return intersection, union

    def _coverage(self, row: bytes, channels: int) -> int:
        return int.from_bytes(row[::channels].translate(self._covered), "big")


def create_silhouette_scorer() -> SilhouetteScorer:
    return SilhouetteScorer(PngReader())
