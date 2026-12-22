import dataclasses
import math

import pytest
import pytest_mock

from treegen.services.geometry.polyline import Polyline, PolylineSample
from treegen.services.geometry.vector_math import Vector3
from treegen.services.skeleton.branch_skeleton import BranchSkeleton, SkeletonNode
from treegen.services.skeleton.skeleton_builder import (
    ChildSpan,
    GrownBranch,
    GrowthRequest,
    Kink,
    Outward,
    SkeletonBuilder,
)
from treegen.services.species.species_parameters import Gnarl, TrunkFork, TrunkParameters, TrunkStems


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


@pytest.mark.parametrize(
    ("t", "expected"),
    [
        (0.0, 2.0),
        (0.5, 1.25),
        (1.0, 0.5),
    ],
)
def test_branch_radius(t: float, expected: float) -> None:
    assert pytest.approx(expected) == SkeletonBuilder._branch_radius(2.0, t)


@pytest.mark.parametrize(
    ("length", "expected"),
    [
        (0.1, 2),
        (0.5, 2),
        (1.0, 4),
        (1.1, 5),
    ],
)
def test_spans(length: float, expected: int) -> None:
    assert expected == SkeletonBuilder._spans(length)


def test_grow(
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    growth_request: GrowthRequest,
    skeleton_nodes: tuple[SkeletonNode, ...],
) -> None:
    spans = mocker.patch.object(SkeletonBuilder, "_spans", return_value=2)
    curl_axis = mocker.patch.object(SkeletonBuilder, "_curl_axis", return_value=None)
    kinked = mocker.patch.object(SkeletonBuilder, "_kinked", side_effect=lambda heading, *_: heading)
    curled = mocker.patch.object(SkeletonBuilder, "_curled", side_effect=lambda heading, *_: heading)
    wandered = mocker.patch.object(
        SkeletonBuilder,
        "_wandered",
        side_effect=lambda bend, *_: bend,
    )
    nodes = [skeleton_nodes[0]]

    actual = SkeletonBuilder()._grow(nodes, growth_request, rng)

    assert GrownBranch((1, 2, 3), 1.0, growth_request.outward) == actual
    assert [
        skeleton_nodes[0],
        SkeletonNode((1.0, 0.0, 0.0), 1.0, 7, 2, 0.5),
        SkeletonNode((1.0, 0.0, 0.5), 0.5, 1, 2, 1.0),
        SkeletonNode((1.0, 0.0, 1.0), 0.0, 2, 2, 1.5),
    ] == nodes
    spans.assert_called_once_with(1.0)
    curl_axis.assert_called_once_with(growth_request, rng)
    assert [
        mocker.call((0.0, 0.0, 1.0), growth_request.kink, 1),
        mocker.call((0.0, 0.0, 1.0), growth_request.kink, 2),
    ] == kinked.call_args_list
    assert [mocker.call((0.0, 0.0, 1.0), None, pytest.approx(0.3))] * 2 == curled.call_args_list
    assert [mocker.call((0.0, 0.0, 0.0), (0.0, 0.0, 1.0), pytest.approx(0.2), rng)] * 2 == wandered.call_args_list


def test_grow_bends_under_gravity(
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    growth_request: GrowthRequest,
) -> None:
    spans = mocker.patch.object(SkeletonBuilder, "_spans", return_value=2)
    curl_axis = mocker.patch.object(SkeletonBuilder, "_curl_axis", return_value=None)
    kinked = mocker.patch.object(SkeletonBuilder, "_kinked", side_effect=lambda heading, *_: heading)
    curled = mocker.patch.object(SkeletonBuilder, "_curled", side_effect=lambda heading, *_: heading)
    wandered = mocker.patch.object(
        SkeletonBuilder,
        "_wandered",
        return_value=(0.0, 0.0, 0.0),
    )
    request = dataclasses.replace(
        growth_request, start_position=(0.0, 0.0, 0.0), direction=(1.0, 0.0, 0.0), gravity_bend=2.0
    )
    nodes: list[SkeletonNode] = []
    first = 0.5 * math.sqrt(0.5)

    SkeletonBuilder()._grow(nodes, request, rng)

    assert [
        (0.0, 0.0, 0.0),
        pytest.approx((first, 0.0, -first)),
        pytest.approx((first + 0.5 * math.cos(3.0 * math.pi / 8.0), 0.0, -first - 0.5 * math.sin(3.0 * math.pi / 8.0))),
    ] == [node.position for node in nodes]
    spans.assert_called_once_with(1.0)
    curl_axis.assert_called_once_with(request, rng)
    assert 2 == kinked.call_count
    assert 2 == curled.call_count
    assert 2 == wandered.call_count


