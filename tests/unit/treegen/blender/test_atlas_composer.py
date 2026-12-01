import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import pytest_mock

from tests.constants import ADAPTER_ATLAS_NAME
from treegen.blender.atlas_composer import AtlasComposer, create_atlas_composer
from treegen.constants import DATA_COLOUR_SPACE, PNG_FILE_EXTENSION

ATLAS_COMPOSER = "treegen.blender.atlas_composer"


@pytest.mark.parametrize("with_alpha", [True, False])
def test_compose(with_alpha: bool, bpy: MagicMock, tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    numpy = mocker.MagicMock()
    numpy.concatenate.return_value.shape = (4, 8, 3)
    pixels = mocker.patch(f"{ATLAS_COMPOSER}.AtlasComposer._pixels", side_effect=["left", "right"])
    view_paths = [tmp_path / "left.png", tmp_path / "right.png"]
    target_path = tmp_path / "out" / f"{ADAPTER_ATLAS_NAME}{PNG_FILE_EXTENSION}"
    image = bpy.data.images.new.return_value

    assert target_path == AtlasComposer(bpy, numpy).compose(view_paths, target_path, with_alpha)

    assert [mocker.call(path) for path in view_paths] == pixels.call_args_list
    numpy.concatenate.assert_called_once_with(["left", "right"], axis=1)
    bpy.data.images.new.assert_called_once_with(ADAPTER_ATLAS_NAME, 8, 4, alpha=with_alpha)
    assert DATA_COLOUR_SPACE == image.colorspace_settings.name
    image.pixels.foreach_set.assert_called_once_with(numpy.concatenate.return_value.ravel.return_value)
    assert str(target_path) == image.filepath_raw
    assert "PNG" == image.file_format
    assert target_path.parent.is_dir() is True
    image.save.assert_called_once()
    bpy.data.images.remove.assert_called_once_with(image)


def test_pixels(bpy: MagicMock, tmp_path: Path, mocker: pytest_mock.MockerFixture) -> None:
    numpy = mocker.MagicMock()
    image = bpy.data.images.load.return_value
    image.size = (2, 3)
    image.channels = 4
    path = tmp_path / "view.png"

    assert numpy.empty.return_value.reshape.return_value == AtlasComposer(bpy, numpy)._pixels(path)

    bpy.data.images.load.assert_called_once_with(str(path))
    assert DATA_COLOUR_SPACE == image.colorspace_settings.name
    numpy.empty.assert_called_once_with(24, dtype=numpy.float32)
    image.pixels.foreach_get.assert_called_once_with(numpy.empty.return_value)
    bpy.data.images.remove.assert_called_once_with(image)
    numpy.empty.return_value.reshape.assert_called_once_with(3, 2, 4)


def test_create_atlas_composer(bpy: MagicMock, mocker: pytest_mock.MockerFixture) -> None:
    numpy = mocker.MagicMock()
    modules = mocker.patch.dict(sys.modules, {"bpy": bpy, "numpy": numpy})
    composer_class = mocker.patch(f"{ATLAS_COMPOSER}.AtlasComposer")

    assert composer_class.return_value == create_atlas_composer()

    composer_class.assert_called_once_with(modules["bpy"], modules["numpy"])
