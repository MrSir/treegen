from unittest.mock import MagicMock

import pytest
import pytest_mock

from treegen.services.review.lod_report import LodReportFormatter, create_lod_report_formatter

FORMATTER = "treegen.services.review.lod_report.LodReportFormatter"


def test_format(lod_mesh: MagicMock, card_coverage: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    coverage_measure = mocker.MagicMock()
    coverage_measure.measure.return_value = [card_coverage, card_coverage]
    lod_line = mocker.patch(f"{FORMATTER}._lod_line", side_effect=["line0", "line1"])
    parameters = mocker.MagicMock()
    parameters.name = "oak"
    parameters.lod_budgets = (1000, 500, 250)
    parameters.card_area_budget.side_effect = [2.0, None]
    generation = mocker.MagicMock()
    generation.skeleton.height.return_value = 18.456
    generation.skeleton.branches.return_value = [1, 2, 3, 4]
    generation.lods = (lod_mesh, lod_mesh)

    report = LodReportFormatter(coverage_measure).format(parameters, generation)

    expected = "\n".join([
        "oak, height 18.46 m, 4 branches, crown side silhouette 25.0 m2",
        "LOD    triangles   budget    bark   cards  card share  branches   card m2  x silh.  budget  status",
        "line0",
        "line1",
    ])
    assert expected == report
    coverage_measure.measure.assert_called_once_with(generation.lods)
    assert [
        mocker.call(lod_mesh, 1000, card_coverage, 2.0),
        mocker.call(lod_mesh, 500, card_coverage, None),
    ] == lod_line.call_args_list
    assert [mocker.call(1), mocker.call(1)] == parameters.card_area_budget.call_args_list


@pytest.mark.parametrize(
    ("area_budget", "area_text"),
    [(2.0, "    2.0x"), (None, "       -")],
)
def test_lod_line(
    area_budget: float | None,
    area_text: str,
    lod_mesh: MagicMock,
    card_coverage: MagicMock,
    mocker: pytest_mock.MockerFixture,
) -> None:
    status = mocker.patch(f"{FORMATTER}._status", return_value="within budget")

    line = LodReportFormatter(mocker.MagicMock())._lod_line(lod_mesh, 1000, card_coverage, area_budget)

    expected = (
        f"LOD1         900     1000     400     500      50.0%          3      42.5    1.70x{area_text}  within budget"
    )
    assert expected == line
    status.assert_called_once_with(lod_mesh, 1000, card_coverage, area_budget)


@pytest.mark.parametrize(("area_budget", "expected"), [(None, "-"), (1.25, "1.2x"), (3.0, "3.0x")])
def test_area_budget_text(area_budget: float | None, expected: str) -> None:
    assert expected == LodReportFormatter._area_budget_text(area_budget)


@pytest.mark.parametrize(("within", "expected"), [(True, "within budget"), (False, "OVER BUDGET")])
def test_status(
    within: bool,
    expected: str,
    lod_mesh: MagicMock,
    card_coverage: MagicMock,
    mocker: pytest_mock.MockerFixture,
) -> None:
    is_within_budget = mocker.patch(f"{FORMATTER}.is_within_budget", return_value=within)
    assert expected == LodReportFormatter._status(lod_mesh, 1000, card_coverage, 2.0)
    is_within_budget.assert_called_once_with(lod_mesh, 1000, card_coverage, 2.0)


@pytest.mark.parametrize(
    ("triangle_count", "card_share", "silhouette_ratio", "area_budget", "expected"),
    [
        (1000, 0.7, 2.0, 2.0, True),
        (1000, 0.5, 9.0, None, True),
        (1001, 0.5, 1.0, None, False),
        (900, 0.71, 1.0, None, False),
        (900, 0.5, 2.1, 2.0, False),
    ],
)
def test_is_within_budget(
    triangle_count: int,
    card_share: float,
    silhouette_ratio: float,
    area_budget: float | None,
    expected: bool,
    lod_mesh: MagicMock,
    card_coverage: MagicMock,
) -> None:
    lod_mesh.triangle_count = triangle_count
    lod_mesh.card_share = card_share
    card_coverage.silhouette_ratio = silhouette_ratio
    assert expected is LodReportFormatter.is_within_budget(lod_mesh, 1000, card_coverage, area_budget)


def test_create_lod_report_formatter(mocker: pytest_mock.MockerFixture) -> None:
    create_measure = mocker.patch("treegen.services.review.lod_report.create_card_coverage_measure")
    formatter_class = mocker.patch(FORMATTER)
    assert formatter_class.return_value == create_lod_report_formatter()
    create_measure.assert_called_once()
    formatter_class.assert_called_once_with(create_measure.return_value)
