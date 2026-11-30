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

# 無限の範囲・頂点ごとに複数の範囲・固定需給・flow_limit=None を総当たりと比較する。
# 頂点の範囲の和を R にする最小費用は、2 つの範囲への分け方 r1 の一次関数なので端点で決まる。
INF = float("inf")


def split_cost(R, rs, feasible_only=False):
    """(lo, hi, cost) の範囲 rs（高々 2 個）の和を R にする最小費用。不可能なら None。
    feasible_only なら可能かどうかだけを見て、可能なら 0 を返す。
    """
    if not rs:
        return 0 if R == 0 else None
    if len(rs) == 1:
        lo, hi, c = rs[0]
        return (0 if feasible_only else c * R) if lo <= R <= hi else None
    (l1, h1, c1), (l2, h2, c2) = rs
    lo, hi = max(l1, R - h2), min(h1, R - l2)
    if lo > hi:
        return None
    if feasible_only:
        return 0
    # 非有界な入力ではないので、費用が下がる向きの端点は有限。
    r1 = lo if c1 > c2 else hi if c1 < c2 else max(lo, min(hi, 0))
    return c1 * r1 + c2 * (R - r1)


rng = Random(1130)
tested = 0
unbounded_tested = 0
for cls in (GeneralMinCostFlow, DAGMinCostFlow):
    for case in range(600):
        n = rng.randrange(2, 5)
        s, t = rng.sample(range(n), 2)
        edges = []
        for _ in range(rng.randrange(5)):
            u, v = rng.sample(range(n), 2)
            if cls is DAGMinCostFlow and u > v:
                u, v = v, u
            hi = rng.randrange(4)
            lo = rng.randrange(hi + 1) if rng.random() < .5 else 0
            edges.append((u, v, lo, hi, rng.randint(-3, 3)))
        fixed = [rng.randint(-2, 2) if rng.random() < .5 else 0 for _ in range(n)]
        zero_cost = case % 2 == 0  # 費用ゼロの範囲だけの経路と、費用付きの範囲の経路
        ranges = [[] for _ in range(n)]
        for v in range(n):
            for _ in range(rng.choice((0, 1, 1, 2, 2))):
                lo = rng.randint(-3, 1)
                hi = lo + rng.randrange(4)
                ranges[v].append(("-inf" if rng.random() < .3 else lo,
                                  "inf" if rng.random() < .3 else hi,
                                  0 if zero_cost else rng.randint(-2, 2)))
        # 費用が下に非有界な向きがあれば、実行可能なときだけ AssertionError（実行不能なら通常の失敗）。
        unbounded = any(min((c for _, h, c in rs if h == "inf"), default=INF)
                        < max((c for lo, _, c in rs if lo == "-inf"), default=-INF) for rs in ranges)
        num = [[(-INF if lo == "-inf" else lo, INF if hi == "inf" else hi, c) for lo, hi, c in rs]
               for rs in ranges]
        # s の範囲の下限と t の範囲の上限が両方無限なら F は非有界。
        free = any(lo == "-inf" for lo, _, _ in ranges[s]) and any(hi == "inf" for _, hi, _ in ranges[t])
        # 有界なら F <= (s から出る上限の和) + |固定需給| + |範囲の有限な端点| の s 側か t 側。
        bound = sum(e[3] for e in edges) + abs(fixed[s]) + abs(fixed[t]) + 1 + sum(
            abs(x) for v in (s, t) for r in ranges[v] for x in r[:2] if isinstance(x, int))
        best = {}
        for x in product(*(range(lo, hi + 1) for _, _, lo, hi, _ in edges)):
            div = [0] * n
            cost = 0
            for f, (u, v, _, _, c) in zip(x, edges):
                div[u] += f
                div[v] -= f
                cost += f * c
            for f in range(5 if unbounded else 1 if free else bound + 1):
                total = cost
                for v in range(n):
                    c = split_cost(div[v] - fixed[v] - (f if v == s else -f if v == t else 0), num[v], unbounded)
                    if c is None:
                        break
                    total += c
                else:
                    best[f] = min(total, best.get(f, total))
        limit = None if rng.random() < .5 else rng.randrange(5)
        if unbounded:
            # 流量を固定する min_cost_bflow / exact_flow で確かめる。
            for mode in range(2):
                g = cls(n)
                for e in edges:
                    g.add_edge(*e)
                for v, b in enumerate(fixed):
                    g.add_balance(v, b)
                for v, rs in enumerate(ranges):
                    for r in rs:
                        g.add_balance_range(v, *r)
                f = 0 if mode == 0 else limit or 0
                try:
                    result = g.min_cost_bflow() if mode == 0 else g.exact_flow(s, t, f)
                except AssertionError:
                    result = "unbounded"
                assert result == ("unbounded" if f in best else (False, 0) if mode == 0 else (-1, 0)), \
                    (edges, fixed, ranges, s, t, f, mode, result)
                unbounded_tested += f in best
            continue
        for mode in range(4):
            if free and mode:
                if limit is None and mode >= 2:
                    g = cls(n)
                    for v, rs in enumerate(ranges):
                        for r in rs:
                            g.add_balance_range(v, *r)
                    try:
                        getattr(g, "flow" if mode == 2 else "min_cost_flow")(s, t)
                    except ValueError:
                        pass
                    else:
                        raise AssertionError("unbounded st-flow must be rejected")
                continue
            g = cls(n, dense=bool(case % 3 == 0))
            for e in edges:
                g.add_edge(*e)
            for v, b in enumerate(fixed):
                g.add_balance(v, b)
            for v, rs in enumerate(ranges):
                for r in rs:
                    g.add_balance_range(v, *r)
            table = {f: c for f, c in best.items() if limit is None or f <= limit}
            if mode == 0:
                ok, cost = g.min_cost_bflow()
                f = 0 if ok else -1
                expected = best.get(0)
            elif mode == 1:
                f, cost = g.exact_flow(s, t, limit or 0)
                expected = best.get(limit or 0)
            elif mode == 2:
                f, cost = g.flow(s, t, limit)
                expected = table[max(table)] if table else None
                assert f == max(table, default=-1)
            else:
                f, cost = g.min_cost_flow(s, t, limit)
                expected = min(table.values(), default=None)
                assert f == min((k for k, c in table.items() if c == expected), default=-1)
            assert (f >= 0) == (expected is not None), (edges, fixed, ranges, s, t, limit, mode)
            if f < 0:
                continue
            assert cost == expected, (edges, fixed, ranges, s, t, limit, mode, cost, expected)
            div = [0] * n
            for e, (u, v, lo, hi, c) in zip(g.edges(), edges):
                assert (e.src, e.dst, e.lower, e.upper, e.cost) == (u, v, lo, hi, c)
                assert lo <= e.flow <= hi
                div[u] += e.flow
                div[v] -= e.flow
            bal = [g.balance(v) for v in range(n)]
            assert div == bal
            # 範囲の部分 R_v が範囲の和に収まる。
            for v in range(n):
                R = bal[v] - fixed[v] - (f if v == s and mode else -f if v == t and mode else 0)
                assert split_cost(R, num[v]) is not None
            # min_cost_flow 後も元辺の費用に対するポテンシャルを返す。
            p = g.potential()
            for e in g.edges():
                rc = e.cost + p[e.src] - p[e.dst]
                assert not (e.flow < e.upper and rc < 0) and not (e.flow > e.lower and rc > 0)
            tested += 1
assert tested >= 1000 and unbounded_tested >= 20, (tested, unbounded_tested)
print("SignedRangeMinCostFlow:", tested, "feasible comparisons with infinite / multiple ranges and",
      unbounded_tested, "unbounded rejections passed")
