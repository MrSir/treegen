from unittest.mock import MagicMock

import pytest
import pytest_mock


@pytest.fixture
def lod_mesh(mocker: pytest_mock.MockerFixture) -> MagicMock:
    lod = mocker.MagicMock()
    lod.lod = 1
    lod.triangle_count = 900
    lod.bark_triangle_count = 400
    lod.card_triangle_count = 500
    lod.card_share = 0.5
    lod.branch_ids = frozenset({1, 2, 3})
    return lod


@pytest.fixture
def card_coverage(mocker: pytest_mock.MockerFixture) -> MagicMock:
    coverage = mocker.MagicMock()
    coverage.area = 42.5
    coverage.silhouette_area = 25.0
    coverage.silhouette_ratio = 1.7
    return coverage
