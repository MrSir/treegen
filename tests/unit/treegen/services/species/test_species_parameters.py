import pytest

from treegen.services.species.species_parameters import (
    BareBranches,
    BarkUvMapping,
    BranchBarkStrip,
    BranchLevelParameters,
    CrownEnvelope,
    HeightRange,
    LeafCardParameters,
    SpeciesParameters,
    TrunkParameters,
    UvScales,
)


def make_branch_level(bare: BareBranches | None) -> BranchLevelParameters:
    return BranchLevelParameters(
        count=4,
        start=0.2,
        angle=45.0,
        length_ratio=0.4,
        radius_ratio=0.5,
        gravity_bend=0.1,
        twist=90.0,
        bare=bare,
    )


def make_leaf_cards(lod_scales: tuple[float, ...]) -> LeafCardParameters:
    return LeafCardParameters(width=0.5, height=0.6, per_metre=10.0, tilt=30.0, atlas_grid=2, lod_scales=lod_scales)


def make_species(card_area_budgets: tuple[float, ...]) -> SpeciesParameters:
    return SpeciesParameters(
        name="tree",
        height=HeightRange(10.0, 12.0),
        trunk=TrunkParameters(radius=0.2, flare=1.5, taper=0.1),
        branch_levels=(make_branch_level(None),),
        crown=CrownEnvelope(((0.0, 0.0), (1.0, 1.0))),
        leaf_cards=make_leaf_cards(()),
        uv=UvScales(bark_around=2.0, bark_along=0.5, card=0.9),
        card_area_budgets=card_area_budgets,
    )


@pytest.mark.parametrize(
    ("bare", "height_fraction", "expected"),
    [
        (None, 0.1, False),
        (BareBranches(below=0.3, length=0.5), 0.1, True),
        (BareBranches(below=0.3, length=0.5), 0.3, False),
    ],
)
def test_branch_level_is_bare_at(bare: BareBranches | None, height_fraction: float, expected: bool) -> None:
    assert expected is make_branch_level(bare).is_bare_at(height_fraction)


@pytest.mark.parametrize(
    ("bare", "height_fraction", "expected"),
    [
        (None, 0.1, 1.0),
        (BareBranches(below=0.3, length=0.5), 0.1, 0.5),
        (BareBranches(below=0.3, length=0.5), 0.6, 1.0),
    ],
)
def test_branch_level_length_scale_at(bare: BareBranches | None, height_fraction: float, expected: float) -> None:
    assert expected == make_branch_level(bare).length_scale_at(height_fraction)


@pytest.mark.parametrize(
    ("profile", "height_fraction", "expected"),
    [
        (((0.2, 0.4), (0.6, 1.0), (1.0, 0.2)), 0.1, 0.4),
        (((0.2, 0.4), (0.6, 1.0), (1.0, 0.2)), 0.2, 0.4),
        (((0.2, 0.4), (0.6, 1.0), (1.0, 0.2)), 0.4, 0.7),
        (((0.2, 0.4), (0.6, 1.0), (1.0, 0.2)), 0.8, 0.6),
        (((0.0, 0.4), (0.5, 1.0)), 0.9, 1.0),
        (((0.0, 0.0), (0.5, 0.3), (0.5, 0.8)), 0.5, 0.3),
        (((0.5, 0.3), (0.5, 0.8), (1.0, 0.0)), 0.5, 0.3),
    ],
)
def test_crown_envelope_width_at(
    profile: tuple[tuple[float, float], ...],
    height_fraction: float,
    expected: float,
) -> None:
    assert expected == pytest.approx(CrownEnvelope(profile).width_at(height_fraction))


@pytest.mark.parametrize(
    ("lod_scales", "lod", "expected"),
    [((), 0, 1.0), ((1.0, 1.5, 2.0, 3.0), 2, 2.0), ((1.0, 1.5), 3, 1.0)],
)
def test_leaf_card_lod_scale(lod_scales: tuple[float, ...], lod: int, expected: float) -> None:
    assert expected == make_leaf_cards(lod_scales).lod_scale(lod)


def test_bark_uv_mapping_uv() -> None:
    assert (0.35, 1.5) == pytest.approx(BarkUvMapping(u_offset=0.25, u_span=0.5, along=0.75).uv(0.2, 2.0))


@pytest.mark.parametrize(("card_width", "expected"), [(None, 0.9), (0.4, 0.4)])
def test_uv_scales_card_u(card_width: float | None, expected: float) -> None:
    assert expected == UvScales(bark_around=2.0, bark_along=0.5, card=0.9, card_width=card_width).card_u


@pytest.mark.parametrize(
    ("branch_bark", "level", "expected"),
    [
        (None, 1, BarkUvMapping(0.0, 2.0, 0.5)),
        (BranchBarkStrip(u_min=0.25, u_max=0.75, along=3.0), 0, BarkUvMapping(0.0, 2.0, 0.5)),
        (BranchBarkStrip(u_min=0.25, u_max=0.75, along=3.0), 2, BarkUvMapping(0.25, 0.5, 3.0)),
    ],
)
def test_uv_scales_bark_mapping(branch_bark: BranchBarkStrip | None, level: int, expected: BarkUvMapping) -> None:
    assert expected == UvScales(bark_around=2.0, bark_along=0.5, card=0.9, branch_bark=branch_bark).bark_mapping(level)


@pytest.mark.parametrize(
    ("card_area_budgets", "lod", "expected"),
    [((), 0, None), ((2.0, 1.5), 1, 1.5), ((2.0, 1.5), 2, None)],
)
def test_species_card_area_budget(card_area_budgets: tuple[float, ...], lod: int, expected: float | None) -> None:
    assert expected == make_species(card_area_budgets).card_area_budget(lod)


@pytest.mark.parametrize(
    ("end_angle", "position", "expected"),
    [
        (None, 0.0, 80.0),
        (None, 1.0, 80.0),
        (0.0, 0.0, 80.0),
        (0.0, 0.25, 60.0),
        (0.0, 1.0, 0.0),
        (180.0, 0.5, 130.0),
        (80.0, 0.5, 80.0),
        (0.0, -1.0, 80.0),
        (0.0, 2.0, 0.0),
        (0.0, float("-inf"), 80.0),
        (0.0, float("inf"), 0.0),
        (0.0, float("nan"), 80.0),
    ],
)
def test_angle_at_changes_linearly_to_the_end_angle(end_angle: float | None, position: float, expected: float) -> None:
    level = BranchLevelParameters(6, 0.2, 80.0, 0.3, 0.5, 0.0, 120.0, end_angle=end_angle)

    assert pytest.approx(expected) == level.angle_at(position)
