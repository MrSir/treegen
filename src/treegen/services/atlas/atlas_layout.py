from dataclasses import dataclass

from treegen.constants import ATLAS_GRIDS
from treegen.services.meshing.card_placer import AtlasCell


class AtlasLayoutError(ValueError):
    pass


@dataclass(frozen=True)
class AtlasCellRect:
    cell: AtlasCell
    u_min: float
    v_min: float
    u_max: float
    v_max: float

    @property
    def centre_u(self) -> float:
        return 0.5 * (self.u_min + self.u_max)

    @property
    def centre_v(self) -> float:
        return 0.5 * (self.v_min + self.v_max)

    @property
    def width(self) -> float:
        return self.u_max - self.u_min

    def inset(self, fraction: float) -> "AtlasCellRect":
        margin = fraction * self.width
        return AtlasCellRect(
            self.cell,
            self.u_min + margin,
            self.v_min + margin,
            self.u_max - margin,
            self.v_max - margin,
        )


class AtlasLayout:
    def __init__(self, grid: int) -> None:
        if grid not in ATLAS_GRIDS:
            raise AtlasLayoutError(f"atlas grid {grid} is not one of {ATLAS_GRIDS}")
        self._grid = grid

    @property
    def grid(self) -> int:
        return self._grid

    def cells(self) -> tuple[AtlasCell, ...]:
        return tuple(AtlasCell(column, row) for row in range(self._grid) for column in range(self._grid))

    def rect(self, cell: AtlasCell) -> AtlasCellRect:
        size = 1.0 / self._grid
        return AtlasCellRect(cell, cell.column * size, cell.row * size, (cell.column + 1) * size, (cell.row + 1) * size)

    def rects(self) -> tuple[AtlasCellRect, ...]:
        return tuple(self.rect(cell) for cell in self.cells())

    def cell_at(self, x: int, y: int, image_size: int) -> AtlasCell:
        column = min(self._grid - 1, x * self._grid // image_size)
        row_from_top = min(self._grid - 1, y * self._grid // image_size)
        return AtlasCell(column, self._grid - 1 - row_from_top)
