from pathlib import Path

import pytest

from tests.constants import SPECIES_FOLDER_NAME
from treegen.services.species.species_folder import SpeciesFolder


@pytest.fixture
def species_folder(tmp_path: Path) -> SpeciesFolder:
    root = tmp_path / SPECIES_FOLDER_NAME
    root.mkdir()
    return SpeciesFolder(root)
