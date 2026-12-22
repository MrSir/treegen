import dataclasses
import math
import random

import pytest

from tests.constants import (
    ANGLE_TOLERANCE,
    FORK_EXTREMES,
    FORKED_SEEDS,
    GNARL_EXTREMES,
    GNARL_SEEDS,
    GNARL_TOLERANCE,
    GNARLED_FORK,
    INTEGRATION_OTHER_SEED,
    LEADER_GNARL,
    SKELETON_SEED,
)
from treegen.constants import BRANCH_END_FRACTION, HEIGHT_LIMITS, NO_PARENT, TRUNK_LEVEL, UP
from treegen.services.geometry import vector_math
from treegen.services.geometry.polyline import Polyline
from treegen.services.skeleton.branch_skeleton import SkeletonNode
from treegen.services.skeleton.skeleton_builder import GrownBranch, GrowthRequest, SkeletonBuilder
from treegen.services.species.species_parameters import (
    BranchLevelParameters,
    CrownEnvelope,
    Gnarl,
    HeightRange,
    SpeciesParameters,
    TrunkFork,
    TrunkParameters,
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


def forked(parameters: SpeciesParameters, gnarl: Gnarl | None, fork: TrunkFork = GNARLED_FORK) -> SpeciesParameters:
    trunk = dataclasses.replace(parameters.trunk, fork=fork, gnarl=gnarl, wander=0.0, curve=0.0)
    return dataclasses.replace(
        parameters,
        trunk=trunk,
        branch_levels=tuple(
            dataclasses.replace(level, gnarl=gnarl, end_angle=0.0) for level in parameters.branch_levels
        ),
    )


@pytest.mark.parametrize("seed", GNARL_SEEDS)
@pytest.mark.parametrize("height", [0.5, 20.0, 100.0])
def test_forked_leader_takes_its_reference_length_from_the_whole_trunk(
    height: float,
    seed: int,
    example_parameters: SpeciesParameters,
) -> None:
    parameters = forked(example_parameters, Gnarl(*LEADER_GNARL))
    nodes: list[SkeletonNode] = []
    co_leader = SkeletonBuilder()._leaders(nodes, parameters.trunk, height, random.Random(seed))[1]

    span = SkeletonBuilder()._child_span(
        nodes,
        co_leader,
        Polyline(nodes[index].position for index in co_leader.node_indices),
        parameters.branch_levels[0],
    )

    assert pytest.approx(height) == span.reference_length


@pytest.mark.parametrize("seed", GNARL_SEEDS)
def test_end_angle_follows_the_smooth_height_on_a_gnarled_forked_leader(seed: int) -> None:
    height = 20.0
    builder = SkeletonBuilder()
    level = BranchLevelParameters(
        10, 0.2, 90.0, 0.2, 0.5, 0.0, 137.5, angle_jitter=0.0, length_jitter=0.0, end_angle=0.0
    )
    trunk = TrunkParameters(0.3, 1.0, 0.2, fork=GNARLED_FORK, gnarl=Gnarl(*LEADER_GNARL))
    nodes: list[SkeletonNode] = []
    co_leader = builder._leaders(nodes, trunk, height, random.Random(seed))[1]
    polyline = Polyline(nodes[index].position for index in co_leader.node_indices)
    span = builder._child_span(nodes, co_leader, polyline, level)

    requests = [
        builder._child_request(
            nodes,
            co_leader,
            polyline,
            span,
            level,
            1,
            CrownEnvelope(((0.0, 1.0), (1.0, 1.0))),
            height,
            child,
            random.Random(child),
        )
        for child in range(span.count)
    ]

    start = level.start * height
    end = BRANCH_END_FRACTION * height
    assert len(requests) > 0
    assert pytest.approx(
        [level.angle_at((request.start_length - start) / (end - start)) for request in requests if request],
        abs=ANGLE_TOLERANCE,
    ) == [
        math.degrees(
            math.acos(
                vector_math.dot(
                    request.direction, polyline.direction(co_leader.node_indices.index(request.parent_index))
                )
            )
        )
        for request in requests
        if request
    ]


@pytest.mark.parametrize("seed", GNARL_SEEDS)
@pytest.mark.parametrize(("amplitude", "spacing"), GNARL_EXTREMES)
def test_child_length_from_base_lies_between_its_parent_segment_nodes(
    amplitude: float,
    spacing: float,
    seed: int,
    example_parameters: SpeciesParameters,
) -> None:
    height = 25.0
    builder = SkeletonBuilder()
    parameters = forked(example_parameters, Gnarl(amplitude, spacing))
    rng = random.Random(seed)
    nodes: list[SkeletonNode] = []
    outside = []
    children = 0

    for leader in builder._leaders(nodes, parameters.trunk, height, rng):
        for child in builder._grow_children(
            nodes, leader, parameters.branch_levels[0], 1, parameters.crown, height, rng
        ):
            first = nodes[child.node_indices[0]]
            upper = nodes[leader.node_indices[leader.node_indices.index(first.parent) + 1]]
            children += 1
            if not nodes[first.parent].length_from_base <= first.length_from_base <= upper.length_from_base:
                outside.append(first)

    assert children > 0
    assert [] == outside


@pytest.mark.parametrize("seed", FORKED_SEEDS)
@pytest.mark.parametrize("fork", FORK_EXTREMES)
@pytest.mark.parametrize("gnarl", [None, *(Gnarl(*extreme) for extreme in GNARL_EXTREMES)])
@pytest.mark.parametrize("height", [HEIGHT_LIMITS[0], 20.0, HEIGHT_LIMITS[1]])
def test_build_of_a_forked_tree_is_finite_ordered_and_repeatable(
    height: float,
    gnarl: Gnarl | None,
    fork: tuple[float, float, float],
    seed: int,
    example_parameters: SpeciesParameters,
) -> None:
    parameters = dataclasses.replace(
        forked(example_parameters, gnarl, TrunkFork(*fork)), height=HeightRange(height, height)
    )

    skeleton = SkeletonBuilder().build(parameters, random.Random(seed))

    assert all(math.isfinite(value) for node in skeleton.nodes for value in (*node.position, node.length_from_base))
    assert pytest.approx(height) == skeleton.height()
    assert (0.0, 0.0, 0.0) == skeleton.nodes[0].position
    assert [] == [
        index
        for index, node in enumerate(skeleton.nodes)
        if index
        and not (0 <= node.parent < index and skeleton.nodes[node.parent].length_from_base <= node.length_from_base)
    ]
    assert skeleton == SkeletonBuilder().build(parameters, random.Random(seed))
