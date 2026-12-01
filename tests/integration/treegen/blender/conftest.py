import sys
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
import pytest_mock

from tests.constants import (
    INTEGRATION_ATLAS_SHAPE,
    INTEGRATION_FBX_CONTENT,
    INTEGRATION_VIEW_CHANNELS,
    INTEGRATION_VIEW_SIZE,
)


@pytest.fixture
def bpy(mocker: pytest_mock.MockerFixture) -> MagicMock:
    def named_object(name: str, _data: Any) -> MagicMock:
        scene_object = mocker.MagicMock()
        scene_object.name = name
        return scene_object

    def write_fbx(filepath: str, **_options: Any) -> None:
        Path(filepath).write_bytes(INTEGRATION_FBX_CONTENT)

    module = mocker.MagicMock()
    module.data.collections.get.return_value = None
    module.data.materials.get.return_value = None
    module.data.objects.new.side_effect = named_object
    module.data.images.load.return_value.size = INTEGRATION_VIEW_SIZE
    module.data.images.load.return_value.channels = INTEGRATION_VIEW_CHANNELS
    module.ops.export_scene.fbx.side_effect = write_fbx
    return module


@pytest.fixture
def numpy(mocker: pytest_mock.MockerFixture) -> MagicMock:
    module = mocker.MagicMock()
    module.concatenate.return_value.shape = INTEGRATION_ATLAS_SHAPE
    return module


@pytest.fixture
def blender_modules(bpy: MagicMock, numpy: MagicMock, mocker: pytest_mock.MockerFixture) -> dict[str, Any]:
    return mocker.patch.dict(sys.modules, {"bpy": bpy, "mathutils": mocker.MagicMock(), "numpy": numpy})
