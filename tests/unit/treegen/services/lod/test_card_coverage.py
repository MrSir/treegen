import pytest
import pytest_mock

from treegen.services.lod.card_coverage import (
    CardAreaMeasure,
    CardCoverage,
    CardCoverageMeasure,
    SideSilhouetteMeasure,
    create_card_coverage_measure,
)
from treegen.services.meshing.mesh_data import MeshPart, TreeMeshData, Triangle


@pytest.mark.parametrize(
    ("area", "silhouette_area", "expected"),
    [(2.0, 4.0, 0.5), (1.0, 0.0, 0.0), (1.0, -1.0, 0.0)],
)
def test_silhouette_ratio(area: float, silhouette_area: float, expected: float) -> None:
    assert expected == pytest.approx(CardCoverage(area, silhouette_area).silhouette_ratio)


def test_card_area_measure_sums_triangle_areas() -> None:
    part = MeshPart(
        positions=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 2.0), (0.0, 2.0, 0.0)),
        triangles=((0, 1, 2), (0, 3, 4)),
    )

    assert 2.5 == pytest.approx(CardAreaMeasure().area(part))


@pytest.mark.parametrize(
    "triangles",
    [((0, 1, 2), (0, 2, 3)), ((0, 2, 1), (0, 3, 2))],
)
def test_side_silhouette_measure_averages_projected_areas(triangles: tuple[Triangle, ...]) -> None:
    part = MeshPart(
        positions=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 1.0), (0.0, 0.0, 1.0)),
        triangles=triangles,
    )

    assert 0.5 == pytest.approx(SideSilhouetteMeasure(0.5, (0, 1)).area(part))


def test_side_silhouette_measure_uses_default_cells() -> None:
    part = MeshPart(
        positions=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 1.0), (0.0, 0.0, 1.0)),
        triangles=((0, 1, 2), (0, 2, 3)),
    )

    assert 0.5 == pytest.approx(SideSilhouetteMeasure().area(part))


def test_card_coverage_measure_measures_each_lod_against_first_silhouette(mocker: pytest_mock.MockerFixture) -> None:
    area_measure = mocker.MagicMock()
    area_measure.area.side_effect = [3.0, 1.5]
    silhouette_measure = mocker.MagicMock()
    silhouette_measure.area.return_value = 6.0
    first_cards = MeshPart(triangles=((0, 1, 2),))
    second_cards = MeshPart()
    lods = [TreeMeshData(0, MeshPart(), first_cards), TreeMeshData(1, MeshPart(), second_cards)]

    coverage = CardCoverageMeasure(area_measure, silhouette_measure).measure(lods)

    assert (CardCoverage(3.0, 6.0), CardCoverage(1.5, 6.0)) == coverage
    silhouette_measure.area.assert_called_once_with(first_cards)
    assert [mocker.call(first_cards), mocker.call(second_cards)] == area_measure.area.call_args_list


def test_create_card_coverage_measure_wires_defaults(mocker: pytest_mock.MockerFixture) -> None:
    card_area_measure = mocker.patch("treegen.services.lod.card_coverage.CardAreaMeasure")
    side_silhouette_measure = mocker.patch("treegen.services.lod.card_coverage.SideSilhouetteMeasure")
    card_coverage_measure = mocker.patch("treegen.services.lod.card_coverage.CardCoverageMeasure")

    assert card_coverage_measure.return_value == create_card_coverage_measure()
    card_area_measure.assert_called_once()
    side_silhouette_measure.assert_called_once()
    card_coverage_measure.assert_called_once_with(card_area_measure.return_value, side_silhouette_measure.return_value)
