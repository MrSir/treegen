from typing import Any

from treegen.blender.scene_collections import SceneCollections, create_scene_collections
from treegen.constants import (
    BRANCH_CURVE_PREFIX,
    CURVE_BEVEL_DEPTH,
    CURVE_BEVEL_RESOLUTION,
    CURVE_LEVEL_PROPERTY,
    CURVE_NODES_PROPERTY,
    CURVE_PARENT_PROPERTY,
    SKELETON_COLLECTION,
    SKELETON_LENGTH_KEY,
    SKELETON_LEVEL_KEY,
    SKELETON_NODES_KEY,
    SKELETON_PARENT_KEY,
    SKELETON_POSITION_KEY,
    SKELETON_RADIUS_KEY,
)
from treegen.services.geometry import vector_math
from treegen.services.skeleton.branch_skeleton import Branch, BranchSkeleton
from treegen.services.skeleton.skeleton_serialization import SkeletonFormatError, SkeletonReader


class SkeletonCurves:
    def __init__(self, bpy: Any, vector: Any, collections: SceneCollections, reader: SkeletonReader) -> None:
        self._bpy = bpy
        self._vector = vector
        self._collections = collections
        self._reader = reader

    def write(self, skeleton: BranchSkeleton) -> Any:
        collection = self._collections.fresh(SKELETON_COLLECTION)
        for branch in skeleton.branches():
            collection.objects.link(self._branch_object(skeleton, branch))
        return collection

    def read(self) -> BranchSkeleton:
        collection = self._bpy.data.collections.get(SKELETON_COLLECTION)
        if collection is None:
            raise SkeletonFormatError(f"collection {SKELETON_COLLECTION} not found in the .blend")
        nodes: dict[int, dict[str, Any]] = {}
        for curve_object in collection.objects:
            if CURVE_NODES_PROPERTY not in curve_object:
                continue
            nodes.update(self._branch_nodes(curve_object))
        return self._reader.read({SKELETON_NODES_KEY: self._ordered_nodes(nodes)})

    def _branch_object(self, skeleton: BranchSkeleton, branch: Branch) -> Any:
        name = f"{BRANCH_CURVE_PREFIX}{branch.identifier:05d}"
        curve = self._bpy.data.curves.new(name, "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = CURVE_BEVEL_DEPTH
        curve.bevel_resolution = CURVE_BEVEL_RESOLUTION
        curve.use_fill_caps = True
        spline = curve.splines.new("POLY")
        spline.points.add(len(branch.node_indices) - 1)
        for point, index in zip(spline.points, branch.node_indices):
            node = skeleton.nodes[index]
            point.co = (*node.position, 1.0)
            point.radius = node.radius
        curve_object = self._bpy.data.objects.new(name, curve)
        curve_object[CURVE_NODES_PROPERTY] = list(branch.node_indices)
        curve_object[CURVE_PARENT_PROPERTY] = skeleton.nodes[branch.node_indices[0]].parent
        curve_object[CURVE_LEVEL_PROPERTY] = branch.level
        return curve_object

    def _branch_nodes(self, curve_object: Any) -> dict[int, dict[str, Any]]:
        indices = [int(index) for index in curve_object[CURVE_NODES_PROPERTY]]
        if curve_object.type != "CURVE" or len(curve_object.data.splines) != 1:
            raise SkeletonFormatError(f"{curve_object.name}: needs to be a curve with exactly one spline")
        points = curve_object.data.splines[0].points
        if len(points) != len(indices):
            raise SkeletonFormatError(
                f"{curve_object.name}: has {len(points)} points, expected {len(indices)}; "
                "adding or removing points is not supported",
            )
        parents = [int(curve_object[CURVE_PARENT_PROPERTY])] + indices[:-1]
        return {
            index: {
                SKELETON_POSITION_KEY: tuple(curve_object.matrix_world @ self._vector(point.co[:3])),
                SKELETON_RADIUS_KEY: point.radius,
                SKELETON_PARENT_KEY: parent,
                SKELETON_LEVEL_KEY: int(curve_object[CURVE_LEVEL_PROPERTY]),
            }
            for index, point, parent in zip(indices, points, parents)
        }

    @staticmethod
    def _ordered_nodes(nodes: dict[int, dict[str, Any]]) -> list[dict[str, Any]]:
        if sorted(nodes) != list(range(len(nodes))):
            raise SkeletonFormatError(f"{SKELETON_COLLECTION}: node indices are not 0..{len(nodes) - 1}")
        ordered = [nodes[index] for index in range(len(nodes))]
        for index, node in enumerate(ordered):
            node[SKELETON_LENGTH_KEY] = SkeletonCurves._length_from_base(ordered, index, node)
        return ordered

    @staticmethod
    def _length_from_base(ordered: list[dict[str, Any]], index: int, node: dict[str, Any]) -> float:
        parent = node[SKELETON_PARENT_KEY]
        if not 0 <= parent < index:
            return 0.0
        return ordered[parent][SKELETON_LENGTH_KEY] + vector_math.distance(
            ordered[parent][SKELETON_POSITION_KEY],
            node[SKELETON_POSITION_KEY],
        )


def create_skeleton_curves() -> SkeletonCurves:
    import bpy
    from mathutils import Vector

    return SkeletonCurves(bpy, Vector, create_scene_collections(), SkeletonReader())
