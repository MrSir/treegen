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
    HeightRange,
)

READER_MODULE = "treegen.services.species.species_parameter_reader.SpeciesParameterReader"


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
