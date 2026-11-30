from collections.abc import Iterable
from dataclasses import replace

from treegen.services.geometry import vector_math
from treegen.services.meshing.card_placer import LeafCard


class CardScaler:
    def scale(self, cards: Iterable[LeafCard], factor: float) -> tuple[LeafCard, ...]:
        if factor == 1.0:
            return tuple(cards)
        return tuple(self._scaled(card, factor) for card in cards)

    @staticmethod
    def _scaled(card: LeafCard, factor: float) -> LeafCard:
        anchor = vector_math.lerp(card.corners[0], card.corners[1], 0.5)
        return replace(
            card,
            corners=tuple(
                vector_math.add(anchor, vector_math.scale(vector_math.subtract(corner, anchor), factor))
                for corner in card.corners
            ),
        )
