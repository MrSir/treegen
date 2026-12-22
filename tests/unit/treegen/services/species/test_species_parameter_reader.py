import json
from pathlib import Path
from typing import Any

import pytest
import pytest_mock

from treegen.constants import DEFAULT_LOD_BUDGETS
from treegen.services.species.species_parameter_reader import (
    FieldReader,
    SpeciesParameterError,
    SpeciesParameterReader,
)
from treegen.services.species.species_parameters import (
    BareBranches,
    BranchBarkStrip,
    BranchLevelParameters,
    CrownEnvelope,
    Gnarl,
    HeightRange,
    LeafCardParameters,
    TrunkFork,
    TrunkParameters,
    TrunkStems,
    UvScales,
)

READER_MODULE = "treegen.services.species.species_parameter_reader.SpeciesParameterReader"

BRANCH_LEVEL_DATA = {
    "count": 6,
    "start": 0.2,
    "angle": 45.0,
    "length_ratio": 0.35,
    "radius_ratio": 0.55,
    "gravity_bend": 0.08,
    "twist": 120.0,
}

LEAF_CARD_DATA = {"width": 0.55, "height": 0.6, "per_metre": 12.0, "tilt": 40.0, "atlas_grid": 4}


@pytest.fixture
def reader() -> SpeciesParameterReader:
    return SpeciesParameterReader()


def test_species_parameter_error_message_and_field_path() -> None:
    error = SpeciesParameterError("trunk.radius", "missing")
    assert "trunk.radius: missing" == str(error)
    assert "trunk.radius" == error.field_path


def test_field_reader_path() -> None:
    assert "trunk" == FieldReader({}, "trunk").path


def test_field_reader_raw() -> None:
    value = {"a": 1}
    assert value is FieldReader(value, "trunk").raw


@pytest.mark.parametrize(("path", "expected"), [("", "radius"), ("trunk", "trunk.radius")])
def test_field_reader_child_path(path: str, expected: str) -> None:
    assert expected == FieldReader({}, path).child_path("radius")


@pytest.mark.parametrize(("key", "expected"), [("radius", True), ("flare", False)])
def test_field_reader_has(key: str, expected: bool) -> None:
    assert expected is FieldReader({"radius": 1.0}, "trunk").has(key)


@pytest.mark.parametrize(
    ("path", "expected"), [("", "species: must be an object"), ("trunk", "trunk: must be an object")]
)
def test_field_reader_has_rejects_non_object(path: str, expected: str) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        FieldReader([1], path).has("radius")
    assert expected == str(error.value)


def test_field_reader_section() -> None:
    section = FieldReader({"trunk": {"radius": 1.0}}, "").section("trunk")
    assert "trunk" == section.path
    assert {"radius": 1.0} == section.raw


@pytest.mark.parametrize(
    ("value", "expected"),
    [({}, "trunk: missing"), ({"trunk": 3}, "trunk: must be an object")],
)
def test_field_reader_section_rejects_invalid(value: dict[str, Any], expected: str) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        FieldReader(value, "").section("trunk")
    assert expected == str(error.value)


def test_field_reader_sequence() -> None:
    sequence = FieldReader({"levels": [1, 2]}, "tree").sequence("levels", (1, 3))
    assert "tree.levels" == sequence.path
    assert [1, 2] == sequence.raw


@pytest.mark.parametrize(
    ("values", "expected"),
    [([], "levels: needs 1 to 2 entries, has 0"), ([1, 2, 3], "levels: needs 1 to 2 entries, has 3")],
)
def test_field_reader_sequence_rejects_count(values: list[int], expected: str) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        FieldReader({"levels": values}, "").sequence("levels", (1, 2))
    assert expected == str(error.value)


def test_field_reader_sequence_rejects_non_list() -> None:
    with pytest.raises(SpeciesParameterError) as error:
        FieldReader({"levels": {}}, "").sequence("levels", (1, 2))
    assert "levels: must be a list" == str(error.value)


def test_field_reader_items() -> None:
    items = FieldReader({"levels": [{"a": 1}, {"b": 2}]}, "").items("levels", (1, 2))
    assert ["levels[0]", "levels[1]"] == [item.path for item in items]
    assert [{"a": 1}, {"b": 2}] == [item.raw for item in items]


def test_field_reader_text() -> None:
    assert "oak" == FieldReader({"name": "oak"}, "").text("name")


