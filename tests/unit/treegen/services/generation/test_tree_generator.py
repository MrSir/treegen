from unittest.mock import MagicMock

import pytest
import pytest_mock

from tests.constants import GENERATION_SEED, GENERATION_TREE_GENERATOR_MODULE
from treegen.constants import CARD_SEED_SALT
from treegen.services.generation.tree_generator import TreeGeneration, TreeGenerator, create_tree_generator
from treegen.services.meshing.mesh_data import TreeMeshData


def test_init_defaults_card_scaler(
    mocker: pytest_mock.MockerFixture,
    skeleton_builder: MagicMock,
    card_placer: MagicMock,
    lod_reducer: MagicMock,
    tube_mesher: MagicMock,
    card_mesher: MagicMock,
) -> None:
    card_scaler_class = mocker.patch(f"{GENERATION_TREE_GENERATOR_MODULE}.CardScaler")
    selection = mocker.MagicMock()
    generator = TreeGenerator(skeleton_builder, card_placer, lod_reducer, tube_mesher, card_mesher)

    generator._mesh(mocker.MagicMock(), [], selection, mocker.MagicMock())

    card_scaler_class.assert_called_once()
    card_scaler_class.return_value.scale.assert_called_once()


def test_init_keeps_given_card_scaler(
    mocker: pytest_mock.MockerFixture,
    skeleton_builder: MagicMock,
    card_placer: MagicMock,
    lod_reducer: MagicMock,
    tube_mesher: MagicMock,
    card_mesher: MagicMock,
    card_scaler: MagicMock,
) -> None:
    card_scaler_class = mocker.patch(f"{GENERATION_TREE_GENERATOR_MODULE}.CardScaler")
    generator = TreeGenerator(skeleton_builder, card_placer, lod_reducer, tube_mesher, card_mesher, card_scaler)

    generator._mesh(mocker.MagicMock(), [], mocker.MagicMock(), mocker.MagicMock())

    card_scaler_class.assert_not_called()
    card_scaler.scale.assert_called_once()


def test_generate_places_cards_on_leafy_top_level_branches_and_meshes_lods(
    mocker: pytest_mock.MockerFixture,
    skeleton_builder: MagicMock,
    card_placer: MagicMock,
    lod_reducer: MagicMock,
    tube_mesher: MagicMock,
    card_mesher: MagicMock,
    card_scaler: MagicMock,
) -> None:
    random_class = mocker.patch(f"{GENERATION_TREE_GENERATOR_MODULE}.random.Random")
    create_drop_order = mocker.patch(f"{GENERATION_TREE_GENERATOR_MODULE}.create_drop_order")
    is_bare = mocker.patch.object(TreeGenerator, "_is_bare", side_effect=[False, True])
    first_mesh = mocker.MagicMock()
    second_mesh = mocker.MagicMock()
    mesh = mocker.patch.object(TreeGenerator, "_mesh", side_effect=[first_mesh, second_mesh])
    leafy = mocker.MagicMock()
    leafy.level = 2
    bare = mocker.MagicMock()
    bare.level = 2
    lower = mocker.MagicMock()
    lower.level = 1
    skeleton = mocker.MagicMock()
    skeleton.branches.return_value = (leafy, bare, lower)
    skeleton.top_level.return_value = 2
    parameters = mocker.MagicMock()
    first_selection = mocker.MagicMock()
    second_selection = mocker.MagicMock()
    lod_reducer.reduce.return_value = (first_selection, second_selection)
    generator = TreeGenerator(skeleton_builder, card_placer, lod_reducer, tube_mesher, card_mesher, card_scaler)

    actual = generator.generate(parameters, GENERATION_SEED, skeleton)

    assert TreeGeneration(skeleton, (first_mesh, second_mesh)) == actual
    skeleton_builder.build.assert_not_called()
    random_class.assert_called_once_with(GENERATION_SEED ^ CARD_SEED_SALT)
    assert [
        mocker.call(skeleton, leafy, parameters.branch_levels),
        mocker.call(skeleton, bare, parameters.branch_levels),
    ] == is_bare.call_args_list
    card_placer.place.assert_called_once_with(
        skeleton,
        [leafy],
        parameters.leaf_cards,
        parameters.uv,
        random_class.return_value,
    )
    create_drop_order.assert_called_once_with(parameters.spread_lod_drops)
    lod_reducer.reduce.assert_called_once_with(
        skeleton,
        (leafy, bare, lower),
        card_placer.place.return_value,
        parameters.lod_budgets,
        parameters.leaf_cards.keep_on_dropped_branches,
        create_drop_order.return_value,
        parameters.trunk.segments_per_metre,
    )
    assert [
        mocker.call(skeleton, (leafy, bare, lower), first_selection, parameters),
        mocker.call(skeleton, (leafy, bare, lower), second_selection, parameters),
    ] == mesh.call_args_list


