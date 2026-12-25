import dataclasses
import math

import pytest
import pytest_mock

from treegen.services.geometry.vector_math import Vector3
from treegen.services.skeleton.branch_skeleton import BranchSkeleton, SkeletonNode
from treegen.services.skeleton.skeleton_builder import (
    GrownBranch,
    GrowthRequest,
    Kink,
    SkeletonBuilder,
)
from treegen.services.species.species_parameters import TrunkFork, TrunkParameters, TrunkStems


def test_build(mocker: pytest_mock.MockerFixture, rng: pytest_mock.MockType) -> None:
    rng.uniform.return_value = 15.0
    parameters = mocker.MagicMock()
    parameters.height.minimum = 10.0
    parameters.height.maximum = 20.0
    first_level = mocker.MagicMock()
    second_level = mocker.MagicMock()
    parameters.branch_levels = (first_level, second_level)
    leader = GrownBranch((0, 1), 15.0)
    child_a = GrownBranch((2, 3), 3.0)
    child_b = GrownBranch((4, 5), 2.0)
    grandchild = GrownBranch((6, 7), 1.0)
    skeleton = BranchSkeleton((SkeletonNode((0.0, 0.0, 15.0), 1.0, -1, 0, 0.0),))
    leaders = mocker.patch.object(SkeletonBuilder, "_leaders", return_value=[leader])
    grow_children = mocker.patch.object(
        SkeletonBuilder,
        "_grow_children",
        side_effect=[[child_a, child_b], [grandchild], []],
    )
    fit_height = mocker.patch.object(SkeletonBuilder, "_fit_height", return_value=skeleton)

    actual = SkeletonBuilder().build(parameters, rng)

    assert skeleton == actual
    rng.uniform.assert_called_once_with(10.0, 20.0)
    leaders.assert_called_once_with([], parameters.trunk, 15.0, rng)
    assert [
        mocker.call([], leader, first_level, 1, parameters.crown, 15.0, rng),
        mocker.call([], child_a, second_level, 2, parameters.crown, 15.0, rng),
        mocker.call([], child_b, second_level, 2, parameters.crown, 15.0, rng),
    ] == grow_children.call_args_list
    fit_height.assert_called_once_with([], 15.0)


def test_leaders_with_stems(
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    trunk_parameters: TrunkParameters,
    trunk_stems: TrunkStems,
) -> None:
    trunk = dataclasses.replace(trunk_parameters, stems=trunk_stems)
    stems = [GrownBranch((0, 1), 3.0), GrownBranch((2, 3), 3.0)]
    grow_stems = mocker.patch.object(SkeletonBuilder, "_stems", return_value=stems)
    trunk_request = mocker.patch.object(SkeletonBuilder, "_trunk_request")
    nodes: list[SkeletonNode] = []

    actual = SkeletonBuilder()._leaders(nodes, trunk, 12.0, rng)

    assert stems == actual
    grow_stems.assert_called_once_with(nodes, trunk, 12.0, rng)
    trunk_request.assert_not_called()


def test_leaders_without_stems(
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    trunk_parameters: TrunkParameters,
    growth_request: GrowthRequest,
) -> None:
    grown = GrownBranch((0, 1, 2), 12.0)
    co_leader = GrownBranch((3, 4), 6.0)
    grow_stems = mocker.patch.object(SkeletonBuilder, "_stems")
    trunk_request = mocker.patch.object(SkeletonBuilder, "_trunk_request", return_value=growth_request)
    grow = mocker.patch.object(SkeletonBuilder, "_grow", return_value=grown)
    co_leaders = mocker.patch.object(SkeletonBuilder, "_co_leaders", return_value=[co_leader])
    nodes: list[SkeletonNode] = []

    actual = SkeletonBuilder()._leaders(nodes, trunk_parameters, 12.0, rng)

    assert [grown, co_leader] == actual
    grow_stems.assert_not_called()
    trunk_request.assert_called_once_with(trunk_parameters, 12.0, rng)
    grow.assert_called_once_with(nodes, growth_request, rng)
    co_leaders.assert_called_once_with(nodes, grown, growth_request, trunk_parameters, rng)


