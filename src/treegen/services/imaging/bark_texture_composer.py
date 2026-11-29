from dataclasses import dataclass

from treegen.constants import GREY_CHANNELS, RGB_CHANNELS
from treegen.services.imaging.capture_image import CaptureDownsampler, CaptureImage, ComposedTexture, TextureRow
from treegen.services.imaging.colour_encoding import linear_to_srgb, to_byte
from treegen.services.imaging.tangent_normal_encoder import TangentNormalEncoder


@dataclass(frozen=True)
class BarkTextures:
    colour: ComposedTexture
    normal: ComposedTexture
    roughness: ComposedTexture


class BarkTextureComposer:
    def __init__(self, downsampler: CaptureDownsampler, normal_encoder: TangentNormalEncoder) -> None:
        self._downsampler = downsampler
        self._normal_encoder = normal_encoder

    def compose(self, base_colour: CaptureImage, normal: CaptureImage, roughness: CaptureImage) -> BarkTextures:
        size = self._downsampler.output_size(base_colour, normal, roughness)
        colour_rows: list[TextureRow] = []
        normal_rows: list[TextureRow] = []
        roughness_rows: list[TextureRow] = []
        for y in range(size):
            colour_row = bytearray()
            normal_row = bytearray()
            roughness_row = bytearray()
            for x in range(size):
                indices = self._downsampler.block_indices(base_colour, x, y)
                colour_row.extend(
                    to_byte(linear_to_srgb(value))
                    for value in self._downsampler.mean(base_colour, indices, RGB_CHANNELS)
                )
                normal_row.extend(
                    to_byte(value)
                    for value in self._normal_encoder.encode(self._downsampler.mean(normal, indices, RGB_CHANNELS))
                )
                roughness_row.append(to_byte(self._downsampler.mean(roughness, indices, GREY_CHANNELS)[0]))
            colour_rows.append(colour_row)
            normal_rows.append(normal_row)
            roughness_rows.append(roughness_row)
        return BarkTextures(
            colour=ComposedTexture(size, RGB_CHANNELS, tuple(colour_rows)),
            normal=ComposedTexture(size, RGB_CHANNELS, tuple(normal_rows)),
            roughness=ComposedTexture(size, GREY_CHANNELS, tuple(roughness_rows)),
        )
