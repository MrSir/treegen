import json
from pathlib import Path

import pytest_mock

from tests.constants import ATLAS_GRID
from treegen.services.atlas.atlas_layout import AtlasCellRect
from treegen.services.atlas.atlas_layout_writer import AtlasCellContent, AtlasLayoutWriter
from treegen.services.meshing.card_placer import AtlasCell


def test_write_describes_layout_and_cells(mocker: pytest_mock.MockerFixture) -> None:
    layout = mocker.MagicMock()
    grid = mocker.PropertyMock(return_value=ATLAS_GRID)
    type(layout).grid = grid
    contents = [
        AtlasCellContent(AtlasCellRect(AtlasCell(0, 0), 0.0, 0.0, 0.5, 0.5), "leaf_a", (0.25, 0.1)),
        AtlasCellContent(AtlasCellRect(AtlasCell(1, 1), 0.5, 0.5, 1.0, 1.0), "leaf_b", (0.75, 0.6)),
    ]

    written = AtlasLayoutWriter().write(layout, contents, {"colour": "cards_colour.png"})

    assert {
        "grid": 2,
        "uv_origin": "bottom_left",
        "textures": {"colour": "cards_colour.png"},
        "cells": [
            {
                "column": 0,
                "row": 0,
                "uv_min": [0.0, 0.0],
                "uv_max": [0.5, 0.5],
                "source": "leaf_a",
                "base_uv": [0.25, 0.1],
            },
            {
                "column": 1,
                "row": 1,
                "uv_min": [0.5, 0.5],
                "uv_max": [1.0, 1.0],
                "source": "leaf_b",
                "base_uv": [0.75, 0.6],
            },
        ],
    } == written
    grid.assert_called_once()


def test_write_file_saves_indented_json(mocker: pytest_mock.MockerFixture, tmp_path: Path) -> None:
    write = mocker.patch(
        "treegen.services.atlas.atlas_layout_writer.AtlasLayoutWriter.write",
        return_value={"grid": 2, "cells": []},
    )
    layout = mocker.MagicMock()
    textures = {"colour": "cards_colour.png"}
    path = tmp_path / "cards_atlas.json"

    AtlasLayoutWriter().write_file(path, layout, [], textures)

    assert json.dumps({"grid": 2, "cells": []}, indent=2) + "\n" == path.read_text(encoding="utf-8")
    write.assert_called_once_with(layout, [], textures)
