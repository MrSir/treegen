from collections.abc import Callable, Sequence
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import pytest_mock

from tests.constants import (
    ADAPTER_FRAME_AXIS,
    ADAPTER_FRAME_BASE,
    ADAPTER_FRAME_HEIGHT,
    ADAPTER_FRAME_RADIUS,
    SPECIES_FOLDER_NAME,
)
from treegen.services.meshing.billboard_mesher import BillboardFrame
from treegen.services.species.species_folder import SpeciesFolder


@pytest.fixture
def bpy(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def vector(mocker: pytest_mock.MockerFixture) -> MagicMock:
    return mocker.MagicMock()


@pytest.fixture
def species_folder(tmp_path: Path) -> SpeciesFolder:
    root = tmp_path / SPECIES_FOLDER_NAME
    root.mkdir()
    return SpeciesFolder(root)


@pytest.fixture
def billboard_frame() -> BillboardFrame:
    return BillboardFrame(
        axis=ADAPTER_FRAME_AXIS,
        base=ADAPTER_FRAME_BASE,
        height=ADAPTER_FRAME_HEIGHT,
        radius=ADAPTER_FRAME_RADIUS,
    )


@pytest.fixture
def shader_node(mocker: pytest_mock.MockerFixture) -> Callable[..., MagicMock]:
    def create(inputs: Sequence[str | int] = (), outputs: Sequence[str] = ()) -> MagicMock:
        node = mocker.MagicMock()
        node.inputs = {name: mocker.MagicMock() for name in inputs}
        node.outputs = {name: mocker.MagicMock() for name in outputs}
        return node

    return create