def test_field_reader_text_rejects_non_string() -> None:
    with pytest.raises(SpeciesParameterError) as error:
        FieldReader({"name": 1}, "").text("name")
    assert "name: must be a string" == str(error.value)


def test_field_reader_flag() -> None:
    assert FieldReader({"hang": True}, "").flag("hang") is True


def test_field_reader_flag_rejects_non_bool() -> None:
    with pytest.raises(SpeciesParameterError) as error:
        FieldReader({"hang": 1}, "cards").flag("hang")
    assert "cards.hang: must be true or false" == str(error.value)


@pytest.mark.parametrize(("value", "expected"), [(2, 2.0), (2.5, 2.5)])
def test_field_reader_number(value: float, expected: float) -> None:
    assert expected == FieldReader({"size": value}, "").number("size", (0.0, 3.0))


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (True, "size: must be a number"),
        ("2", "size: must be a number"),
        (4.0, "size: 4.0 is outside [0.0, 3.0]"),
        (-1, "size: -1.0 is outside [0.0, 3.0]"),
    ],
)
def test_field_reader_number_rejects_invalid(value: Any, expected: str) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        FieldReader({"size": value}, "").number("size", (0.0, 3.0))
    assert expected == str(error.value)


@pytest.mark.parametrize("value", [3, 3.0])
def test_field_reader_integer(value: float) -> None:
    result = FieldReader({"count": value}, "").integer("count", (1, 5))
    assert 3 == result
    assert isinstance(result, int) is True


@pytest.mark.parametrize(
    ("value", "expected"),
    [(2.5, "count: must be a whole number, is 2.5"), (9, "count: 9 is outside [1, 5]")],
)
def test_field_reader_integer_rejects_invalid(value: float, expected: str) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        FieldReader({"count": value}, "").integer("count", (1, 5))
    assert expected == str(error.value)


def test_field_reader_choice() -> None:
    assert 4 == FieldReader({"grid": 4}, "").choice("grid", (2, 4))


@pytest.mark.parametrize(
    ("value", "expected"),
    [(3, "grid: must be one of [2, 4], is 3"), (8, "grid: 8 is outside [2, 4]")],
)
def test_field_reader_choice_rejects_invalid(value: int, expected: str) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        FieldReader({"grid": value}, "").choice("grid", (2, 4))
    assert expected == str(error.value)


@pytest.mark.parametrize(("index", "expected"), [(0, 1.0), (1, 0.5)])
def test_field_reader_element_number(index: int, expected: float) -> None:
    assert expected == FieldReader([1, 0.5], "point").element_number(index, (0.0, 2.0))


@pytest.mark.parametrize(
    ("value", "index", "expected"),
    [
        ({"a": 1}, 0, "point[0]: missing"),
        ([1.0], 1, "point[1]: missing"),
        ([True], 0, "point[0]: must be a number"),
        (["1"], 0, "point[0]: must be a number"),
        ([3.0], 0, "point[0]: 3.0 is outside [0.0, 2.0]"),
    ],
)
def test_field_reader_element_number_rejects_invalid(value: Any, index: int, expected: str) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        FieldReader(value, "point").element_number(index, (0.0, 2.0))
    assert expected == str(error.value)


@pytest.mark.parametrize("value", [7, 7.0])
def test_field_reader_element_integer(value: float) -> None:
    result = FieldReader([value], "budgets").element_integer(0, (2, 10))
    assert 7 == result
    assert isinstance(result, int) is True


def test_field_reader_element_integer_rejects_fraction() -> None:
    with pytest.raises(SpeciesParameterError) as error:
        FieldReader([7.5], "budgets").element_integer(0, (2, 10))
    assert "budgets[0]: must be a whole number, is 7.5" == str(error.value)


def test_read_file(
    reader: SpeciesParameterReader,
    species_data: dict[str, Any],
    tmp_path: Path,
    mocker: pytest_mock.MockerFixture,
) -> None:
    path = tmp_path / "species.json"
    path.write_text(json.dumps(species_data), encoding="utf-8")
    read = mocker.patch(f"{READER_MODULE}.read")
    assert read.return_value == reader.read_file(path)
    read.assert_called_once_with(species_data)


