# competitive-verifier: STANDALONE

from itertools import product
from random import Random

from python.graph.flow.mincostflow.MinCostTension import MinCostTension


g = MinCostTension(2)
g.add_potential_bounds(0, lower=4)
g.add_potential_bounds(1, upper=-2)
g.add_linear(1, 0, 1)
assert g.solve() == 6
assert g.potentials() == [4, -2]

g = MinCostTension(2)
for v in range(2):
    g.add_potential_bounds(v, 5, 7)
g.add_bounds(0, 1, lower=3)
assert g.solve() is None

for b, optimum in [(3, 4), (-3, 7)]:
    g = MinCostTension(1)
    g.add_potential_bounds(0, 4, 7)
    g.add_potential_linear(0, b)
    assert g.solve() == b * optimum
    assert g.potentials() == [optimum]

g = MinCostTension(1)
g.add_potential_linear(0, 1)
assert g.solve() is None

rng = Random(1729)
for _ in range(100):
    g = MinCostTension(3)
    for v in (1, 2):
        g.add_bounds(0, v, -3, 3)
    a, b, c = [rng.randint(-3, 3) for _ in range(3)]
    g.add_abs(0, 1, a, 2)
    g.add_linear(0, 2, b)
    g.add_piecewise_linear(1, 2, [-2, 1], [-3, 0, 4], 7)
    g.add_discrete_convex(0, 2, -2, 2, lambda x: (x - c) ** 2)

    def objective(x, y):
        d = y - x
        return (2 * abs(x - a) + b * y + (y - c) ** 2 + 7
                + 3 * max(0, -2 - d) + 4 * max(0, d - 1))

    value = g.solve()
    assert value == min(objective(x, y) for x, y in product(range(-3, 4), range(-2, 3)))
    p, q, r = g.potentials()
    assert -3 <= q - p <= 3 and -2 <= r - p <= 2
    assert objective(q - p, r - p) == value

g = MinCostTension(2)
g.add_bounds(0, 1, upper=-2)
g.add_linear(0, 1, -3)
assert g.solve() == 6
p, q = g.potentials()
assert q - p == -2

for contradictory, linear in [(False, True), (True, False), (True, True)]:
    g = MinCostTension(4)
    if contradictory:
        g.add_bounds(0, 1, 2, 1)
    if linear:
        g.add_linear(2, 3, 1)
    assert g.solve() is None

# 双対辺が DAG の型（u<v で上限・ヒンジ、v→u の下限）と閉路を含む型を総当たりと比較する。
# 非有界は箱を広げても最小値が下がることで判定する。
rng = Random(20261130)
tested = [0, 0]
for case in range(600):
    n = 3
    cyclic = case % 2 == 1
    terms = []
    for _ in range(rng.randrange(1, 6)):
        u, v = sorted(rng.sample(range(n), 2))
        kind = rng.randrange(4)
        if cyclic and rng.random() < .5:
            u, v = v, u
        if kind == 0:
            terms.append(("upper", u, v, rng.randint(-2, 2)))
        elif kind == 1:
            terms.append(("lower", v, u, rng.randint(-2, 2)))  # 辺 u→v
        elif kind == 2:
            terms.append(("hinge", u, v, rng.randint(-2, 2), rng.randint(1, 2)))
        else:
            terms.append(("linear", u, v, rng.randint(-3, 1)))
    if cyclic:
        terms.append(("abs", 0, 2, rng.randint(-2, 2), 1))

    def best(radius):
        res = None
        for p1 in range(-radius, radius + 1):
            for p2 in range(-radius, radius + 1):
                p = (0, p1, p2)
                total = 0
                for t in terms:
                    x = p[t[2]] - p[t[1]]
                    if t[0] == "upper" and x > t[3] or t[0] == "lower" and x < t[3]:
                        break
                    if t[0] == "hinge":
                        total += t[4] * max(0, x - t[3])
                    elif t[0] == "linear":
                        total += t[3] * x
                    elif t[0] == "abs":
                        total += t[4] * abs(x - t[3])
                else:
                    res = total if res is None else min(res, total)
        return res

    small, large = best(12), best(24)
    expected = small if small == large else None
    g = MinCostTension(n)
    for t in terms:
        if t[0] == "upper":
            g.add_bounds(t[1], t[2], upper=t[3])
        elif t[0] == "lower":
            g.add_bounds(t[1], t[2], lower=t[3])
        elif t[0] == "hinge":
            g.add_hinge(t[1], t[2], t[3], t[4])
        elif t[0] == "linear":
            g.add_linear(t[1], t[2], t[3])
        else:
            g.add_abs(t[1], t[2], t[3], t[4])
    assert g.solve() == expected, (terms, expected)
    tested[cyclic] += expected is not None
assert min(tested) >= 50, tested
print("MinCostTension:", tested, "bounded brute-force comparisons passed")
