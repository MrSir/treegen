import json
import os
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from treegen.constants import (
    ATLAS_BASE_UV_KEY,
    ATLAS_CELLS_KEY,
    ATLAS_COLUMN_KEY,
    ATLAS_GRID_KEY,
    ATLAS_ROW_KEY,
    ATLAS_SOURCE_KEY,
    ATLAS_TEXTURES_KEY,
    ATLAS_UV_MAX_KEY,
    ATLAS_UV_MIN_KEY,
    ATLAS_UV_ORIGIN,
    ATLAS_UV_ORIGIN_KEY,
)
from treegen.services.atlas.atlas_layout import AtlasCellRect, AtlasLayout


@dataclass(frozen=True)
class AtlasCellContent:
    rect: AtlasCellRect
    source: str
    base_uv: tuple[float, float]


class AtlasLayoutWriter:
    def write(
        self,
        layout: AtlasLayout,
        contents: Iterable[AtlasCellContent],
        textures: Mapping[str, str],
    ) -> dict[str, Any]:
        return {
            ATLAS_GRID_KEY: layout.grid,
            ATLAS_UV_ORIGIN_KEY: ATLAS_UV_ORIGIN,
            ATLAS_TEXTURES_KEY: dict(textures),
            ATLAS_CELLS_KEY: [self._cell(content) for content in contents],
        }

    def write_file(
        self,
        path: str | os.PathLike[str],
        layout: AtlasLayout,
        contents: Iterable[AtlasCellContent],
        textures: Mapping[str, str],
    ) -> None:
        with open(path, "w", encoding="utf-8", newline="\n") as atlas_file:
            json.dump(self.write(layout, contents, textures), atlas_file, indent=2)
            atlas_file.write("\n")

    @staticmethod
    def _cell(content: AtlasCellContent) -> dict[str, Any]:
        rect = content.rect
        return {
            ATLAS_COLUMN_KEY: rect.cell.column,
            ATLAS_ROW_KEY: rect.cell.row,
            ATLAS_UV_MIN_KEY: [rect.u_min, rect.v_min],
            ATLAS_UV_MAX_KEY: [rect.u_max, rect.v_max],
            ATLAS_SOURCE_KEY: content.source,
            ATLAS_BASE_UV_KEY: list(content.base_uv),
        }
