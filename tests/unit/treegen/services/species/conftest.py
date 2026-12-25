import copy
import json
from pathlib import Path
from typing import Any

import pytest

from tests.constants import SPECIES_EXAMPLE_FILE_NAME, SPECIES_EXAMPLES_FOLDER
from treegen.services.species.species_parameter_reader import (
    SpeciesParameterReader,
)


@pytest.fixture(scope="session")
def example_species_path() -> Path:
    return Path(__file__).resolve().parents[5] / SPECIES_EXAMPLES_FOLDER / SPECIES_EXAMPLE_FILE_NAME


@pytest.fixture(scope="session")
def example_species_source(example_species_path: Path) -> dict[str, Any]:
    with open(example_species_path, encoding="utf-8") as species_file:
        data: dict[str, Any] = json.load(species_file)
    return data


@pytest.fixture
def species_data(example_species_source: dict[str, Any]) -> dict[str, Any]:
    return copy.deepcopy(example_species_source)


@pytest.fixture
def reader() -> SpeciesParameterReader:
    return SpeciesParameterReader()
