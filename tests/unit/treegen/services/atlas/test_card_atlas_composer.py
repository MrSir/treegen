import pytest
import pytest_mock

from tests.constants import ATLAS_GRID
from treegen.services.atlas.card_atlas_composer import (
    CardAtlasComposer,
    CardAtlasTextures,
    CardSample,
    CardSamples,
    CellEdgeCoverage,
    CellFillColours,
    CoverageSampler,
)
from treegen.services.imaging.capture_image import CaptureImage, ComposedTexture
from treegen.services.meshing.card_placer import AtlasCell


@pytest.mark.parametrize(("alpha", "expected"), [(0.0, False), (0.25, True), (1.0, True)])
def test_card_sample_covered(alpha: float, expected: bool) -> None:
    assert expected is CardSample(alpha, None, None).covered


def test_card_samples_at_reads_row_major() -> None:
    samples = tuple(CardSample(float(index), None, None) for index in range(4))

    assert samples[2] == CardSamples(2, samples).at(0, 1)


def test_coverage_sampler_sample_averages_covered_pixels(mocker: pytest_mock.MockerFixture) -> None:
    downsampler = mocker.MagicMock()
    downsampler.output_size.return_value = 1
    downsampler.block_indices.return_value = [0, 1, 2, 3]
    downsampler.mean.return_value = (0.2, 0.3, 0.4)
    base_colour = CaptureImage(2, 2, ((0.0, 0.0, 0.0),) * 4)
    normal = CaptureImage(2, 2, ((0.1, 0.2, 0.3), (0.4, 0.5, 0.6), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)))
    depth = CaptureImage(2, 2, ((1.0,), (2.0,), (9.0,), (5.0,)))

    samples = CoverageSampler(downsampler, 5.0).sample(base_colour, normal, depth)

    assert 1 == samples.size
    assert 0.5 == samples.samples[0].alpha
    assert (0.2, 0.3, 0.4) == samples.samples[0].colour
    assert (0.5, 0.7, 0.9) == pytest.approx(samples.samples[0].normal)
    downsampler.output_size.assert_called_once_with(base_colour, normal, depth)
    downsampler.block_indices.assert_called_once_with(base_colour, 0, 0)
    downsampler.mean.assert_called_once_with(base_colour, [0, 1], 3)


def test_coverage_sampler_sample_leaves_uncovered_blocks_empty(mocker: pytest_mock.MockerFixture) -> None:
    downsampler = mocker.MagicMock()
    downsampler.output_size.return_value = 2
    downsampler.block_indices.side_effect = lambda _image, x, y: [y * 2 + x]
    image = CaptureImage(2, 2, ((0.0, 0.0, 0.0),) * 4)
    depth = CaptureImage(2, 2, ((5.0,),) * 4)

    samples = CoverageSampler(downsampler, 5.0).sample(image, image, depth)

    assert CardSamples(2, (CardSample(0.0, None, None),) * 4) == samples
    assert [mocker.call(image, x, y) for y in range(2) for x in range(2)] == downsampler.block_indices.call_args_list
    downsampler.mean.assert_not_called()


def test_cell_fill_colours_averages_covered_samples_per_cell(mocker: pytest_mock.MockerFixture) -> None:
    filled = AtlasCell(0, 0)
    empty = AtlasCell(1, 0)
    layout = mocker.MagicMock()
    layout.cells.return_value = (filled, empty)
    layout.cell_at.return_value = filled
    card_samples = CardSamples(
        2,
        (
            CardSample(1.0, (0.2, 0.4, 0.6), None),
            CardSample(0.0, None, None),
            CardSample(0.5, (0.4, 0.0, 0.2), None),
            CardSample(0.0, None, None),
        ),
    )

    fills = CellFillColours(layout).compute(card_samples)

    assert {filled, empty} == set(fills)
    assert (0.3, 0.2, 0.4) == pytest.approx(fills[filled])
    assert (0.0, 0.0, 0.0) == fills[empty]
    layout.cells.assert_called_once()
    assert [mocker.call(0, 0, 2), mocker.call(0, 1, 2)] == layout.cell_at.call_args_list


