import json
from pathlib import Path
from typing import Any

import pytest

from tests.constants import (
    INTEGRATION_EXAMPLE_SPECIES_NAME,
    INTEGRATION_SAMPLE_BARE,
    INTEGRATION_SAMPLE_FORK,
    INTEGRATION_SAMPLE_STEMS,
)
from treegen.constants import (
    BARE_BRANCH_BELOW_LIMITS,
    BARE_BRANCH_LENGTH_LIMITS,
    BRANCH_ANGLE_JITTER_LIMITS,
    BRANCH_LENGTH_JITTER_LIMITS,
    BRANCH_TWIST_JITTER_LIMITS,
    DEFAULT_LOD_BUDGETS,
)
from treegen.services.species.species_parameter_reader import SpeciesParameterError, SpeciesParameterReader
from treegen.services.species.species_parameters import (
    BareBranches,
    BranchLevelParameters,
    CrownEnvelope,
    HeightRange,
    LeafCardParameters,
    SpeciesParameters,
    TrunkParameters,
    TrunkStems,
    UvScales,
)


def test_read_file_reads_example_species(example_species_path: Path) -> None:
    expected = SpeciesParameters(
        name=INTEGRATION_EXAMPLE_SPECIES_NAME,
        height=HeightRange(16.0, 22.0),
        trunk=TrunkParameters(radius=0.28, flare=1.6, taper=0.12, wander=6.0, curve=1.5),
        branch_levels=(
            BranchLevelParameters(12, 0.3, 55.0, 0.38, 0.45, 0.04, 137.5, wander=20.0, curve=18.0),
            BranchLevelParameters(6, 0.2, 45.0, 0.35, 0.55, 0.08, 120.0, wander=30.0, curve=25.0),
            BranchLevelParameters(4, 0.15, 40.0, 0.4, 0.6, 0.1, 90.0, wander=35.0, curve=30.0),
        ),
        crown=CrownEnvelope(((0.0, 0.0), (0.28, 0.0), (0.35, 0.75), (0.6, 1.0), (0.85, 0.7), (1.0, 0.25))),
        leaf_cards=LeafCardParameters(width=0.55, height=0.6, per_metre=12.0, tilt=40.0, atlas_grid=4),
        uv=UvScales(bark_around=2.0, bark_along=0.5, card=0.95),
        lod_budgets=DEFAULT_LOD_BUDGETS,
        card_area_budgets=(),
        spread_lod_drops=False,
    )

    assert expected == SpeciesParameterReader().read_file(example_species_path)


@pytest.mark.parametrize(
    ("section", "value", "message"),
    [
        ("branch_levels", [{}], "branch_levels[0].count: missing"),
        ("crown", {"profile": [[0.5, 0.0], [0.2, 1.0]]}, "crown.profile[1]: height fractions must not decrease"),
        ("lod_budgets", [12000, 6000, 3000], "lod_budgets: needs 4 to 4 entries, has 3"),
    ],
)
def test_read_file_names_the_invalid_field(
    section: str,
    value: Any,
    message: str,
    tmp_path: Path,
    example_species_path: Path,
) -> None:
    data = json.loads(example_species_path.read_text(encoding="utf-8"))
    data[section] = value
    species = tmp_path / "broken.json"
    species.write_text(json.dumps(data), encoding="utf-8")

    with pytest.raises(SpeciesParameterError) as error:
        SpeciesParameterReader().read_file(species)

    assert message == str(error.value)


def parent_of(data: dict[str, Any], path: tuple[str | int, ...]) -> Any:
    parent: Any = data
    for part in path[:-1]:
        parent = parent[part]
    return parent