def test_read(reader: SpeciesParameterReader, species_data: dict[str, Any], mocker: pytest_mock.MockerFixture) -> None:
    height = mocker.patch(f"{READER_MODULE}._height")
    trunk = mocker.patch(f"{READER_MODULE}._trunk")
    branch_level = mocker.patch(f"{READER_MODULE}._branch_level", side_effect=["level0", "level1", "level2"])
    crown = mocker.patch(f"{READER_MODULE}._crown")
    leaf_cards = mocker.patch(f"{READER_MODULE}._leaf_cards")
    uv = mocker.patch(f"{READER_MODULE}._uv")
    lod_budgets = mocker.patch(f"{READER_MODULE}._lod_budgets")
    card_area_budgets = mocker.patch(f"{READER_MODULE}._card_area_budgets")

    parameters = reader.read(species_data)

    assert "example_broadleaf" == parameters.name
    assert height.return_value == parameters.height
    assert trunk.return_value == parameters.trunk
    assert ("level0", "level1", "level2") == parameters.branch_levels
    assert crown.return_value == parameters.crown
    assert leaf_cards.return_value == parameters.leaf_cards
    assert uv.return_value == parameters.uv
    assert lod_budgets.return_value == parameters.lod_budgets
    assert card_area_budgets.return_value == parameters.card_area_budgets
    assert parameters.spread_lod_drops is False
    assert ("height", species_data["height"]) == (height.call_args.args[0].path, height.call_args.args[0].raw)
    assert ("trunk", species_data["trunk"]) == (trunk.call_args.args[0].path, trunk.call_args.args[0].raw)
    assert ["branch_levels[0]", "branch_levels[1]", "branch_levels[2]"] == [
        call.args[0].path for call in branch_level.call_args_list
    ]
    assert "crown" == crown.call_args.args[0].path
    assert "leaf_cards" == leaf_cards.call_args.args[0].path
    assert "uv" == uv.call_args.args[0].path
    assert species_data is lod_budgets.call_args.args[0].raw
    assert species_data is card_area_budgets.call_args.args[0].raw


@pytest.mark.parametrize("spread", [True, False])
def test_read_spread_lod_drops(spread: bool, reader: SpeciesParameterReader, species_data: dict[str, Any]) -> None:
    species_data["spread_lod_drops"] = spread
    assert spread is reader.read(species_data).spread_lod_drops


def test_height(reader: SpeciesParameterReader) -> None:
    assert HeightRange(10.0, 12.0) == reader._height(FieldReader({"min": 10.0, "max": 12.0}, "height"))


def test_height_rejects_max_below_min(reader: SpeciesParameterReader) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        reader._height(FieldReader({"min": 12.0, "max": 10.0}, "height"))
    assert "height.max: 10.0 is below min 12.0" == str(error.value)


def test_trunk_defaults(reader: SpeciesParameterReader) -> None:
    trunk = reader._trunk(FieldReader({"radius": 0.3, "flare": 1.5, "taper": 0.1}, "trunk"))
    assert TrunkParameters(radius=0.3, flare=1.5, taper=0.1) == trunk


def test_trunk_with_fork(reader: SpeciesParameterReader) -> None:
    data = {
        "radius": 0.3,
        "flare": 1.5,
        "taper": 0.1,
        "wander": 10.0,
        "curve": 5.0,
        "fork": {"at": 0.5, "angle": 30.0, "radius_ratio": 0.7},
    }
    expected = TrunkParameters(
        radius=0.3,
        flare=1.5,
        taper=0.1,
        wander=10.0,
        fork=TrunkFork(at=0.5, angle=30.0, radius_ratio=0.7),
        curve=5.0,
    )
    assert expected == reader._trunk(FieldReader(data, "trunk"))


def test_trunk_with_stems(reader: SpeciesParameterReader) -> None:
    data = {
        "radius": 0.3,
        "flare": 1.5,
        "taper": 0.1,
        "stems": {"count": 3, "spacing": 0.5, "splay": 20.0, "upturn": 1.0, "outward_arc": 120.0},
    }
    expected = TrunkParameters(
        radius=0.3,
        flare=1.5,
        taper=0.1,
        stems=TrunkStems(count=3, spacing=0.5, splay=20.0, upturn=1.0, outward_arc=120.0),
    )
    assert expected == reader._trunk(FieldReader(data, "trunk"))


def test_trunk_rejects_fork_with_stems(reader: SpeciesParameterReader) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        reader._trunk(FieldReader({"fork": {}, "stems": {}}, "trunk"))
    assert "trunk.stems: can't be used together with fork" == str(error.value)


