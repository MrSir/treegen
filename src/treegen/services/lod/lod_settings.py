import math
from dataclasses import dataclass

from treegen.constants import (
    GEOMETRY_EPSILON,
    LOD_CARD_DENSITY,
    LOD_RING_SEGMENTS,
    LOD_SEGMENTS_PER_METRE,
    MIN_RING_SEGMENTS,
    MIN_TUBE_SPANS,
    TRIANGLES_PER_QUAD,
    TRUNK_LEVEL,
)
from treegen.services.skeleton.branch_skeleton import Branch


@dataclass(frozen=True)
class LodSettings:
    lod: int
    ring_segments: int
    segments_per_metre: float
    card_density: float


def default_lod_settings() -> tuple[LodSettings, ...]:
    return tuple(
        LodSettings(lod, ring_segments, segments_per_metre, card_density)
        for lod, (ring_segments, segments_per_metre, card_density) in enumerate(
            zip(LOD_RING_SEGMENTS, LOD_SEGMENTS_PER_METRE, LOD_CARD_DENSITY),
        )
    )


class TubeResolution:
    def __init__(
        self,
        settings: LodSettings,
        reference_radius: float,
        trunk_segments_per_metre: float | None = None,
    ) -> None:
        self._settings = settings
        self._reference_radius = reference_radius
        self._trunk_segments_per_metre = trunk_segments_per_metre

    def ring_segments(self, radius: float) -> int:
        scaled = math.ceil(self._settings.ring_segments * math.sqrt(max(radius, 0.0) / self._reference_radius))
        return max(MIN_RING_SEGMENTS, min(self._settings.ring_segments, scaled))

    def spans(self, length: float, level: int | None = None) -> int:
        return max(MIN_TUBE_SPANS, math.ceil(length * self._segments_per_metre(level)))

    def _segments_per_metre(self, level: int | None) -> float:
        if level != TRUNK_LEVEL or self._trunk_segments_per_metre is None:
            return self._settings.segments_per_metre
        return self._trunk_segments_per_metre

    def triangles(self, branch: Branch) -> int:
        if branch.length < GEOMETRY_EPSILON:
            return 0
        return TRIANGLES_PER_QUAD * self.ring_segments(branch.base_radius) * self.spans(branch.length, branch.level)
