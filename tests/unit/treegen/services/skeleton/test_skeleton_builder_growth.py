import dataclasses
import math

import pytest
import pytest_mock

from treegen.services.geometry.vector_math import Vector3
from treegen.services.skeleton.branch_skeleton import SkeletonNode
from treegen.services.skeleton.skeleton_builder import (
    GrownBranch,
    GrowthRequest,
    Kink,
    SkeletonBuilder,
)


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
