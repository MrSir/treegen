from typing import Any

import pytest

from treegen.services.species.species_parameter_reader import (
    FieldReader,
    SpeciesParameterError,
    SpeciesParameterReader,
)
from treegen.services.species.species_parameters import (
    Gnarl,
    TrunkFork,
    TrunkParameters,
    TrunkStems,
)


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