@pytest.mark.parametrize(("data", "expected"), [({}, 0.0), ({"wander": 12.0}, 12.0)])
def test_wander(data: dict[str, float], expected: float) -> None:
    assert expected == SpeciesParameterReader._wander(FieldReader(data, ""))


@pytest.mark.parametrize(("data", "expected"), [({}, 0.0), ({"curve": 8.0}, 8.0)])
def test_curve(data: dict[str, float], expected: float) -> None:
    assert expected == SpeciesParameterReader._curve(FieldReader(data, ""))


def test_wander_is_non_zero_on_every_example_section(species_data: dict[str, Any]) -> None:
    sections = [species_data["trunk"], *species_data["branch_levels"]]

    assert [] == [
        index
        for index, section in enumerate(sections)
        if 0.0 == SpeciesParameterReader._wander(FieldReader(section, ""))
    ]


def test_curve_is_non_zero_on_every_example_section(species_data: dict[str, Any]) -> None:
    sections = [species_data["trunk"], *species_data["branch_levels"]]

    assert [] == [
        index
        for index, section in enumerate(sections)
        if 0.0 == SpeciesParameterReader._curve(FieldReader(section, ""))
    ]


def test_stems() -> None:
    data = {"count": 2, "spacing": 0.1, "splay": 10.0, "upturn": 0.5, "outward_arc": 90.0}
    expected = TrunkStems(count=2, spacing=0.1, splay=10.0, upturn=0.5, outward_arc=90.0)
    assert expected == SpeciesParameterReader._stems(FieldReader(data, "stems"))


def test_fork() -> None:
    expected = TrunkFork(at=0.4, angle=20.0, radius_ratio=0.8)
    data = {"at": 0.4, "angle": 20.0, "radius_ratio": 0.8}
    assert expected == SpeciesParameterReader._fork(FieldReader(data, "fork"))


def test_branch_level_defaults(reader: SpeciesParameterReader) -> None:
    expected = BranchLevelParameters(
        count=6,
        start=0.2,
        angle=45.0,
        length_ratio=0.35,
        radius_ratio=0.55,
        gravity_bend=0.08,
        twist=120.0,
    )
    assert expected == reader._branch_level(FieldReader(BRANCH_LEVEL_DATA, "level"))


def test_branch_level_with_options(reader: SpeciesParameterReader) -> None:
    data = {
        **BRANCH_LEVEL_DATA,
        "wander": 4.0,
        "curve": 6.0,
        "twist_jitter": 30.0,
        "angle_jitter": 0.2,
        "length_jitter": 0.3,
        "bare": {"below": 0.4, "length": 0.5},
    }
    expected = BranchLevelParameters(
        count=6,
        start=0.2,
        angle=45.0,
        length_ratio=0.35,
        radius_ratio=0.55,
        gravity_bend=0.08,
        twist=120.0,
        wander=4.0,
        curve=6.0,
        twist_jitter=30.0,
        angle_jitter=0.2,
        length_jitter=0.3,
        bare=BareBranches(below=0.4, length=0.5),
    )
    assert expected == reader._branch_level(FieldReader(data, "level"))


def test_bare() -> None:
    assert BareBranches(below=0.2, length=0.6) == SpeciesParameterReader._bare(
        FieldReader({"below": 0.2, "length": 0.6}, "bare"),
    )


@pytest.mark.parametrize(("data", "expected"), [({}, 7.0), ({"jitter": 0.5}, 0.5)])
def test_optional(data: dict[str, float], expected: float) -> None:
    assert expected == SpeciesParameterReader._optional(FieldReader(data, ""), "jitter", (0.0, 1.0), 7.0)


def test_crown(reader: SpeciesParameterReader) -> None:
    fields = FieldReader({"profile": [[0.0, 0.0], [0.5, 1.0], [0.5, 0.8], [1.0, 0.2]]}, "crown")
    assert CrownEnvelope(((0.0, 0.0), (0.5, 1.0), (0.5, 0.8), (1.0, 0.2))) == reader._crown(fields)


def test_crown_rejects_decreasing_heights(reader: SpeciesParameterReader) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        reader._crown(FieldReader({"profile": [[0.0, 0.0], [0.6, 1.0], [0.4, 0.5]]}, "crown"))
    assert "crown.profile[2]: height fractions must not decrease" == str(error.value)


