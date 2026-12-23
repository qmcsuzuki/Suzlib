# competitive-verifier: STANDALONE

from itertools import combinations, product

from python.misc.IntervalsUtility import IntervalsUtility, intervals_including, intervals_included_by


def check_intervals(A, B=None):
    util = IntervalsUtility(A)
    same = B is None
    disjoint = []
    included = []
    counts = [0]*len(A)
    inside = [0]*len(A)
    outside = [0]*len(A)
    for i,(l,r) in enumerate(A):
        for j,(x,y) in enumerate(A if same else B):
            if same and i == j: continue
            if r <= x or y <= l:
                disjoint.append((i,j))
                counts[i] += 1
            if x <= l and r <= y:
                included.append((i,j))
                outside[i] += 1
            if l <= x and y <= r:
                inside[i] += 1

    for result, pairs in [(util.find_non_overlapping_pair(B), disjoint),
                          (util.find_including_pair(B), included)]:
        assert result in pairs if pairs else result == (-1,-1)
    assert util.count_non_overlapping_intervals(B) == counts
    assert util.count_including_intervals(B) == inside
    assert util.count_included_by_intervals(B) == outside
    if same:
        LRI = [(l,r,i) for i,(l,r) in enumerate(A)][::-1]
        assert intervals_including(LRI) == inside
        assert intervals_included_by(LRI) == outside


if __name__ == "__main__":
    choices = list(combinations(range(-2,4), 2))
    for n in range(4):
        for A in product(choices, repeat=n):
            check_intervals(list(A))
    choices = list(combinations(range(-1,3), 2))
    groups = [A for n in range(4) for A in product(choices, repeat=n)]
    for A in groups:
        for B in groups:
            check_intervals(A, B)
    A = [(0,1), (1,1 << 40), (-10,-5), (-10,-5)]
    check_intervals(A)
    check_intervals(A, A)
    check_intervals(A, [(-10**9,10**9), (-5,0), (1,10**9)])
