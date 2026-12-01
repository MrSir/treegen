import json
from pathlib import Path
from typing import Any

import pytest


@pytest.fixture
def example_species_data(example_species_path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(example_species_path.read_text(encoding="utf-8"))
    return data
