from unittest.mock import MagicMock

import pytest
import pytest_mock


@pytest.fixture
def skeleton_builder(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def card_placer(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def lod_reducer(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def tube_mesher(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def card_mesher(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def card_scaler(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()
