from pathlib import Path

import pytest

from tests.constants import (
    GENERATION_SEED,
    INTEGRATION_RENDERS_FOLDER,
    INTEGRATION_ROUND_SHEET_VIEW,
    INTEGRATION_UNMATCHED_VIEW,
    SPECIES_EXAMPLE_FILE_NAME,
    SPECIES_EXAMPLES_FOLDER,
    SPECIES_FOLDER_NAME,
)
from treegen.constants import PNG_FILE_EXTENSION
from treegen.services.generation.tree_generator import TreeGeneration, create_tree_generator
from treegen.services.imaging.png_reader import PngImage
from treegen.services.imaging.png_writer import PngWriter
from treegen.services.species.species_folder import SpeciesFolder
from treegen.services.species.species_parameter_reader import SpeciesParameterReader
from treegen.services.species.species_parameters import SpeciesParameters


@pytest.fixture(scope="session")
def example_species_path() -> Path:
    return Path(__file__).resolve().parents[3] / SPECIES_EXAMPLES_FOLDER / SPECIES_EXAMPLE_FILE_NAME


@pytest.fixture(scope="session")
def example_parameters(example_species_path: Path) -> SpeciesParameters:
    return SpeciesParameterReader().read_file(example_species_path)


@pytest.fixture(scope="session")
def example_generation(example_parameters: SpeciesParameters) -> TreeGeneration:
    return create_tree_generator().generate(example_parameters, GENERATION_SEED)


@pytest.fixture
def species_folder(tmp_path: Path, example_species_path: Path) -> SpeciesFolder:
    folder = SpeciesFolder(tmp_path / SPECIES_FOLDER_NAME)
    folder.root.mkdir()
    folder.parameters_path.write_text(example_species_path.read_text(encoding="utf-8"), encoding="utf-8")
    return folder


@pytest.fixture
def round_sheet_renders(species_folder: SpeciesFolder) -> Path:
    writer = PngWriter()
    species_folder.reference_folder.mkdir()
    writer.write(
        species_folder.reference_render_path(INTEGRATION_ROUND_SHEET_VIEW),
        2,
        1,
        3,
        [bytes([10, 20, 30, 40, 50, 60])],
    )
    renders = species_folder.root.parent / INTEGRATION_RENDERS_FOLDER
    renders.mkdir()
    writer.write(renders / f"{INTEGRATION_ROUND_SHEET_VIEW}{PNG_FILE_EXTENSION}", 1, 1, 4, [bytes([70, 80, 90, 255])])
    writer.write(renders / f"{INTEGRATION_UNMATCHED_VIEW}{PNG_FILE_EXTENSION}", 1, 1, 3, [bytes([1, 2, 3])])
    return renders


@pytest.fixture
def expected_round_sheet() -> PngImage:
    return PngImage(11, 1, 3, (bytes([10, 20, 30, 40, 50, 60, *([255] * 24), 70, 80, 90]),))
