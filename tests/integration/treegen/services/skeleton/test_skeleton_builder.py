import dataclasses
import math
import random

import pytest

from tests.constants import (
    GNARL_EXTREMES,
    GNARL_SEEDS,
    GNARL_TOLERANCE,
    INTEGRATION_OTHER_SEED,
    SKELETON_SEED,
)
from treegen.constants import BRANCH_END_FRACTION, NO_PARENT, TRUNK_LEVEL, UP
from treegen.services.geometry import vector_math
from treegen.services.geometry.polyline import Polyline
from treegen.services.skeleton.branch_skeleton import SkeletonNode
from treegen.services.skeleton.skeleton_builder import GrownBranch, GrowthRequest, SkeletonBuilder
from treegen.services.species.species_parameters import (
    BranchLevelParameters,
    CrownEnvelope,
    Gnarl,
    SpeciesParameters,
    TrunkFork,
    TrunkStems,
)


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


def with_gnarl(parameters: SpeciesParameters, gnarl: Gnarl) -> SpeciesParameters:
    return dataclasses.replace(
        parameters,
        trunk=dataclasses.replace(parameters.trunk, gnarl=gnarl),
        branch_levels=tuple(
            dataclasses.replace(level, gnarl=gnarl, end_angle=0.0) for level in parameters.branch_levels
        ),
    )


@pytest.mark.parametrize("seed", GNARL_SEEDS)
@pytest.mark.parametrize(("amplitude", "spacing"), GNARL_EXTREMES)
def test_build_with_gnarl_is_finite_rooted_at_its_height_and_repeatable(
    amplitude: float,
    spacing: float,
    seed: int,
    example_parameters: SpeciesParameters,
) -> None:
    parameters = with_gnarl(example_parameters, Gnarl(amplitude, spacing))

    skeleton = SkeletonBuilder().build(parameters, random.Random(seed))

    height = random.Random(seed).uniform(parameters.height.minimum, parameters.height.maximum)
    assert all(math.isfinite(value) for node in skeleton.nodes for value in node.position) is True
    assert pytest.approx(height) == skeleton.height()
    assert (0.0, 0.0, 0.0) == skeleton.nodes[0].position
    assert all(0 <= node.parent < index for index, node in enumerate(skeleton.nodes) if index) is True
    assert skeleton == SkeletonBuilder().build(parameters, random.Random(seed))


@pytest.mark.parametrize("seed", GNARL_SEEDS)
@pytest.mark.parametrize(("amplitude", "spacing"), GNARL_EXTREMES)
def test_grow_keeps_every_node_within_one_amplitude_of_the_smooth_path(
    amplitude: float,
    spacing: float,
    seed: int,
) -> None:
    request = GrowthRequest((0.0, 0.0, 0.0), 0.0, NO_PARENT, UP, 12.0, 0.0, TRUNK_LEVEL, lambda _: 0.1)
    nodes: list[SkeletonNode] = []

    SkeletonBuilder()._grow(nodes, dataclasses.replace(request, gnarl=Gnarl(amplitude, spacing)), random.Random(seed))

    offsets = [math.hypot(node.position[0], node.position[1]) for node in nodes]
    assert max(offsets) <= amplitude + GNARL_TOLERANCE
    assert pytest.approx([node.length_from_base for node in nodes]) == [node.position[2] for node in nodes]


@pytest.mark.parametrize("seed", GNARL_SEEDS)
def test_co_leader_keeps_its_course_on_a_gnarled_trunk(seed: int, example_parameters: SpeciesParameters) -> None:
    fork = TrunkFork(at=0.4, angle=30.0, radius_ratio=0.8)
    smooth = dataclasses.replace(example_parameters.trunk, fork=fork, wander=0.0, curve=0.0)
    gnarl = Gnarl(0.1, 1.1)

    ends = []
    for trunk in (smooth, dataclasses.replace(smooth, gnarl=gnarl)):
        nodes: list[SkeletonNode] = []
        leaders = SkeletonBuilder()._leaders(nodes, trunk, 20.0, random.Random(seed))
        ends.append(nodes[leaders[1].node_indices[-1]].position)

    assert vector_math.distance(*ends) <= 3.0 * gnarl.amplitude


def child_angles(
    nodes: list[SkeletonNode],
    parent: GrownBranch,
    level: BranchLevelParameters,
    crown: CrownEnvelope,
    height: float,
) -> list[tuple[float, float]]:
    builder = SkeletonBuilder()
    polyline = Polyline(nodes[index].position for index in parent.node_indices)
    span = builder._child_span(nodes, parent, polyline, level)
    requests = [
        builder._child_request(nodes, parent, polyline, span, level, 1, crown, height, child, random.Random(child))
        for child in range(span.count)
    ]
    return [
        (request.start_position[2], math.degrees(math.acos(request.direction[2])))
        for request in requests
        if request is not None
    ]


@pytest.mark.parametrize("fork_height", [0.0, 3.0, 5.0, 8.0])
def test_end_angle_follows_the_height_on_every_trunk_leader(fork_height: float) -> None:
    height = 10.0
    level = BranchLevelParameters(
        10, 0.2, 90.0, 0.2, 0.5, 0.0, 137.5, angle_jitter=0.0, length_jitter=0.0, end_angle=0.0
    )
    crown = CrownEnvelope(((0.0, 1.0), (1.0, 1.0)))
    nodes = [
        SkeletonNode((0.0, 0.0, fork_height), 0.3, NO_PARENT, TRUNK_LEVEL, fork_height),
        SkeletonNode((0.0, 0.0, height), 0.1, 0, TRUNK_LEVEL, height),
    ]

    angles = child_angles(nodes, GrownBranch((0, 1), height - fork_height), level, crown, height)

    start = level.start * height
    end = BRANCH_END_FRACTION * height
    assert len(angles) > 0
    assert pytest.approx([90.0 * (1.0 - (z - start) / (end - start)) for z, _ in angles]) == [
        angle for _, angle in angles
    ]
