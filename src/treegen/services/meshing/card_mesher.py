from collections.abc import Iterable

from treegen.constants import CARD_CORNER_WIND_WEIGHTS
from treegen.services.meshing.card_placer import LeafCard
from treegen.services.meshing.mesh_data import MeshPart, MeshPartBuilder


class CardMesher:
    def mesh(self, cards: Iterable[LeafCard]) -> MeshPart:
        builder = MeshPartBuilder()
        for card in cards:
            self._add_card(builder, card)
        return builder.build()

    @staticmethod
    def _add_card(builder: MeshPartBuilder, card: LeafCard) -> None:
        first = builder.vertex_count
        for corner, uv, wind_weight in zip(card.corners, card.uvs, CARD_CORNER_WIND_WEIGHTS):
            builder.add_vertex(corner, card.normal, uv, wind_weight)
        builder.add_triangle(first, first + 1, first + 2)
        builder.add_triangle(first, first + 2, first + 3)
