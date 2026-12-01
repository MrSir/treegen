import sys
from typing import Any
from unittest.mock import MagicMock

import pytest
import pytest_mock

from tests.constants import ADAPTER_CURVE_NAME
from treegen.blender.skeleton_curves import SkeletonCurves, create_skeleton_curves
from treegen.constants import (
    BRANCH_CURVE_PREFIX,
    CURVE_BEVEL_DEPTH,
    CURVE_BEVEL_RESOLUTION,
    CURVE_LEVEL_PROPERTY,
    CURVE_NODES_PROPERTY,
    CURVE_PARENT_PROPERTY,
    NO_PARENT,
    SKELETON_COLLECTION,
    SKELETON_LENGTH_KEY,
    SKELETON_LEVEL_KEY,
    SKELETON_NODES_KEY,
    SKELETON_PARENT_KEY,
    SKELETON_POSITION_KEY,
    SKELETON_RADIUS_KEY,
)
from treegen.services.skeleton.branch_skeleton import Branch, BranchSkeleton, SkeletonNode
from treegen.services.skeleton.skeleton_serialization import SkeletonFormatError

SKELETON_CURVES = "treegen.blender.skeleton_curves"


@pytest.fixture
def collections(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def reader(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def curves(bpy: MagicMock, vector: MagicMock, collections: MagicMock, reader: MagicMock) -> SkeletonCurves:
    return SkeletonCurves(bpy, vector, collections, reader)


def curve_object(mocker: pytest_mock.MockerFixture, properties: dict[str, Any], points: list[MagicMock]) -> MagicMock:
    stored = mocker.MagicMock(type="CURVE")
    stored.name = ADAPTER_CURVE_NAME
    stored.__contains__.side_effect = lambda key: key in properties
    stored.__getitem__.side_effect = lambda key: properties[key]
    stored.data.splines = [mocker.MagicMock(points=points)]
    stored.matrix_world.__matmul__.side_effect = lambda position: [value * 2.0 for value in position]
    return stored


def curve_point(mocker: pytest_mock.MockerFixture, co: tuple[float, ...], radius: float) -> MagicMock:
    return mocker.MagicMock(co=co, radius=radius)


def node(position: tuple[float, float, float], parent: int) -> dict[str, Any]:
    return {
        SKELETON_POSITION_KEY: position,
        SKELETON_RADIUS_KEY: 0.1,
        SKELETON_PARENT_KEY: parent,
        SKELETON_LEVEL_KEY: 0,
    }


def test_write(curves: SkeletonCurves, collections: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    branches = (mocker.MagicMock(), mocker.MagicMock())
    skeleton = mocker.MagicMock()
    skeleton.branches.return_value = branches
    curve_objects = [mocker.MagicMock(), mocker.MagicMock()]
    branch_object = mocker.patch(f"{SKELETON_CURVES}.SkeletonCurves._branch_object", side_effect=curve_objects)
    collection = collections.fresh.return_value

    assert collection == curves.write(skeleton)

    collections.fresh.assert_called_once_with(SKELETON_COLLECTION)
    assert [mocker.call(skeleton, branch) for branch in branches] == branch_object.call_args_list
    assert [mocker.call(curve) for curve in curve_objects] == collection.objects.link.call_args_list


def test_read(curves: SkeletonCurves, bpy: MagicMock, reader: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    branch = curve_object(mocker, {CURVE_NODES_PROPERTY: [0]}, [])
    stray = curve_object(mocker, {}, [])
    bpy.data.collections.get.return_value.objects = [branch, stray]
    branch_nodes = mocker.patch(f"{SKELETON_CURVES}.SkeletonCurves._branch_nodes", return_value={0: "trunk"})
    ordered_nodes = mocker.patch(f"{SKELETON_CURVES}.SkeletonCurves._ordered_nodes")

    assert reader.read.return_value == curves.read()

    bpy.data.collections.get.assert_called_once_with(SKELETON_COLLECTION)
    branch_nodes.assert_called_once_with(branch)
    ordered_nodes.assert_called_once_with({0: "trunk"})
    reader.read.assert_called_once_with({SKELETON_NODES_KEY: ordered_nodes.return_value})


def test_read_rejects_a_missing_skeleton_collection(curves: SkeletonCurves, bpy: MagicMock, reader: MagicMock) -> None:
    bpy.data.collections.get.return_value = None

    with pytest.raises(SkeletonFormatError, match=f"collection {SKELETON_COLLECTION} not found"):
        curves.read()

    reader.read.assert_not_called()


def test_branch_object(curves: SkeletonCurves, bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    skeleton = BranchSkeleton(
        (
            SkeletonNode((0.0, 0.0, 0.0), 0.3, NO_PARENT, 0, 0.0),
            SkeletonNode((0.0, 0.0, 1.0), 0.2, 0, 0, 1.0),
            SkeletonNode((0.0, 0.0, 2.0), 0.1, 1, 0, 2.0),
        ),
    )
    branch = Branch(identifier=7, level=1, node_indices=(1, 2), parent_branch=0, length=1.0, base_radius=0.2)
    curve = bpy.data.curves.new.return_value
    spline = curve.splines.new.return_value
    points = [mocker.MagicMock(), mocker.MagicMock()]
    spline.points.__iter__.return_value = iter(points)
    stored = bpy.data.objects.new.return_value
    name = f"{BRANCH_CURVE_PREFIX}00007"

    assert stored == curves._branch_object(skeleton, branch)

    bpy.data.curves.new.assert_called_once_with(name, "CURVE")
    assert ("3D", CURVE_BEVEL_DEPTH, CURVE_BEVEL_RESOLUTION, True) == (
        curve.dimensions,
        curve.bevel_depth,
        curve.bevel_resolution,
        curve.use_fill_caps,
    )
    curve.splines.new.assert_called_once_with("POLY")
    spline.points.add.assert_called_once_with(1)
    assert [((0.0, 0.0, 1.0, 1.0), 0.2), ((0.0, 0.0, 2.0, 1.0), 0.1)] == [(point.co, point.radius) for point in points]
    bpy.data.objects.new.assert_called_once_with(name, curve)
    assert [
        mocker.call(CURVE_NODES_PROPERTY, [1, 2]),
        mocker.call(CURVE_PARENT_PROPERTY, 0),
        mocker.call(CURVE_LEVEL_PROPERTY, 1),
    ] == stored.__setitem__.call_args_list


def test_branch_nodes(curves: SkeletonCurves, vector: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    vector.side_effect = list
    points = [curve_point(mocker, (1.0, 2.0, 3.0, 1.0), 0.2), curve_point(mocker, (4.0, 5.0, 6.0, 1.0), 0.1)]
    stored = curve_object(
        mocker,
        {CURVE_NODES_PROPERTY: [3.0, 4.0], CURVE_PARENT_PROPERTY: 1.0, CURVE_LEVEL_PROPERTY: 2.0},
        points,
    )

    assert {
        3: {
            SKELETON_POSITION_KEY: (2.0, 4.0, 6.0),
            SKELETON_RADIUS_KEY: 0.2,
            SKELETON_PARENT_KEY: 1,
            SKELETON_LEVEL_KEY: 2,
        },
        4: {
            SKELETON_POSITION_KEY: (8.0, 10.0, 12.0),
            SKELETON_RADIUS_KEY: 0.1,
            SKELETON_PARENT_KEY: 3,
            SKELETON_LEVEL_KEY: 2,
        },
    } == curves._branch_nodes(stored)

    assert [mocker.call((1.0, 2.0, 3.0)), mocker.call((4.0, 5.0, 6.0))] == vector.call_args_list


@pytest.mark.parametrize(("curve_type", "spline_count"), [("MESH", 1), ("CURVE", 2), ("CURVE", 0)])
def test_branch_nodes_rejects_a_curve_without_exactly_one_spline(
    curve_type: str,
    spline_count: int,
    curves: SkeletonCurves,
    mocker: pytest_mock.MockerFixture,
) -> None:
    stored = curve_object(mocker, {CURVE_NODES_PROPERTY: [0]}, [])
    stored.type = curve_type
    stored.data.splines = [mocker.MagicMock()] * spline_count

    with pytest.raises(SkeletonFormatError, match=f"{ADAPTER_CURVE_NAME}: needs to be a curve with exactly one spline"):
        curves._branch_nodes(stored)


def test_branch_nodes_rejects_a_changed_point_count(curves: SkeletonCurves, mocker: pytest_mock.MockerFixture) -> None:
    stored = curve_object(mocker, {CURVE_NODES_PROPERTY: [0, 1]}, [curve_point(mocker, (0.0, 0.0, 0.0, 1.0), 0.1)])

    with pytest.raises(SkeletonFormatError, match=f"{ADAPTER_CURVE_NAME}: has 1 points, expected 2"):
        curves._branch_nodes(stored)


def test_ordered_nodes(mocker: pytest_mock.MockerFixture) -> None:
    trunk = node((0.0, 0.0, 0.0), NO_PARENT)
    tip = node((0.0, 0.0, 1.0), 0)
    length_from_base = mocker.patch(f"{SKELETON_CURVES}.SkeletonCurves._length_from_base", side_effect=[0.0, 1.5])

    ordered = SkeletonCurves._ordered_nodes({1: tip, 0: trunk})

    assert [trunk, tip] == ordered
    assert [0.0, 1.5] == [entry[SKELETON_LENGTH_KEY] for entry in ordered]
    assert [mocker.call(ordered, 0, trunk), mocker.call(ordered, 1, tip)] == length_from_base.call_args_list


def test_ordered_nodes_rejects_missing_indices() -> None:
    with pytest.raises(SkeletonFormatError, match=f"{SKELETON_COLLECTION}: node indices are not 0..1"):
        SkeletonCurves._ordered_nodes({0: node((0.0, 0.0, 0.0), NO_PARENT), 2: node((0.0, 0.0, 1.0), 0)})


@pytest.mark.parametrize(("parent", "expected"), [(NO_PARENT, 0.0), (1, 0.0), (2, 0.0), (0, 2.5)])
def test_length_from_base(parent: int, expected: float) -> None:
    ordered = [{**node((0.0, 0.0, 1.0), NO_PARENT), SKELETON_LENGTH_KEY: 0.5}, node((0.0, 0.0, 3.0), parent)]

    assert pytest.approx(expected) == SkeletonCurves._length_from_base(ordered, 1, ordered[1])


def test_create_skeleton_curves(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    mathutils = mocker.MagicMock()
    modules = mocker.patch.dict(sys.modules, {"bpy": bpy, "mathutils": mathutils})
    create_collections = mocker.patch(f"{SKELETON_CURVES}.create_scene_collections")
    reader_class = mocker.patch(f"{SKELETON_CURVES}.SkeletonReader")
    curves_class = mocker.patch(f"{SKELETON_CURVES}.SkeletonCurves")

    assert curves_class.return_value == create_skeleton_curves()

    curves_class.assert_called_once_with(
        modules["bpy"],
        modules["mathutils"].Vector,
        create_collections.return_value,
        reader_class.return_value,
    )
