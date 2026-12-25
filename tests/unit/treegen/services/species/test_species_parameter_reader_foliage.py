from typing import Any

import pytest

from treegen.services.species.species_parameter_reader import (
    FieldReader,
    SpeciesParameterError,
    SpeciesParameterReader,
)
from treegen.services.species.species_parameters import (
    BranchBarkStrip,
    CrownEnvelope,
    LeafCardParameters,
    UvScales,
)

LEAF_CARD_DATA = {"width": 0.55, "height": 0.6, "per_metre": 12.0, "tilt": 40.0, "atlas_grid": 4}


def test_crown(reader: SpeciesParameterReader) -> None:
    fields = FieldReader({"profile": [[0.0, 0.0], [0.5, 1.0], [0.5, 0.8], [1.0, 0.2]]}, "crown")
    assert CrownEnvelope(((0.0, 0.0), (0.5, 1.0), (0.5, 0.8), (1.0, 0.2))) == reader._crown(fields)


def test_crown_rejects_decreasing_heights(reader: SpeciesParameterReader) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        reader._crown(FieldReader({"profile": [[0.0, 0.0], [0.6, 1.0], [0.4, 0.5]]}, "crown"))
    assert "crown.profile[2]: height fractions must not decrease" == str(error.value)


def test_crown_rejects_too_few_points(reader: SpeciesParameterReader) -> None:
    with pytest.raises(SpeciesParameterError) as error:
        reader._crown(FieldReader({"profile": [[0.0, 0.0]]}, "crown"))
    assert "crown.profile: needs 2 to inf entries, has 1" == str(error.value)


def test_leaf_cards_defaults(reader: SpeciesParameterReader) -> None:
    expected = LeafCardParameters(width=0.55, height=0.6, per_metre=12.0, tilt=40.0, atlas_grid=4)
    assert expected == reader._leaf_cards(FieldReader(LEAF_CARD_DATA, "leaf_cards"))


def test_leaf_cards_with_options(reader: SpeciesParameterReader) -> None:
    data = {**LEAF_CARD_DATA, "keep_on_dropped_branches": True, "lod_scales": [1, 1.2, 1.5, 2.0], "hang": True}
    expected = LeafCardParameters(
        width=0.55,
        height=0.6,
        per_metre=12.0,
        tilt=40.0,
        atlas_grid=4,
        keep_on_dropped_branches=True,
        lod_scales=(1.0, 1.2, 1.5, 2.0),
        hang=True,
    )
    assert expected == reader._leaf_cards(FieldReader(data, "leaf_cards"))


@pytest.mark.parametrize(
    ("data", "expected"),
    [({}, ()), ({"lod_scales": [1, 1.5, 2, 3]}, (1.0, 1.5, 2.0, 3.0))],
)
def test_card_lod_scales(data: dict[str, Any], expected: tuple[float, ...]) -> None:
    assert expected == SpeciesParameterReader._card_lod_scales(FieldReader(data, "leaf_cards"))


def test_card_lod_scales_rejects_wrong_count() -> None:
    with pytest.raises(SpeciesParameterError) as error:
        SpeciesParameterReader._card_lod_scales(FieldReader({"lod_scales": [1.0]}, "leaf_cards"))
    assert "leaf_cards.lod_scales: needs 4 to 4 entries, has 1" == str(error.value)


def test_uv_defaults(reader: SpeciesParameterReader) -> None:
    fields = FieldReader({"bark_around": 2.0, "bark_along": 0.5, "card": 0.95}, "uv")
    assert UvScales(bark_around=2.0, bark_along=0.5, card=0.95) == reader._uv(fields)


def test_uv_with_options(reader: SpeciesParameterReader) -> None:
    data = {
        "bark_around": 2.0,
        "bark_along": 0.5,
        "card": 0.95,
        "card_width": 0.5,
        "branch_bark": {"u": [0.5, 1.0], "along": 2.0},
    }
    expected = UvScales(
        bark_around=2.0,
        bark_along=0.5,
        card=0.95,
        card_width=0.5,
        branch_bark=BranchBarkStrip(u_min=0.5, u_max=1.0, along=2.0),
    )
    assert expected == reader._uv(FieldReader(data, "uv"))
