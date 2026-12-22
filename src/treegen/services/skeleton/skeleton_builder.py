import math
import random
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import cast

from treegen.constants import (
    BRANCH_END_FRACTION,
    BRANCH_POSITION_JITTER,
    BRANCH_TIP_RADIUS_FRACTION,
    CROWN_BRANCH_LEVEL,
    GEOMETRY_EPSILON,
    MIN_BRANCH_LENGTH,
    MIN_SKELETON_SPANS,
    NO_PARENT,
    SKELETON_NODE_SPACING,
    STEM_AZIMUTH_JITTER_DEGREES,
    STEM_LENGTH_SHORTFALL,
    STEM_SPLAY_JITTER_FRACTION,
    TRUNK_FLARE_EXTENT,
    TRUNK_LEAN_MAX_DEGREES,
    TRUNK_LEVEL,
    UP,
    WANDER_PERSISTENCE,
)
from treegen.services.geometry import vector_math
from treegen.services.geometry.polyline import Polyline
from treegen.services.geometry.vector_math import Vector3
from treegen.services.skeleton.branch_skeleton import BranchSkeleton, SkeletonNode
from treegen.services.skeleton.gnarl_offsets import GnarlOffsets
from treegen.services.species.species_parameters import (
    BranchLevelParameters,
    CrownEnvelope,
    Gnarl,
    SpeciesParameters,
    TrunkFork,
    TrunkParameters,
    TrunkStems,
)


@dataclass(frozen=True)
class Kink:
    span: int
    axis: Vector3
    angle: float


@dataclass(frozen=True)
class Outward:
    direction: Vector3
    arc: float


@dataclass(frozen=True)
class GrowthRequest:
    start_position: Vector3
    start_length: float
    parent_index: int
    direction: Vector3
    length: float
    gravity_bend: float
    level: int
    radius_at: Callable[[float], float]
    wander: float = 0.0
    kink: Kink | None = None
    curve: float = 0.0
    outward: Outward | None = None
    gnarl: Gnarl | None = None


@dataclass(frozen=True)
class GrownBranch:
    node_indices: tuple[int, ...]
    length: float
    outward: Outward | None = None
    bumps: tuple[Vector3, ...] = ()

    def smooth_length(self, polyline: Polyline) -> float:
        return self.length if self.bumps else polyline.length

    def smooth_position(self, nodes: list[SkeletonNode], index: int) -> Vector3:
        position = nodes[self.node_indices[index]].position
        return vector_math.subtract(position, self.bumps[index]) if self.bumps else position


@dataclass(frozen=True)
class ChildSpan:
    low: float
    high: float
    count: int
    reference_length: float