@pytest.mark.parametrize(
    ("path", "expected_field"),
    [
        (("name",), "name"),
        (("height",), "height"),
        (("height", "min"), "height.min"),
        (("height", "max"), "height.max"),
        (("trunk", "radius"), "trunk.radius"),
        (("trunk", "flare"), "trunk.flare"),
        (("trunk", "taper"), "trunk.taper"),
        (("branch_levels",), "branch_levels"),
        (("branch_levels", 0, "count"), "branch_levels[0].count"),
        (("branch_levels", 1, "start"), "branch_levels[1].start"),
        (("branch_levels", 1, "angle"), "branch_levels[1].angle"),
        (("branch_levels", 2, "length_ratio"), "branch_levels[2].length_ratio"),
        (("branch_levels", 2, "radius_ratio"), "branch_levels[2].radius_ratio"),
        (("branch_levels", 0, "gravity_bend"), "branch_levels[0].gravity_bend"),
        (("branch_levels", 0, "twist"), "branch_levels[0].twist"),
        (("crown",), "crown"),
        (("crown", "profile"), "crown.profile"),
        (("leaf_cards", "width"), "leaf_cards.width"),
        (("leaf_cards", "height"), "leaf_cards.height"),
        (("leaf_cards", "per_metre"), "leaf_cards.per_metre"),
        (("leaf_cards", "tilt"), "leaf_cards.tilt"),
        (("leaf_cards", "atlas_grid"), "leaf_cards.atlas_grid"),
        (("uv", "bark_around"), "uv.bark_around"),
        (("uv", "bark_along"), "uv.bark_along"),
        (("uv", "card"), "uv.card"),
    ],
)
def test_read_names_the_missing_field(
    path: tuple[str | int, ...],
    expected_field: str,
    example_species_data: dict[str, Any],
) -> None:
    del parent_of(example_species_data, path)[path[-1]]

    with pytest.raises(SpeciesParameterError) as error:
        SpeciesParameterReader().read(example_species_data)

    assert (expected_field, f"{expected_field}: missing") == (error.value.field_path, str(error.value))


