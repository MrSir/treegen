from typing import Any

import pytest

from treegen.services.species.species_parameter_reader import (
    FieldReader,
    SpeciesParameterError,
    SpeciesParameterReader,
)
from treegen.services.species.species_parameters import BareBranches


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


def test_bare() -> None:
    assert BareBranches(below=0.2, length=0.6) == SpeciesParameterReader._bare(
        FieldReader({"below": 0.2, "length": 0.6}, "bare"),
    )


@pytest.mark.parametrize(("data", "expected"), [({}, 7.0), ({"jitter": 0.5}, 0.5)])
def test_optional(data: dict[str, float], expected: float) -> None:
    assert expected == SpeciesParameterReader._optional(FieldReader(data, ""), "jitter", (0.0, 1.0), 7.0)
