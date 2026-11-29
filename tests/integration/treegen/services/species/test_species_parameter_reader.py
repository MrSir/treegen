import json
from pathlib import Path
from typing import Any

import pytest

from tests.constants import INTEGRATION_EXAMPLE_SPECIES_NAME
from treegen.constants import DEFAULT_LOD_BUDGETS
from treegen.services.species.species_parameter_reader import SpeciesParameterError, SpeciesParameterReader
from treegen.services.species.species_parameters import (
    BranchLevelParameters,
    CrownEnvelope,
    HeightRange,
    LeafCardParameters,
    SpeciesParameters,
    TrunkParameters,
    UvScales,
)


def test_read_file_reads_example_species(example_species_path: Path) -> None:
    expected = SpeciesParameters(
        name=INTEGRATION_EXAMPLE_SPECIES_NAME,
        height=HeightRange(16.0, 22.0),
        trunk=TrunkParameters(radius=0.28, flare=1.6, taper=0.12),
        branch_levels=(
            BranchLevelParameters(12, 0.3, 55.0, 0.38, 0.45, 0.04, 137.5),
            BranchLevelParameters(6, 0.2, 45.0, 0.35, 0.55, 0.08, 120.0),
            BranchLevelParameters(4, 0.15, 40.0, 0.4, 0.6, 0.1, 90.0),
        ),
        crown=CrownEnvelope(((0.0, 0.0), (0.28, 0.0), (0.35, 0.75), (0.6, 1.0), (0.85, 0.7), (1.0, 0.25))),
        leaf_cards=LeafCardParameters(width=0.55, height=0.6, per_metre=12.0, tilt=40.0, atlas_grid=4),
        uv=UvScales(bark_around=2.0, bark_along=0.5, card=0.95),
        lod_budgets=DEFAULT_LOD_BUDGETS,
        card_area_budgets=(),
        spread_lod_drops=False,
    )

    assert expected == SpeciesParameterReader().read_file(example_species_path)


@pytest.mark.parametrize(
    ("section", "value", "message"),
    [
        ("branch_levels", [{}], "branch_levels[0].count: missing"),
        ("crown", {"profile": [[0.5, 0.0], [0.2, 1.0]]}, "crown.profile[1]: height fractions must not decrease"),
        ("lod_budgets", [12000, 6000, 3000], "lod_budgets: needs 4 to 4 entries, has 3"),
    ],
)
def test_read_file_names_the_invalid_field(
    section: str,
    value: Any,
    message: str,
    tmp_path: Path,
    example_species_path: Path,
) -> None:
    data = json.loads(example_species_path.read_text(encoding="utf-8"))
    data[section] = value
    species = tmp_path / "broken.json"
    species.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(SpeciesParameterError) as error:
        SpeciesParameterReader().read_file(species)

    assert message == str(error.value)
