from treegen.services.imaging.bark_texture_composer import BarkTextureComposer, BarkTextures
from treegen.services.imaging.capture_image import CaptureDownsampler, CaptureImage, ComposedTexture, Pixel
from treegen.services.imaging.tangent_normal_encoder import CaptureBasis, TangentNormalEncoder


def test_compose_downsamples_and_encodes_each_map() -> None:
    blocks = [(x // 2, y // 2) for y in range(4) for x in range(4)]
    colours: dict[tuple[int, int], Pixel] = {(1, 0): (1.0, 0.0, 0.0), (0, 1): (0.0, 1.0, 0.0), (1, 1): (0.0, 0.0, 0.0)}
    roughness_values: dict[tuple[int, int], Pixel] = {(1, 0): (1.0,), (0, 1): (0.0,), (1, 1): (0.2,)}
    top_left_colours = iter([(1.0, 1.0, 1.0), (1.0, 1.0, 1.0), (1.0, 1.0, 1.0), (0.0, 0.0, 0.0)])
    top_left_roughness = iter([(0.0,), (1.0,), (0.0,), (1.0,)])
    base_colour = CaptureImage(4, 4, tuple(colours.get(block) or next(top_left_colours) for block in blocks))
    normal = CaptureImage(
        4,
        4,
        tuple((0.0, 0.0, 1.0) if block == (1, 1) else (0.0, -1.0, 0.0) for block in blocks),
    )
    roughness = CaptureImage(4, 4, tuple(roughness_values.get(block) or next(top_left_roughness) for block in blocks))
    composer = BarkTextureComposer(
        CaptureDownsampler(2),
        TangentNormalEncoder(CaptureBasis(right=(1.0, 0.0, 0.0), up=(0.0, 0.0, 1.0), forward=(0.0, 1.0, 0.0))),
    )

    actual = composer.compose(base_colour, normal, roughness)

    expected = BarkTextures(
        colour=ComposedTexture(2, 3, (bytearray([225, 225, 225, 255, 0, 0]), bytearray([0, 255, 0, 0, 0, 0]))),
        normal=ComposedTexture(
            2,
            3,
            (bytearray([128, 128, 255, 128, 128, 255]), bytearray([128, 128, 255, 128, 0, 128])),
        ),
        roughness=ComposedTexture(2, 1, (bytearray([128, 255]), bytearray([0, 51]))),
    )
    assert expected == actual
