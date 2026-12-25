from typing import Any

import pytest

from treegen.services.species.species_parameter_reader import (
    FieldReader,
    SpeciesParameterError,
    SpeciesParameterReader,
)
from treegen.services.species.species_parameters import (
    BareBranches,
    BranchBarkStrip,
    BranchLevelParameters,
    Gnarl,
)

BRANCH_LEVEL_DATA = {
    "count": 6,
    "start": 0.2,
    "angle": 45.0,
    "length_ratio": 0.35,
    "radius_ratio": 0.55,
    "gravity_bend": 0.08,
    "twist": 120.0,
}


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


def test_branch_bark() -> None:
    fields = FieldReader({"u": [0.0, 0.25], "along": 3.0}, "branch_bark")
    assert BranchBarkStrip(u_min=0.0, u_max=0.25, along=3.0) == SpeciesParameterReader._branch_bark(fields)


@pytest.mark.parametrize("u_range", [[0.5, 0.5], [0.6, 0.2]])
def test_branch_bark_rejects_inverted_range(u_range: list[float]) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        SpeciesParameterReader._branch_bark(FieldReader({"u": u_range, "along": 3.0}, "uv.branch_bark"))
    assert f"uv.branch_bark.u: {u_range[1]} must be above {u_range[0]}" == str(error.value)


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
