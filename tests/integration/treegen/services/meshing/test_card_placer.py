import random

import pytest

from tests.constants import CARD_PLACER_SEED
from treegen.constants import CARD_SIZE_JITTER_FRACTION
from treegen.services.geometry import vector_math
from treegen.services.meshing.card_placer import CardPlacer
from treegen.services.skeleton.branch_skeleton import BranchSkeleton, SkeletonNode
from treegen.services.species.species_parameters import LeafCardParameters, UvScales


def test_place_hangs_jittered_cards_along_each_twig() -> None:
    skeleton = BranchSkeleton(
        (
            SkeletonNode((0.0, 0.0, 0.0), 0.05, -1, 0, 0.0),
            SkeletonNode((0.0, 0.0, 1.0), 0.02, 0, 0, 1.0),
        ),
    )
    leaf_cards = LeafCardParameters(width=0.5, height=0.4, per_metre=4.0, tilt=30.0, atlas_grid=2)
    placer = CardPlacer()

    cards = placer.place(
        skeleton, skeleton.branches(), leaf_cards, UvScales(1.0, 1.0, 0.5), random.Random(CARD_PLACER_SEED)
    )

    anchors = [vector_math.lerp(card.corners[0], card.corners[1], 0.5) for card in cards]
    widths = [vector_math.distance(card.corners[0], card.corners[1]) for card in cards]
    heights = [vector_math.distance(card.corners[0], card.corners[3]) for card in cards]
    assert [0] * 4 == [card.branch_id for card in cards]
    assert [0.0] * 8 == pytest.approx([value for anchor in anchors for value in anchor[:2]])
    assert all(0.0 <= anchor[2] <= 1.0 for anchor in anchors) is True
    assert (
        all(
            (1.0 - CARD_SIZE_JITTER_FRACTION) * 0.5 <= width <= (1.0 + CARD_SIZE_JITTER_FRACTION) * 0.5
            for width in widths
        )
        is True
    )
    assert [0.4 / 0.5] * 4 == pytest.approx([height / width for height, width in zip(heights, widths, strict=True)])
    assert [1.0] * 4 == pytest.approx([vector_math.length(card.normal) for card in cards])
    assert (
        all(
            card.cell.column * 0.5 <= u <= (card.cell.column + 1) * 0.5
            and card.cell.row * 0.5 <= v <= (card.cell.row + 1) * 0.5
            for card in cards
            for u, v in card.uvs
        )
        is True
    )
    assert all(0.0 <= card.rank < 1.0 for card in cards) is True
    assert cards == placer.place(
        skeleton,
        skeleton.branches(),
        leaf_cards,
        UvScales(1.0, 1.0, 0.5),
        random.Random(CARD_PLACER_SEED),
    )
