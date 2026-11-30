# competitive-verifier: STANDALONE

from itertools import product
from random import Random

from python.graph.flow.mincostflow.DAGMinCostFlow import DAGMinCostFlow
from python.graph.flow.mincostflow.GeneralMinCostFlow import GeneralMinCostFlow


rng = Random(421)
for cls in (GeneralMinCostFlow, DAGMinCostFlow):
    for case in range(500):
        n = rng.randrange(2, 5)
        s, t = rng.sample(range(n), 2)
        edges = []
        for _ in range(rng.randrange(6)):
            u, v = rng.sample(range(n), 2)
            if cls is DAGMinCostFlow and u > v:
                u, v = v, u
            hi = rng.randrange(4)
            edges.append((u, v, rng.randrange(hi + 1), hi, rng.randint(-3, 3)))
        ranges = []
        for v in range(n):
            lo = rng.randint(-3, 1)
            ranges.append((lo, lo + rng.randrange(5), rng.randint(-2, 2) if case % 2 else 0))
        limit = rng.randrange(5)
        best = {}
        for x in product(*(range(lo, hi + 1) for _, _, lo, hi, _ in edges)):
            div = [0] * n
            cost = 0
            for f, (u, v, _, _, c) in zip(x, edges):
                div[u] += f
                div[v] -= f
                cost += f * c
            for f in range(limit + 1):
                b = div.copy()
                b[s] -= f
                b[t] += f
                if all(lo <= a <= hi for a, (lo, hi, _) in zip(b, ranges)):
                    total = cost + sum(a * c for a, (_, _, c) in zip(b, ranges))
                    best[f] = min(total, best.get(f, total))
        for mode in range(4):
            g = cls(n, dense=bool(case % 2))
            for e in edges:
                g.add_edge(*e)
            for v, r in enumerate(ranges):
                g.add_balance_range(v, *r)
            if mode == 0:
                ok, cost = g.min_cost_bflow()
                f = 0 if ok else -1
                expected = best.get(0)
            elif mode == 1:
                f, cost = g.exact_flow(s, t, limit)
                expected = best.get(limit)
            elif mode == 2:
                f, cost = g.flow(s, t, limit)
                expected = best[max(best)] if best else None
                assert f == max(best, default=-1)
            else:
                f, cost = g.min_cost_flow(s, t, limit)
                expected = min(best.values(), default=None)
                # 同費用なら流量最小。
                assert f == min((k for k, c in best.items() if c == expected), default=-1)
            assert (f >= 0) == (expected is not None)
            if f >= 0:
                assert cost == best[f] == expected
                div = [0] * n
                assert len(g.edges()) == len(edges)
                p = g.potential()
                for e in g.edges():
                    rc = e.cost + p[e.src] - p[e.dst]
                    assert e.flow == e.upper or rc >= 0
                    assert e.flow == e.lower or rc <= 0
                    div[e.src] += e.flow
                    div[e.dst] -= e.flow
                assert div == [g.balance(v) for v in range(n)]

# 直接経路では元のポテンシャルをそのまま返す。
g = DAGMinCostFlow(2)
g.add_edge(0, 1, 0, 2, -3)
assert g.min_cost_flow(0, 1, 1) == (1, -3)
p = g.potential()
assert p[1] - p[0] == -3

# 局所的に費用を減らせても、孤立頂点の需給は満たせない。
for cls in (GeneralMinCostFlow, DAGMinCostFlow):
    for method in ("exact_flow", "flow", "min_cost_flow"):
        g = cls(3)
        g.add_balance(2, 1)
        g.add_balance_range(0, 0, "inf", 0)
        g.add_balance_range(0, "-inf", 0, 1)
        assert getattr(g, method)(0, 1, 0) == (-1, 0)
