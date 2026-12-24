# competitive-verifier: STANDALONE

from itertools import combinations, product

from python.misc.IntervalsUtility import IntervalsUtility, intervals_including, intervals_included_by


def check_intervals(A, B=None):
    util = IntervalsUtility(A)
    same = B is None
    disjoint = []
    included = []
    other = A if same else B
    wt = [(-2,0,3,1)[j%4] for j in range(len(other))]
    counts = [[0]*len(A) for _ in range(6)]
    weighted = [[0]*len(A) for _ in range(6)]
    for i,(l,r) in enumerate(A):
        for j,(x,y) in enumerate(other):
            if same and i == j: continue
            length = max(0, min(r,y)-max(l,x))
            if not length: disjoint.append((i,j))
            if x <= l and r <= y: included.append((i,j))
            values = (length == 0, length > 0, l <= x and y <= r, x <= l and r <= y,
                      l < x < r < y or x < l < y < r, length)
            for k,v in enumerate(values):
                counts[k][i] += v
                weighted[k][i] += v*wt[j]

    for result, pairs in [(util.find_non_overlapping_pair(B), disjoint),
                          (util.find_including_pair(B), included)]:
        assert result in pairs if pairs else result == (-1,-1)
    methods = (util.count_non_overlapping_intervals, util.count_overlapping_intervals,
               util.count_including_intervals, util.count_included_by_intervals,
               util.count_crossing_intervals, util.sum_overlap_lengths)
    for k,method in enumerate(methods):
        assert method(B) == counts[k], (method.__name__, A, B)
        assert method(B, wt) == weighted[k], (method.__name__, A, B, wt)
    if same:
        LRI = [(l,r,i) for i,(l,r) in enumerate(A)][::-1]
        assert intervals_including(LRI) == counts[2]
        assert intervals_included_by(LRI) == counts[3]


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
    check_intervals([(0,4), (1,5)], [(-1,2), (0,5), (2,6), (2,6), (4,7)])
