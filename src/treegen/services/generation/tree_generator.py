import random
from collections.abc import Sequence
from dataclasses import dataclass

from treegen.constants import CARD_SEED_SALT
from treegen.services.lod.branch_drop_order import create_drop_order
from treegen.services.lod.lod_reducer import LodReducer, LodSelection
from treegen.services.lod.lod_settings import default_lod_settings
from treegen.services.meshing.card_mesher import CardMesher
from treegen.services.meshing.card_placer import CardPlacer
from treegen.services.meshing.card_scaler import CardScaler
from treegen.services.meshing.mesh_data import TreeMeshData
from treegen.services.meshing.tube_mesher import TubeMesher
from treegen.services.skeleton.branch_skeleton import Branch, BranchSkeleton
from treegen.services.skeleton.skeleton_builder import SkeletonBuilder
from treegen.services.species.species_parameters import BranchLevelParameters, SpeciesParameters


@dataclass(frozen=True)
class TreeGeneration:
    skeleton: BranchSkeleton
    lods: tuple[TreeMeshData, ...]


class TreeGenerator:
    def __init__(
        self,
        skeleton_builder: SkeletonBuilder,
        card_placer: CardPlacer,
        lod_reducer: LodReducer,
        tube_mesher: TubeMesher,
        card_mesher: CardMesher,
        card_scaler: CardScaler | None = None,
    ) -> None:
        self._skeleton_builder = skeleton_builder
        self._card_placer = card_placer
        self._lod_reducer = lod_reducer
        self._tube_mesher = tube_mesher
        self._card_mesher = card_mesher
        self._card_scaler = card_scaler or CardScaler()

    def generate(
        self,
        parameters: SpeciesParameters,
        seed: int,
        skeleton: BranchSkeleton | None = None,
    ) -> TreeGeneration:
        tree_skeleton = skeleton or self._skeleton_builder.build(parameters, random.Random(seed))
        branches = tree_skeleton.branches()
        top_level = tree_skeleton.top_level()
        twigs = [
            branch
            for branch in branches
            if branch.level == top_level and not self._is_bare(tree_skeleton, branch, parameters.branch_levels)
        ]
        cards = self._card_placer.place(
            tree_skeleton,
            twigs,
            parameters.leaf_cards,
            parameters.uv,
            random.Random(seed ^ CARD_SEED_SALT),
        )
        selections = self._lod_reducer.reduce(
            tree_skeleton,
            branches,
            cards,
            parameters.lod_budgets,
            parameters.leaf_cards.keep_on_dropped_branches,
            create_drop_order(parameters.spread_lod_drops),
            parameters.trunk.segments_per_metre,
        )
        return TreeGeneration(
            tree_skeleton,
            tuple(self._mesh(tree_skeleton, branches, selection, parameters) for selection in selections),
        )

    @staticmethod
    def _is_bare(skeleton: BranchSkeleton, branch: Branch, levels: Sequence[BranchLevelParameters]) -> bool:
        if not 0 < branch.level <= len(levels):
            return False
        return levels[branch.level - 1].is_bare_at(skeleton.points(branch)[0][2] / skeleton.height())

    def _mesh(
        self,
        skeleton: BranchSkeleton,
        branches: Sequence[Branch],
        selection: LodSelection,
        parameters: SpeciesParameters,
    ) -> TreeMeshData:
        return TreeMeshData(
            lod=selection.settings.lod,
            bark=self._tube_mesher.mesh(
                skeleton,
                [branch for branch in branches if branch.identifier in selection.branch_ids],
                selection.resolution,
                parameters.uv,
            ),
            cards=self._card_mesher.mesh(
                self._card_scaler.scale(selection.cards, parameters.leaf_cards.lod_scale(selection.settings.lod)),
            ),
            branch_ids=selection.branch_ids,
        )


def create_tree_generator() -> TreeGenerator:
    return TreeGenerator(
        SkeletonBuilder(),
        CardPlacer(),
        LodReducer(default_lod_settings()),
        TubeMesher(),
        CardMesher(),
    )
