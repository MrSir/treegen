from treegen.services.atlas.atlas_layout import AtlasLayout
from treegen.services.atlas.card_atlas_composer import CardAtlasComposer, CardAtlasTextures, CoverageSampler
from treegen.services.imaging.capture_image import CaptureDownsampler, CaptureImage, ComposedTexture, Pixel
from treegen.services.imaging.tangent_normal_encoder import CaptureBasis, TangentNormalEncoder
from treegen.services.meshing.card_placer import AtlasCell


def test_compose_fills_uncovered_texels_with_their_cell_colour() -> None:
    red = (1.0, 0.0, 0.0)
    green = (0.0, 1.0, 0.0)
    blue = (0.0, 0.0, 1.0)
    covered: dict[tuple[int, int], Pixel] = {
        (0, 0): red,
        (1, 0): red,
        (0, 1): blue,
        (0, 2): green,
        (1, 2): green,
        (0, 3): green,
        (1, 3): green,
        (3, 3): blue,
    }
    texels = [(x, y) for y in range(4) for x in range(4)]
    base_colour = CaptureImage(4, 4, tuple(covered.get(texel, (0.5, 0.5, 0.5)) for texel in texels))
    normal = CaptureImage(
        4,
        4,
        tuple((0.0, 0.0, 1.0) if covered.get(texel) == green else (0.0, -1.0, 0.0) for texel in texels),
    )
    depth = CaptureImage(4, 4, tuple((1.0,) if texel in covered else (9.0,) for texel in texels))
    layout = AtlasLayout(2)
    composer = CardAtlasComposer(
        layout,
        CoverageSampler(CaptureDownsampler(1), 5.0),
        TangentNormalEncoder(CaptureBasis(right=(1.0, 0.0, 0.0), up=(0.0, 0.0, 1.0), forward=(0.0, 1.0, 0.0))),
    )

    actual = composer.compose(base_colour, normal, depth)

    flat = [128, 128, 255]
    bent = [128, 0, 128]
    expected = CardAtlasTextures(
        colour=ComposedTexture(
            4,
            4,
            (
                bytearray([255, 0, 0, 255, 255, 0, 0, 255, 0, 0, 0, 0, 0, 0, 0, 0]),
                bytearray([0, 0, 255, 255, 213, 0, 156, 0, 0, 0, 0, 0, 0, 0, 0, 0]),
                bytearray([0, 255, 0, 255, 0, 255, 0, 255, 0, 0, 255, 0, 0, 0, 255, 0]),
                bytearray([0, 255, 0, 255, 0, 255, 0, 255, 0, 0, 255, 0, 0, 0, 255, 255]),
            ),
        ),
        normal=ComposedTexture(
            4,
            3,
            (
                bytearray(flat * 4),
                bytearray(flat * 4),
                bytearray(bent * 2 + flat * 2),
                bytearray(bent * 2 + flat * 2),
            ),
        ),
        edge_coverage={AtlasCell(0, 1): 3, AtlasCell(1, 1): 0, AtlasCell(0, 0): 4, AtlasCell(1, 0): 1},
    )
    assert expected == actual
