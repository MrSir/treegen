from dataclasses import dataclass, field
from typing import cast

from treegen.constants import (
    BRANCH_ANGLE_JITTER_FRACTION,
    BRANCH_LENGTH_JITTER_FRACTION,
    BRANCH_TWIST_JITTER_DEGREES,
    DEFAULT_LOD_BUDGETS,
    TRUNK_LEVEL,
)


@dataclass(frozen=True)
class HeightRange:
    minimum: float
    maximum: float


@dataclass(frozen=True)
class Gnarl:
    amplitude: float
    spacing: float


@dataclass(frozen=True)
class TrunkFork:
    at: float
    angle: float
    radius_ratio: float


@dataclass(frozen=True)
class TrunkStems:
    count: int
    spacing: float
    splay: float
    upturn: float
    outward_arc: float


@dataclass(frozen=True)
class TrunkParameters:
    radius: float
    flare: float
    taper: float
    wander: float = 0.0
    fork: TrunkFork | None = None
    curve: float = 0.0
    stems: TrunkStems | None = None
    gnarl: Gnarl | None = None
    segments_per_metre: tuple[float, ...] = ()


@dataclass(frozen=True)
class BranchLevelParameters:
    count: int
    start: float
    angle: float
    length_ratio: float
    radius_ratio: float
    gravity_bend: float
    twist: float
    wander: float = 0.0
    curve: float = 0.0
    twist_jitter: float = BRANCH_TWIST_JITTER_DEGREES
    angle_jitter: float = BRANCH_ANGLE_JITTER_FRACTION
    length_jitter: float = BRANCH_LENGTH_JITTER_FRACTION
    bare: "BareBranches | None" = None
    end_angle: float | None = None
    gnarl: Gnarl | None = None

    def is_bare_at(self, height_fraction: float) -> bool:
        return self.bare is not None and height_fraction < self.bare.below

    def angle_at(self, position: float) -> float:
        if self.end_angle is None:
            return self.angle
        return self.angle + (self.end_angle - self.angle) * min(1.0, max(0.0, position))

    def length_scale_at(self, height_fraction: float) -> float:
        return cast(BareBranches, self.bare).length if self.is_bare_at(height_fraction) else 1.0


@dataclass(frozen=True)
class BareBranches:
    below: float
    length: float


@dataclass(frozen=True)
class CrownEnvelope:
    profile: tuple[tuple[float, float], ...]

    def width_at(self, height_fraction: float) -> float:
        points = self.profile
        if height_fraction <= points[0][0]:
            return points[0][1]
        for (low_height, low_width), (high_height, high_width) in zip(points, points[1:]):
            if height_fraction <= high_height:
                span = high_height - low_height
                fraction = 0.0 if span <= 0.0 else (height_fraction - low_height) / span
                return low_width + (high_width - low_width) * fraction
        return points[-1][1]


@dataclass(frozen=True)
class LeafCardParameters:
    width: float
    height: float
    per_metre: float
    tilt: float
    atlas_grid: int
    keep_on_dropped_branches: bool = False
    lod_scales: tuple[float, ...] = ()
    hang: bool = False

    def lod_scale(self, lod: int) -> float:
        return self.lod_scales[lod] if lod < len(self.lod_scales) else 1.0


@dataclass(frozen=True)
class BranchBarkStrip:
    u_min: float
    u_max: float
    along: float


@dataclass(frozen=True)
class BarkUvMapping:
    u_offset: float
    u_span: float
    along: float

    def uv(self, around_fraction: float, along: float) -> tuple[float, float]:
        return (self.u_offset + self.u_span * around_fraction, self.along * along)


@dataclass(frozen=True)
class UvScales:
    bark_around: float
    bark_along: float
    card: float
    card_width: float | None = None
    branch_bark: BranchBarkStrip | None = None

    @property
    def card_u(self) -> float:
        return self.card if self.card_width is None else self.card_width

    def bark_mapping(self, level: int) -> BarkUvMapping:
        strip = self.branch_bark
        if strip is None or level == TRUNK_LEVEL:
            return BarkUvMapping(0.0, self.bark_around, self.bark_along)
        return BarkUvMapping(strip.u_min, strip.u_max - strip.u_min, strip.along)


@dataclass(frozen=True)
class SpeciesParameters:
    name: str
    height: HeightRange
    trunk: TrunkParameters
    branch_levels: tuple[BranchLevelParameters, ...]
    crown: CrownEnvelope
    leaf_cards: LeafCardParameters
    uv: UvScales
    lod_budgets: tuple[int, ...] = field(default=DEFAULT_LOD_BUDGETS)
    card_area_budgets: tuple[float, ...] = ()
    spread_lod_drops: bool = False

    def card_area_budget(self, lod: int) -> float | None:
        return self.card_area_budgets[lod] if lod < len(self.card_area_budgets) else None
