from pathlib import Path

from treegen.constants import PNG_FILE_EXTENSION
from treegen.services.imaging.png_reader import PngReader
from treegen.services.imaging.png_writer import PngWriter
from treegen.services.imaging.side_by_side import SideBySideComposer
from treegen.services.species.species_folder import SpeciesFolder


class RoundSheetBuilder:
    def __init__(self, reader: PngReader, composer: SideBySideComposer, writer: PngWriter) -> None:
        self._reader = reader
        self._composer = composer
        self._writer = writer

    def build(self, folder: SpeciesFolder, renders: Path, output: Path) -> list[Path]:
        output.mkdir(parents=True, exist_ok=True)
        written = []
        for render in sorted(renders.glob(f"*{PNG_FILE_EXTENSION}")):
            reference = folder.reference_render_path(render.stem)
            if not reference.is_file():
                continue
            sheet = self._composer.compose(self._reader.read(reference), self._reader.read(render))
            target = output / render.name
            self._writer.write(target, sheet.width, sheet.height, sheet.channels, sheet.rows)
            written.append(target)
        return written


def create_round_sheet_builder() -> RoundSheetBuilder:
    return RoundSheetBuilder(PngReader(), SideBySideComposer(), PngWriter())
