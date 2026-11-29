from collections.abc import Sequence
from typing import Any, cast

from treegen.constants import (
    GEOMETRY_EPSILON,
    NO_PARENT,
    SKELETON_LENGTH_KEY,
    SKELETON_LEVEL_KEY,
    SKELETON_NODES_KEY,
    SKELETON_PARENT_KEY,
    SKELETON_POSITION_KEY,
    SKELETON_RADIUS_KEY,
    TRUNK_LEVEL,
)
from treegen.services.geometry.vector_math import Vector3
from treegen.services.skeleton.branch_skeleton import BranchSkeleton, SkeletonNode


class SkeletonFormatError(ValueError):
    pass


class SkeletonWriter:
    def write(self, skeleton: BranchSkeleton) -> dict[str, list[dict[str, object]]]:
        return {SKELETON_NODES_KEY: [self._node(node) for node in skeleton.nodes]}

    @staticmethod
    def _node(node: SkeletonNode) -> dict[str, object]:
        return {
            SKELETON_POSITION_KEY: list(node.position),
            SKELETON_RADIUS_KEY: node.radius,
            SKELETON_PARENT_KEY: node.parent,
            SKELETON_LEVEL_KEY: node.level,
            SKELETON_LENGTH_KEY: node.length_from_base,
        }


class SkeletonReader:
    def read(self, data: object) -> BranchSkeleton:
        if (
            not isinstance(data, dict)
            or not isinstance(data.get(SKELETON_NODES_KEY), list)
            or not data[SKELETON_NODES_KEY]
        ):
            raise SkeletonFormatError(f"{SKELETON_NODES_KEY}: needs a non-empty list")
        return BranchSkeleton(tuple(self._node(index, node) for index, node in enumerate(data[SKELETON_NODES_KEY])))

    def _node(self, index: int, data: dict[str, Any]) -> SkeletonNode:
        required = (
            SKELETON_POSITION_KEY,
            SKELETON_RADIUS_KEY,
            SKELETON_PARENT_KEY,
            SKELETON_LEVEL_KEY,
            SKELETON_LENGTH_KEY,
        )
        missing = [key for key in required if key not in data]
        if missing:
            raise SkeletonFormatError(f"{SKELETON_NODES_KEY}[{index}]: missing {', '.join(missing)}")
        self._check_parent(index, data[SKELETON_PARENT_KEY], data[SKELETON_LEVEL_KEY], data[SKELETON_POSITION_KEY])
        return SkeletonNode(
            position=cast(Vector3, tuple(float(value) for value in data[SKELETON_POSITION_KEY])),
            radius=float(data[SKELETON_RADIUS_KEY]),
            parent=int(data[SKELETON_PARENT_KEY]),
            level=int(data[SKELETON_LEVEL_KEY]),
            length_from_base=float(data[SKELETON_LENGTH_KEY]),
        )

    @staticmethod
    def _check_parent(index: int, parent: int, level: int, position: Sequence[float]) -> None:
        if parent == NO_PARENT and (index == 0 or (level == TRUNK_LEVEL and abs(position[2]) <= GEOMETRY_EPSILON)):
            return
        if 0 <= parent < index:
            return
        raise SkeletonFormatError(
            f"{SKELETON_NODES_KEY}[{index}].{SKELETON_PARENT_KEY}: {parent} must be an earlier node",
        )
