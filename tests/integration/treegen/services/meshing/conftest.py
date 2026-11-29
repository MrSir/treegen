import pytest

from treegen.services.meshing.card_placer import AtlasCell, LeafCard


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
