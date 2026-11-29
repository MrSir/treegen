import pytest
import pytest_mock

from tests.constants import ATLAS_GRID, ATLAS_IMAGE_SIZE
from treegen.services.atlas.atlas_layout import AtlasCellRect, AtlasLayout, AtlasLayoutError
from treegen.services.meshing.card_placer import AtlasCell


def test_cell_rect_centre_u() -> None:
    assert 0.375 == pytest.approx(AtlasCellRect(AtlasCell(1, 0), 0.25, 0.0, 0.5, 0.25).centre_u)


def test_cell_rect_centre_v() -> None:
    assert 0.625 == pytest.approx(AtlasCellRect(AtlasCell(0, 2), 0.0, 0.5, 0.25, 0.75).centre_v)


def test_cell_rect_width() -> None:
    assert 0.25 == pytest.approx(AtlasCellRect(AtlasCell(1, 0), 0.25, 0.0, 0.5, 0.25).width)


def test_cell_rect_inset_shrinks_by_fraction_of_width() -> None:
    inset = AtlasCellRect(AtlasCell(1, 1), 0.5, 0.5, 1.0, 1.0).inset(0.1)

    assert AtlasCell(1, 1) == inset.cell
    assert (0.55, 0.55, 0.95, 0.95) == pytest.approx((inset.u_min, inset.v_min, inset.u_max, inset.v_max))


@pytest.mark.parametrize("grid", [0, 3, 8])
def test_layout_rejects_unsupported_grid(grid: int) -> None:
    with pytest.raises(AtlasLayoutError, match=f"atlas grid {grid} is not one of"):
        AtlasLayout(grid)


@pytest.mark.parametrize("grid", [2, 4])
def test_layout_grid(grid: int) -> None:
    assert grid == AtlasLayout(grid).grid


def test_layout_cells_runs_row_by_row() -> None:
    assert (AtlasCell(0, 0), AtlasCell(1, 0), AtlasCell(0, 1), AtlasCell(1, 1)) == AtlasLayout(ATLAS_GRID).cells()


def test_layout_rect_covers_cell_fraction() -> None:
    assert AtlasCellRect(AtlasCell(3, 1), 0.75, 0.25, 1.0, 0.5) == AtlasLayout(4).rect(AtlasCell(3, 1))


def test_layout_rects_maps_every_cell(mocker: pytest_mock.MockerFixture) -> None:
    first = AtlasCell(0, 0)
    second = AtlasCell(1, 0)
    cells = mocker.patch("treegen.services.atlas.atlas_layout.AtlasLayout.cells", return_value=(first, second))
    rect = mocker.patch("treegen.services.atlas.atlas_layout.AtlasLayout.rect", side_effect=["first", "second"])

    assert ("first", "second") == AtlasLayout(ATLAS_GRID).rects()
    cells.assert_called_once()
    assert [mocker.call(first), mocker.call(second)] == rect.call_args_list


@pytest.mark.parametrize(
    ("x", "y", "expected"),
    [
        (0, 0, AtlasCell(0, 1)),
        (7, 7, AtlasCell(1, 0)),
        (4, 3, AtlasCell(1, 1)),
        (3, 4, AtlasCell(0, 0)),
        (8, 8, AtlasCell(1, 0)),
    ],
)
def test_layout_cell_at_maps_pixels_from_top_left(x: int, y: int, expected: AtlasCell) -> None:
    assert expected == AtlasLayout(ATLAS_GRID).cell_at(x, y, ATLAS_IMAGE_SIZE)