@pytest.mark.parametrize("curve", [0.0, -0.5])
def test_curl_axis_without_curve(curve: float, rng: pytest_mock.MockType, growth_request: GrowthRequest) -> None:
    assert SkeletonBuilder._curl_axis(dataclasses.replace(growth_request, curve=curve), rng) is None
    rng.uniform.assert_not_called()


@pytest.mark.parametrize(
    ("angle", "expected"),
    [
        (0.0, (0.0, 1.0, 0.0)),
        (math.pi / 2.0, (-1.0, 0.0, 0.0)),
    ],
)
def test_curl_axis(
    angle: float,
    expected: Vector3,
    rng: pytest_mock.MockType,
    growth_request: GrowthRequest,
) -> None:
    rng.uniform.return_value = angle

    actual = SkeletonBuilder._curl_axis(growth_request, rng)

    assert pytest.approx(expected, abs=1e-12) == actual
    rng.uniform.assert_called_once_with(0.0, 2.0 * math.pi)


@pytest.mark.parametrize(
    ("axis", "expected"),
    [
        (None, (1.0, 0.0, 0.0)),
        ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0)),
    ],
)
def test_curled(axis: Vector3 | None, expected: Vector3) -> None:
    assert pytest.approx(expected, abs=1e-12) == SkeletonBuilder._curled((1.0, 0.0, 0.0), axis, math.pi / 2.0)


@pytest.mark.parametrize(
    ("kink", "span", "expected"),
    [
        (None, 3, (1.0, 0.0, 0.0)),
        (Kink(2, (0.0, 0.0, 1.0), math.pi / 2.0), 2, (1.0, 0.0, 0.0)),
        (Kink(2, (0.0, 0.0, 1.0), math.pi / 2.0), 4, (1.0, 0.0, 0.0)),
        (Kink(2, (0.0, 0.0, 1.0), math.pi / 2.0), 3, (0.0, 1.0, 0.0)),
    ],
)
def test_kinked(kink: Kink | None, span: int, expected: Vector3) -> None:
    assert pytest.approx(expected, abs=1e-12) == SkeletonBuilder._kinked((1.0, 0.0, 0.0), kink, span)


@pytest.mark.parametrize("amount", [0.0, -0.1])
def test_wandered_without_amount(amount: float, rng: pytest_mock.MockType) -> None:
    assert (1.0, 0.0, 0.0) == SkeletonBuilder._wandered((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), amount, rng)
    rng.uniform.assert_not_called()


def test_wandered(rng: pytest_mock.MockType) -> None:
    actual = SkeletonBuilder._wandered((1.0, 0.0, 0.0), (0.0, 0.0, 1.0), 0.5, rng)

    assert pytest.approx((0.8, 0.5, 0.0)) == actual
    rng.uniform.assert_called_once_with(0.0, 2.0 * math.pi)


def test_grow_children(
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    growth_request: GrowthRequest,
    skeleton_nodes: tuple[SkeletonNode, ...],
) -> None:
    nodes = list(skeleton_nodes)
    parent = GrownBranch((0, 1, 2), 3.0)
    level = mocker.MagicMock()
    crown = mocker.MagicMock()
    span = ChildSpan(0.0, 1.0, 3, 5.0)
    first_request = dataclasses.replace(growth_request, level=1)
    second_request = dataclasses.replace(growth_request, level=3)
    first_grown = GrownBranch((6, 7), 1.0)
    second_grown = GrownBranch((8, 9), 1.0)
    polyline = mocker.patch("treegen.services.skeleton.skeleton_builder.Polyline")
    child_span = mocker.patch.object(SkeletonBuilder, "_child_span", return_value=span)
    child_request = mocker.patch.object(
        SkeletonBuilder,
        "_child_request",
        side_effect=[first_request, None, second_request],
    )
    grow = mocker.patch.object(SkeletonBuilder, "_grow", side_effect=[first_grown, second_grown])

    actual = SkeletonBuilder()._grow_children(nodes, parent, level, 2, crown, 10.0, rng)

    assert [first_grown, second_grown] == actual
    polyline.assert_called_once()
    assert [node.position for node in skeleton_nodes[:3]] == list(polyline.call_args.args[0])
    child_span.assert_called_once_with(nodes, parent, polyline.return_value, level)
    assert [
        mocker.call(nodes, parent, polyline.return_value, span, level, 2, crown, 10.0, child, rng) for child in range(3)
    ] == child_request.call_args_list
    assert [mocker.call(nodes, first_request, rng), mocker.call(nodes, second_request, rng)] == grow.call_args_list


