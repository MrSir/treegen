import dataclasses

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
from treegen.services.species.species_parameters import Gnarl, TrunkParameters, TrunkStems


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