def test_generate_builds_skeleton_when_none_given(
    mocker: pytest_mock.MockerFixture,
    skeleton_builder: MagicMock,
    card_placer: MagicMock,
    lod_reducer: MagicMock,
    tube_mesher: MagicMock,
    card_mesher: MagicMock,
    card_scaler: MagicMock,
) -> None:
    skeleton_random = mocker.MagicMock()
    card_random = mocker.MagicMock()
    random_class = mocker.patch(
        f"{GENERATION_TREE_GENERATOR_MODULE}.random.Random",
        side_effect=[skeleton_random, card_random],
    )
    create_drop_order = mocker.patch(f"{GENERATION_TREE_GENERATOR_MODULE}.create_drop_order")
    mesh = mocker.patch.object(TreeGenerator, "_mesh")
    parameters = mocker.MagicMock()
    skeleton = skeleton_builder.build.return_value
    skeleton.branches.return_value = ()
    lod_reducer.reduce.return_value = ()
    generator = TreeGenerator(skeleton_builder, card_placer, lod_reducer, tube_mesher, card_mesher, card_scaler)

    actual = generator.generate(parameters, GENERATION_SEED)

    assert TreeGeneration(skeleton, ()) == actual
    skeleton_builder.build.assert_called_once_with(parameters, skeleton_random)
    assert [mocker.call(GENERATION_SEED), mocker.call(GENERATION_SEED ^ CARD_SEED_SALT)] == random_class.call_args_list
    card_placer.place.assert_called_once_with(skeleton, [], parameters.leaf_cards, parameters.uv, card_random)
    create_drop_order.assert_called_once_with(parameters.spread_lod_drops)
    mesh.assert_not_called()


@pytest.mark.parametrize("level", [0, 3])
def test_is_bare_is_false_outside_configured_levels(level: int, mocker: pytest_mock.MockerFixture) -> None:
    branch = mocker.MagicMock()
    branch.level = level
    levels = (mocker.MagicMock(), mocker.MagicMock())

    assert TreeGenerator._is_bare(mocker.MagicMock(), branch, levels) is False
    levels[0].is_bare_at.assert_not_called()
    levels[1].is_bare_at.assert_not_called()


@pytest.mark.parametrize("bare", [True, False])
def test_is_bare_asks_level_at_branch_base_height_fraction(bare: bool, mocker: pytest_mock.MockerFixture) -> None:
    branch = mocker.MagicMock()
    branch.level = 2
    skeleton = mocker.MagicMock()
    skeleton.points.return_value = [(0.0, 0.0, 3.0), (0.0, 0.0, 5.0)]
    skeleton.height.return_value = 6.0
    levels = (mocker.MagicMock(), mocker.MagicMock())
    levels[1].is_bare_at.return_value = bare

    assert bare is TreeGenerator._is_bare(skeleton, branch, levels)
    skeleton.points.assert_called_once_with(branch)
    levels[1].is_bare_at.assert_called_once_with(0.5)
    levels[0].is_bare_at.assert_not_called()


def test_mesh_meshes_selected_branches_and_scaled_cards(
    mocker: pytest_mock.MockerFixture,
    skeleton_builder: MagicMock,
    card_placer: MagicMock,
    lod_reducer: MagicMock,
    tube_mesher: MagicMock,
    card_mesher: MagicMock,
    card_scaler: MagicMock,
) -> None:
    kept = mocker.MagicMock()
    kept.identifier = 1
    dropped = mocker.MagicMock()
    dropped.identifier = 2
    other_kept = mocker.MagicMock()
    other_kept.identifier = 3
    selection = mocker.MagicMock()
    selection.settings.lod = 2
    selection.branch_ids = frozenset({1, 3})
    parameters = mocker.MagicMock()
    skeleton = mocker.MagicMock()
    generator = TreeGenerator(skeleton_builder, card_placer, lod_reducer, tube_mesher, card_mesher, card_scaler)

    actual = generator._mesh(skeleton, [kept, dropped, other_kept], selection, parameters)

    expected = TreeMeshData(
        lod=2,
        bark=tube_mesher.mesh.return_value,
        cards=card_mesher.mesh.return_value,
        branch_ids=frozenset({1, 3}),
    )
    assert expected == actual
    tube_mesher.mesh.assert_called_once_with(skeleton, [kept, other_kept], selection.resolution, parameters.uv)
    parameters.leaf_cards.lod_scale.assert_called_once_with(2)
    card_scaler.scale.assert_called_once_with(selection.cards, parameters.leaf_cards.lod_scale.return_value)
    card_mesher.mesh.assert_called_once_with(card_scaler.scale.return_value)


def test_create_tree_generator_wires_defaults(mocker: pytest_mock.MockerFixture) -> None:
    skeleton_builder_class = mocker.patch(f"{GENERATION_TREE_GENERATOR_MODULE}.SkeletonBuilder")
    card_placer_class = mocker.patch(f"{GENERATION_TREE_GENERATOR_MODULE}.CardPlacer")
    lod_reducer_class = mocker.patch(f"{GENERATION_TREE_GENERATOR_MODULE}.LodReducer")
    default_lod_settings = mocker.patch(f"{GENERATION_TREE_GENERATOR_MODULE}.default_lod_settings")
    tube_mesher_class = mocker.patch(f"{GENERATION_TREE_GENERATOR_MODULE}.TubeMesher")
    card_mesher_class = mocker.patch(f"{GENERATION_TREE_GENERATOR_MODULE}.CardMesher")
    tree_generator_class = mocker.patch(f"{GENERATION_TREE_GENERATOR_MODULE}.TreeGenerator")

    actual = create_tree_generator()

    assert tree_generator_class.return_value == actual
    default_lod_settings.assert_called_once()
    lod_reducer_class.assert_called_once_with(default_lod_settings.return_value)
    tree_generator_class.assert_called_once_with(
        skeleton_builder_class.return_value,
        card_placer_class.return_value,
        lod_reducer_class.return_value,
        tube_mesher_class.return_value,
        card_mesher_class.return_value,
    )
