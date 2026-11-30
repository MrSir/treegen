from dataclasses import dataclass

from treegen.constants import NO_PARENT
from treegen.services.geometry.polyline import Polyline
from treegen.services.geometry.vector_math import Vector3


@dataclass(frozen=True)
class SkeletonNode:
    position: Vector3
    radius: float
    parent: int
    level: int
    length_from_base: float


@dataclass(frozen=True)
class Branch:
    identifier: int
    level: int
    node_indices: tuple[int, ...]
    parent_branch: int
    length: float
    base_radius: float

    @property
    def is_trunk(self) -> bool:
        return self.parent_branch == NO_PARENT


@dataclass(frozen=True)
class BranchSkeleton:
    nodes: tuple[SkeletonNode, ...]

    def height(self) -> float:
        return max(node.position[2] for node in self.nodes)

    def top_level(self) -> int:
        return max(node.level for node in self.nodes)

    def points(self, branch: Branch) -> list[Vector3]:
        return [self.nodes[index].position for index in branch.node_indices]

    def branches(self) -> tuple[Branch, ...]:
        chains = self._chains()
        branch_of_node = {index: start for start, chain in chains.items() for index in chain}
        return tuple(self._branch(start, chain, branch_of_node) for start, chain in chains.items())

    def _chains(self) -> dict[int, list[int]]:
        chains: dict[int, list[int]] = {}
        branch_of_node: dict[int, int] = {}
        continued: set[int] = set()
        for index, node in enumerate(self.nodes):
            start = self._chain_start(index, node, continued, branch_of_node)
            branch_of_node[index] = start
            chains.setdefault(start, []).append(index)
        return chains

    def _chain_start(
        self,
        index: int,
        node: SkeletonNode,
        continued: set[int],
        branch_of_node: dict[int, int],
    ) -> int:
        if node.parent == NO_PARENT:
            return index
        if self.nodes[node.parent].level != node.level or node.parent in continued:
            return index
        continued.add(node.parent)
        return branch_of_node[node.parent]

    def _branch(self, start: int, chain: list[int], branch_of_node: dict[int, int]) -> Branch:
        first = self.nodes[start]
        parent_branch = NO_PARENT if first.parent == NO_PARENT else branch_of_node[first.parent]
        return Branch(
            identifier=start,
            level=first.level,
            node_indices=tuple(chain),
            parent_branch=parent_branch,
            length=Polyline(self.nodes[index].position for index in chain).length,
            base_radius=first.radius,
        )
