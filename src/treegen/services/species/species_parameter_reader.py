import json
from pathlib import Path
from typing import Any, TypeAlias, TypeVar

from treegen.constants import (
    ATLAS_GRIDS,
    BARE_BRANCH_BELOW_LIMITS,
    BARE_BRANCH_LENGTH_LIMITS,
    BARK_UV_SCALE_LIMITS,
    BRANCH_ANGLE_JITTER_FRACTION,
    BRANCH_ANGLE_JITTER_LIMITS,
    BRANCH_ANGLE_LIMITS,
    BRANCH_BARK_U_LIMITS,
    BRANCH_COUNT_LIMITS,
    BRANCH_GRAVITY_BEND_LIMITS,
    BRANCH_LENGTH_JITTER_FRACTION,
    BRANCH_LENGTH_JITTER_LIMITS,
    BRANCH_LENGTH_RATIO_LIMITS,
    BRANCH_LEVEL_COUNT_LIMITS,
    BRANCH_RADIUS_RATIO_LIMITS,
    BRANCH_START_LIMITS,
    BRANCH_TWIST_JITTER_DEGREES,
    BRANCH_TWIST_JITTER_LIMITS,
    BRANCH_TWIST_LIMITS,
    CARD_AREA_BUDGET_LIMITS,
    CARD_LOD_SCALE_LIMITS,
    CARD_PER_METRE_LIMITS,
    CARD_SIZE_LIMITS,
    CARD_TILT_LIMITS,
    CARD_UV_SCALE_LIMITS,
    CROWN_HEIGHT_FRACTION_LIMITS,
    CROWN_PROFILE_MIN_POINTS,
    CROWN_WIDTH_FRACTION_LIMITS,
    CURVE_LIMITS,
    DEFAULT_LOD_BUDGETS,
    GNARL_AMPLITUDE_LIMITS,
    GNARL_SPACING_LIMITS,
    HEIGHT_LIMITS,
    LOD_BUDGET_LIMITS,
    LOD_COUNT,
    SEGMENTS_PER_METRE_LIMITS,
    TRUNK_FLARE_LIMITS,
    TRUNK_FORK_ANGLE_LIMITS,
    TRUNK_FORK_AT_LIMITS,
    TRUNK_FORK_RADIUS_RATIO_LIMITS,
    TRUNK_RADIUS_LIMITS,
    TRUNK_STEM_COUNT_LIMITS,
    TRUNK_STEM_OUTWARD_ARC_LIMITS,
    TRUNK_STEM_SPACING_LIMITS,
    TRUNK_STEM_SPLAY_LIMITS,
    TRUNK_STEM_UPTURN_LIMITS,
    TRUNK_TAPER_LIMITS,
    WANDER_LIMITS,
)
from treegen.services.species.species_parameters import (
    BareBranches,
    BranchBarkStrip,
    BranchLevelParameters,
    CrownEnvelope,
    Gnarl,
    HeightRange,
    LeafCardParameters,
    SpeciesParameters,
    TrunkFork,
    TrunkParameters,
    TrunkStems,
    UvScales,
)

Limits: TypeAlias = tuple[float, float]
Number = TypeVar("Number", int, float)


class SpeciesParameterError(ValueError):
    def __init__(self, field_path: str, problem: str) -> None:
        super().__init__(f"{field_path}: {problem}")
        self.field_path = field_path


