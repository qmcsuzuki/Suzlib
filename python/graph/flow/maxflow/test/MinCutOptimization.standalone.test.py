# competitive-verifier: STANDALONE

from itertools import product
from random import Random

from python.graph.flow.maxflow.MinCutOptimization import MinCutOptimization


def brute_force(
    n,
    unary,
    pairwise,
    penalties,
    implications,
    forces,
):
    best = None
    best_x = None
    for x in product([False, True], repeat=n):
        if any(x[i] and not x[j] for i, j in implications):
            continue
        if any(x[i] != value for i, value in forces):
            continue

        cost = 0
        for i in range(n):
            cost += unary[i][x[i]]
        for i, j, costs in pairwise:
            cost += costs[(x[i] << 1) | x[j]]
        for i, j, penalty in penalties:
            if x[i] and not x[j]:
                cost += penalty

        if best is None or cost < best:
            best = cost
            best_x = x
    return best, best_x


def evaluate(x, unary, pairwise, penalties):
    cost = 0
    for i in range(len(x)):
        cost += unary[i][x[i]]
    for i, j, costs in pairwise:
        cost += costs[(x[i] << 1) | x[j]]
    for i, j, penalty in penalties:
        if x[i] and not x[j]:
            cost += penalty
    return cost


if __name__ == "__main__":
    rng = Random(91)

    for _ in range(1000):
        n = rng.randint(1, 6)
        opt = MinCutOptimization(n)

        unary = [[0, 0] for _ in range(n)]
        pairwise = []
        penalties = []
        implications = []
        forces = []

        for i in range(n):
            cost_false = rng.randint(-5, 5)
            cost_true = rng.randint(-5, 5)
            opt.add_unary_cost(i, cost_false, cost_true)
            unary[i][0] += cost_false
            unary[i][1] += cost_true

            if rng.randrange(2):
                cost = rng.randint(-3, 3)
                opt.add_unary_cost(i, 0, cost)
                unary[i][1] += cost
            if rng.randrange(2):
                cost = rng.randint(-3, 3)
                opt.add_unary_cost(i, cost, 0)
                unary[i][0] += cost

        for i in range(n):
            for j in range(i + 1, n):
                if rng.randrange(3) == 0:
                    offset = rng.randint(-3, 3)
                    a = rng.randint(-3, 3)
                    b = rng.randint(-3, 3)
                    penalty = rng.randint(0, 5)
                    costs = (
                        offset,
                        offset + b,
                        offset + a + penalty,
                        offset + a + b,
                    )
                    opt.add_pairwise(i, j, *costs)
                    pairwise.append((i, j, costs))

                if rng.randrange(5) == 0:
                    penalty = rng.randint(0, 5)
                    opt.add_penalty(i, j, penalty)
                    penalties.append((i, j, penalty))

                if rng.randrange(8) == 0:
                    opt.add_implication(i, j, True)
                    implications.append((i, j))
                if rng.randrange(10) == 0:
                    opt.add_implication(i, j, False)
                    implications.append((j, i))

        for i in range(n):
            if rng.randrange(12) == 0:
                value = bool(rng.randrange(2))
                opt.force(i, value)
                forces.append((i, value))

        expected, _ = brute_force(
            n,
            unary,
            pairwise,
            penalties,
            implications,
            forces,
        )

        if expected is None:
            try:
                opt.solve()
            except ValueError:
                pass
            else:
                assert False
            continue

        actual, x = opt.solve()
        assert actual == expected
        assert evaluate(x, unary, pairwise, penalties) == expected
        assert all(not x[i] or x[j] for i, j in implications)
        assert all(x[i] == value for i, value in forces)

    # Non-submodular pairwise costs cannot be represented by an s-t cut.
    opt = MinCutOptimization(2)
    try:
        opt.add_pairwise(0, 1, 0, 0, 0, 1)
    except AssertionError:
        pass
    else:
        assert False

    def check_auto(n, unary, pairwise, penalties=(), implications=(), forces=()):
        opt = MinCutOptimization(n, auto_flip=True)
        for i, (c0, c1) in enumerate(unary):
            opt.add_unary_cost(i, c0, c1)
        for i, j, costs in pairwise:
            opt.add_pairwise(i, j, *costs)
        for i, j, cost in penalties:
            opt.add_penalty(i, j, cost)
        # 各項を個別に反転判定する。合算して表現可能なだけでは不十分。
        items = list(pairwise)
        items.extend((i, j, (0, 0, cost, 0))
                     for i, j, cost in penalties if i != j and cost)
        for i, j in implications:
            if i < j:
                opt.add_implication(j, i, False)
            else:
                opt.add_implication(i, j, True)
        for i, value in forces:
            opt.force(i, value)

        # 反転の全候補について、変換した表の劣モジュラ性を直接確認する。
        representable = False
        for flip in product(range(2), repeat=n):
            if any(flip[i] != flip[j] for i, j in implications):
                continue
            valid = True
            for i, j, costs in items:
                transformed = [costs[((a ^ flip[i]) << 1) | (b ^ flip[j])]
                               for a, b in product(range(2), repeat=2)]
                if transformed[0] + transformed[3] > transformed[1] + transformed[2]:
                    valid = False
                    break
            if valid:
                representable = True
                break
        expected, _ = brute_force(n, unary, pairwise, penalties, implications, forces)
        if not representable or expected is None:
            message = ("hard constraints are infeasible" if representable else
                       "auto-flip constraints are inconsistent")
            try:
                opt.solve()
            except ValueError as exc:
                assert str(exc) == message
            else:
                assert False
            return
        actual, x = opt.solve()
        assert len(x) == n and all(type(v) is bool for v in x)
        assert actual == expected
        assert evaluate(x, unary, pairwise, penalties) == expected
        assert all(not x[i] or x[j] for i, j in implications)
        assert all(x[i] == value for i, value in forces)

    check_auto(0, [], [])
    # 合算すれば表現可能でも、個々の項の反転条件が矛盾すれば拒否する。
    check_auto(2, [[0, 2], [3, 0]],
               [(0, 1, [0, 0, 3, 0]), (1, 0, [0, 0, 0, 1])])
    check_auto(2, [[0, 2], [3, 0]], [(1, 0, [0, 0, -5, 0])],
               [(1, 0, 5)])
    check_auto(2, [[0, 0]] * 2,
               [(0, 1, [0, 0, 0, 1]), (0, 1, [0, 0, 1, 0])])
    # 同じ組・逆順での複数登録も、反転条件が一致すれば許す。
    check_auto(2, [[0, 2], [3, 0]],
               [(0, 1, [0, 0, 3, 0]), (1, 0, [0, 4, 0, 0])])
    check_auto(2, [[0, 0]] * 2,
               [(0, 1, [2, 0, 0, 2]), (1, 0, [3, 0, 0, 3])])
    # 逆 Monge の奇数閉路は反転不能。偶数閉路は可能。
    for n in (3, 4):
        check_auto(n, [[0, 0] for _ in range(n)],
                   [(i, (i + 1) % n, [1, 0, 0, 1]) for i in range(n)])
    # 頂点 1, 2 が反転され、含意の向きと force の値が変わる。
    check_auto(3, [[0, 0]] * 3,
               [(0, 1, [2, 0, 0, 2]), (0, 2, [2, 0, 0, 2])],
               implications=[(1, 2)], forces=[(1, True), (2, False)])
    check_auto(3, [[0, 0]] * 3,
               [(0, 1, [2, 0, 0, 2]), (0, 2, [2, 0, 0, 2])],
               implications=[(1, 2)], forces=[(1, True)])
    check_auto(2, [[0, 0]] * 2, [(0, 1, [1, 0, 0, 1])],
               implications=[(0, 1)])
    check_auto(1, [[0, 0]], [], [(0, 0, 3)], [(0, 0)],
               [(0, False), (0, True)])

    for _ in range(1500):
        n = rng.randint(1, 6)
        unary = [[rng.randint(-5, 5), rng.randint(-5, 5)] for _ in range(n)]
        pairwise = []
        penalties = []
        implications = []
        forces = []
        # 半分は既知の反転を持つ問題、残りは任意のコスト表。
        planted = rng.randrange(2)
        flip = [rng.randrange(2) for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                if rng.randrange(2):
                    costs = [rng.randint(-6, 6) for _ in range(4)]
                    if planted:
                        costs[3] = costs[1] + costs[2] - costs[0] - rng.randrange(6)
                        mask = (flip[i] << 1) | flip[j]
                        costs = [costs[k ^ mask] for k in range(4)]
                    # 同じ変数対への複数項と逆順登録を検証する。
                    for _ in range(rng.randrange(1, 4)):
                        if rng.randrange(2):
                            pairwise.append((i, j, costs[:]))
                        else:
                            pairwise.append((j, i, [costs[0], costs[2], costs[1], costs[3]]))
                if not planted or flip[i] == flip[j]:
                    if rng.randrange(5) == 0:
                        penalties.append((j, i, rng.randrange(6)))
                    if rng.randrange(7) == 0:
                        implications.append((j, i))
            if rng.randrange(5) == 0:
                forces.append((i, bool(rng.randrange(2))))
        check_auto(n, unary, pairwise, penalties, implications, forces)

    group_methods = [
        'add_reward_all_false', 'add_reward_all_true',
        'add_penalty_any_false', 'add_penalty_any_true',
    ]
    # 重複除去後のサイズが 2 以下なら補助頂点を使わない。
    # 各割り当てを固定して、最適値だけでなくコスト表全体を検査する。
    for kind, method in enumerate(group_methods):
        for indices in ([], [0], [0, 0], [0, 1], [1, 0], [0, 1, 0],
                        [0, 1, 2], [0, 1, 2, 0]):
            for amount in (0, 5):
                for x in product([False, True], repeat=3):
                    opt = MinCutOptimization(3)
                    getattr(opt, method)(indices, amount)
                    expected_aux = int(amount > 0 and len(set(indices)) >= 3)
                    assert len(opt._graph.residual_graph()) == 5 + expected_aux
                    for i, value in enumerate(x):
                        opt.force(i, value)
                    flags = [x[i] for i in indices]
                    expected = (-amount * all(not v for v in flags),
                                -amount * all(flags),
                                amount * any(not v for v in flags),
                                amount * any(flags))[kind]
                    assert opt.solve() == (expected, list(x))

    for _ in range(1000):
        n = rng.randrange(7)
        opt = MinCutOptimization(n)
        constant = rng.randint(-20, 20)
        opt.add_constant(constant)
        unary = [[rng.randint(-5, 5), rng.randint(-5, 5)] for _ in range(n)]
        for i, costs in enumerate(unary):
            opt.add_unary_cost(i, *costs)
        groups = []
        penalties = []
        implications = []
        forces = []
        for __ in range(8):
            kind = rng.randrange(4)
            indices = [rng.randrange(n) for ___ in range(rng.randrange(8))] if n else []
            amount = rng.randrange(15)
            groups.append((kind, indices[:], amount))
            getattr(opt, group_methods[kind])(indices, amount)
            indices.clear()  # 呼び出し元での変更に影響されない。
        for i in range(n):
            j = rng.randrange(n)
            amount = rng.randrange(8)
            opt.add_penalty(i, j, amount)
            penalties.append((i, j, amount))
            if rng.randrange(3) == 0:
                if rng.randrange(2):
                    opt.add_implication(i, j, True)
                    implications.append((i, j))
                else:
                    opt.add_implication(i, j, False)
                    implications.append((j, i))
            if rng.randrange(3) == 0:
                value = bool(rng.randrange(2))
                opt.force(i, value)
                forces.append((i, value))

        def group_cost(x):
            cost = constant + evaluate(x, unary, [], penalties)
            for kind, indices, amount in groups:
                if kind == 0:
                    cost -= amount * all(not x[i] for i in indices)
                elif kind == 1:
                    cost -= amount * all(x[i] for i in indices)
                elif kind == 2:
                    cost += amount * any(not x[i] for i in indices)
                else:
                    cost += amount * any(x[i] for i in indices)
            return cost

        feasible = [x for x in product([False, True], repeat=n)
                    if all(not x[i] or x[j] for i, j in implications)
                    and all(x[i] == value for i, value in forces)]
        if not feasible:
            try:
                opt.solve()
            except ValueError as exc:
                assert str(exc) == 'hard constraints are infeasible'
            else:
                assert False
        else:
            expected = min(map(group_cost, feasible))
            cost, x = opt.solve()
            assert len(x) == n and all(type(v) is bool for v in x)
            assert tuple(x) in feasible
            assert cost == expected == group_cost(x)
        for method in group_methods:
            try:
                getattr(opt, method)([], 0)
            except AssertionError:
                pass
            else:
                assert False
        try:
            opt.add_constant(0)
        except AssertionError:
            pass
        else:
            assert False

    for method in group_methods:
        for auto, indices, amount in [(True, [], 0), (False, [0], -1),
                                      (False, [2], 1)]:
            opt = MinCutOptimization(2, auto_flip=auto)
            try:
                getattr(opt, method)(indices, amount)
            except AssertionError:
                pass
            else:
                assert False
            assert opt.solve()[0] == 0  # 拒否した呼び出しは目的関数を変えない。
    for auto in (False, True):
        opt = MinCutOptimization(0, auto_flip=auto)
        opt.add_constant(-10**30)
        assert opt.solve() == (-10**30, [])