def test_stems(
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    trunk_parameters: TrunkParameters,
    trunk_stems: TrunkStems,
    growth_request: GrowthRequest,
) -> None:
    rng.uniform.return_value = 1.0
    trunk = dataclasses.replace(trunk_parameters, stems=dataclasses.replace(trunk_stems, count=3))
    requests = [dataclasses.replace(growth_request, level=index) for index in range(3)]
    grown = [GrownBranch((index,), 1.0) for index in range(3)]
    stem_request = mocker.patch.object(SkeletonBuilder, "_stem_request", side_effect=requests)
    grow = mocker.patch.object(SkeletonBuilder, "_grow", side_effect=grown)
    nodes: list[SkeletonNode] = []

    actual = SkeletonBuilder()._stems(nodes, trunk, 10.0, rng)

    assert grown == actual
    rng.uniform.assert_called_once_with(0.0, 2.0 * math.pi)
    assert [mocker.call(trunk, 10.0, 1.0, index, rng) for index in range(3)] == stem_request.call_args_list
    assert [mocker.call(nodes, request, rng) for request in requests] == grow.call_args_list


@pytest.mark.parametrize(
    ("index", "expected_start", "expected_direction", "expected_outward"),
    [
        (0, (0.5, 0.0, 0.0), (0.5, 0.0, math.sqrt(3.0) / 2.0), (1.0, 0.0, 0.0)),
        (1, (-0.5, 0.0, 0.0), (-0.5, 0.0, math.sqrt(3.0) / 2.0), (-1.0, 0.0, 0.0)),
    ],
)
def test_stem_request(
    index: int,
    expected_start: Vector3,
    expected_direction: Vector3,
    expected_outward: Vector3,
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    trunk_parameters: TrunkParameters,
    trunk_stems: TrunkStems,
) -> None:
    trunk = dataclasses.replace(trunk_parameters, stems=trunk_stems)
    trunk_radius = mocker.patch.object(SkeletonBuilder, "_trunk_radius", return_value=0.7)

    actual = SkeletonBuilder()._stem_request(trunk, 10.0, 0.0, index, rng)

    assert pytest.approx(expected_start, abs=1e-12) == actual.start_position
    assert 0.0 == actual.start_length
    assert -1 == actual.parent_index
    assert pytest.approx(expected_direction, abs=1e-12) == actual.direction
    assert 10.0 == actual.length
    assert -0.2 == actual.gravity_bend
    assert 0 == actual.level
    assert pytest.approx(math.radians(10.0)) == actual.wander
    assert actual.kink is None
    assert pytest.approx(math.radians(20.0)) == actual.curve
    assert actual.outward is not None
    assert pytest.approx(expected_outward, abs=1e-12) == actual.outward.direction
    assert pytest.approx(math.radians(90.0)) == actual.outward.arc
    assert [
        mocker.call(-15.0, 15.0),
        mocker.call(-0.25, 0.25),
        mocker.call(0.0, 0.12),
    ] == rng.uniform.call_args_list
    assert 0.7 == actual.radius_at(0.25)
    trunk_radius.assert_called_once_with(trunk, 0.25)


@pytest.mark.parametrize(
    ("kink", "t", "expected_past_fork"),
    [
        (Kink(4, (1.0, 0.0, 0.0), 0.3), 0.25, False),
        (Kink(4, (1.0, 0.0, 0.0), 0.3), 0.5, False),
        (Kink(4, (1.0, 0.0, 0.0), 0.3), 0.75, True),
        (None, 0.75, False),
    ],
)
def test_trunk_request(
    kink: Kink | None,
    t: float,
    expected_past_fork: bool,
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    trunk_parameters: TrunkParameters,
) -> None:
    spans = mocker.patch.object(SkeletonBuilder, "_spans", return_value=8)
    fork_kink = mocker.patch.object(SkeletonBuilder, "_fork_kink", return_value=kink)
    leader_radius = mocker.patch.object(SkeletonBuilder, "_leader_radius", return_value=0.9)

    actual = SkeletonBuilder()._trunk_request(trunk_parameters, 12.0, rng)

    assert (0.0, 0.0, 0.0) == actual.start_position
    assert 0.0 == actual.start_length
    assert -1 == actual.parent_index
    assert pytest.approx((0.0, 0.0, 1.0)) == actual.direction
    assert 12.0 == actual.length
    assert 0.0 == actual.gravity_bend
    assert 0 == actual.level
    assert pytest.approx(math.radians(10.0)) == actual.wander
    assert kink == actual.kink
    assert pytest.approx(math.radians(20.0)) == actual.curve
    assert actual.outward is None
    assert [mocker.call(0.0, 2.0 * math.pi), mocker.call(0.0, 3.0)] == rng.uniform.call_args_list
    spans.assert_called_once_with(12.0)
    fork_kink.assert_called_once_with(trunk_parameters.fork, 8, rng)
    assert 0.9 == actual.radius_at(t)
    leader_radius.assert_called_once_with(trunk_parameters, t, expected_past_fork)