@pytest.mark.parametrize(
    ("level", "length_from_base", "polyline_length", "start", "count", "expected"),
    [
        (1, 3.0, 10.0, 0.2, 5, ChildSpan(2.0, 9.7, 5, 4.0)),
        (0, 0.0, 10.0, 0.2, 5, ChildSpan(2.0, 9.7, 5, 4.0)),
        (0, 2.0, 8.0, 0.1, 10, ChildSpan(0.0, 7.7, 9, 10.0)),
        (0, 1.0, 9.0, 0.3, 10, ChildSpan(2.0, 8.7, 10, 10.0)),
        (0, 9.8, 0.1, 0.1, 10, ChildSpan(0.0, -0.197, 0, 9.9)),
    ],
)
def test_child_span(
    level: int,
    length_from_base: float,
    polyline_length: float,
    start: float,
    count: int,
    expected: ChildSpan,
    mocker: pytest_mock.MockerFixture,
) -> None:
    length = mocker.patch(
        "treegen.services.geometry.polyline.Polyline.length",
        new_callable=mocker.PropertyMock,
        return_value=polyline_length,
    )
    branch_level = mocker.MagicMock()
    branch_level.start = start
    branch_level.count = count
    nodes = [SkeletonNode((0.0, 0.0, 0.0), 1.0, -1, level, length_from_base)]

    actual = SkeletonBuilder._child_span(nodes, GrownBranch((0,), 4.0), Polyline([(0.0, 0.0, 0.0)]), branch_level)

    assert pytest.approx(dataclasses.astuple(expected)) == dataclasses.astuple(actual)
    length.assert_called()


@pytest.fixture
def child_nodes() -> list[SkeletonNode]:
    return [
        SkeletonNode((0.0, 0.0, 0.0), 1.5, -1, 0, 0.0),
        SkeletonNode((0.0, 0.0, 2.0), 1.0, 0, 0, 2.0),
        SkeletonNode((0.0, 0.0, 4.0), 0.5, 1, 0, 4.0),
    ]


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


@pytest.mark.parametrize(
    ("level_number", "expected_length", "expected_width_calls"),
    [
        (1, 2.5, 1),
        (2, 5.0, 0),
    ],
)
def test_child_request(
    level_number: int,
    expected_length: float,
    expected_width_calls: int,
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    child_nodes: list[SkeletonNode],
    branch_level: pytest_mock.MockType,
) -> None:
    polyline = mocker.MagicMock()
    polyline.sample.return_value = PolylineSample(1, 0.5, (0.0, 0.0, 3.0))
    polyline.direction.return_value = (0.0, 0.0, 1.0)
    crown = mocker.MagicMock()
    crown.width_at.return_value = 0.5
    parent = GrownBranch((0, 1, 2), 4.0)
    child_direction = mocker.patch.object(SkeletonBuilder, "_child_direction", return_value=(1.0, 0.0, 0.0))
    branch_radius = mocker.patch.object(SkeletonBuilder, "_branch_radius", return_value=0.11)

    actual = SkeletonBuilder()._child_request(
        child_nodes,
        parent,
        polyline,
        ChildSpan(0.0, 4.0, 2, 10.0),
        branch_level,
        level_number,
        crown,
        6.0,
        1,
        rng,
    )

    assert actual is not None
    assert (0.0, 0.0, 3.0) == actual.start_position
    assert 3.0 == actual.start_length
    assert 1 == actual.parent_index
    assert (1.0, 0.0, 0.0) == actual.direction
    assert pytest.approx(expected_length) == actual.length
    assert 0.2 == actual.gravity_bend
    assert level_number == actual.level
    assert pytest.approx(math.radians(10.0)) == actual.wander
    assert pytest.approx(math.radians(20.0)) == actual.curve
    assert actual.kink is None
    assert actual.outward is None
    assert branch_level.gnarl is actual.gnarl
    branch_level.angle_at.assert_called_once_with(0.75)
    polyline.sample.assert_called_once_with(3.0)
    polyline.direction.assert_called_once_with(1)
    assert expected_width_calls == crown.width_at.call_count
    branch_level.length_scale_at.assert_called_once_with(0.5)
    assert [
        mocker.call(-0.4, 0.4),
        mocker.call(-0.1, 0.1),
        mocker.call(-10.0, 10.0),
        mocker.call(-0.2, 0.2),
    ] == rng.uniform.call_args_list
    child_direction.assert_called_once_with(
        parent,
        (0.0, 0.0, 1.0),
        pytest.approx(math.radians(90.0)),
        pytest.approx(math.radians(45.0)),
    )
    assert 0.11 == actual.radius_at(0.3)
    branch_radius.assert_called_once_with(pytest.approx(0.375), 0.3)


