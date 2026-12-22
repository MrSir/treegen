import pytest
import pytest_mock

from tests.constants import LOD_MAX_SHARE
from treegen.services.lod.lod_reducer import (
    CardShareLimit,
    LodBudgetError,
    LodLevelSearch,
    LodReducer,
    LodSelection,
)
from treegen.services.lod.lod_settings import LodSettings
from treegen.services.meshing.card_placer import LeafCard
from treegen.services.skeleton.branch_skeleton import Branch


@pytest.mark.parametrize(("bark_triangles", "cards", "expected"), [(4, 2, True), (4, 3, False), (0, 0, True)])
def test_card_share_limit_allows(bark_triangles: int, cards: int, expected: bool) -> None:
    assert expected is CardShareLimit(LOD_MAX_SHARE).allows(bark_triangles, cards)


def test_card_share_limit_max_cards_returns_estimate_when_allowed(mocker: pytest_mock.MockerFixture) -> None:
    allows = mocker.patch("treegen.services.lod.lod_reducer.CardShareLimit.allows", return_value=True)

    assert 2 == CardShareLimit(LOD_MAX_SHARE).max_cards(4)
    allows.assert_called_once_with(4, 2)


def test_card_share_limit_max_cards_reduces_until_allowed(mocker: pytest_mock.MockerFixture) -> None:
    allows = mocker.patch("treegen.services.lod.lod_reducer.CardShareLimit.allows", side_effect=[False, False, True])

    assert 3 == CardShareLimit(LOD_MAX_SHARE).max_cards(10)
    assert [mocker.call(10, 5), mocker.call(10, 4), mocker.call(10, 3)] == allows.call_args_list


def test_card_share_limit_max_cards_stops_at_zero(mocker: pytest_mock.MockerFixture) -> None:
    allows = mocker.patch("treegen.services.lod.lod_reducer.CardShareLimit.allows", return_value=False)

    assert 0 == CardShareLimit(LOD_MAX_SHARE).max_cards(2)
    allows.assert_called_once_with(2, 1)


def test_card_share_limit_max_cards_skips_check_without_bark(mocker: pytest_mock.MockerFixture) -> None:
    allows = mocker.patch("treegen.services.lod.lod_reducer.CardShareLimit.allows")

    assert 0 == CardShareLimit(LOD_MAX_SHARE).max_cards(0)
    allows.assert_not_called()


def test_level_search_drop_order_uses_ranking(mocker: pytest_mock.MockerFixture, branches: tuple[Branch, ...]) -> None:
    ranking = mocker.MagicMock(side_effect=lambda branch: -branch.identifier)
    search = LodLevelSearch(branches, (), mocker.MagicMock(), 1.0, mocker.MagicMock(), ranking=ranking)

    assert [branches[3], branches[1]] == search.drop_order(frozenset({0, 1, 3}))
    assert 2 == ranking.call_count


def test_level_search_drop_order_defaults_to_thinnest_first(
    mocker: pytest_mock.MockerFixture,
    branches: tuple[Branch, ...],
) -> None:
    search = LodLevelSearch(branches, (), mocker.MagicMock(), 1.0, mocker.MagicMock())

    assert [branches[3], branches[2], branches[1]] == search.drop_order(frozenset({0, 1, 2, 3}))


@pytest.mark.parametrize(
    ("dropped_ids", "expected"),
    [
        ((1,), frozenset({0, 2})),
        ((1, 3), frozenset({0, 2})),
        ((), frozenset({0, 1, 2, 3})),
        ((3,), frozenset({0, 1, 2})),
    ],
)
def test_level_search_without_drops_roots_and_descendants(
    dropped_ids: tuple[int, ...],
    expected: frozenset[int],
    mocker: pytest_mock.MockerFixture,
    branches: tuple[Branch, ...],
) -> None:
    search = LodLevelSearch(branches, (), mocker.MagicMock(), 1.0, mocker.MagicMock())

    assert expected == search.without(
        frozenset({0, 1, 2, 3}),
        [branches[identifier] for identifier in dropped_ids],
    )


def test_level_search_bark_triangles_sums_kept_branches(
    mocker: pytest_mock.MockerFixture,
    branches: tuple[Branch, ...],
) -> None:
    resolution = mocker.MagicMock()
    resolution.triangles.side_effect = lambda branch: 10 * (branch.identifier + 1)
    search = LodLevelSearch(branches, (), resolution, 1.0, mocker.MagicMock())

    assert 70 == search.bark_triangles(frozenset({0, 1, 3}))
    assert [mocker.call(branch) for branch in branches] == resolution.triangles.call_args_list


