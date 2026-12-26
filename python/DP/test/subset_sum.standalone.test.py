# competitive-verifier: STANDALONE
from itertools import product
from python.DP.subset_sum import SubsetSum, SubsetSumBySize


def check(A):
    ss = SubsetSum(A)
    S = sum(A)
    assert len(ss.dp) == S + 1
    reachable = {0}
    for i in range(len(A) + 1):
        assert {x for x in range(S + 1) if ss.dp[x] < i} == reachable
        if i < len(A):
            reachable |= {x + A[i] for x in reachable}

    for x in range(-1, S + 2):
        assert (x in ss) == (x in reachable)
        indices = ss.restore(x)
        if x not in reachable:
            assert indices is None
        elif x == 0:
            assert indices == []
        else:
            assert indices == sorted(set(indices))
            assert 0 <= indices[0] and indices[-1] == ss.dp[x]
            assert sum(A[i] for i in indices) == x


for n in range(7):
    for A in product(range(4), repeat=n):
        check(A)
check([7, 2, 0, 19, 7, 4, 31, 1])
check([5] * 40)


def check_by_size(A):
    ss = SubsetSumBySize(A)
    n = len(A)
    reachable = {(0, 0)}
    for a in A:
        reachable |= {(k+1, x+a) for k, x in reachable}

    b = min(A, default=0)
    S = sum(a-b for a in A)
    for k in range(-1, n+2):
        for x in range(k*b-1, k*b+S+2):
            assert ((k, x) in ss) == ((k, x) in reachable)
            indices = ss.restore(k, x)
            if (k, x) not in reachable:
                assert indices is None
            else:
                assert len(indices) == k and indices == sorted(set(indices))
                assert all(0 <= i < n for i in indices)
                assert sum(A[i] for i in indices) == x


for n in range(6):
    for A in product(range(-2, 3), repeat=n):
        check_by_size(A)
check_by_size([10**9, 10**9+1, 10**9-2, 10**9])
