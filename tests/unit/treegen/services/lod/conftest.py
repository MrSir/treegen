import pytest

from treegen.services.meshing.card_placer import AtlasCell, LeafCard
from treegen.services.skeleton.branch_skeleton import Branch


@pytest.fixture
def branches() -> tuple[Branch, ...]:
    return (
        Branch(0, 0, (0, 1), -1, 4.0, 0.3),
        Branch(1, 1, (2, 3), 0, 2.0, 0.1),
        Branch(2, 1, (4, 5), 0, 1.5, 0.08),
        Branch(3, 2, (6, 7), 1, 0.5, 0.02),
    )


@pytest.fixture
def leaf_cards() -> tuple[LeafCard, ...]:
    return tuple(
        LeafCard(branch_id, rank, (), (0.0, 0.0, 1.0), (), AtlasCell(0, 0))
        for branch_id, rank in ((1, 0.4), (3, 0.1), (2, 0.9), (3, 0.6), (1, 0.2))
    )