def test_crown_rejects_too_few_points(reader: SpeciesParameterReader) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        reader._crown(FieldReader({"profile": [[0.0, 0.0]]}, "crown"))
    assert "crown.profile: needs 2 to inf entries, has 1" == str(error.value)


def test_leaf_cards_defaults(reader: SpeciesParameterReader) -> None:
    expected = LeafCardParameters(width=0.55, height=0.6, per_metre=12.0, tilt=40.0, atlas_grid=4)
    assert expected == reader._leaf_cards(FieldReader(LEAF_CARD_DATA, "leaf_cards"))


def test_leaf_cards_with_options(reader: SpeciesParameterReader) -> None:
    data = {**LEAF_CARD_DATA, "keep_on_dropped_branches": True, "lod_scales": [1, 1.2, 1.5, 2.0], "hang": True}
    expected = LeafCardParameters(
        width=0.55,
        height=0.6,
        per_metre=12.0,
        tilt=40.0,
        atlas_grid=4,
        keep_on_dropped_branches=True,
        lod_scales=(1.0, 1.2, 1.5, 2.0),
        hang=True,
    )
    assert expected == reader._leaf_cards(FieldReader(data, "leaf_cards"))


@pytest.mark.parametrize(
    ("data", "expected"),
    [({}, ()), ({"lod_scales": [1, 1.5, 2, 3]}, (1.0, 1.5, 2.0, 3.0))],
)
def test_card_lod_scales(data: dict[str, Any], expected: tuple[float, ...]) -> None:
    assert expected == SpeciesParameterReader._card_lod_scales(FieldReader(data, "leaf_cards"))


def test_card_lod_scales_rejects_wrong_count() -> None:
    with pytest.raises(SpeciesParameterError) as error:
        SpeciesParameterReader._card_lod_scales(FieldReader({"lod_scales": [1.0]}, "leaf_cards"))
    assert "leaf_cards.lod_scales: needs 4 to 4 entries, has 1" == str(error.value)


def test_uv_defaults(reader: SpeciesParameterReader) -> None:
    fields = FieldReader({"bark_around": 2.0, "bark_along": 0.5, "card": 0.95}, "uv")
    assert UvScales(bark_around=2.0, bark_along=0.5, card=0.95) == reader._uv(fields)


def test_uv_with_options(reader: SpeciesParameterReader) -> None:
    data = {
        "bark_around": 2.0,
        "bark_along": 0.5,
        "card": 0.95,
        "card_width": 0.5,
        "branch_bark": {"u": [0.5, 1.0], "along": 2.0},
    }
    expected = UvScales(
        bark_around=2.0,
        bark_along=0.5,
        card=0.95,
        card_width=0.5,
        branch_bark=BranchBarkStrip(u_min=0.5, u_max=1.0, along=2.0),
    )
    assert expected == reader._uv(FieldReader(data, "uv"))


def test_branch_bark() -> None:
    fields = FieldReader({"u": [0.0, 0.25], "along": 3.0}, "branch_bark")
    assert BranchBarkStrip(u_min=0.0, u_max=0.25, along=3.0) == SpeciesParameterReader._branch_bark(fields)


@pytest.mark.parametrize("u_range", [[0.5, 0.5], [0.6, 0.2]])
def test_branch_bark_rejects_inverted_range(u_range: list[float]) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        SpeciesParameterReader._branch_bark(FieldReader({"u": u_range, "along": 3.0}, "uv.branch_bark"))
    assert f"uv.branch_bark.u: {u_range[1]} must be above {u_range[0]}" == str(error.value)


@pytest.mark.parametrize(
    ("data", "expected"),
    [({}, DEFAULT_LOD_BUDGETS), ({"lod_budgets": [800, 400, 200, 100.0]}, (800, 400, 200, 100))],
)
def test_lod_budgets(data: dict[str, Any], expected: tuple[int, ...], reader: SpeciesParameterReader) -> None:
    assert expected == reader._lod_budgets(FieldReader(data, ""))


@pytest.mark.parametrize(
    ("data", "expected"),
    [({}, ()), ({"card_area_budgets": [2, 1.5]}, (2.0, 1.5))],
)
def test_card_area_budgets(data: dict[str, Any], expected: tuple[float, ...], reader: SpeciesParameterReader) -> None:
    assert expected == reader._card_area_budgets(FieldReader(data, ""))