class FieldReader:
    def __init__(self, value: Any, path: str) -> None:
        self._value = value
        self._path = path

    @property
    def path(self) -> str:
        return self._path

    @property
    def raw(self) -> Any:
        return self._value

    def child_path(self, key: str) -> str:
        return f"{self._path}.{key}" if self._path else str(key)

    def has(self, key: str) -> bool:
        return key in self._mapping()

    def section(self, key: str) -> "FieldReader":
        return FieldReader(self._required(key, dict, "an object"), self.child_path(key))

    def sequence(self, key: str, count_limits: Limits) -> "FieldReader":
        values = self._required(key, list, "a list")
        path = self.child_path(key)
        if not count_limits[0] <= len(values) <= count_limits[1]:
            raise SpeciesParameterError(
                path,
                f"needs {count_limits[0]} to {count_limits[1]} entries, has {len(values)}",
            )
        return FieldReader(values, path)

    def items(self, key: str, count_limits: Limits) -> tuple["FieldReader", ...]:
        values = self.sequence(key, count_limits)
        return tuple(FieldReader(value, f"{values.path}[{index}]") for index, value in enumerate(values.raw))

    def text(self, key: str) -> str:
        return self._required(key, str, "a string")

    def flag(self, key: str) -> bool:
        return self._required(key, bool, "true or false")

    def number(self, key: str, limits: Limits) -> float:
        return self._in_range(key, float(self._numeric(key)), limits)

    def integer(self, key: str, limits: Limits) -> int:
        value = self._numeric(key)
        if not float(value).is_integer():
            raise SpeciesParameterError(self.child_path(key), f"must be a whole number, is {value}")
        return self._in_range(key, int(value), limits)

    def choice(self, key: str, options: tuple[int, ...]) -> int:
        value = self.integer(key, (min(options), max(options)))
        if value not in options:
            raise SpeciesParameterError(self.child_path(key), f"must be one of {list(options)}, is {value}")
        return value

    def element_number(self, index: int, limits: Limits) -> float:
        return float(self._element(index, limits))

    def element_integer(self, index: int, limits: Limits) -> int:
        element = self._element(index, limits)
        if not float(element).is_integer():
            raise SpeciesParameterError(f"{self._path}[{index}]", f"must be a whole number, is {element}")
        return int(element)

    def _element(self, index: int, limits: Limits) -> float:
        path = f"{self._path}[{index}]"
        if not isinstance(self._value, list) or index >= len(self._value):
            raise SpeciesParameterError(path, "missing")
        element = self._value[index]
        if isinstance(element, bool) or not isinstance(element, (int, float)):
            raise SpeciesParameterError(path, "must be a number")
        if not limits[0] <= element <= limits[1]:
            raise SpeciesParameterError(path, f"{element} is outside [{limits[0]}, {limits[1]}]")
        return element

    def _mapping(self) -> dict[str, Any]:
        if not isinstance(self._value, dict):
            raise SpeciesParameterError(self._path or "species", "must be an object")
        return self._value

    def _required(self, key: str, expected_type: type | tuple[type, ...], description: str) -> Any:
        mapping = self._mapping()
        if key not in mapping:
            raise SpeciesParameterError(self.child_path(key), "missing")
        if not isinstance(mapping[key], expected_type):
            raise SpeciesParameterError(self.child_path(key), f"must be {description}")
        return mapping[key]

    def _numeric(self, key: str) -> float:
        value = self._required(key, (int, float), "a number")
        if isinstance(value, bool):
            raise SpeciesParameterError(self.child_path(key), "must be a number")
        return value

    def _in_range(self, key: str, value: Number, limits: Limits) -> Number:
        if not limits[0] <= value <= limits[1]:
            raise SpeciesParameterError(self.child_path(key), f"{value} is outside [{limits[0]}, {limits[1]}]")
        return value


