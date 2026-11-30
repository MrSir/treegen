from collections.abc import Callable, Sequence
from typing import Protocol, TypeAlias

from treegen.constants import TRUNK_LEVEL
from treegen.services.skeleton.branch_skeleton import Branch, BranchSkeleton

DropRank: TypeAlias = tuple[float, float, int] | int
DropRanking: TypeAlias = Callable[[Branch], DropRank]


class BranchDropOrder(Protocol):
    def ranking(self, skeleton: BranchSkeleton, branches: Sequence[Branch], /) -> DropRanking: ...


class ThinnestFirstDropOrder:
    def ranking(self, _skeleton: BranchSkeleton | None, _branches: Sequence[Branch]) -> DropRanking:
        return lambda branch: (branch.base_radius, branch.length, branch.identifier)


class HeightSpreadDropOrder:
    def ranking(self, skeleton: BranchSkeleton, branches: Sequence[Branch]) -> DropRanking:
        by_height = sorted(
            (branch for branch in branches if branch.level != TRUNK_LEVEL),
            key=lambda branch: (skeleton.points(branch)[0][2], branch.identifier),
        )
        bits = max(1, (len(by_height) - 1).bit_length())
        ranks = {branch.identifier: self._reversed(index, bits) for index, branch in enumerate(by_height)}
        return lambda branch: ranks[branch.identifier]

    @staticmethod
    def _reversed(index: int, bits: int) -> int:
        return int(format(index, f"0{bits}b")[::-1], 2)


def create_drop_order(spread_over_height: bool) -> BranchDropOrder:
    if spread_over_height:
        return HeightSpreadDropOrder()
    return ThinnestFirstDropOrder()
