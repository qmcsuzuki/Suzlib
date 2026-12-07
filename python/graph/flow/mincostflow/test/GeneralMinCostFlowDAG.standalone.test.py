# competitive-verifier: STANDALONE
from itertools import product
from random import Random

from python.graph.flow.mincostflow.GeneralMinCostFlow import GeneralMinCostFlow


def rejects(fn, error=AssertionError):
    try:
        fn()
    except error:
        return
    raise AssertionError("expected exception")


def random_dag(rng):
    n = rng.randrange(2, 6)
    order = list(range(n))
    rng.shuffle(order)
    pairs = [(order[i], order[j]) for i in range(n) for j in range(i + 1, n)]
    edges = []
    for _ in range(rng.randrange(8)):
        u, v = rng.choice(pairs)
        hi = rng.randrange(4)
        edges.append((u, v, rng.randrange(hi + 1), hi, rng.randrange(-5, 6)))
    s, t = rng.sample(range(n), 2)
    return n, s, t, edges


def feasible_flows(n, s, t, edges):
    candidates = []
    for fs in product(*(range(lo, hi + 1) for _, _, lo, hi, _ in edges)):
        balance = [0] * n
        cost = 0
        for (u, v, _, _, c), f in zip(edges, fs):
            balance[u] += f
            balance[v] -= f
            cost += f * c
        amount = balance[s]
        if amount >= 0 and balance[t] == -amount and all(
            balance[v] == 0 for v in range(n) if v != s and v != t
        ):
            candidates.append((amount, cost))
    return candidates


def check_restored(g, n, s, t, amount, best, edges):
    restored = g.edges()
    assert len(restored) == len(edges)
    balance = [0] * n
    cost = 0
    for i, e in enumerate(restored):
        u, v, lo, hi, c = edges[i]
        assert (e.src, e.dst, e.lower, e.upper, e.cost) == (u, v, lo, hi, c)
        assert lo <= e.flow <= hi
        balance[u] += e.flow
        balance[v] -= e.flow
        cost += e.flow * c
    target = [0] * n
    target[s], target[t] = amount, -amount
    assert balance == target and cost == best


def check(n, s, t, amount, edges):
    best = min((c for f, c in feasible_flows(n, s, t, edges) if f == amount), default=None)
    for dense in (False, True):
        g = GeneralMinCostFlow(n, dag=True, dense=dense)
        for i, e in enumerate(edges):
            assert g.add_edge(*e) == i
        rejects(g.edges)
        result = g.exact_flow(s, t, amount)
        assert result == ((-1, 0) if best is None else (amount, best)), (edges, result, best)
        rejects(lambda: g.exact_flow(s, t, amount))
        rejects(lambda: g.add_edge(s, t, 0, 1, 0))
        if best is None:
            rejects(g.edges)
            continue
        check_restored(g, n, s, t, amount, best, edges)


rng = Random(1107)
for _ in range(1000):
    n, s, t, edges = random_dag(rng)
    check(n, s, t, rng.randrange(4), edges)

check(2, 0, 1, 0, [])
check(2, 0, 1, 1, [])
check(3, 0, 2, 5, [(0, 1, 2, 7, 3), (1, 2, 1, 6, -4)])
check(4, 0, 3, 1, [(0, 3, 0, 1, 0), (1, 2, 1, 1, -10)])
for dense in (False, True):
    g = GeneralMinCostFlow(2, dag=True, dense=dense)
    g.add_edge(1, 0, 10**18 - 1, 10**18 + 1, -10**30)
    assert g.exact_flow(1, 0, 10**18) == (10**18, -10**48)
    assert g.get_edge(0).flow == 10**18
for edges in [[(0, 0)], [(0, 1), (1, 0)]]:
    g = GeneralMinCostFlow(2, dag=True)
    for u, v in edges:
        g.add_edge(u, v, 0, 0, -1)
    assert g.exact_flow(0, 1, 0) == (0, 0)
rejects(lambda: GeneralMinCostFlow(2, dag=True).exact_flow(0, 0, 0), AssertionError)
g = GeneralMinCostFlow(2, dag=True)
rejects(lambda: g.exact_flow(0, 1, -1), AssertionError)
rejects(lambda: g.flow(0, 1, -1), AssertionError)
rejects(lambda: g.min_cost_flow(0, 1, -1), AssertionError)
g = GeneralMinCostFlow(2, dag=True)
rejects(lambda: g.add_edge(0, 1, 2, 1, 0), AssertionError)
print("GeneralMinCostFlow(dag=True): 2008 brute-force comparisons and regressions passed")