class SpeciesParameterReader:
    def read_file(self, path: str | Path) -> SpeciesParameters:
        with open(path, encoding="utf-8") as species_file:
            return self.read(json.load(species_file))

    def read(self, data: Any) -> SpeciesParameters:
        fields = FieldReader(data, "")
        return SpeciesParameters(
            name=fields.text("name"),
            height=self._height(fields.section("height")),
            trunk=self._trunk(fields.section("trunk")),
            branch_levels=tuple(
                self._branch_level(level) for level in fields.items("branch_levels", BRANCH_LEVEL_COUNT_LIMITS)
            ),
            crown=self._crown(fields.section("crown")),
            leaf_cards=self._leaf_cards(fields.section("leaf_cards")),
            uv=self._uv(fields.section("uv")),
            lod_budgets=self._lod_budgets(fields),
            card_area_budgets=self._card_area_budgets(fields),
            spread_lod_drops=fields.flag("spread_lod_drops") if fields.has("spread_lod_drops") else False,
        )

    def _height(self, fields: FieldReader) -> HeightRange:
        minimum = fields.number("min", HEIGHT_LIMITS)
        maximum = fields.number("max", HEIGHT_LIMITS)
        if maximum < minimum:
            raise SpeciesParameterError(fields.child_path("max"), f"{maximum} is below min {minimum}")
        return HeightRange(minimum, maximum)

    def _trunk(self, fields: FieldReader) -> TrunkParameters:
        if fields.has("fork") and fields.has("stems"):
            raise SpeciesParameterError(fields.child_path("stems"), "can't be used together with fork")
        return TrunkParameters(
            radius=fields.number("radius", TRUNK_RADIUS_LIMITS),
            flare=fields.number("flare", TRUNK_FLARE_LIMITS),
            taper=fields.number("taper", TRUNK_TAPER_LIMITS),
            wander=self._wander(fields),
            fork=self._fork(fields.section("fork")) if fields.has("fork") else None,
            curve=self._curve(fields),
            stems=self._stems(fields.section("stems")) if fields.has("stems") else None,
            gnarl=self._gnarl(fields.section("gnarl")) if fields.has("gnarl") else None,
            segments_per_metre=self._segments_per_metre(fields),
        )

    @staticmethod
    def _segments_per_metre(fields: FieldReader) -> tuple[float, ...]:
        if not fields.has("segments_per_metre"):
            return ()
        values = fields.sequence("segments_per_metre", (1, LOD_COUNT))
        return tuple(values.element_number(index, SEGMENTS_PER_METRE_LIMITS) for index in range(len(values.raw)))

    @staticmethod
    def _gnarl(fields: FieldReader) -> Gnarl:
        return Gnarl(
            amplitude=fields.number("amplitude", GNARL_AMPLITUDE_LIMITS),
            spacing=fields.number("spacing", GNARL_SPACING_LIMITS),
        )

    @staticmethod
    def _wander(fields: FieldReader) -> float:
        return fields.number("wander", WANDER_LIMITS) if fields.has("wander") else 0.0

    @staticmethod
    def _curve(fields: FieldReader) -> float:
        return fields.number("curve", CURVE_LIMITS) if fields.has("curve") else 0.0

    @staticmethod
    def _stems(fields: FieldReader) -> TrunkStems:
        return TrunkStems(
            count=fields.integer("count", TRUNK_STEM_COUNT_LIMITS),
            spacing=fields.number("spacing", TRUNK_STEM_SPACING_LIMITS),
            splay=fields.number("splay", TRUNK_STEM_SPLAY_LIMITS),
            upturn=fields.number("upturn", TRUNK_STEM_UPTURN_LIMITS),
            outward_arc=fields.number("outward_arc", TRUNK_STEM_OUTWARD_ARC_LIMITS),
        )

    @staticmethod
    def _fork(fields: FieldReader) -> TrunkFork:
        return TrunkFork(
            at=fields.number("at", TRUNK_FORK_AT_LIMITS),
            angle=fields.number("angle", TRUNK_FORK_ANGLE_LIMITS),
            radius_ratio=fields.number("radius_ratio", TRUNK_FORK_RADIUS_RATIO_LIMITS),
        )

    def _branch_level(self, fields: FieldReader) -> BranchLevelParameters:
        return BranchLevelParameters(
            count=fields.integer("count", BRANCH_COUNT_LIMITS),
            start=fields.number("start", BRANCH_START_LIMITS),
            angle=fields.number("angle", BRANCH_ANGLE_LIMITS),
            length_ratio=fields.number("length_ratio", BRANCH_LENGTH_RATIO_LIMITS),
            radius_ratio=fields.number("radius_ratio", BRANCH_RADIUS_RATIO_LIMITS),
            gravity_bend=fields.number("gravity_bend", BRANCH_GRAVITY_BEND_LIMITS),
            twist=fields.number("twist", BRANCH_TWIST_LIMITS),
            wander=self._wander(fields),
            curve=self._curve(fields),
            twist_jitter=self._optional(
                fields,
                "twist_jitter",
                BRANCH_TWIST_JITTER_LIMITS,
                BRANCH_TWIST_JITTER_DEGREES,
            ),
            angle_jitter=self._optional(
                fields,
                "angle_jitter",
                BRANCH_ANGLE_JITTER_LIMITS,
                BRANCH_ANGLE_JITTER_FRACTION,
            ),
            length_jitter=self._optional(
                fields,
                "length_jitter",
                BRANCH_LENGTH_JITTER_LIMITS,
                BRANCH_LENGTH_JITTER_FRACTION,
            ),
            bare=self._bare(fields.section("bare")) if fields.has("bare") else None,
            end_angle=fields.number("end_angle", BRANCH_ANGLE_LIMITS) if fields.has("end_angle") else None,
            gnarl=self._gnarl(fields.section("gnarl")) if fields.has("gnarl") else None,
        )

    @staticmethod
    def _bare(fields: FieldReader) -> BareBranches:
        return BareBranches(
            below=fields.number("below", BARE_BRANCH_BELOW_LIMITS),
            length=fields.number("length", BARE_BRANCH_LENGTH_LIMITS),
        )

    @staticmethod
    def _optional(fields: FieldReader, name: str, limits: Limits, default: float) -> float:
        return fields.number(name, limits) if fields.has(name) else default

    def _crown(self, fields: FieldReader) -> CrownEnvelope:
        points = fields.items("profile", (CROWN_PROFILE_MIN_POINTS, float("inf")))
        profile = tuple(
            (
                point.element_number(0, CROWN_HEIGHT_FRACTION_LIMITS),
                point.element_number(1, CROWN_WIDTH_FRACTION_LIMITS),
            )
            for point in points
        )
        for index, (previous, current) in enumerate(zip(profile, profile[1:]), start=1):
            if current[0] < previous[0]:
                raise SpeciesParameterError(points[index].path, "height fractions must not decrease")
        return CrownEnvelope(profile)

    def _leaf_cards(self, fields: FieldReader) -> LeafCardParameters:
        return LeafCardParameters(
            width=fields.number("width", CARD_SIZE_LIMITS),
            height=fields.number("height", CARD_SIZE_LIMITS),
            per_metre=fields.number("per_metre", CARD_PER_METRE_LIMITS),
            tilt=fields.number("tilt", CARD_TILT_LIMITS),
            atlas_grid=fields.choice("atlas_grid", ATLAS_GRIDS),
            keep_on_dropped_branches=fields.flag("keep_on_dropped_branches")
            if fields.has("keep_on_dropped_branches")
            else False,
            lod_scales=self._card_lod_scales(fields),
            hang=fields.flag("hang") if fields.has("hang") else False,
        )

    @staticmethod
    def _card_lod_scales(fields: FieldReader) -> tuple[float, ...]:
        if not fields.has("lod_scales"):
            return ()
        scales = fields.sequence("lod_scales", (LOD_COUNT, LOD_COUNT))
        return tuple(scales.element_number(index, CARD_LOD_SCALE_LIMITS) for index in range(LOD_COUNT))

    def _uv(self, fields: FieldReader) -> UvScales:
        return UvScales(
            bark_around=fields.number("bark_around", BARK_UV_SCALE_LIMITS),
            bark_along=fields.number("bark_along", BARK_UV_SCALE_LIMITS),
            card=fields.number("card", CARD_UV_SCALE_LIMITS),
            card_width=fields.number("card_width", CARD_UV_SCALE_LIMITS) if fields.has("card_width") else None,
            branch_bark=self._branch_bark(fields.section("branch_bark")) if fields.has("branch_bark") else None,
        )

    @staticmethod
    def _branch_bark(fields: FieldReader) -> BranchBarkStrip:
        u_range = fields.sequence("u", (2, 2))
        u_min = u_range.element_number(0, BRANCH_BARK_U_LIMITS)
        u_max = u_range.element_number(1, BRANCH_BARK_U_LIMITS)
        if u_max <= u_min:
            raise SpeciesParameterError(u_range.path, f"{u_max} must be above {u_min}")
        return BranchBarkStrip(u_min=u_min, u_max=u_max, along=fields.number("along", BARK_UV_SCALE_LIMITS))

    def _lod_budgets(self, fields: FieldReader) -> tuple[int, ...]:
        if not fields.has("lod_budgets"):
            return DEFAULT_LOD_BUDGETS
        budgets = fields.sequence("lod_budgets", (LOD_COUNT, LOD_COUNT))
        return tuple(budgets.element_integer(index, LOD_BUDGET_LIMITS) for index in range(LOD_COUNT))

    def _card_area_budgets(self, fields: FieldReader) -> tuple[float, ...]:
        if not fields.has("card_area_budgets"):
            return ()
        budgets = fields.sequence("card_area_budgets", (1, LOD_COUNT))
        return tuple(budgets.element_number(index, CARD_AREA_BUDGET_LIMITS) for index in range(len(budgets.raw)))