@pytest.mark.parametrize(("max_cards", "expected"), [(10, 3), (1, 1)])
def test_level_search_card_count_is_capped_by_share_limit(
    max_cards: int,
    expected: int,
    mocker: pytest_mock.MockerFixture,
    branches: tuple[Branch, ...],
    leaf_cards: tuple[LeafCard, ...],
) -> None:
    bark_triangles = mocker.patch(
        "treegen.services.lod.lod_reducer.LodLevelSearch.bark_triangles",
        return_value=40,
    )
    share_limit = mocker.MagicMock()
    share_limit.max_cards.return_value = max_cards
    search = LodLevelSearch(branches, leaf_cards, mocker.MagicMock(), 0.5, share_limit)

    assert expected == search.card_count(frozenset({0, 1, 3}))
    bark_triangles.assert_called_once_with(frozenset({0, 1, 3}))
    share_limit.max_cards.assert_called_once_with(40)


def test_level_search_triangles_adds_bark_and_card_quads(
    mocker: pytest_mock.MockerFixture,
    branches: tuple[Branch, ...],
) -> None:
    bark_triangles = mocker.patch(
        "treegen.services.lod.lod_reducer.LodLevelSearch.bark_triangles",
        return_value=40,
    )
    card_count = mocker.patch("treegen.services.lod.lod_reducer.LodLevelSearch.card_count", return_value=3)
    search = LodLevelSearch(branches, (), mocker.MagicMock(), 1.0, mocker.MagicMock())

    assert 46 == search.triangles(frozenset({0, 1}))
    bark_triangles.assert_called_once_with(frozenset({0, 1}))
    card_count.assert_called_once_with(frozenset({0, 1}))


@pytest.mark.parametrize(
    ("keep_dropped_cards", "kept", "expected_indices"),
    [(False, frozenset({0, 1}), (4, 0)), (False, frozenset({0, 3}), (1,)), (True, frozenset({0}), (1, 4))],
)
def test_level_search_cards_returns_best_ranked_dense_cards(
    keep_dropped_cards: bool,
    kept: frozenset[int],
    expected_indices: tuple[int, ...],
    mocker: pytest_mock.MockerFixture,
    branches: tuple[Branch, ...],
    leaf_cards: tuple[LeafCard, ...],
) -> None:
    card_count = mocker.patch("treegen.services.lod.lod_reducer.LodLevelSearch.card_count", return_value=2)
    search = LodLevelSearch(branches, leaf_cards, mocker.MagicMock(), 0.5, mocker.MagicMock(), keep_dropped_cards)

    assert tuple(leaf_cards[index] for index in expected_indices) == search.cards(kept)
    card_count.assert_called_once_with(kept)


def test_level_search_cards_keeps_owners_without_trunk(
    mocker: pytest_mock.MockerFixture,
    branches: tuple[Branch, ...],
    leaf_cards: tuple[LeafCard, ...],
) -> None:
    card_count = mocker.patch("treegen.services.lod.lod_reducer.LodLevelSearch.card_count", return_value=5)
    search = LodLevelSearch(branches[1:], leaf_cards, mocker.MagicMock(), 0.5, mocker.MagicMock(), True)

    assert (leaf_cards[4], leaf_cards[0]) == search.cards(frozenset({1}))
    card_count.assert_called_once_with(frozenset({1}))


def test_reducer_reduce_builds_one_selection_per_budget(
    mocker: pytest_mock.MockerFixture,
    branches: tuple[Branch, ...],
    leaf_cards: tuple[LeafCard, ...],
) -> None:
    tube_resolution = mocker.patch("treegen.services.lod.lod_reducer.TubeResolution")
    level_search = mocker.patch("treegen.services.lod.lod_reducer.LodLevelSearch")
    fit = mocker.patch(
        "treegen.services.lod.lod_reducer.LodReducer._fit",
        side_effect=[frozenset({0, 1}), frozenset({0})],
    )
    search = level_search.return_value
    search.cards.side_effect = [(leaf_cards[0],), ()]
    search.bark_triangles.side_effect = [80, 40]
    skeleton = mocker.MagicMock()
    skeleton.nodes[0].radius = 0.3
    drop_order = mocker.MagicMock()
    share_limit = mocker.MagicMock()
    first = LodSettings(0, 10, 1.5, 1.0)
    second = LodSettings(1, 7, 0.75, 0.5)

    selections = LodReducer([first, second], share_limit).reduce(
        skeleton,
        branches,
        leaf_cards,
        [100, 50, 25],
        True,
        drop_order,
    )

    assert (
        LodSelection(first, tube_resolution.return_value, frozenset({0, 1}), (leaf_cards[0],), 80),
        LodSelection(second, tube_resolution.return_value, frozenset({0}), (), 40),
    ) == selections
    drop_order.ranking.assert_called_once_with(skeleton, branches)
    assert [mocker.call(first, 0.3, None), mocker.call(second, 0.3, None)] == tube_resolution.call_args_list
    assert [
        mocker.call(
            branches,
            leaf_cards,
            tube_resolution.return_value,
            settings.card_density,
            share_limit,
            True,
            drop_order.ranking.return_value,
        )
        for settings in (first, second)
    ] == level_search.call_args_list
    assert [
        mocker.call(search, frozenset({0, 1, 2, 3}), first, 100),
        mocker.call(search, frozenset({0, 1}), second, 50),
    ] == fit.call_args_list
    assert [mocker.call(frozenset({0, 1})), mocker.call(frozenset({0}))] == search.cards.call_args_list


