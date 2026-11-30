import pytest

from treegen.services.lod.lod_settings import LodSettings
from treegen.services.meshing.card_placer import AtlasCell, LeafCard
from treegen.services.skeleton.branch_skeleton import BranchSkeleton, SkeletonNode


@pytest.fixture
def lod_skeleton() -> BranchSkeleton:
    return BranchSkeleton(
        (
            SkeletonNode((0.0, 0.0, 0.0), 0.5, -1, 0, 0.0),
            SkeletonNode((0.0, 0.0, 1.0), 0.5, 0, 0, 1.0),
            SkeletonNode((0.0, 0.0, 2.0), 0.5, 1, 0, 2.0),
            SkeletonNode((0.0, 0.0, 1.0), 0.5, 1, 1, 1.0),
            SkeletonNode((1.0, 0.0, 1.0), 0.5, 3, 1, 2.0),
            SkeletonNode((0.0, 0.0, 2.0), 0.125, 2, 1, 2.0),
            SkeletonNode((0.0, 1.0, 2.0), 0.125, 5, 1, 3.0),
        ),
    )


@pytest.fixture
def lod_cards() -> tuple[LeafCard, ...]:
    return tuple(
        LeafCard(branch_id, rank, (), (0.0, 0.0, 1.0), (), AtlasCell(0, 0))
        for branch_id, rank in ((3, 0.3), (5, 0.2), (3, 0.1))
    )


@pytest.fixture
def lod_settings() -> tuple[LodSettings, ...]:
    return (LodSettings(0, 4, 1.0, 1.0), LodSettings(1, 4, 1.0, 1.0))
