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
    Outward,
    SkeletonBuilder,
)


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