@pytest.mark.parametrize(
    ("path", "value", "expected_field"),
    [
        (("height", "min"), 0.1, "height.min"),
        (("height", "max"), 500.0, "height.max"),
        (("height", "max"), 10.0, "height.max"),
        (("trunk", "radius"), 0.0, "trunk.radius"),
        (("trunk", "flare"), 0.5, "trunk.flare"),
        (("trunk", "taper"), 1.5, "trunk.taper"),
        (("branch_levels",), [], "branch_levels"),
        (("branch_levels", 0, "count"), 0, "branch_levels[0].count"),
        (("branch_levels", 0, "count"), 2.5, "branch_levels[0].count"),
        (("branch_levels", 1, "start"), 0.99, "branch_levels[1].start"),
        (("branch_levels", 1, "angle"), 270.0, "branch_levels[1].angle"),
        (("branch_levels", 2, "length_ratio"), 3.0, "branch_levels[2].length_ratio"),
        (("branch_levels", 2, "radius_ratio"), 1.2, "branch_levels[2].radius_ratio"),
        (("branch_levels", 0, "gravity_bend"), -6.0, "branch_levels[0].gravity_bend"),
        (("branch_levels", 0, "twist"), 400.0, "branch_levels[0].twist"),
        (("crown", "profile"), [[0.0, 0.5]], "crown.profile"),
        (("crown", "profile", 2, 1), 3.0, "crown.profile[2][1]"),
        (("crown", "profile", 2, 0), 1.5, "crown.profile[2][0]"),
        (("crown", "profile", 3, 0), 0.1, "crown.profile[3]"),
        (("leaf_cards", "width"), 0.0, "leaf_cards.width"),
        (("leaf_cards", "height"), 10.0, "leaf_cards.height"),
        (("leaf_cards", "per_metre"), -1.0, "leaf_cards.per_metre"),
        (("leaf_cards", "tilt"), 200.0, "leaf_cards.tilt"),
        (("leaf_cards", "atlas_grid"), 3, "leaf_cards.atlas_grid"),
        (("leaf_cards", "atlas_grid"), 8, "leaf_cards.atlas_grid"),
        (("uv", "bark_around"), 0.0, "uv.bark_around"),
        (("uv", "bark_along"), 1000.0, "uv.bark_along"),
        (("uv", "card"), 1.5, "uv.card"),
        (("trunk", "radius"), "thick", "trunk.radius"),
        (("trunk", "radius"), True, "trunk.radius"),
        (("name",), 7, "name"),
        (("trunk",), [1, 2], "trunk"),
        (("lod_budgets",), [12000, 6000, 3000], "lod_budgets"),
        (("lod_budgets",), [12000, 6000, 3000, 1500, 750], "lod_budgets"),
        (("lod_budgets",), [1, 6000, 3000, 1500], "lod_budgets[0]"),
        (("lod_budgets",), [12000, 6000.5, 3000, 1500], "lod_budgets[1]"),
        (("lod_budgets",), [12000, 6000, "many", 1500], "lod_budgets[2]"),
        (("lod_budgets",), [12000, 6000, 3000, 2000000], "lod_budgets[3]"),
        (("uv", "card_width"), 0.0, "uv.card_width"),
        (("uv", "card_width"), 1.5, "uv.card_width"),
        (("card_area_budgets",), [], "card_area_budgets"),
        (("card_area_budgets",), [5.0, 5.0, 5.0, 5.0, 5.0], "card_area_budgets"),
        (("card_area_budgets",), 10.0, "card_area_budgets"),
        (("card_area_budgets",), [10.0, 0.05], "card_area_budgets[1]"),
        (("card_area_budgets",), [500.0], "card_area_budgets[0]"),
        (("card_area_budgets",), ["wide"], "card_area_budgets[0]"),
        (("leaf_cards", "keep_on_dropped_branches"), 1, "leaf_cards.keep_on_dropped_branches"),
        (("leaf_cards", "keep_on_dropped_branches"), "yes", "leaf_cards.keep_on_dropped_branches"),
        (("spread_lod_drops",), 1, "spread_lod_drops"),
        (("spread_lod_drops",), "yes", "spread_lod_drops"),
        (("leaf_cards", "lod_scales"), [1.0, 1.0, 1.0], "leaf_cards.lod_scales"),
        (("leaf_cards", "lod_scales"), [1.0, 5.0, 1.0, 1.0], "leaf_cards.lod_scales[1]"),
        (("leaf_cards", "lod_scales"), [1.0, 1.0, 1.0, 0.0], "leaf_cards.lod_scales[3]"),
        (("trunk", "wander"), -1.0, "trunk.wander"),
        (("trunk", "wander"), 200.0, "trunk.wander"),
        (("branch_levels", 2, "wander"), 181.0, "branch_levels[2].wander"),
        (("trunk", "fork"), 0.5, "trunk.fork"),
        (("trunk", "fork"), {"angle": 30.0, "radius_ratio": 0.8}, "trunk.fork.at"),
        (("trunk", "fork"), {"at": 0.5, "radius_ratio": 0.8}, "trunk.fork.angle"),
        (("trunk", "fork"), {"at": 0.5, "angle": 30.0}, "trunk.fork.radius_ratio"),
        (("trunk", "fork"), {**INTEGRATION_SAMPLE_FORK, "at": 0.99}, "trunk.fork.at"),
        (("trunk", "fork"), {**INTEGRATION_SAMPLE_FORK, "angle": 95.0}, "trunk.fork.angle"),
        (("trunk", "fork"), {**INTEGRATION_SAMPLE_FORK, "radius_ratio": 0.05}, "trunk.fork.radius_ratio"),
        (("trunk", "stems"), 3, "trunk.stems"),
        (("trunk", "stems"), {**INTEGRATION_SAMPLE_STEMS, "count": 1}, "trunk.stems.count"),
        (("trunk", "stems"), {**INTEGRATION_SAMPLE_STEMS, "count": 7}, "trunk.stems.count"),
        (("trunk", "stems"), {**INTEGRATION_SAMPLE_STEMS, "count": 2.5}, "trunk.stems.count"),
        (("trunk", "stems"), {**INTEGRATION_SAMPLE_STEMS, "spacing": -0.1}, "trunk.stems.spacing"),
        (("trunk", "stems"), {**INTEGRATION_SAMPLE_STEMS, "spacing": 2.5}, "trunk.stems.spacing"),
        (("trunk", "stems"), {**INTEGRATION_SAMPLE_STEMS, "splay": 61.0}, "trunk.stems.splay"),
        (("trunk", "stems"), {**INTEGRATION_SAMPLE_STEMS, "upturn": -0.1}, "trunk.stems.upturn"),
        (("trunk", "stems"), {**INTEGRATION_SAMPLE_STEMS, "upturn": 5.5}, "trunk.stems.upturn"),
        (("trunk", "stems"), {**INTEGRATION_SAMPLE_STEMS, "outward_arc": 361.0}, "trunk.stems.outward_arc"),
        (("trunk", "stems"), {"spacing": 0.3, "splay": 20.0, "upturn": 0.4, "outward_arc": 90.0}, "trunk.stems.count"),
        (("trunk", "stems"), {"count": 3, "spacing": 0.3, "splay": 20.0, "upturn": 0.4}, "trunk.stems.outward_arc"),
        (("trunk", "curve"), -1.0, "trunk.curve"),
        (("trunk", "curve"), 91.0, "trunk.curve"),
        (("branch_levels", 1, "curve"), 95.0, "branch_levels[1].curve"),
        (("branch_levels", 0, "curve"), "bent", "branch_levels[0].curve"),
        (("uv", "branch_bark"), 0.9, "uv.branch_bark"),
        (("uv", "branch_bark"), {"along": 1.0}, "uv.branch_bark.u"),
        (("uv", "branch_bark"), {"u": [0.9, 1.0]}, "uv.branch_bark.along"),
        (("uv", "branch_bark"), {"u": [0.9], "along": 1.0}, "uv.branch_bark.u"),
        (("uv", "branch_bark"), {"u": [0.1, 0.5, 0.9], "along": 1.0}, "uv.branch_bark.u"),
        (("uv", "branch_bark"), {"u": [-0.1, 0.5], "along": 1.0}, "uv.branch_bark.u[0]"),
        (("uv", "branch_bark"), {"u": [0.5, 1.1], "along": 1.0}, "uv.branch_bark.u[1]"),
        (("uv", "branch_bark"), {"u": [0.9, 0.9], "along": 1.0}, "uv.branch_bark.u"),
        (("uv", "branch_bark"), {"u": [0.95, 0.9], "along": 1.0}, "uv.branch_bark.u"),
        (("uv", "branch_bark"), {"u": [0.9, 1.0], "along": 0.0}, "uv.branch_bark.along"),
        (("leaf_cards", "hang"), 1, "leaf_cards.hang"),
        (("leaf_cards", "hang"), "yes", "leaf_cards.hang"),
        (("branch_levels", 0, "twist_jitter"), BRANCH_TWIST_JITTER_LIMITS[0] - 1.0, "branch_levels[0].twist_jitter"),
        (("branch_levels", 1, "twist_jitter"), BRANCH_TWIST_JITTER_LIMITS[1] + 1.0, "branch_levels[1].twist_jitter"),
        (("branch_levels", 2, "twist_jitter"), "some", "branch_levels[2].twist_jitter"),
        (("branch_levels", 0, "angle_jitter"), BRANCH_ANGLE_JITTER_LIMITS[0] - 0.1, "branch_levels[0].angle_jitter"),
        (("branch_levels", 1, "angle_jitter"), BRANCH_ANGLE_JITTER_LIMITS[1] + 0.1, "branch_levels[1].angle_jitter"),
        (("branch_levels", 2, "angle_jitter"), True, "branch_levels[2].angle_jitter"),
        (
            ("branch_levels", 0, "length_jitter"),
            BRANCH_LENGTH_JITTER_LIMITS[0] - 0.1,
            "branch_levels[0].length_jitter",
        ),
        (
            ("branch_levels", 1, "length_jitter"),
            BRANCH_LENGTH_JITTER_LIMITS[1] + 0.1,
            "branch_levels[1].length_jitter",
        ),
        (("branch_levels", 2, "length_jitter"), None, "branch_levels[2].length_jitter"),
        (("branch_levels", 0, "bare"), 0.2, "branch_levels[0].bare"),
        (("branch_levels", 0, "bare"), [0.2, 0.5], "branch_levels[0].bare"),
        (("branch_levels", 0, "bare"), {"length": 0.5}, "branch_levels[0].bare.below"),
        (("branch_levels", 1, "bare"), {"below": 0.2}, "branch_levels[1].bare.length"),
        (
            ("branch_levels", 0, "bare"),
            {**INTEGRATION_SAMPLE_BARE, "below": BARE_BRANCH_BELOW_LIMITS[0] - 0.1},
            "branch_levels[0].bare.below",
        ),
        (
            ("branch_levels", 0, "bare"),
            {**INTEGRATION_SAMPLE_BARE, "below": BARE_BRANCH_BELOW_LIMITS[1] + 0.1},
            "branch_levels[0].bare.below",
        ),
        (("branch_levels", 0, "bare"), {**INTEGRATION_SAMPLE_BARE, "length": 0.0}, "branch_levels[0].bare.length"),
        (
            ("branch_levels", 0, "bare"),
            {**INTEGRATION_SAMPLE_BARE, "length": BARE_BRANCH_LENGTH_LIMITS[1] + 0.1},
            "branch_levels[0].bare.length",
        ),
        (("branch_levels", 2, "bare"), {**INTEGRATION_SAMPLE_BARE, "length": "short"}, "branch_levels[2].bare.length"),
    ],
)
def test_read_names_the_invalid_field(
    path: tuple[str | int, ...],
    value: Any,
    expected_field: str,
    example_species_data: dict[str, Any],
) -> None:
    parent_of(example_species_data, path)[path[-1]] = value

    with pytest.raises(SpeciesParameterError) as error:
        SpeciesParameterReader().read(example_species_data)

    assert expected_field == error.value.field_path
    assert str(error.value).startswith(f"{expected_field}: ") is True


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("twist_jitter", BRANCH_TWIST_JITTER_LIMITS[0]),
        ("twist_jitter", BRANCH_TWIST_JITTER_LIMITS[1]),
        ("angle_jitter", BRANCH_ANGLE_JITTER_LIMITS[0]),
        ("angle_jitter", BRANCH_ANGLE_JITTER_LIMITS[1]),
        ("length_jitter", BRANCH_LENGTH_JITTER_LIMITS[0]),
        ("length_jitter", BRANCH_LENGTH_JITTER_LIMITS[1]),
    ],
)
def test_read_accepts_the_jitter_limits(name: str, value: float, example_species_data: dict[str, Any]) -> None:
    example_species_data["branch_levels"][0][name] = value

    assert value == getattr(SpeciesParameterReader().read(example_species_data).branch_levels[0], name)


