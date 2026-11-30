import pytest

from treegen.services.meshing.card_placer import AtlasCell, LeafCard
from treegen.services.species.species_parameters import LeafCardParameters, UvScales


@pytest.fixture
def leaf_card() -> LeafCard:
    return LeafCard(
        branch_id=7,
        rank=0.25,
        corners=((0.0, 0.0, 0.0), (2.0, 0.0, 0.0), (2.0, 0.0, 2.0), (0.0, 0.0, 2.0)),
        normal=(0.0, -1.0, 0.0),
        uvs=((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)),
        cell=AtlasCell(1, 2),
    )


@pytest.fixture
def uv_scales() -> UvScales:
    return UvScales(bark_around=1.0, bark_along=0.5, card=0.5, card_width=0.25)


@pytest.fixture
def leaf_card_parameters() -> LeafCardParameters:
    return LeafCardParameters(width=0.5, height=0.4, per_metre=10.0, tilt=90.0, atlas_grid=4)
