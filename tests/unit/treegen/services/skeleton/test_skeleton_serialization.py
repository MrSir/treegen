import re

import pytest
import pytest_mock

from treegen.services.skeleton.branch_skeleton import BranchSkeleton, SkeletonNode
from treegen.services.skeleton.skeleton_serialization import SkeletonFormatError, SkeletonReader, SkeletonWriter


def test_writer_write(mocker: pytest_mock.MockerFixture, branch_skeleton: BranchSkeleton) -> None:
    write_node = mocker.patch.object(SkeletonWriter, "_node", side_effect=lambda node: {"radius": node.radius})

    actual = SkeletonWriter().write(branch_skeleton)

    assert {"nodes": [{"radius": node.radius} for node in branch_skeleton.nodes]} == actual
    assert [mocker.call(node) for node in branch_skeleton.nodes] == write_node.call_args_list


def test_writer_node() -> None:
    node = SkeletonNode((1.0, 2.0, 3.0), 0.4, 2, 1, 5.5)

    assert {
        "position": [1.0, 2.0, 3.0],
        "radius": 0.4,
        "parent": 2,
        "level": 1,
        "length_from_base": 5.5,
    } == SkeletonWriter._node(node)


@pytest.mark.parametrize(
    "data",
    [
        None,
        [],
        {},
        {"nodes": {}},
        {"nodes": []},
    ],
)
def test_reader_read_rejects_invalid_data(data: object) -> None:
    with pytest.raises(SkeletonFormatError, match="nodes: needs a non-empty list"):
        SkeletonReader().read(data)


def test_reader_read(mocker: pytest_mock.MockerFixture, skeleton_nodes: tuple[SkeletonNode, ...]) -> None:
    raw_nodes = [{"index": 0}, {"index": 1}]
    read_node = mocker.patch.object(SkeletonReader, "_node", side_effect=skeleton_nodes[:2])

    actual = SkeletonReader().read({"nodes": raw_nodes})

    assert BranchSkeleton(skeleton_nodes[:2]) == actual
    assert [mocker.call(0, raw_nodes[0]), mocker.call(1, raw_nodes[1])] == read_node.call_args_list


@pytest.mark.parametrize(
    ("data", "expected_message"),
    [
        ({}, "nodes[3]: missing position, radius, parent, level, length_from_base"),
        ({"position": [0, 0, 0], "parent": 0, "level": 1}, "nodes[3]: missing radius, length_from_base"),
    ],
)
def test_reader_node_rejects_missing_keys(
    data: dict[str, object],
    expected_message: str,
    mocker: pytest_mock.MockerFixture,
) -> None:
    check_parent = mocker.patch.object(SkeletonReader, "_check_parent")

    with pytest.raises(SkeletonFormatError, match=re.escape(expected_message)):
        SkeletonReader()._node(3, data)

    check_parent.assert_not_called()


def test_reader_node(mocker: pytest_mock.MockerFixture) -> None:
    check_parent = mocker.patch.object(SkeletonReader, "_check_parent")
    data: dict[str, object] = {
        "position": [1, "2.5", 3],
        "radius": "0.4",
        "parent": "2",
        "level": 1.0,
        "length_from_base": 5,
    }

    actual = SkeletonReader()._node(3, data)

    assert SkeletonNode((1.0, 2.5, 3.0), 0.4, 2, 1, 5.0) == actual
    check_parent.assert_called_once_with(3, "2", 1.0, [1, "2.5", 3])


@pytest.mark.parametrize(
    ("index", "parent", "level", "position"),
    [
        (0, -1, 0, [0.0, 0.0, 0.0]),
        (0, -1, 2, [0.0, 0.0, 5.0]),
        (4, -1, 0, [3.0, 1.0, 0.0]),
        (4, -1, 0, [3.0, 1.0, 1e-10]),
        (4, 0, 1, [0.0, 0.0, 1.0]),
        (4, 3, 2, [0.0, 0.0, 1.0]),
    ],
)
def test_reader_check_parent_accepts(index: int, parent: int, level: int, position: list[float]) -> None:
    SkeletonReader._check_parent(index, parent, level, position)


@pytest.mark.parametrize(
    ("index", "parent", "level", "position"),
    [
        (4, -1, 1, [0.0, 0.0, 0.0]),
        (4, -1, 0, [0.0, 0.0, 0.5]),
        (4, 4, 0, [0.0, 0.0, 0.0]),
        (4, 7, 1, [0.0, 0.0, 0.0]),
        (4, -2, 1, [0.0, 0.0, 0.0]),
        (0, 0, 0, [0.0, 0.0, 0.0]),
    ],
)
def test_reader_check_parent_rejects(index: int, parent: int, level: int, position: list[float]) -> None:
    expected_message = f"nodes[{index}].parent: {parent} must be an earlier node"

    with pytest.raises(SkeletonFormatError, match=re.escape(expected_message)):
        SkeletonReader._check_parent(index, parent, level, position)