@pytest.mark.parametrize(
    "bare",
    [
        {**INTEGRATION_SAMPLE_BARE, "below": BARE_BRANCH_BELOW_LIMITS[0]},
        {**INTEGRATION_SAMPLE_BARE, "below": BARE_BRANCH_BELOW_LIMITS[1]},
        {**INTEGRATION_SAMPLE_BARE, "length": BARE_BRANCH_LENGTH_LIMITS[0]},
        {**INTEGRATION_SAMPLE_BARE, "length": BARE_BRANCH_LENGTH_LIMITS[1]},
    ],
)
def test_read_accepts_the_bare_limits(bare: dict[str, float], example_species_data: dict[str, Any]) -> None:
    example_species_data["branch_levels"][0]["bare"] = bare

    assert BareBranches(**bare) == SpeciesParameterReader().read(example_species_data).branch_levels[0].bare


def test_read_accepts_integral_float_counts(example_species_data: dict[str, Any]) -> None:
    example_species_data["branch_levels"][0]["count"] = 12.0
    example_species_data["trunk"]["stems"] = {**INTEGRATION_SAMPLE_STEMS, "count": 3.0}

    parameters = SpeciesParameterReader().read(example_species_data)

    assert (12, TrunkStems(**INTEGRATION_SAMPLE_STEMS)) == (parameters.branch_levels[0].count, parameters.trunk.stems)  # type:ignore[arg-type]
    assert [int, int] == [type(parameters.branch_levels[0].count), type(getattr(parameters.trunk.stems, "count", None))]


def test_read_accepts_an_atlas_grid_of_two(example_species_data: dict[str, Any]) -> None:
    example_species_data["leaf_cards"]["atlas_grid"] = 2

    assert 2 == SpeciesParameterReader().read(example_species_data).leaf_cards.atlas_grid