class SkeletonBuilder:
    def build(self, parameters: SpeciesParameters, rng: random.Random) -> BranchSkeleton:
        nodes: list[SkeletonNode] = []
        height = rng.uniform(parameters.height.minimum, parameters.height.maximum)
        parents = self._leaders(nodes, parameters.trunk, height, rng)
        for level_number, level in enumerate(parameters.branch_levels, start=1):
            parents = [
                child
                for parent in parents
                for child in self._grow_children(nodes, parent, level, level_number, parameters.crown, height, rng)
            ]
        return self._fit_height(nodes, height)

    def _leaders(
        self,
        nodes: list[SkeletonNode],
        trunk: TrunkParameters,
        height: float,
        rng: random.Random,
    ) -> list[GrownBranch]:
        if trunk.stems is not None:
            return self._stems(nodes, trunk, height, rng)
        trunk_request = self._trunk_request(trunk, height, rng)
        grown = self._grow(nodes, trunk_request, rng)
        return [grown] + self._co_leaders(nodes, grown, trunk_request, trunk, rng)

    def _stems(
        self,
        nodes: list[SkeletonNode],
        trunk: TrunkParameters,
        height: float,
        rng: random.Random,
    ) -> list[GrownBranch]:
        first_azimuth = rng.uniform(0.0, 2.0 * math.pi)
        requests = [
            self._stem_request(trunk, height, first_azimuth, index, rng)
            for index in range(cast(TrunkStems, trunk.stems).count)
        ]
        return [self._grow(nodes, request, rng) for request in requests]

    def _stem_request(
        self,
        trunk: TrunkParameters,
        height: float,
        first_azimuth: float,
        index: int,
        rng: random.Random,
    ) -> GrowthRequest:
        stems = cast(TrunkStems, trunk.stems)
        jitter = math.radians(rng.uniform(-STEM_AZIMUTH_JITTER_DEGREES, STEM_AZIMUTH_JITTER_DEGREES))
        outward = vector_math.rotate((1.0, 0.0, 0.0), UP, first_azimuth + 2.0 * math.pi * index / stems.count + jitter)
        splay = math.radians(stems.splay * (1.0 + rng.uniform(-STEM_SPLAY_JITTER_FRACTION, STEM_SPLAY_JITTER_FRACTION)))
        return GrowthRequest(
            start_position=vector_math.scale(outward, stems.spacing),
            start_length=0.0,
            parent_index=NO_PARENT,
            direction=vector_math.rotate(UP, vector_math.cross(UP, outward), splay),
            length=height * (1.0 - rng.uniform(0.0, STEM_LENGTH_SHORTFALL)),
            gravity_bend=-stems.upturn,
            level=TRUNK_LEVEL,
            radius_at=lambda t: self._trunk_radius(trunk, t),
            wander=math.radians(trunk.wander),
            curve=math.radians(trunk.curve),
            outward=Outward(outward, math.radians(stems.outward_arc)),
            gnarl=trunk.gnarl,
        )

    def _trunk_request(self, trunk: TrunkParameters, height: float, rng: random.Random) -> GrowthRequest:
        azimuth = rng.uniform(0.0, 2.0 * math.pi)
        lean = math.radians(rng.uniform(0.0, TRUNK_LEAN_MAX_DEGREES))
        lean_axis = vector_math.rotate((1.0, 0.0, 0.0), UP, azimuth)
        spans = self._spans(height)
        kink = self._fork_kink(trunk.fork, spans, rng)
        return GrowthRequest(
            start_position=(0.0, 0.0, 0.0),
            start_length=0.0,
            parent_index=NO_PARENT,
            direction=vector_math.rotate(UP, lean_axis, lean),
            length=height,
            gravity_bend=0.0,
            level=TRUNK_LEVEL,
            radius_at=lambda t: self._leader_radius(trunk, t, kink is not None and t * spans > kink.span),
            wander=math.radians(trunk.wander),
            kink=kink,
            curve=math.radians(trunk.curve),
            gnarl=trunk.gnarl,
        )

    @staticmethod
    def _fork_kink(fork: TrunkFork | None, spans: int, rng: random.Random) -> Kink | None:
        if fork is None:
            return None
        axis = vector_math.rotate((1.0, 0.0, 0.0), UP, rng.uniform(0.0, 2.0 * math.pi))
        return Kink(max(1, min(spans - 1, round(fork.at * spans))), axis, math.radians(0.5 * fork.angle))

    def _co_leaders(
        self,
        nodes: list[SkeletonNode],
        trunk: GrownBranch,
        trunk_request: GrowthRequest,
        trunk_parameters: TrunkParameters,
        rng: random.Random,
    ) -> list[GrownBranch]:
        kink = trunk_request.kink
        if kink is None:
            return []
        fork_node = nodes[trunk.node_indices[kink.span]]
        before = vector_math.normalize(
            vector_math.subtract(
                trunk.smooth_position(nodes, kink.span),
                trunk.smooth_position(nodes, kink.span - 1),
            ),
        )
        start = kink.span / (len(trunk.node_indices) - 1)
        request = GrowthRequest(
            start_position=fork_node.position,
            start_length=fork_node.length_from_base,
            parent_index=trunk.node_indices[kink.span],
            direction=vector_math.rotate(before, kink.axis, -kink.angle),
            length=trunk.length * (1.0 - start),
            gravity_bend=0.0,
            level=TRUNK_LEVEL,
            radius_at=lambda t: self._leader_radius(trunk_parameters, start + (1.0 - start) * t, True),
            wander=trunk_request.wander,
            curve=trunk_request.curve,
            gnarl=trunk_request.gnarl,
        )
        return [self._grow(nodes, request, rng)]

    def _leader_radius(self, trunk: TrunkParameters, t: float, past_fork: bool) -> float:
        return self._trunk_radius(trunk, t) * (cast(TrunkFork, trunk.fork).radius_ratio if past_fork else 1.0)

    @staticmethod
    def _trunk_radius(trunk: TrunkParameters, t: float) -> float:
        flare = 1.0 + (trunk.flare - 1.0) * max(0.0, 1.0 - t / TRUNK_FLARE_EXTENT) ** 2
        return trunk.radius * (1.0 - (1.0 - trunk.taper) * t) * flare

    @staticmethod
    def _branch_radius(base_radius: float, t: float) -> float:
        return base_radius * (1.0 - (1.0 - BRANCH_TIP_RADIUS_FRACTION) * t)

    @staticmethod
    def _spans(length: float) -> int:
        return max(MIN_SKELETON_SPANS, math.ceil(length / SKELETON_NODE_SPACING))

    def _grow(self, nodes: list[SkeletonNode], request: GrowthRequest, rng: random.Random) -> GrownBranch:
        spans = self._spans(request.length)
        step = request.length / spans
        position = request.start_position
        heading = request.direction
        bend = (0.0, 0.0, 0.0)
        curl_axis = self._curl_axis(request, rng)
        gnarl = GnarlOffsets(request.gnarl, rng)
        along = request.start_length
        nodes.append(SkeletonNode(position, request.radius_at(0.0), request.parent_index, request.level, along))
        indices = [len(nodes) - 1]
        bumps: list[Vector3] = [(0.0, 0.0, 0.0)]
        for span in range(1, spans + 1):
            heading = self._kinked(heading, request.kink, span)
            heading = self._curled(heading, curl_axis, request.curve * step)
            heading = vector_math.normalize(vector_math.add(heading, (0.0, 0.0, -request.gravity_bend * step)))
            bend = self._wandered(bend, heading, request.wander * step, rng)
            direction = vector_math.normalize(vector_math.add(heading, bend))
            position = vector_math.add(position, vector_math.scale(direction, step))
            along += step
            bumps.append(gnarl.at(span * step, heading))
            nodes.append(
                SkeletonNode(
                    vector_math.add(position, bumps[-1]),
                    request.radius_at(span / spans),
                    indices[-1],
                    request.level,
                    along,
                ),
            )
            indices.append(len(nodes) - 1)
        return GrownBranch(
            tuple(indices),
            request.length,
            request.outward,
            () if request.gnarl is None else tuple(bumps),
        )

    @staticmethod
    def _curl_axis(request: GrowthRequest, rng: random.Random) -> Vector3 | None:
        if request.curve <= 0.0:
            return None
        return vector_math.rotate(
            vector_math.perpendicular(request.direction),
            request.direction,
            rng.uniform(0.0, 2.0 * math.pi),
        )

    @staticmethod
    def _curled(heading: Vector3, axis: Vector3 | None, angle: float) -> Vector3:
        if axis is None:
            return heading
        return vector_math.rotate(heading, axis, angle)

    @staticmethod
    def _kinked(direction: Vector3, kink: Kink | None, span: int) -> Vector3:
        if kink is None or span != kink.span + 1:
            return direction
        return vector_math.rotate(direction, kink.axis, kink.angle)

    @staticmethod
    def _wandered(bend: Vector3, direction: Vector3, amount: float, rng: random.Random) -> Vector3:
        if amount <= 0.0:
            return bend
        side = vector_math.rotate(vector_math.perpendicular(direction), direction, rng.uniform(0.0, 2.0 * math.pi))
        return vector_math.add(vector_math.scale(bend, WANDER_PERSISTENCE), vector_math.scale(side, amount))

    def _grow_children(
        self,
        nodes: list[SkeletonNode],
        parent: GrownBranch,
        level: BranchLevelParameters,
        level_number: int,
        crown: CrownEnvelope,
        height: float,
        rng: random.Random,
    ) -> list[GrownBranch]:
        polyline = Polyline(nodes[index].position for index in parent.node_indices)
        span = self._child_span(nodes, parent, polyline, level)
        requests = [
            self._child_request(nodes, parent, polyline, span, level, level_number, crown, height, child, rng)
            for child in range(span.count)
        ]
        return [self._grow(nodes, request, rng) for request in requests if request is not None]

    @staticmethod
    def _fork_offset(nodes: list[SkeletonNode], parent: GrownBranch) -> float:
        first = nodes[parent.node_indices[0]]
        return first.length_from_base if first.level == TRUNK_LEVEL else 0.0

    @staticmethod
    def _child_span(
        nodes: list[SkeletonNode],
        parent: GrownBranch,
        polyline: Polyline,
        level: BranchLevelParameters,
    ) -> ChildSpan:
        offset = SkeletonBuilder._fork_offset(nodes, parent)
        if offset <= 0.0:
            return ChildSpan(
                level.start * polyline.length,
                BRANCH_END_FRACTION * polyline.length,
                level.count,
                parent.length,
            )
        smooth_length = parent.smooth_length(polyline)
        path = offset + smooth_length
        low = max(level.start * path, offset)
        high = BRANCH_END_FRACTION * path
        full = (BRANCH_END_FRACTION - level.start) * path
        count = round(level.count * (high - low) / full) if high > low and full > 0.0 else 0
        stretch = polyline.length / smooth_length
        return ChildSpan((low - offset) * stretch, (high - offset) * stretch, count, path)

    def _child_request(
        self,
        nodes: list[SkeletonNode],
        parent: GrownBranch,
        polyline: Polyline,
        span: ChildSpan,
        level: BranchLevelParameters,
        level_number: int,
        crown: CrownEnvelope,
        height: float,
        child: int,
        rng: random.Random,
    ) -> GrowthRequest | None:
        slot = (child + 0.5 + rng.uniform(-BRANCH_POSITION_JITTER, BRANCH_POSITION_JITTER)) / span.count
        sample = polyline.sample(span.low + (span.high - span.low) * slot)
        length = (
            level.length_ratio
            * span.reference_length
            * (1.0 + rng.uniform(-level.length_jitter, level.length_jitter))
            * (crown.width_at(sample.position[2] / height) if level_number == CROWN_BRANCH_LEVEL else 1.0)
            * level.length_scale_at(sample.position[2] / height)
        )
        roll = math.radians(child * level.twist + rng.uniform(-level.twist_jitter, level.twist_jitter))
        lower = nodes[parent.node_indices[sample.segment]]
        upper = nodes[parent.node_indices[sample.segment + 1]]
        start_length = lower.length_from_base + (upper.length_from_base - lower.length_from_base) * sample.fraction
        angle = math.radians(
            level.angle_at(self._position_on_path(nodes, parent, span, level, start_length, slot))
            * (1.0 + rng.uniform(-level.angle_jitter, level.angle_jitter)),
        )
        if length < MIN_BRANCH_LENGTH:
            return None
        base_radius = level.radius_ratio * (lower.radius + (upper.radius - lower.radius) * sample.fraction)
        parent_direction = polyline.direction(sample.segment)
        return GrowthRequest(
            start_position=sample.position,
            start_length=start_length,
            parent_index=parent.node_indices[sample.segment],
            direction=self._child_direction(parent, parent_direction, roll, angle),
            length=length,
            gravity_bend=level.gravity_bend,
            level=level_number,
            radius_at=lambda t: self._branch_radius(base_radius, t),
            wander=math.radians(level.wander),
            curve=math.radians(level.curve),
            gnarl=level.gnarl,
        )

    def _position_on_path(
        self,
        nodes: list[SkeletonNode],
        parent: GrownBranch,
        span: ChildSpan,
        level: BranchLevelParameters,
        along: float,
        slot: float,
    ) -> float:
        if self._fork_offset(nodes, parent) <= 0.0:
            return slot
        start = level.start * span.reference_length
        return (along - start) / (BRANCH_END_FRACTION * span.reference_length - start)

    @staticmethod
    def _child_direction(parent: GrownBranch, parent_direction: Vector3, roll: float, angle: float) -> Vector3:
        if parent.outward is None:
            roll_axis = vector_math.rotate(vector_math.perpendicular(parent_direction), parent_direction, roll)
            return vector_math.rotate(parent_direction, roll_axis, angle)
        spread = parent.outward.arc * ((roll / (2.0 * math.pi)) % 1.0 - 0.5)
        target = vector_math.rotate(parent.outward.direction, UP, spread)
        axis = vector_math.cross(parent_direction, target)
        if vector_math.length(axis) <= GEOMETRY_EPSILON:
            axis = vector_math.perpendicular(parent_direction)
        return vector_math.rotate(parent_direction, vector_math.normalize(axis), angle)

    @staticmethod
    def _fit_height(nodes: list[SkeletonNode], height: float) -> BranchSkeleton:
        factor = height / max(node.position[2] for node in nodes)
        return BranchSkeleton(
            tuple(
                replace(
                    node,
                    position=vector_math.scale(node.position, factor),
                    length_from_base=node.length_from_base * factor,
                )
                for node in nodes
            ),
        )
