import pytest

from treegen.services.lod.branch_drop_order import create_drop_order
from treegen.services.lod.lod_reducer import LodBudgetError, LodReducer
from treegen.services.lod.lod_settings import LodSettings
from treegen.services.meshing.card_placer import LeafCard
from treegen.services.skeleton.branch_skeleton import BranchSkeleton


@pytest.mark.parametrize(
    ("keep_dropped_cards", "spread_over_height", "branch_ids", "card_ranks", "bark_triangles"),
    [
        (False, False, frozenset({0, 3}), (0.1, 0.3), 24),
        (True, False, frozenset({0, 3}), (0.1, 0.2, 0.3), 24),
        (False, True, frozenset({0, 5}), (0.2,), 22),
    ],
)
def test_reduce_drops_branches_until_each_lod_fits_its_budget(
    keep_dropped_cards: bool,
    spread_over_height: bool,
    branch_ids: frozenset[int],
    card_ranks: tuple[float, ...],
    bark_triangles: int,
    lod_skeleton: BranchSkeleton,
    lod_cards: tuple[LeafCard, ...],
    lod_settings: tuple[LodSettings, ...],
) -> None:
    selections = LodReducer(lod_settings).reduce(
        lod_skeleton,
        lod_skeleton.branches(),
        lod_cards,
        (36, 30),
        keep_dropped_cards,
        create_drop_order(spread_over_height),
    )

    assert list(lod_settings) == [selection.settings for selection in selections]
    assert [frozenset({0, 3, 5}), branch_ids] == [selection.branch_ids for selection in selections]
    assert [(0.1, 0.2, 0.3), card_ranks] == [tuple(card.rank for card in selection.cards) for selection in selections]
    assert [30, bark_triangles] == [selection.bark_triangles for selection in selections]


def test_reduce_rejects_budget_below_bare_trunk(
    lod_skeleton: BranchSkeleton,
    lod_cards: tuple[LeafCard, ...],
    lod_settings: tuple[LodSettings, ...],
) -> None:
    with pytest.raises(LodBudgetError) as error:
        LodReducer(lod_settings).reduce(lod_skeleton, lod_skeleton.branches(), lod_cards, (36, 15))

    expected = (
        "LOD1 needs 16 triangles with every branch dropped (4 ring segments, 1.0 segments per metre); its budget is 15"
    )
    assert expected == str(error.value)
