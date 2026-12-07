# competitive-verifier: TITLE 凸折れ線費用の最小費用テンション

from collections.abc import Callable, Sequence

from python.graph.flow.mincostflow.GeneralMinCostFlow import GeneralMinCostFlow
from python.graph.topological_sort import topological_sort


class MinCostTension:
    """整数電位 p に対し、テンション x = p[v]-p[u] と各電位 p[v] の制約の下で費用の総和を最小化する。
    負費用辺がある場合は双対グラフを O(n + 双対辺数) で判定し、DAG なら DAG 版を使う。
    求解は GeneralMinCostFlow 一回と、成功時の電位取得・上下限検査 O(n + 制約辺数)。空間は O(n + 双対辺数)。
    """

    def __init__(self, n: int) -> None:
        self._origin = n
        self._hinges: list[tuple[int, int, int, int]] = []
        self._balance = [0] * (n + 1)
        self._bounds: list[tuple[int, int, int]] = []
        self._capacity = 0
        self._constant = 0
        self._solved = False
        self._potential: list[int] | None = None

    def add_bounds(self, u: int, v: int, lower: int | None = None,
                   upper: int | None = None) -> None:
        """lower <= x <= upper を課す。None は片側の制約なし。"""
        assert not self._solved
        assert 0 <= u < self._origin and 0 <= v < self._origin
        self._add_bounds(u, v, lower, upper)

    def add_potential_bounds(self, v: int, lower: int | None = None,
                             upper: int | None = None) -> None:
        """lower <= p[v] <= upper を課す。None は片側の制約なし。"""
        assert not self._solved
        assert 0 <= v < self._origin
        self._add_bounds(self._origin, v, lower, upper)

    def _add_bounds(self, u: int, v: int, lower: int | None, upper: int | None) -> None:
        if lower is not None:
            self._bounds.append((v, u, -lower))
        if upper is not None:
            self._bounds.append((u, v, upper))

    def add_linear(self, u: int, v: int, cost: int) -> None:
        """cost * x を加える。"""
        assert not self._solved
        assert 0 <= u < self._origin and 0 <= v < self._origin
        self._balance[u] -= cost
        self._balance[v] += cost

    def add_potential_linear(self, v: int, b: int) -> None:
        """目的関数に b * p[v] を加える。"""
        assert not self._solved
        assert 0 <= v < self._origin
        self._balance[self._origin] -= b
        self._balance[v] += b

    def add_hinge(self, u: int, v: int, a: int, weight: int) -> None:
        """weight * max(0, x-a) を加える。"""
        assert not self._solved and weight >= 0
        assert 0 <= u < self._origin and 0 <= v < self._origin
        if weight:
            self._hinges.append((u, v, weight, a))
            self._capacity += weight

    def add_abs(self, u: int, v: int, a: int, weight: int) -> None:
        """weight * abs(x-a) を加える。双対辺は両方向に一本ずつ。"""
        self.add_hinge(u, v, a, weight)
        self.add_hinge(v, u, -a, weight)

    def add_piecewise_linear(self, u: int, v: int, breakpoints: Sequence[int],
                             slopes: Sequence[int], value_at_zero: int = 0) -> None:
        """昇順の折れ点、各区間の傾き、x=0 の値から凸折れ線費用を加える。"""
        assert len(slopes) == len(breakpoints) + 1
        assert all(a < b for a, b in zip(breakpoints, breakpoints[1:]))
        assert all(a <= b for a, b in zip(slopes, slopes[1:]))
        self._add_convex(u, v, 0, value_at_zero, breakpoints, slopes)

    def add_discrete_convex(self, u: int, v: int, lower: int, upper: int,
                            f: Callable[[int], int]) -> None:
        """lower <= x <= upper を課し、整数上の凸費用 f(x) を加える。O(upper-lower+1)。"""
        assert lower <= upper
        values = [f(x) for x in range(lower, upper + 1)]
        slopes = [b - a for a, b in zip(values, values[1:])] or [0]
        assert all(a <= b for a, b in zip(slopes, slopes[1:]))
        self.add_bounds(u, v, lower, upper)
        self._add_convex(u, v, lower, values[0], range(lower + 1, upper), slopes)

    def _add_convex(self, u, v, x0, y0, breakpoints, slopes):
        # x = x0 で値 y0、breakpoints で傾きが slopes の順に変わる凸折れ線を加える。
        self.add_linear(u, v, slopes[0])
        self._constant += y0 - slopes[0] * x0
        for a, p, q in zip(breakpoints, slopes, slopes[1:]):
            self.add_hinge(u, v, a, q - p)
            self._constant -= (q - p) * max(0, x0 - a)

    def _use_dag(self) -> bool:
        if not (any(cost < 0 for _, _, cost in self._bounds)
                or any(cost < 0 for _, _, _, cost in self._hinges)):
            return False
        adj = [[] for _ in self._balance]
        for u, v, _ in self._bounds:
            adj[u].append(v)
        for u, v, _, _ in self._hinges:
            adj[u].append(v)
        return topological_sort(adj) is not None

    def solve(self) -> int | None:
        """最小費用を返す。制約矛盾または下に非有界なら None。"""
        assert not self._solved
        self._solved = True
        # ヒンジ辺の流量を固定し、制約辺上の循環を除くと各流量は cap 未満。
        cap = 1 + self._capacity + sum(max(0, b) for b in self._balance)
        flow = GeneralMinCostFlow(len(self._balance), dag=self._use_dag())
        for u, v, weight, cost in self._hinges:
            flow.add_edge(u, v, 0, weight, cost)
        for v, b in enumerate(self._balance):
            flow.add_balance(v, b)
        for u, v, cost in self._bounds:
            flow.add_edge(u, v, 0, cap, cost)
        ok, cost = flow.min_cost_bflow()
        if not ok:
            return None
        p = flow.potential()
        # 制約が整合するなら全制約辺が未飽和の最適解が存在し、
        # 相補性により任意の最適電位が元の上下限を満たす。
        if any(p[v] - p[u] > limit for u, v, limit in self._bounds):
            return None
        self._potential = [p[v] - p[self._origin] for v in range(self._origin)]
        return self._constant - cost

    def potentials(self) -> list[int]:
        """有限最適値が得られた後、最適電位のコピーを返す。O(n)。"""
        assert self._potential is not None
        return self._potential.copy()