def test_fork_kink_without_fork(rng: pytest_mock.MockType) -> None:
    assert SkeletonBuilder._fork_kink(None, 8, rng) is None
    rng.uniform.assert_not_called()


@pytest.mark.parametrize(
    ("at", "spans", "expected_span"),
    [
        (0.5, 8, 4),
        (0.05, 8, 1),
        (0.95, 8, 7),
        (0.95, 2, 1),
    ],
)
def test_fork_kink(
    at: float,
    spans: int,
    expected_span: int,
    rng: pytest_mock.MockType,
    trunk_fork: TrunkFork,
) -> None:
    actual = SkeletonBuilder._fork_kink(dataclasses.replace(trunk_fork, at=at), spans, rng)

    assert actual is not None
    assert expected_span == actual.span
    assert pytest.approx((1.0, 0.0, 0.0)) == actual.axis
    assert pytest.approx(math.radians(20.0)) == actual.angle
    rng.uniform.assert_called_once_with(0.0, 2.0 * math.pi)


def test_co_leaders_without_kink(
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    trunk_parameters: TrunkParameters,
    growth_request: GrowthRequest,
) -> None:
    grow = mocker.patch.object(SkeletonBuilder, "_grow")

    actual = SkeletonBuilder()._co_leaders(
        [],
        GrownBranch((0, 1), 1.0),
        dataclasses.replace(growth_request, kink=None),
        trunk_parameters,
        rng,
    )

    assert [] == actual
    grow.assert_not_called()


def test_co_leaders(
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    trunk_parameters: TrunkParameters,
    growth_request: GrowthRequest,
) -> None:
    nodes = [SkeletonNode((0.0, 0.0, float(index)), 1.0, index - 1, 0, float(index)) for index in range(5)]
    trunk = GrownBranch((0, 1, 2, 3, 4), 4.0)
    trunk_request = dataclasses.replace(
        growth_request,
        kink=Kink(2, (1.0, 0.0, 0.0), math.radians(30.0)),
        wander=0.1,
        curve=0.2,
    )
    co_leader = GrownBranch((5, 6), 2.0)
    grow = mocker.patch.object(SkeletonBuilder, "_grow", return_value=co_leader)
    leader_radius = mocker.patch.object(SkeletonBuilder, "_leader_radius", return_value=0.3)

    actual = SkeletonBuilder()._co_leaders(nodes, trunk, trunk_request, trunk_parameters, rng)

    assert [co_leader] == actual
    grow.assert_called_once()
    assert nodes is grow.call_args.args[0]
    assert rng is grow.call_args.args[2]
    request = grow.call_args.args[1]
    assert (0.0, 0.0, 2.0) == request.start_position
    assert 2.0 == request.start_length
    assert 2 == request.parent_index
    assert pytest.approx((0.0, 0.5, math.sqrt(3.0) / 2.0)) == request.direction
    assert 2.0 == request.length
    assert 0.0 == request.gravity_bend
    assert 0 == request.level
    assert 0.1 == request.wander
    assert 0.2 == request.curve
    assert request.kink is None
    assert request.outward is None
    assert 0.3 == request.radius_at(0.5)
    leader_radius.assert_called_once_with(trunk_parameters, 0.75, True)


@pytest.mark.parametrize(
    ("past_fork", "expected"),
    [
        (True, 1.0),
        (False, 2.0),
    ],
)
def test_leader_radius(
    past_fork: bool,
    expected: float,
    mocker: pytest_mock.MockerFixture,
    trunk_parameters: TrunkParameters,
) -> None:
    trunk_radius = mocker.patch.object(SkeletonBuilder, "_trunk_radius", return_value=2.0)

    assert expected == SkeletonBuilder()._leader_radius(trunk_parameters, 0.3, past_fork)
    trunk_radius.assert_called_once_with(trunk_parameters, 0.3)


@pytest.mark.parametrize(
    ("t", "expected"),
    [
        (0.0, 2.0),
        (0.04, 1.225),
        (0.08, 0.96),
        (1.0, 0.5),
    ],
)
def test_trunk_radius(t: float, expected: float, trunk_parameters: TrunkParameters) -> None:
    assert pytest.approx(expected) == SkeletonBuilder._trunk_radius(trunk_parameters, t)