def test_child_request_drops_short_branch(
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    child_nodes: list[SkeletonNode],
    branch_level: pytest_mock.MockType,
) -> None:
    branch_level.length_scale_at.return_value = 0.001
    polyline = mocker.MagicMock()
    polyline.sample.return_value = PolylineSample(1, 0.5, (0.0, 0.0, 3.0))
    child_direction = mocker.patch.object(SkeletonBuilder, "_child_direction")

    actual = SkeletonBuilder()._child_request(
        child_nodes,
        GrownBranch((0, 1, 2), 4.0),
        polyline,
        ChildSpan(0.0, 4.0, 2, 10.0),
        branch_level,
        2,
        mocker.MagicMock(),
        6.0,
        1,
        rng,
    )

    assert actual is None
    child_direction.assert_not_called()
    polyline.direction.assert_not_called()


@pytest.mark.parametrize(
    ("outward", "parent_direction", "roll", "angle", "expected"),
    [
        (None, (0.0, 0.0, 1.0), 0.0, math.pi / 2.0, (1.0, 0.0, 0.0)),
        (None, (0.0, 0.0, 1.0), math.pi / 2.0, math.pi / 2.0, (0.0, 1.0, 0.0)),
        (Outward((1.0, 0.0, 0.0), 0.0), (0.0, 0.0, 1.0), 0.0, math.pi / 6.0, (0.5, 0.0, math.sqrt(3.0) / 2.0)),
        (Outward((1.0, 0.0, 0.0), 2.0 * math.pi), (0.0, 0.0, 1.0), math.pi / 2.0, math.pi / 2.0, (0.0, -1.0, 0.0)),
        (Outward((1.0, 0.0, 0.0), 0.0), (1.0, 0.0, 0.0), 0.0, math.pi / 2.0, (0.0, 1.0, 0.0)),
    ],
)
def test_child_direction(
    outward: Outward | None,
    parent_direction: Vector3,
    roll: float,
    angle: float,
    expected: Vector3,
) -> None:
    actual = SkeletonBuilder._child_direction(GrownBranch((0, 1), 1.0, outward), parent_direction, roll, angle)

    assert pytest.approx(expected, abs=1e-12) == actual


def test_fit_height() -> None:
    nodes = [
        SkeletonNode((0.0, 0.0, 0.0), 1.0, -1, 0, 0.0),
        SkeletonNode((1.0, 0.5, 2.0), 0.5, 0, 1, 2.5),
    ]

    actual = SkeletonBuilder._fit_height(nodes, 4.0)

    assert (
        BranchSkeleton(
            (
                SkeletonNode((0.0, 0.0, 0.0), 1.0, -1, 0, 0.0),
                SkeletonNode((2.0, 1.0, 4.0), 0.5, 0, 1, 5.0),
            ),
        )
        == actual
    )


def test_trunk_request_passes_the_trunk_gnarl(
    rng: pytest_mock.MockType,
    trunk_parameters: TrunkParameters,
) -> None:
    gnarl = Gnarl(0.1, 1.0)

    actual = SkeletonBuilder()._trunk_request(dataclasses.replace(trunk_parameters, gnarl=gnarl), 12.0, rng)

    assert gnarl is actual.gnarl


def test_stem_request_passes_the_trunk_gnarl(
    rng: pytest_mock.MockType,
    trunk_parameters: TrunkParameters,
    trunk_stems: TrunkStems,
) -> None:
    gnarl = Gnarl(0.1, 1.0)
    trunk = dataclasses.replace(trunk_parameters, stems=trunk_stems, gnarl=gnarl)

    actual = SkeletonBuilder()._stem_request(trunk, 10.0, 0.0, 0, rng)

    assert gnarl is actual.gnarl


