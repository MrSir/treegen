import math
from collections.abc import Iterable
from dataclasses import dataclass

from treegen.constants import GEOMETRY_EPSILON
from treegen.services.geometry import vector_math
from treegen.services.geometry.polyline import Polyline
from treegen.services.geometry.vector_math import Vector3
from treegen.services.lod.lod_settings import TubeResolution
from treegen.services.meshing.mesh_data import MeshPart, MeshPartBuilder
from treegen.services.skeleton.branch_skeleton import Branch, BranchSkeleton
from treegen.services.species.species_parameters import BarkUvMapping, UvScales


@dataclass(frozen=True)
class TubeRing:
    position: Vector3
    radius: float
    along: float


class TubeMesher:
    def mesh(
        self,
        skeleton: BranchSkeleton,
        branches: Iterable[Branch],
        resolution: TubeResolution,
        uv_scales: UvScales,
    ) -> MeshPart:
        builder = MeshPartBuilder()
        for branch in branches:
            self._mesh_branch(builder, skeleton, branch, resolution, uv_scales)
        return builder.build()

    def _mesh_branch(
        self,
        builder: MeshPartBuilder,
        skeleton: BranchSkeleton,
        branch: Branch,
        resolution: TubeResolution,
        uv_scales: UvScales,
    ) -> None:
        if branch.length < GEOMETRY_EPSILON:
            return
        rings = self._rings(skeleton, branch, resolution.spans(branch.length, branch.level))
        segments = resolution.ring_segments(branch.base_radius)
        first_vertex = builder.vertex_count
        mapping = uv_scales.bark_mapping(branch.level)
        for ring, (tangent, normal) in zip(rings, self._frames([ring.position for ring in rings])):
            self._add_ring(builder, ring, tangent, normal, segments, mapping)
        self._add_ring_triangles(builder, first_vertex, len(rings), segments)

    @staticmethod
    def _rings(skeleton: BranchSkeleton, branch: Branch, spans: int) -> list[TubeRing]:
        nodes = [skeleton.nodes[index] for index in branch.node_indices]
        polyline = Polyline(node.position for node in nodes)
        rings: list[TubeRing] = []
        for span in range(spans + 1):
            sample = polyline.sample(polyline.length * span / spans)
            lower = nodes[sample.segment]
            upper = nodes[min(sample.segment + 1, len(nodes) - 1)]
            rings.append(
                TubeRing(
                    sample.position,
                    lower.radius + (upper.radius - lower.radius) * sample.fraction,
                    lower.length_from_base + (upper.length_from_base - lower.length_from_base) * sample.fraction,
                ),
            )
        return rings

    @staticmethod
    def _frames(points: list[Vector3]) -> list[tuple[Vector3, Vector3]]:
        last = len(points) - 1
        tangents = [
            vector_math.normalize(vector_math.subtract(points[min(index + 1, last)], points[max(index - 1, 0)]))
            for index in range(len(points))
        ]
        frames: list[tuple[Vector3, Vector3]] = []
        normal = vector_math.perpendicular(tangents[0])
        for tangent in tangents:
            transported = vector_math.remove_component(normal, tangent)
            normal = (
                transported
                if vector_math.length(transported) > GEOMETRY_EPSILON
                else vector_math.perpendicular(tangent)
            )
            normal = vector_math.normalize(normal)
            frames.append((tangent, normal))
        return frames

    @staticmethod
    def _add_ring(
        builder: MeshPartBuilder,
        ring: TubeRing,
        tangent: Vector3,
        normal: Vector3,
        segments: int,
        mapping: BarkUvMapping,
    ) -> None:
        binormal = vector_math.cross(tangent, normal)
        for segment in range(segments + 1):
            angle = 2.0 * math.pi * segment / segments
            radial = vector_math.normalize(
                vector_math.add(
                    vector_math.scale(normal, math.cos(angle)),
                    vector_math.scale(binormal, math.sin(angle)),
                ),
            )
            builder.add_vertex(
                vector_math.add(ring.position, vector_math.scale(radial, ring.radius)),
                radial,
                mapping.uv(segment / segments, ring.along),
            )

    @staticmethod
    def _add_ring_triangles(builder: MeshPartBuilder, first_vertex: int, ring_count: int, segments: int) -> None:
        stride = segments + 1
        for ring in range(ring_count - 1):
            for segment in range(segments):
                lower = first_vertex + ring * stride + segment
                upper = lower + stride
                builder.add_triangle(lower, lower + 1, upper + 1)
                builder.add_triangle(lower, upper + 1, upper)
