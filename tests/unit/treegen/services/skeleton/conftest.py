import pytest
import pytest_mock

from treegen.services.skeleton.branch_skeleton import BranchSkeleton, SkeletonNode
from treegen.services.skeleton.skeleton_builder import (
    GrowthRequest,
    Kink,
    Outward,
)
from treegen.services.species.species_parameters import TrunkFork, TrunkParameters, TrunkStems


@pytest.fixture
def skeleton_nodes() -> tuple[SkeletonNode, ...]:
    return (
        SkeletonNode((0.0, 0.0, 0.0), 1.0, -1, 0, 0.0),
        SkeletonNode((0.0, 0.0, 1.0), 0.8, 0, 0, 1.0),
        SkeletonNode((0.0, 0.0, 3.0), 0.6, 1, 0, 3.0),
        SkeletonNode((0.0, 0.0, 1.0), 0.4, 1, 1, 1.0),
        SkeletonNode((2.0, 0.0, 1.0), 0.2, 3, 1, 3.0),
        SkeletonNode((0.0, 1.0, 2.0), 0.5, 1, 0, 2.0),
    )


@pytest.fixture
def branch_skeleton(skeleton_nodes: tuple[SkeletonNode, ...]) -> BranchSkeleton:
    return BranchSkeleton(skeleton_nodes)


@pytest.fixture
def rng(mocker: pytest_mock.MockerFixture) -> pytest_mock.MockType:
    generator = mocker.MagicMock()
    generator.uniform.return_value = 0.0
    return generator


@pytest.fixture
def trunk_fork() -> TrunkFork:
    return TrunkFork(at=0.5, angle=40.0, radius_ratio=0.5)


@pytest.fixture
def trunk_stems() -> TrunkStems:
    return TrunkStems(count=2, spacing=0.5, splay=30.0, upturn=0.2, outward_arc=90.0)


@pytest.fixture
def trunk_parameters(trunk_fork: TrunkFork) -> TrunkParameters:
    return TrunkParameters(radius=1.0, flare=2.0, taper=0.5, wander=10.0, fork=trunk_fork, curve=20.0)


@pytest.fixture
def growth_request() -> GrowthRequest:
    return GrowthRequest(
        start_position=(1.0, 0.0, 0.0),
        start_length=0.5,
        parent_index=7,
        direction=(0.0, 0.0, 1.0),
        length=1.0,
        gravity_bend=0.0,
        level=2,
        radius_at=lambda t: 1.0 - t,
        wander=0.4,
        kink=Kink(0, (1.0, 0.0, 0.0), 0.5),
        curve=0.6,
        outward=Outward((1.0, 0.0, 0.0), 1.5),
    )


@pytest.fixture
def branch_level(mocker: pytest_mock.MockerFixture) -> pytest_mock.MockType:
    level = mocker.MagicMock()
    level.length_ratio = 0.5
    level.length_jitter = 0.1
    level.twist = 90.0
    level.twist_jitter = 10.0
    level.angle = 45.0
    level.angle_jitter = 0.2
    level.gravity_bend = 0.2
    level.radius_ratio = 0.5
    level.wander = 10.0
    level.curve = 20.0
    level.length_scale_at.return_value = 1.0
    level.angle_at.return_value = 45.0
    return level
