import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from treegen.constants import MAX_CARD_TRIANGLE_SHARE, TRIANGLES_PER_QUAD, TRUNK_LEVEL
from treegen.services.lod.branch_drop_order import BranchDropOrder, DropRanking, ThinnestFirstDropOrder
from treegen.services.lod.lod_settings import LodSettings, TubeResolution
from treegen.services.meshing.card_placer import LeafCard
from treegen.services.skeleton.branch_skeleton import Branch, BranchSkeleton


class LodBudgetError(ValueError):
    pass


@dataclass(frozen=True)
class LodSelection:
    settings: LodSettings
    resolution: TubeResolution
    branch_ids: frozenset[int]
    cards: tuple[LeafCard, ...]
    bark_triangles: int


class CardShareLimit:
    def __init__(self, max_share: float) -> None:
        self._max_share = max_share

    def max_cards(self, bark_triangles: int) -> int:
        cards = math.floor(self._max_share * bark_triangles / (TRIANGLES_PER_QUAD * (1.0 - self._max_share)))
        while cards > 0 and not self.allows(bark_triangles, cards):
            cards -= 1
        return cards

    def allows(self, bark_triangles: int, cards: int) -> bool:
        card_triangles = TRIANGLES_PER_QUAD * cards
        return card_triangles <= self._max_share * (bark_triangles + card_triangles)


class LodLevelSearch:
    def __init__(
        self,
        branches: Sequence[Branch],
        cards: Sequence[LeafCard],
        resolution: TubeResolution,
        card_density: float,
        share_limit: CardShareLimit,
        keep_dropped_cards: bool = False,
        ranking: DropRanking | None = None,
    ) -> None:
        self._ranking = ranking or ThinnestFirstDropOrder().ranking(None, branches)
        self._branches = {branch.identifier: branch for branch in branches}
        self._children = self._child_map(branches)
        self._bark = {branch.identifier: resolution.triangles(branch) for branch in branches}
        self._cards = self._dense_cards(cards, card_density, self._card_owner(branches, keep_dropped_cards))
        self._share_limit = share_limit

    @staticmethod
    def _child_map(branches: Sequence[Branch]) -> dict[int, list[int]]:
        children: dict[int, list[int]] = {}
        for branch in branches:
            children.setdefault(branch.parent_branch, []).append(branch.identifier)
        return children

    @staticmethod
    def _card_owner(branches: Sequence[Branch], keep_dropped_cards: bool) -> Callable[[LeafCard], int]:
        trunk = next((branch.identifier for branch in branches if branch.is_trunk), None)
        if keep_dropped_cards and trunk is not None:
            return lambda _card: trunk
        return lambda card: card.branch_id

    @staticmethod
    def _dense_cards(
        cards: Sequence[LeafCard],
        card_density: float,
        owner: Callable[[LeafCard], int],
    ) -> dict[int, list[LeafCard]]:
        dense: dict[int, list[LeafCard]] = {}
        for card in sorted((card for card in cards if card.rank < card_density), key=lambda card: card.rank):
            dense.setdefault(owner(card), []).append(card)
        return dense

    def drop_order(self, kept: frozenset[int]) -> list[Branch]:
        return sorted(
            (self._branches[identifier] for identifier in kept if self._branches[identifier].level != TRUNK_LEVEL),
            key=self._ranking,
        )

    def without(self, kept: frozenset[int], dropped_roots: Sequence[Branch]) -> frozenset[int]:
        dropped: set[int] = set()
        pending = [branch.identifier for branch in dropped_roots]
        while pending:
            identifier = pending.pop()
            if identifier in dropped:
                continue
            dropped.add(identifier)
            pending.extend(self._children.get(identifier, ()))
        return frozenset(kept - dropped)

    def bark_triangles(self, kept: frozenset[int]) -> int:
        return sum(self._bark[identifier] for identifier in kept)

    def card_count(self, kept: frozenset[int]) -> int:
        return min(
            sum(len(self._cards.get(identifier, ())) for identifier in kept),
            self._share_limit.max_cards(self.bark_triangles(kept)),
        )

    def triangles(self, kept: frozenset[int]) -> int:
        return self.bark_triangles(kept) + TRIANGLES_PER_QUAD * self.card_count(kept)

    def cards(self, kept: frozenset[int]) -> tuple[LeafCard, ...]:
        candidates = sorted(
            (card for identifier in kept for card in self._cards.get(identifier, ())),
            key=lambda card: card.rank,
        )
        return tuple(candidates[: self.card_count(kept)])


class LodReducer:
    def __init__(self, lod_settings: Iterable[LodSettings], share_limit: CardShareLimit | None = None) -> None:
        self._lod_settings = tuple(lod_settings)
        self._share_limit = share_limit or CardShareLimit(MAX_CARD_TRIANGLE_SHARE)

    def reduce(
        self,
        skeleton: BranchSkeleton,
        branches: Sequence[Branch],
        cards: Sequence[LeafCard],
        budgets: Iterable[int],
        keep_dropped_cards: bool = False,
        drop_order: BranchDropOrder | None = None,
        trunk_segments_per_metre: Sequence[float] = (),
    ) -> tuple[LodSelection, ...]:
        ranking = (drop_order or ThinnestFirstDropOrder()).ranking(skeleton, branches)
        reference_radius = skeleton.nodes[0].radius
        kept = frozenset(branch.identifier for branch in branches)
        selections = []
        for settings, budget in zip(self._lod_settings, budgets):
            resolution = TubeResolution(
                settings,
                reference_radius,
                trunk_segments_per_metre[settings.lod] if settings.lod < len(trunk_segments_per_metre) else None,
            )
            search = LodLevelSearch(
                branches,
                cards,
                resolution,
                settings.card_density,
                self._share_limit,
                keep_dropped_cards,
                ranking,
            )
            kept = self._fit(search, kept, settings, budget)
            selections.append(LodSelection(settings, resolution, kept, search.cards(kept), search.bark_triangles(kept)))
        return tuple(selections)

    def _fit(self, search: LodLevelSearch, kept: frozenset[int], settings: LodSettings, budget: int) -> frozenset[int]:
        order = search.drop_order(kept)
        minimum = search.without(kept, order)
        if search.triangles(minimum) > budget:
            raise LodBudgetError(
                f"LOD{settings.lod} needs {search.triangles(minimum)} triangles with every branch dropped "
                f"({settings.ring_segments} ring segments, {settings.segments_per_metre} segments per metre); "
                f"its budget is {budget}",
            )
        low = 0
        high = len(order)
        while low < high:
            middle = (low + high) // 2
            if search.triangles(search.without(kept, order[:middle])) <= budget:
                high = middle
                continue
            low = middle + 1
        return search.without(kept, order[:low])
