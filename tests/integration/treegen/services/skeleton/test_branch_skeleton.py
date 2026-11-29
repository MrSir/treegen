from treegen.services.skeleton.branch_skeleton import Branch, BranchSkeleton, SkeletonNode


def test_branches_splits_nodes_into_measured_chains() -> None:
    skeleton = BranchSkeleton(
        (
            SkeletonNode((0.0, 0.0, 0.0), 1.0, -1, 0, 0.0),
            SkeletonNode((0.0, 0.0, 1.0), 0.8, 0, 0, 1.0),
            SkeletonNode((0.0, 0.0, 3.0), 0.6, 1, 0, 3.0),
            SkeletonNode((0.0, 0.0, 1.0), 0.4, 1, 1, 1.0),
            SkeletonNode((2.0, 0.0, 1.0), 0.2, 3, 1, 3.0),
            SkeletonNode((0.0, 1.0, 2.0), 0.5, 1, 0, 2.0),
        ),
    )

    expected = (
        Branch(0, 0, (0, 1, 2), -1, 3.0, 1.0),
        Branch(3, 1, (3, 4), 0, 2.0, 0.4),
        Branch(5, 0, (5,), 0, 0.0, 0.5),
    )
    assert expected == skeleton.branches()
