# competitive-verifier: STANDALONE
from itertools import product
from python.DP.subset_sum import SubsetSum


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
