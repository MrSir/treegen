import dataclasses
import random

import pytest

from tests.constants import INTEGRATION_OTHER_SEED, SKELETON_SEED
from treegen.constants import NO_PARENT, TRUNK_LEVEL
from treegen.services.skeleton.skeleton_builder import SkeletonBuilder
from treegen.services.species.species_parameters import SpeciesParameters, TrunkFork, TrunkStems


def test_build_grows_every_level_from_a_rooted_trunk(example_parameters: SpeciesParameters) -> None:
    skeleton = SkeletonBuilder().build(example_parameters, random.Random(SKELETON_SEED))

    height = random.Random(SKELETON_SEED).uniform(example_parameters.height.minimum, example_parameters.height.maximum)
    assert pytest.approx(height) == skeleton.height()
    assert (0.0, 0.0, 0.0) == skeleton.nodes[0].position
    assert NO_PARENT == skeleton.nodes[0].parent
    assert all(0 <= node.parent < index for index, node in enumerate(skeleton.nodes) if index) is True
    assert set(range(len(example_parameters.branch_levels) + 1)) == {node.level for node in skeleton.nodes}


def test_build_is_deterministic_per_seed(example_parameters: SpeciesParameters) -> None:
    builder = SkeletonBuilder()

    skeleton = builder.build(example_parameters, random.Random(SKELETON_SEED))

    assert skeleton == builder.build(example_parameters, random.Random(SKELETON_SEED))
    assert skeleton != builder.build(example_parameters, random.Random(INTEGRATION_OTHER_SEED))


@pytest.mark.parametrize(
    ("fork", "stems", "leader_count", "trunk_count"),
    [
        (None, None, 1, 1),
        (TrunkFork(at=0.5, angle=40.0, radius_ratio=0.7), None, 2, 1),
        (None, TrunkStems(count=3, spacing=0.5, splay=20.0, upturn=0.1, outward_arc=90.0), 3, 3),
    ],
)
def test_build_grows_configured_leaders(
    fork: TrunkFork | None,
    stems: TrunkStems | None,
    leader_count: int,
    trunk_count: int,
    example_parameters: SpeciesParameters,
) -> None:
    trunk = dataclasses.replace(example_parameters.trunk, fork=fork, stems=stems)
    parameters = dataclasses.replace(example_parameters, trunk=trunk)

    skeleton = SkeletonBuilder().build(parameters, random.Random(SKELETON_SEED))

    leaders = [branch for branch in skeleton.branches() if branch.level == TRUNK_LEVEL]
    assert leader_count == len(leaders)
    assert trunk_count == len([branch for branch in leaders if branch.is_trunk])