def test_trunk_with_gnarl_and_ring_density(reader: SpeciesParameterReader) -> None:
    data = {
        "radius": 0.3,
        "flare": 1.5,
        "taper": 0.1,
        "gnarl": {"amplitude": 0.02, "spacing": 0.45},
        "segments_per_metre": [6, 3.0],
    }
    expected = TrunkParameters(
        radius=0.3,
        flare=1.5,
        taper=0.1,
        gnarl=Gnarl(amplitude=0.02, spacing=0.45),
        segments_per_metre=(6.0, 3.0),
    )

    assert expected == reader._trunk(FieldReader(data, "trunk"))


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ({}, ()),
        ({"segments_per_metre": [0.1]}, (0.1,)),
        ({"segments_per_metre": [20.0, 20.0, 20.0, 20.0]}, (20.0, 20.0, 20.0, 20.0)),
    ],
)
def test_segments_per_metre(data: dict[str, Any], expected: tuple[float, ...]) -> None:
    assert expected == SpeciesParameterReader._segments_per_metre(FieldReader(data, "trunk"))


@pytest.mark.parametrize(
    ("value", "field"),
    [
        ([], "trunk.segments_per_metre"),
        ([1.0, 1.0, 1.0, 1.0, 1.0], "trunk.segments_per_metre"),
        (6.0, "trunk.segments_per_metre"),
        ([0.0], "trunk.segments_per_metre[0]"),
        ([6.0, 20.1], "trunk.segments_per_metre[1]"),
        ([-1.0], "trunk.segments_per_metre[0]"),
        ([float("nan")], "trunk.segments_per_metre[0]"),
        ([float("inf")], "trunk.segments_per_metre[0]"),
        ([True], "trunk.segments_per_metre[0]"),
        (["6"], "trunk.segments_per_metre[0]"),
    ],
)
def test_segments_per_metre_rejects_invalid(value: Any, field: str) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        SpeciesParameterReader._segments_per_metre(FieldReader({"segments_per_metre": value}, "trunk"))

    assert field == error.value.field_path


@pytest.mark.parametrize(("amplitude", "spacing"), [(0.0, 0.25), (1.0, 10.0), (0.1, 1.4)])
def test_gnarl(amplitude: float, spacing: float) -> None:
    data = {"amplitude": amplitude, "spacing": spacing}

    assert Gnarl(amplitude, spacing) == SpeciesParameterReader._gnarl(FieldReader(data, "gnarl"))


@pytest.mark.parametrize(
    ("data", "field"),
    [
        ({"spacing": 1.0}, "gnarl.amplitude"),
        ({"amplitude": 0.1}, "gnarl.spacing"),
        ({"amplitude": -0.01, "spacing": 1.0}, "gnarl.amplitude"),
        ({"amplitude": 1.01, "spacing": 1.0}, "gnarl.amplitude"),
        ({"amplitude": float("nan"), "spacing": 1.0}, "gnarl.amplitude"),
        ({"amplitude": 0.1, "spacing": 0.0}, "gnarl.spacing"),
        ({"amplitude": 0.1, "spacing": 0.24}, "gnarl.spacing"),
        ({"amplitude": 0.1, "spacing": 10.1}, "gnarl.spacing"),
        ({"amplitude": 0.1, "spacing": float("inf")}, "gnarl.spacing"),
    ],
)
def test_gnarl_rejects_invalid(data: dict[str, float], field: str) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        SpeciesParameterReader._gnarl(FieldReader(data, "gnarl"))

    assert field == error.value.field_path


@pytest.mark.parametrize("end_angle", [0.0, 90.0, 180.0])
def test_branch_level_with_end_angle_and_gnarl(end_angle: float, reader: SpeciesParameterReader) -> None:
    data = {**BRANCH_LEVEL_DATA, "end_angle": end_angle, "gnarl": {"amplitude": 0.1, "spacing": 1.0}}

    level = reader._branch_level(FieldReader(data, "level"))

    assert (end_angle, Gnarl(0.1, 1.0)) == (level.end_angle, level.gnarl)


@pytest.mark.parametrize("end_angle", [-1.0, 181.0, float("nan"), float("inf"), True, "0"])
def test_branch_level_rejects_invalid_end_angle(end_angle: Any, reader: SpeciesParameterReader) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        reader._branch_level(FieldReader({**BRANCH_LEVEL_DATA, "end_angle": end_angle}, "level"))

    assert "level.end_angle" == error.value.field_path
