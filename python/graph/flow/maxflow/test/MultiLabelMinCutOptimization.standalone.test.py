# competitive-verifier: STANDALONE

from itertools import product
from random import Random

from python.graph.flow.maxflow.MultiLabelMinCutOptimization import MultiLabelMinCutOptimization

INF = float("inf")


def rejects(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def random_costs(rng, k):
    return [rng.randint(-5, 5) for _ in range(k)]


def random_monge(rng, rows, cols):
    """単項 + w[x_i >= a][x_j < b] (w >= 0) の和は Monge。"""
    ui, uj = random_costs(rng, rows), random_costs(rng, cols)
    costs = [[ui[p] + uj[q] for q in range(cols)] for p in range(rows)]
    for _ in range(rng.randint(0, 3)):
        a, b, w = rng.randrange(1, rows + 1), rng.randrange(cols), rng.randint(0, 3)
        for p in range(a, rows):
            for q in range(b):
                costs[p][q] += w
    return costs


def add_random_term(rng, g, ks, terms):
    """g にランダムな項を加え、同じコストを terms に関数として記録する。"""
    n = len(ks)
    i, j = rng.randrange(n), rng.randrange(n)
    typ = rng.choice(["const", "unary", "ge_lt", "if_ge", "ge", "pge", "abs",
                      "convex", "pair", "pair_inf", "group"])
    if typ == "const":
        c = rng.randint(-5, 5)
        g.add_constant(c)
        terms.append(lambda x: c)
    elif typ == "unary":
        costs = [("inf" if rng.random() < 0.3 else rng.randint(-5, 5)) for _ in range(ks[i])]
        if all(c == "inf" for c in costs):
            rejects(lambda: g.add_unary(i, costs))
            return
        g.add_unary(i, costs)
        terms.append(lambda x: INF if costs[x[i]] == "inf" else costs[x[i]])
    elif typ in ("ge_lt", "if_ge"):
        # 値域外の閾値も含める。
        a, b = rng.randint(-1, ks[i] + 1), rng.randint(-1, ks[j] + 1)
        if typ == "ge_lt":
            w = rng.randint(0, 4)
            g.add_penalty_ge_lt(i, a, j, b, w)
            terms.append(lambda x: w if x[i] >= a and x[j] < b else 0)
        elif a <= 0 and b >= ks[j]:
            rejects(lambda: g.add_if_ge_then_ge(i, a, j, b))
        else:
            g.add_if_ge_then_ge(i, a, j, b)
            terms.append(lambda x: INF if x[i] >= a and x[j] < b else 0)
    elif typ == "ge":
        d = rng.randint(-4, 4)
        if d >= ks[i] or (i == j and d > 0):
            rejects(lambda: g.add_ge(i, j, d))
            return
        g.add_ge(i, j, d)
        terms.append(lambda x: 0 if x[i] >= x[j] + d else INF)
    elif typ == "pge":
        d, w = rng.randint(-5, 5), rng.randint(0, 3)
        g.add_penalty_ge(i, j, d, w)
        terms.append(lambda x: w * max(0, x[j] + d - x[i]))
    elif typ == "abs":
        w = rng.randint(0, 3)
        g.add_abs_diff(i, j, w)
        terms.append(lambda x: w * abs(x[i] - x[j]))
    elif typ == "convex":
        a, b, c = rng.randint(0, 3), rng.randint(-3, 3), rng.randint(-3, 3)
        f = lambda d: a * d * d + b * d + c + (2 * abs(d) if a == 0 else 0)
        g.add_convex_diff(i, j, f)
        terms.append(lambda x: f(x[i] - x[j]))
    elif typ in ("pair", "pair_inf"):
        rows, cols = ks[i], ks[j]
        costs = random_monge(rng, rows, cols)
        if i == j:
            g.add_pairwise(i, j, costs)
            terms.append(lambda x: costs[x[i]][x[i]])
            return
        if typ == "pair_inf":
            # 右上に広がる階段状の禁止領域。半分は転置して左下にする。
            widths = sorted(rng.randint(0, cols) for _ in range(rows))
            widths[-1] = max(widths[-1], 1)
            costs = [[v if q < widths[p] else "inf" for q, v in enumerate(row)]
                     for p, row in enumerate(costs)]
            if rng.random() < 0.5:
                costs = [list(row) for row in zip(*costs)]
                i, j = j, i
        g.add_pairwise(i, j, costs)
        terms.append(lambda x: INF if costs[x[i]][x[j]] == "inf" else costs[x[i]][x[j]])
    else:
        conditions = []
        for _ in range(rng.randint(0, 3)):
            v = rng.randrange(n)
            conditions.append((v, rng.randint(-1, ks[v] + 1)))
        amount = rng.randint(0, 4)
        kind = rng.randrange(4)
        if kind == 0:
            g.add_reward_all_ge(conditions, amount)
            terms.append(lambda x: -amount if all(x[v] >= a for v, a in conditions) else 0)
        elif kind == 1:
            g.add_reward_all_lt(conditions, amount)
            terms.append(lambda x: -amount if all(x[v] < a for v, a in conditions) else 0)
        elif kind == 2:
            g.add_penalty_any_ge(conditions, amount)
            terms.append(lambda x: amount if any(x[v] >= a for v, a in conditions) else 0)
        else:
            g.add_penalty_any_lt(conditions, amount)
            terms.append(lambda x: amount if any(x[v] < a for v, a in conditions) else 0)


def check(rng):
    n = rng.randint(1, 3)
    ks = [rng.randint(1, 4) for _ in range(n)]
    g = MultiLabelMinCutOptimization(ks)
    terms = []
    for _ in range(rng.randint(0, 6)):
        add_random_term(rng, g, ks, terms)
    evaluate = lambda x: sum(t(x) for t in terms)
    best = min(evaluate(x) for x in product(*map(range, ks)))
    if best == INF:
        rejects(g.solve)
        return False
    cost, x = g.solve()
    assert len(x) == n and all(0 <= v < k for v, k in zip(x, ks))
    assert cost == best == evaluate(x), (ks, cost, best, x)
    return True


rng = Random(20261120)
feasible = sum(check(rng) for _ in range(3000))
assert feasible >= 1000

# docstring の例。
g = MultiLabelMinCutOptimization([3, 3])
g.add_unary(0, [4, 1, 0])
g.add_ge(1, 0)
assert g.solve() == (0, [2, 2])

# 変数なし・単一ラベルのみ。
g = MultiLabelMinCutOptimization([])
g.add_constant(-7)
assert g.solve() == (-7, [])
g = MultiLabelMinCutOptimization([1, 1])
g.add_unary(0, [3])
g.add_abs_diff(0, 1, 5)
g.add_ge(0, 1)
assert g.solve() == (3, [0, 0])

# グループ条件の値域外の閾値と空リストを全探索で検査する。
for ks in ([1, 1], [1, 3], [2, 3]):
    for a, b in product(range(-1, ks[0] + 2), range(-1, ks[1] + 2)):
        for conditions in ([], [(0, a)], [(1, b)], [(0, a), (1, b)]):
            for kind in range(4):
                g = MultiLabelMinCutOptimization(ks)
                methods = (g.add_reward_all_ge, g.add_reward_all_lt,
                           g.add_penalty_any_ge, g.add_penalty_any_lt)
                methods[kind](conditions, 5)
                def evaluate(x):
                    flags = [x[v] >= t if kind % 2 == 0 else x[v] < t
                             for v, t in conditions]
                    return -5 * all(flags) if kind < 2 else 5 * any(flags)
                cost, x = g.solve()
                assert cost == evaluate(x) == min(evaluate(y) for y in product(*map(range, ks)))

# 2 変数の条件の値域外の閾値を全探索で検査する（同じ変数どうしも含む）。
for ks in ([1, 1], [1, 3], [2, 3]):
    for i, j in product(range(2), repeat=2):
        for a, b in product(range(-1, ks[i] + 2), range(-1, ks[j] + 2)):
            for kind in range(3):
                g = MultiLabelMinCutOptimization(ks)
                if kind == 0:
                    g.add_penalty_ge_lt(i, a, j, b, 5)
                    evaluate = lambda x: 5 * (x[i] >= a and x[j] < b)
                elif kind == 1 and a <= 0 and b >= ks[j]:
                    rejects(lambda: g.add_if_ge_then_ge(i, a, j, b))
                    continue
                elif kind == 1:
                    g.add_if_ge_then_ge(i, a, j, b)
                    evaluate = lambda x: INF if x[i] >= a and x[j] < b else 0
                elif a >= ks[i] - 1 and b < 0:
                    rejects(lambda: g.add_if_le_then_le(i, a, j, b))
                    continue
                else:
                    g.add_if_le_then_le(i, a, j, b)
                    evaluate = lambda x: INF if x[i] <= a and x[j] > b else 0
                best = min(evaluate(y) for y in product(*map(range, ks)))
                if best == INF:
                    rejects(g.solve)
                    continue
                cost, x = g.solve()
                assert cost == evaluate(x) == best, (ks, i, j, a, b, kind, cost, x, best)

# 階段状でない "inf" は拒否する。
g = MultiLabelMinCutOptimization([2, 2])
rejects(lambda: g.add_pairwise(0, 1, [[0, "inf"], ["inf", 0]]))
rejects(lambda: g.add_pairwise(0, 1, [["inf", "inf"], ["inf", "inf"]]))
# 単項の禁止区間：各ラベルに固定し、許可ラベルのコストと禁止ラベルの拒否を検査する。
# 禁止区間ごとに追加される制約辺は一本だけ。
for k in range(1, 6):
    for costs in product((-3, 2, "inf"), repeat=k):
        costs = list(costs)
        runs = sum(c == "inf" and (a == 0 or costs[a - 1] != "inf")
                   for a, c in enumerate(costs))
        for a, c in enumerate(costs):
            g = MultiLabelMinCutOptimization([k])
            before = len(g._cut._hard_edges)
            if all(v == "inf" for v in costs):
                rejects(lambda: g.add_unary(0, costs))
                assert len(g._cut._hard_edges) == before
                g.add_unary(0, [0] * k)
                assert g.solve()[0] == 0
                continue
            g.add_unary(0, costs)
            assert len(g._cut._hard_edges) == before + runs
            g.add_if_ge_then_ge(0, 0, 0, a)
            g.add_if_ge_then_ge(0, a + 1, 0, k)
            if c == "inf":
                rejects(g.solve)
            else:
                assert g.solve() == (c, [a])

# 複数の長い禁止区間と単項コストの重ね合わせ。
costs = ["inf"] * 400 + [-7, "inf", "inf", 3] + ["inf"] * 97
g = MultiLabelMinCutOptimization([len(costs)])
before = len(g._cut._hard_edges)
g.add_unary(0, costs)
assert len(g._cut._hard_edges) == before + 3
g.add_unary(0, list(range(len(costs))))
assert g.solve() == (393, [400])

print(f"MultiLabelMinCutOptimization: OK ({feasible} feasible random comparisons)")
