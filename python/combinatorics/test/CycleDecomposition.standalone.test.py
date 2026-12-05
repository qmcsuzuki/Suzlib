# competitive-verifier: STANDALONE

from itertools import permutations

from python.combinatorics.CycleDecomposition import CycleDecomposition


for n in range(8):
    for p in permutations(range(n)):
        cycles, group_id = CycleDecomposition(p)
        assert sorted(v for cycle in cycles for v in cycle) == list(range(n))
        assert len(group_id) == n
        for gid, cycle in enumerate(cycles):
            assert cycle[0] == min(cycle)
            for i, v in enumerate(cycle):
                assert group_id[v] == gid
                assert p[cycle[i - 1]] == v