def test_co_leaders_pass_the_trunk_gnarl(
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    trunk_parameters: TrunkParameters,
    growth_request: GrowthRequest,
) -> None:
    gnarl = Gnarl(0.1, 1.0)
    nodes = [SkeletonNode((0.0, 0.0, float(index)), 1.0, index - 1, 0, float(index)) for index in range(3)]
    grow = mocker.patch.object(SkeletonBuilder, "_grow")
    request = dataclasses.replace(growth_request, kink=Kink(1, (1.0, 0.0, 0.0), 0.3), gnarl=gnarl)

    SkeletonBuilder()._co_leaders(nodes, GrownBranch((0, 1, 2), 2.0), request, trunk_parameters, rng)

    assert gnarl is grow.call_args.args[1].gnarl


def test_grow_offsets_nodes_by_the_gnarl_without_moving_the_path(
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    growth_request: GrowthRequest,
) -> None:
    gnarl_class = mocker.patch("treegen.services.skeleton.skeleton_builder.GnarlOffsets")
    gnarl_class.return_value.at.side_effect = [(0.1, 0.0, 0.0), (0.0, 0.2, 0.0)]
    mocker.patch.object(SkeletonBuilder, "_spans", return_value=2)
    mocker.patch.object(SkeletonBuilder, "_curl_axis", return_value=None)
    request = dataclasses.replace(growth_request, kink=None, wander=0.0, curve=0.0, gnarl=Gnarl(0.2, 1.0))
    nodes: list[SkeletonNode] = []

    SkeletonBuilder()._grow(nodes, request, rng)

    assert [(1.0, 0.0, 0.0), (1.1, 0.0, 0.5), (1.0, 0.2, 1.0)] == [node.position for node in nodes]
    assert [0.5, 1.0, 1.5] == [node.length_from_base for node in nodes]
    gnarl_class.assert_called_once_with(request.gnarl, rng)
    assert [mocker.call(0.5, (0.0, 0.0, 1.0)), mocker.call(1.0, (0.0, 0.0, 1.0))] == (
        gnarl_class.return_value.at.call_args_list
    )


@pytest.mark.parametrize(
    ("bumps", "expected"),
    [
        ((), 7.0),
        (((0.0, 0.0, 0.0),), 4.0),
    ],
)
def test_grown_branch_smooth_length(
    bumps: tuple[Vector3, ...],
    expected: float,
    mocker: pytest_mock.MockerFixture,
) -> None:
    polyline = mocker.MagicMock()
    polyline.length = 7.0

    assert expected == GrownBranch((0,), 4.0, bumps=bumps).smooth_length(polyline)


@pytest.mark.parametrize(
    ("bumps", "expected"),
    [
        ((), (1.0, 2.0, 3.0)),
        (((9.0, 9.0, 9.0), (0.5, 1.0, 1.5)), (0.5, 1.0, 1.5)),
    ],
)
def test_grown_branch_smooth_position(bumps: tuple[Vector3, ...], expected: Vector3) -> None:
    nodes = [SkeletonNode((0.0, 0.0, 0.0), 1.0, -1, 0, 0.0), SkeletonNode((1.0, 2.0, 3.0), 1.0, 0, 0, 1.0)]

    assert expected == GrownBranch((0, 1), 1.0, bumps=bumps).smooth_position(nodes, 1)


@pytest.mark.parametrize(
    ("gnarl", "expected"),
    [
        (None, ()),
        (Gnarl(0.2, 1.0), ((0.0, 0.0, 0.0), (0.1, 0.0, 0.0), (0.0, 0.2, 0.0))),
    ],
)
def test_grow_records_the_bumps_of_a_gnarled_branch(
    gnarl: Gnarl | None,
    expected: tuple[Vector3, ...],
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    growth_request: GrowthRequest,
) -> None:
    gnarl_class = mocker.patch("treegen.services.skeleton.skeleton_builder.GnarlOffsets")
    gnarl_class.return_value.at.side_effect = [(0.1, 0.0, 0.0), (0.0, 0.2, 0.0)]
    spans = mocker.patch.object(SkeletonBuilder, "_spans", return_value=2)
    request = dataclasses.replace(growth_request, kink=None, wander=0.0, curve=0.0, gnarl=gnarl)

    actual = SkeletonBuilder()._grow([], request, rng)

    assert expected == actual.bumps
    spans.assert_called_once_with(1.0)