def test_reducer_reduce_uses_default_drop_order_and_share_limit(
    mocker: pytest_mock.MockerFixture,
    branches: tuple[Branch, ...],
) -> None:
    card_share_limit = mocker.patch("treegen.services.lod.lod_reducer.CardShareLimit")
    thinnest_first = mocker.patch("treegen.services.lod.lod_reducer.ThinnestFirstDropOrder")
    tube_resolution = mocker.patch("treegen.services.lod.lod_reducer.TubeResolution")
    level_search = mocker.patch("treegen.services.lod.lod_reducer.LodLevelSearch")
    fit = mocker.patch("treegen.services.lod.lod_reducer.LodReducer._fit", return_value=frozenset({0}))
    skeleton = mocker.MagicMock()
    settings = LodSettings(0, 10, 1.5, 1.0)

    LodReducer([settings]).reduce(skeleton, branches, (), [100])

    card_share_limit.assert_called_once_with(0.7)
    thinnest_first.return_value.ranking.assert_called_once_with(skeleton, branches)
    tube_resolution.assert_called_once_with(settings, skeleton.nodes[0].radius, None)
    level_search.assert_called_once_with(
        branches,
        (),
        tube_resolution.return_value,
        1.0,
        card_share_limit.return_value,
        False,
        thinnest_first.return_value.ranking.return_value,
    )
    fit.assert_called_once_with(level_search.return_value, frozenset({0, 1, 2, 3}), settings, 100)


@pytest.mark.parametrize(
    ("budget", "expected"), [(40, frozenset({0, 1, 2, 3})), (20, frozenset({0, 1})), (10, frozenset({0}))]
)
def test_reducer_fit_drops_fewest_branches_within_budget(
    budget: int,
    expected: frozenset[int],
    mocker: pytest_mock.MockerFixture,
    branches: tuple[Branch, ...],
) -> None:
    search = mocker.MagicMock()
    search.drop_order.return_value = [branches[3], branches[2], branches[1]]
    search.without.side_effect = lambda kept, dropped: kept - {branch.identifier for branch in dropped}
    search.triangles.side_effect = lambda kept: 10 * len(kept)

    kept = LodReducer([])._fit(search, frozenset({0, 1, 2, 3}), LodSettings(0, 10, 1.5, 1.0), budget)

    assert expected == kept
    search.drop_order.assert_called_once_with(frozenset({0, 1, 2, 3}))


def test_reducer_fit_raises_when_trunk_exceeds_budget(
    mocker: pytest_mock.MockerFixture,
    branches: tuple[Branch, ...],
) -> None:
    search = mocker.MagicMock()
    search.drop_order.return_value = [branches[1]]
    search.without.return_value = frozenset({0})
    search.triangles.return_value = 40

    with pytest.raises(LodBudgetError, match="LOD2 needs 40 triangles .*5 ring segments, 0.4 segments per metre.* 30"):
        LodReducer([])._fit(search, frozenset({0, 1}), LodSettings(2, 5, 0.4, 0.5), 30)
    search.without.assert_called_once_with(frozenset({0, 1}), [branches[1]])


@pytest.mark.parametrize(
    ("densities", "expected"),
    [
        ((), (None, None)),
        ((6.0,), (6.0, None)),
        ((6.0, 3.0), (6.0, 3.0)),
        ((6.0, 3.0, 2.0, 1.0), (6.0, 3.0)),
    ],
)
def test_reducer_reduce_gives_each_lod_its_trunk_density(
    densities: tuple[float, ...],
    expected: tuple[float | None, ...],
    mocker: pytest_mock.MockerFixture,
    branches: tuple[Branch, ...],
) -> None:
    tube_resolution = mocker.patch("treegen.services.lod.lod_reducer.TubeResolution")
    level_search = mocker.patch("treegen.services.lod.lod_reducer.LodLevelSearch")
    fit = mocker.patch("treegen.services.lod.lod_reducer.LodReducer._fit", return_value=frozenset({0}))
    skeleton = mocker.MagicMock()
    skeleton.nodes[0].radius = 0.3
    first = LodSettings(0, 10, 1.5, 1.0)
    second = LodSettings(1, 7, 0.75, 0.5)

    LodReducer([first, second]).reduce(skeleton, branches, (), [100, 50], trunk_segments_per_metre=densities)

    assert [
        mocker.call(first, 0.3, expected[0]),
        mocker.call(second, 0.3, expected[1]),
    ] == tube_resolution.call_args_list
    assert 2 == level_search.call_count
    assert 2 == fit.call_count