def test_cell_edge_coverage_counts_covered_edge_pixels(mocker: pytest_mock.MockerFixture) -> None:
    cells = tuple(AtlasCell(column, row) for row in range(2) for column in range(2))
    layout = mocker.MagicMock()
    grid = mocker.PropertyMock(return_value=ATLAS_GRID)
    type(layout).grid = grid
    layout.cells.return_value = cells
    layout.cell_at.side_effect = lambda x, y, size: AtlasCell(x * 2 // size, 1 - y * 2 // size)
    samples = tuple(CardSample(0.0 if (x, y) == (5, 0) else 1.0, None, None) for y in range(6) for x in range(6))

    counts = CellEdgeCoverage(layout).count(CardSamples(6, samples))

    assert {AtlasCell(0, 0): 8, AtlasCell(1, 0): 8, AtlasCell(0, 1): 8, AtlasCell(1, 1): 7} == counts
    grid.assert_called_once()
    layout.cells.assert_called_once()
    assert 31 == layout.cell_at.call_count


def test_composer_compose_builds_colour_and_normal_textures(mocker: pytest_mock.MockerFixture) -> None:
    cell_fill_colours = mocker.patch("treegen.services.atlas.card_atlas_composer.CellFillColours")
    cell_edge_coverage = mocker.patch("treegen.services.atlas.card_atlas_composer.CellEdgeCoverage")
    cell = AtlasCell(0, 0)
    cell_fill_colours.return_value.compute.return_value = {cell: (0.0, 1.0, 0.0)}
    cell_edge_coverage.return_value.count.return_value = {cell: 3}
    layout = mocker.MagicMock()
    layout.cell_at.return_value = cell
    card_samples = CardSamples(
        2,
        (
            CardSample(1.0, (1.0, 0.0, 1.0), (0.0, 0.0, 1.0)),
            CardSample(0.0, None, None),
            CardSample(0.0, None, None),
            CardSample(0.25, (0.0, 0.0, 0.0), (0.0, 1.0, 0.0)),
        ),
    )
    sampler = mocker.MagicMock()
    sampler.sample.return_value = card_samples
    normal_encoder = mocker.MagicMock()
    normal_encoder.encode.side_effect = [(1.0, 0.0, 1.0), (0.0, 1.0, 0.0)]
    base_colour = mocker.MagicMock()
    normal = mocker.MagicMock()
    depth = mocker.MagicMock()

    textures = CardAtlasComposer(layout, sampler, normal_encoder).compose(base_colour, normal, depth)

    assert (
        CardAtlasTextures(
            colour=ComposedTexture(
                2,
                4,
                (bytearray([255, 0, 255, 255, 0, 255, 0, 0]), bytearray([0, 255, 0, 0, 0, 0, 0, 64])),
            ),
            normal=ComposedTexture(
                2,
                3,
                (bytearray([255, 0, 255, 128, 128, 255]), bytearray([128, 128, 255, 0, 255, 0])),
            ),
            edge_coverage={cell: 3},
        )
        == textures
    )
    sampler.sample.assert_called_once_with(base_colour, normal, depth)
    cell_fill_colours.assert_called_once_with(layout)
    cell_fill_colours.return_value.compute.assert_called_once_with(card_samples)
    cell_edge_coverage.assert_called_once_with(layout)
    cell_edge_coverage.return_value.count.assert_called_once_with(card_samples)
    assert [mocker.call((0.0, 0.0, 1.0)), mocker.call((0.0, 1.0, 0.0))] == normal_encoder.encode.call_args_list
    assert [mocker.call(1, 0, 2), mocker.call(0, 1, 2)] == layout.cell_at.call_args_list