def test_co_leaders_fork_from_the_smooth_path(
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    trunk_parameters: TrunkParameters,
    growth_request: GrowthRequest,
) -> None:
    bumps = ((0.0, 0.0, 0.0), (0.4, 0.0, 0.0), (-0.3, 0.2, 0.0))
    nodes = [
        SkeletonNode((bump[0], bump[1], float(index)), 1.0, index - 1, 0, float(index))
        for index, bump in enumerate(bumps)
    ]
    grow = mocker.patch.object(SkeletonBuilder, "_grow")
    request = dataclasses.replace(growth_request, kink=Kink(2, (1.0, 0.0, 0.0), 0.0))

    SkeletonBuilder()._co_leaders(nodes, GrownBranch((0, 1, 2), 4.0, bumps=bumps), request, trunk_parameters, rng)

    assert pytest.approx((0.0, 0.0, 1.0), abs=1e-12) == grow.call_args.args[1].direction
    assert (-0.3, 0.2, 2.0) == grow.call_args.args[1].start_position


@pytest.mark.parametrize(
    ("level_number", "length_from_base", "expected"),
    [
        (0, 3.0, 3.0),
        (0, 0.0, 0.0),
        (1, 3.0, 0.0),
    ],
)
def test_fork_offset(level_number: int, length_from_base: float, expected: float) -> None:
    nodes = [SkeletonNode((0.0, 0.0, 0.0), 1.0, -1, level_number, length_from_base)]

    assert expected == SkeletonBuilder._fork_offset(nodes, GrownBranch((0,), 4.0))


def test_child_span_stretches_the_smooth_span_over_a_gnarled_forked_leader(
    mocker: pytest_mock.MockerFixture,
) -> None:
    polyline = mocker.MagicMock()
    polyline.length = 10.0
    branch_level = mocker.MagicMock()
    branch_level.start = 0.1
    branch_level.count = 10
    nodes = [SkeletonNode((0.0, 0.0, 0.0), 1.0, -1, 0, 2.0)]
    parent = GrownBranch((0,), 8.0, bumps=((0.0, 0.0, 0.0),))

    actual = SkeletonBuilder._child_span(nodes, parent, polyline, branch_level)

    assert pytest.approx((0.0, 9.625, 9, 10.0)) == dataclasses.astuple(actual)


@pytest.mark.parametrize(
    ("fork_length", "along", "expected"),
    [
        (0.0, 5.85, 0.3),
        (4.0, 2.0, 0.0),
        (4.0, 5.85, 0.5),
        (4.0, 9.7, 1.0),
    ],
)
def test_position_on_path(
    fork_length: float,
    along: float,
    expected: float,
    mocker: pytest_mock.MockerFixture,
) -> None:
    level = mocker.MagicMock()
    level.start = 0.2
    nodes = [SkeletonNode((0.0, 0.0, 0.0), 1.0, -1, 0, fork_length)]

    actual = SkeletonBuilder()._position_on_path(
        nodes, GrownBranch((0,), 4.0), ChildSpan(0.0, 1.0, 1, 10.0), level, along, 0.3
    )

    assert pytest.approx(expected) == actual


def test_child_request_takes_its_length_from_base_from_the_parent_nodes(
    mocker: pytest_mock.MockerFixture,
    rng: pytest_mock.MockType,
    branch_level: pytest_mock.MockType,
) -> None:
    nodes = [
        SkeletonNode((0.0, 0.0, 0.0), 1.5, -1, 1, 10.0),
        SkeletonNode((0.0, 0.0, 2.0), 1.0, 0, 1, 12.0),
        SkeletonNode((0.0, 0.0, 9.0), 0.5, 1, 1, 16.0),
    ]
    polyline = mocker.MagicMock()
    polyline.sample.return_value = PolylineSample(1, 0.25, (0.0, 0.0, 3.0))
    child_direction = mocker.patch.object(SkeletonBuilder, "_child_direction", return_value=(1.0, 0.0, 0.0))

    actual = SkeletonBuilder()._child_request(
        nodes,
        GrownBranch((0, 1, 2), 6.0),
        polyline,
        ChildSpan(0.0, 4.0, 2, 10.0),
        branch_level,
        2,
        mocker.MagicMock(),
        6.0,
        1,
        rng,
    )

    assert actual is not None
    assert 13.0 == actual.start_length
    child_direction.assert_called_once()
