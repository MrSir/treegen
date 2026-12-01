import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest_mock

from tests.constants import ADAPTER_BLEND_FILE_NAME
from treegen.blender.blend_file import BlendFile, create_blend_file


def test_reset(bpy: MagicMock) -> None:
    BlendFile(bpy).reset()

    bpy.ops.wm.read_factory_settings.assert_called_once_with(use_empty=True)


def test_open(bpy: MagicMock, tmp_path: Path) -> None:
    path = tmp_path / ADAPTER_BLEND_FILE_NAME

    BlendFile(bpy).open(path)

    bpy.ops.wm.open_mainfile.assert_called_once_with(filepath=str(path))


def test_save(bpy: MagicMock, tmp_path: Path) -> None:
    path = tmp_path / "nested" / ADAPTER_BLEND_FILE_NAME

    BlendFile(bpy).save(path)

    assert path.parent.is_dir() is True
    assert 0 == bpy.context.preferences.filepaths.save_version
    bpy.ops.wm.save_as_mainfile.assert_called_once_with(filepath=str(path), check_existing=False)


def test_create_blend_file(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    modules = mocker.patch.dict(sys.modules, {"bpy": bpy})
    blend_file_class = mocker.patch("treegen.blender.blend_file.BlendFile")

    assert blend_file_class.return_value == create_blend_file()

    blend_file_class.assert_called_once_with(modules["bpy"])