# 可変流量: 上限あり/なし、流量最大優先/費用最小優先を独立に全探索する。
variable_tests = 0
for _ in range(500):
    n, s, t, edges = random_dag(rng)
    candidates = feasible_flows(n, s, t, edges)
    for limit, method, dense in product((None, 0, 1, 3), ("flow", "min_cost_flow"), (False, True)):
        feasible = [x for x in candidates if limit is None or x[0] <= limit]
        key = (lambda x: (-x[0], x[1])) if method == "flow" else (lambda x: (x[1], x[0]))
        expected = min(feasible, key=key) if feasible else (-1, 0)
        g = GeneralMinCostFlow(n, dag=True, dense=dense)
        for e in edges:
            g.add_edge(*e)
        result = getattr(g, method)(s, t, limit)
        assert result == expected, (edges, s, t, limit, method, result, expected)
        rejects(lambda: g.flow(s, t))
        rejects(lambda: g.min_cost_flow(s, t))
        if result[0] == -1:
            rejects(g.edges)
        else:
            check_restored(g, n, s, t, result[0], result[1], edges)
        variable_tests += 1

# 正費用でも下限分は必須。同費用なら min_cost_flow は流量最小。
for method, expected in [("exact_flow", (5, 0)), ("flow", (5, 0)), ("min_cost_flow", (2, 0))]:
    g = GeneralMinCostFlow(2, dag=True)
    g.add_edge(0, 1, 2, 8, 0)
    assert getattr(g, method)(0, 1, 5) == expected
for method, expected in [("flow", (8, 24)), ("min_cost_flow", (2, 6))]:
    g = GeneralMinCostFlow(2, dag=True)
    g.add_edge(0, 1, 2, 8, 3)
    assert getattr(g, method)(0, 1) == expected
g = GeneralMinCostFlow(2, dag=True)
rejects(lambda: g.exact_flow(0, 1, None), TypeError)
assert g.min_cost_flow(0, 1) == (0, 0)
for method, expected in [("flow", (10**18, 10**48)), ("min_cost_flow", (1, 10**30))]:
    g = GeneralMinCostFlow(2, dag=True)
    g.add_edge(0, 1, 1, 10**18, 10**30)
    assert getattr(g, method)(0, 1) == expected
# 巨大な上限でも、費用最小・同費用なら流量最小を保つ（倍率は上限に依存しない）。
# 0→1→3 は費用0、0→2→3 は費用-1、0→3 は費用0。
for limit in (None, 10**18):
    g = GeneralMinCostFlow(4, dag=True)
    g.add_edge(0, 1, 0, 5, -2)
    g.add_edge(1, 3, 0, 5, 2)
    g.add_edge(0, 2, 0, 5, -1)
    g.add_edge(2, 3, 0, 5, 0)
    g.add_edge(0, 3, 0, 10**18, 0)
    assert g.min_cost_flow(0, 3, limit) == (5, -5)
    assert [e.flow for e in g.edges()] == [0, 0, 5, 5, 0]
# flow は下限部分を埋めた後に固定して増やす。固定しないと、下限部分を逆にたどる
# 増加路で流量を増やし、下限を破った解を返す。s=0, u=1, w=2, t=3、u→w に下限 1。
# 下限を無視すれば s→u→t と s→w→t で流量 2 だが、下限を守ると最大は 1。
for limit in (None, 5):
    g = GeneralMinCostFlow(4, dag=True)
    for e in [(0, 1, 0, 1, 0), (1, 2, 1, 1, 0), (2, 3, 0, 1, 0), (0, 2, 0, 1, 0), (1, 3, 0, 1, 0)]:
        g.add_edge(*e)
    assert g.flow(0, 3, limit) == (1, 0)
    assert [e.flow for e in g.edges()] == [1, 1, 1, 0, 0]
    assert [g.balance(v) for v in range(4)] == [1, 0, 0, -1]
print("Variable flow:", variable_tests, "brute-force comparisons and regressions passed")
