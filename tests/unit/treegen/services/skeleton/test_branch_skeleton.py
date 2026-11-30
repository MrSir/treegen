import pytest
import pytest_mock

from treegen.services.skeleton.branch_skeleton import Branch, BranchSkeleton, SkeletonNode


@pytest.mark.parametrize(
    ("parent_branch", "expected"),
    [
        (-1, True),
        (0, False),
        (4, False),
    ],
)
def test_branch_is_trunk(parent_branch: int, expected: bool) -> None:
    assert expected is Branch(1, 0, (1, 2), parent_branch, 1.0, 0.5).is_trunk


def test_height(branch_skeleton: BranchSkeleton) -> None:
    assert 3.0 == branch_skeleton.height()


def test_top_level(branch_skeleton: BranchSkeleton) -> None:
    assert 1 == branch_skeleton.top_level()


def test_points(branch_skeleton: BranchSkeleton) -> None:
    branch = Branch(3, 1, (3, 4), 0, 2.0, 0.4)

    assert [(0.0, 0.0, 1.0), (2.0, 0.0, 1.0)] == branch_skeleton.points(branch)


def test_branches(mocker: pytest_mock.MockerFixture, branch_skeleton: BranchSkeleton) -> None:
    first = Branch(0, 0, (0, 1), -1, 1.0, 1.0)
    second = Branch(2, 0, (2,), 0, 0.0, 0.6)
    chains = mocker.patch.object(BranchSkeleton, "_chains", return_value={0: [0, 1], 2: [2]})
    build_branch = mocker.patch.object(BranchSkeleton, "_branch", side_effect=[first, second])

    actual = branch_skeleton.branches()

    assert (first, second) == actual
    chains.assert_called_once()
    assert [
        mocker.call(0, [0, 1], {0: 0, 1: 0, 2: 2}),
        mocker.call(2, [2], {0: 0, 1: 0, 2: 2}),
    ] == build_branch.call_args_list


def test_chains(mocker: pytest_mock.MockerFixture, branch_skeleton: BranchSkeleton) -> None:
    chain_start = mocker.patch.object(BranchSkeleton, "_chain_start", side_effect=[0, 0, 0, 3, 3, 5])

    actual = branch_skeleton._chains()

    assert {0: [0, 1, 2], 3: [3, 4], 5: [5]} == actual
    assert 6 == chain_start.call_count
    assert mocker.call(5, branch_skeleton.nodes[5], set(), {0: 0, 1: 0, 2: 0, 3: 3, 4: 3, 5: 5}) == (
        chain_start.call_args
    )


@pytest.mark.parametrize(
    ("index", "continued", "branch_of_node", "expected", "expected_continued"),
    [
        (0, set(), {}, 0, set()),
        (3, set(), {0: 0, 1: 0, 2: 0}, 3, set()),
        (5, {1}, {0: 0, 1: 0, 2: 0, 3: 3, 4: 3}, 5, {1}),
        (2, {0}, {0: 0, 1: 0}, 0, {0, 1}),
        (4, {0, 1}, {0: 0, 1: 0, 2: 0, 3: 3}, 3, {0, 1, 3}),
    ],
)
def test_chain_start(
    index: int,
    continued: set[int],
    branch_of_node: dict[int, int],
    expected: int,
    expected_continued: set[int],
    branch_skeleton: BranchSkeleton,
) -> None:
    actual = branch_skeleton._chain_start(index, branch_skeleton.nodes[index], continued, branch_of_node)

    assert expected == actual
    assert expected_continued == continued


@pytest.mark.parametrize(
    ("start", "chain", "expected"),
    [
        (0, [0, 1, 2], Branch(0, 0, (0, 1, 2), -1, 7.5, 1.0)),
        (3, [3, 4], Branch(3, 1, (3, 4), 0, 7.5, 0.4)),
        (5, [5], Branch(5, 0, (5,), 0, 7.5, 0.5)),
    ],
)
def test_branch(
    start: int,
    chain: list[int],
    expected: Branch,
    mocker: pytest_mock.MockerFixture,
    branch_skeleton: BranchSkeleton,
    skeleton_nodes: tuple[SkeletonNode, ...],
) -> None:
    polyline = mocker.patch("treegen.services.skeleton.branch_skeleton.Polyline")
    polyline.return_value.length = 7.5

    actual = branch_skeleton._branch(start, chain, {0: 0, 1: 0, 2: 0, 3: 3, 4: 3, 5: 5})

    assert expected == actual
    polyline.assert_called_once()
    assert [skeleton_nodes[index].position for index in chain] == list(polyline.call_args.args[0])
