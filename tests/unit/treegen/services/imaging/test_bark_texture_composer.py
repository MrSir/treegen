from collections.abc import Sequence

import pytest_mock

from treegen.services.imaging.bark_texture_composer import BarkTextureComposer, BarkTextures
from treegen.services.imaging.capture_image import CaptureImage, ComposedTexture


def test_bark_texture_composer_compose(mocker: pytest_mock.MockerFixture) -> None:
    base_colour = CaptureImage(1, 1, ((0.1, 0.1, 0.1),))
    normal = CaptureImage(1, 1, ((0.2, 0.2, 0.2),))
    roughness = CaptureImage(1, 1, ((0.3,),))
    means = {
        id(base_colour): (0.1, 0.2, 0.3),
        id(normal): (0.0, 0.0, 1.0),
        id(roughness): (0.7,),
    }

    def mean(image: CaptureImage, _indices: Sequence[int], channels: int) -> tuple[float, ...]:
        return means[id(image)][:channels]

    downsampler = mocker.MagicMock()
    downsampler.output_size.return_value = 2
    downsampler.block_indices.return_value = [0]
    downsampler.mean.side_effect = mean
    normal_encoder = mocker.MagicMock()
    normal_encoder.encode.return_value = (0.4, 0.5, 0.6)
    linear_to_srgb = mocker.patch(
        "treegen.services.imaging.bark_texture_composer.linear_to_srgb",
        side_effect=lambda value: value * 2.0,
    )
    to_byte = mocker.patch(
        "treegen.services.imaging.bark_texture_composer.to_byte",
        side_effect=lambda value: round(value * 100),
    )

    actual = BarkTextureComposer(downsampler, normal_encoder).compose(base_colour, normal, roughness)

    colour_row = bytes([20, 40, 60] * 2)
    normal_row = bytes([40, 50, 60] * 2)
    roughness_row = bytes([70] * 2)
    expected = BarkTextures(
        colour=ComposedTexture(2, 3, (colour_row, colour_row)),
        normal=ComposedTexture(2, 3, (normal_row, normal_row)),
        roughness=ComposedTexture(2, 1, (roughness_row, roughness_row)),
    )
    assert expected == actual
    downsampler.output_size.assert_called_once_with(base_colour, normal, roughness)
    assert [
        mocker.call(base_colour, 0, 0),
        mocker.call(base_colour, 1, 0),
        mocker.call(base_colour, 0, 1),
        mocker.call(base_colour, 1, 1),
    ] == downsampler.block_indices.call_args_list
    assert [
        mocker.call(base_colour, [0], 3),
        mocker.call(normal, [0], 3),
        mocker.call(roughness, [0], 1),
    ] * 4 == downsampler.mean.call_args_list
    assert [mocker.call((0.0, 0.0, 1.0))] * 4 == normal_encoder.encode.call_args_list
    assert [mocker.call(0.1), mocker.call(0.2), mocker.call(0.3)] * 4 == linear_to_srgb.call_args_list
    assert 28 == to_byte.call_count
