import pytest
import pytest_mock

from treegen.services.lod.branch_drop_order import (
    HeightSpreadDropOrder,
    ThinnestFirstDropOrder,
    create_drop_order,
)
from treegen.services.skeleton.branch_skeleton import Branch


def test_thinnest_first_ranking_orders_by_radius_length_and_identifier(branches: tuple[Branch, ...]) -> None:
    ranking = ThinnestFirstDropOrder().ranking(None, branches)

    assert (0.08, 1.5, 2) == ranking(branches[2])


def test_height_spread_ranking_spreads_branches_over_height(
    mocker: pytest_mock.MockerFixture,
) -> None:
    trunk = Branch(0, 0, (0,), -1, 4.0, 0.3)
    side_branches = [Branch(identifier, 1, (identifier,), 0, 1.0, 0.1) for identifier in (1, 2, 3, 4)]
    heights = {0: 0.0, 1: 3.0, 2: 1.0, 3: 2.0, 4: 1.0}
    skeleton = mocker.MagicMock()
    skeleton.points.side_effect = lambda branch: [(0.0, 0.0, heights[branch.identifier])]

    ranking = HeightSpreadDropOrder().ranking(skeleton, [trunk, *side_branches])

    assert [3, 0, 1, 2] == [ranking(branch) for branch in side_branches]
    assert 4 == skeleton.points.call_count


def test_height_spread_ranking_handles_single_branch(mocker: pytest_mock.MockerFixture) -> None:
    branch = Branch(5, 1, (0,), 0, 1.0, 0.1)
    skeleton = mocker.MagicMock()
    skeleton.points.return_value = [(0.0, 0.0, 1.0)]

    ranking = HeightSpreadDropOrder().ranking(skeleton, [branch])

    assert 0 == ranking(branch)
    skeleton.points.assert_called_once_with(branch)


def test_height_spread_ranking_excludes_trunk(mocker: pytest_mock.MockerFixture, branches: tuple[Branch, ...]) -> None:
    skeleton = mocker.MagicMock()
    skeleton.points.return_value = [(0.0, 0.0, 1.0)]

    ranking = HeightSpreadDropOrder().ranking(skeleton, branches)

    with pytest.raises(KeyError):
        ranking(branches[0])
    assert 3 == skeleton.points.call_count


@pytest.mark.parametrize(
    ("spread_over_height", "expected_type"),
    [(True, HeightSpreadDropOrder), (False, ThinnestFirstDropOrder)],
)
def test_create_drop_order_picks_order(spread_over_height: bool, expected_type: type) -> None:
    assert expected_type is type(create_drop_order(spread_over_height))
