# competitive-verifier: TITLE 上下限・需給付き最小費用流

from typing import NamedTuple

from python.graph.flow.maxflow.BFlow import BFlow
from python.graph.flow.mincostflow.MinCostFlow import MCFGraph
from python.graph.topological_sort import topological_sort


class GeneralMinCostFlow:
    """流出量 - 流入量 = balance （外部から b が流入）を満たす最小費用流。st 流量も指定できる。

    一般グラフは GeneralMinCostFlow(n, dag=False)、DAG は GeneralMinCostFlow(n, dag=True) で構築する。
    求解は次のいずれか一度のみ。実行不能なら min_cost_bflow は (False, 0)、他は (-1, 0)。
    - min_cost_bflow(): 需給だけを満たして費用最小。(True, 費用)
    - exact_flow(s, t, F): s→t の流量 F ちょうどで費用最小。F が分かっていれば効率的 (F, 費用)
    - flow(s, t, limit=None): 流量 limit 以下で最大、その中で費用最小。(流量, 費用)
    - min_cost_flow(s, t, limit=None): 流量 limit 以下で費用最小、同費用なら流量最小。(流量, 費用)
    st 系では元辺の流出量 - 流入量 = balance + F(e_s - e_t)。limit を省略すると s, t の需給と
    辺容量から上界を取り、s の需給の下限と t の需給の上限が両方 "-inf" / "inf" なら ValueError。

    頂点の値 x_v = d_v + 流入 - 流出 に条件があるときは、balance = 流出 - 流入 で書き直す。
    x_v = d_v - balance なので、lo <= x_v <= hi は add_balance_range(v, d_v - hi, d_v - lo)。
    例: x_v >= 0 は balance <= d_v で、add_balance_range(v, "-inf", d_v)。

    使用例:
        g = GeneralMinCostFlow(2, dag=False)
        g.add_balance(0, 2)
        g.add_balance(1, -2)
        g.add_edge(0, 1, lower=1, upper=5, cost=-3)
        assert g.min_cost_bflow() == (True, -6)

        g = GeneralMinCostFlow(2, dag=True)
        g.add_edge(0, 1, lower=1, upper=5, cost=-3)
        assert g.exact_flow(0, 1, 2) == (2, -6)
    """

    class Edge(NamedTuple):
        src: int
        dst: int
        lower: int
        upper: int
        flow: int
        cost: int

    def __init__(self, n: int, dense: bool = False, *, dag: bool) -> None:
        """n 頂点、全需給 0 で初期化。dense=True は密 Dijkstra を用いる。

        dag=False: 非負費用辺は下限、負費用辺は上限まで流した状態を基準にし、負費用辺は反転する。
        負費用辺の容量が必須の増流量に入る。負閉路・自己ループも可。
        dag=True: 負費用辺も下限から始め、DAG 上の初期ポテンシャルで扱う。負費用辺の上限まで最初に流さずに済むので、負費用辺が多く流す量が少ない問題では大幅に速い（大容量の辺が主な問題では
        dag=False の方が速いこともある）。upper > lower の辺全体が DAG であることを仮定し、
        正容量の負費用辺があるのに閉路があれば求解時に AssertionError（負費用の範囲も負費用辺と数える）。
        flow / min_cost_flow は経路によって負費用辺がなくても DAG を assert する。
        dag=True で区間需給がなく、下限を戻した元の需給の絶対値和の方が小さいときは、下限部分を
        費用 c - P（P = 1 + n * max|c|）の平行辺にして先に流さない（増流量が下限の和によらない）。
        下限部分が埋まらなければ実行不能。値の固定された辺も含めて閉路があれば従来の方法を使う。
        flow / min_cost_flow では、元の需給がすべて 0 のときに同じ方法を使う。
        """
        assert n >= 0
        self._n = n
        self._dag = dag
        self._graph = MCFGraph(n + 2, dense=dense)
        self._balance = [0] * n
        self._ranges: list[tuple[int, int | str, int | str, int]] = []
        self._balances: list[int] = []
        self._edges: list[tuple[int, int, int, int, int]] = []
        self._initial_cost = 0
        self._solved = False
        self._feasible = False
        self._scaled = False

    def add_balance(self, v: int, amount: int) -> None:
        """頂点 v の需給に amount を加える。求解前のみ。"""
        assert not self._solved
        assert 0 <= v < self._n
        self._balance[v] += amount

    def add_balance_range(self, v: int, lo: int | str, hi: int | str, cost: int = 0) -> None:
        """頂点 v の需給に、範囲 [lo, hi] から選ぶ量 x と費用 cost * x を加える。求解前のみ。
        lo は整数か "-inf"、hi は整数か "inf"。呼び出しごとに独立な量として足し合わせる。
        """
        assert not self._solved
        assert 0 <= v < self._n
        assert lo == "-inf" or isinstance(lo, int)
        assert hi == "inf" or isinstance(hi, int)
        assert lo == "-inf" or hi == "inf" or lo <= hi
        self._ranges.append((v, lo, hi, cost))

    def add_edge(self, src: int, dst: int, lower: int, upper: int,
                 cost: int) -> int:
        """上下限・単位費用を指定して辺を追加し、0始まりの辺番号を返す。"""
        assert not self._solved
        assert 0 <= src < self._n and 0 <= dst < self._n
        assert 0 <= lower <= upper
        if cost < 0 and not self._dag:
            initial = upper
            i = self._graph.add_edge(dst, src, upper - lower, -cost)
        else:
            initial = lower
            i = self._graph.add_edge(src, dst, upper - lower, cost)
        self._edges.append((src, dst, lower, upper, cost))
        self._balance[src] -= initial
        self._balance[dst] += initial
        self._initial_cost += initial * cost
        return i

    def _signed_ranges(self, need):
        # 基準状態の残余辺から、各頂点で実現しうる需給の上下界を求める。
        n = self._n
        lower = [0] * n
        upper = [0] * n
        for i in range(len(self._edges)):
            e = self._graph.get_edge(i)
            upper[e.src] += e.cap
            lower[e.dst] -= e.cap
        lo = need.copy()
        hi = need.copy()
        for v, l, h, _ in self._ranges:
            if l == "-inf":
                lo[v] = None
            elif lo[v] is not None:
                lo[v] += l
            if h == "inf":
                hi[v] = None
            elif hi[v] is not None:
                hi[v] += h
        g = self._graph
        s, t = g.add_vertex(), g.add_vertex()
        for v in range(n):
            l = lower[v] if lo[v] is None else max(lower[v], lo[v])
            h = upper[v] if hi[v] is None else min(upper[v], hi[v])
            if l > h:
                return None
            a = min(max(0, l), h)
            need[v] = a
            if h > a:
                g.add_edge(s, v, h - a, 0)
            if l < a:
                g.add_edge(v, t, a - l, 0)
        supply = sum(max(b, 0) for b in need)
        demand = sum(max(-b, 0) for b in need)
        need.extend((0, 0, demand, -supply))
        if supply and demand:
            g.add_edge(s, t, min(supply, demand), 0)
        return s, t

    def _penalty_balance(self):
        # 下限を戻したときの元の固定需給。固定辺を戻すと閉路になる場合は
        # upper > lower の辺だけが DAG という既存の契約を優先する。
        if not self._dag or self._ranges or self._scaled:
            return None
        if not any(lo for _, _, lo, _, _ in self._edges):
            return None
        balance = self._balance.copy()
        for u, v, lo, _, _ in self._edges:
            balance[u] += lo
            balance[v] -= lo
        return balance

    def _try_lower_segments(self, s, t):
        # 単純残余閉路（可変流量では t→s の費用 0 の辺も含む）の
        # 元費用の絶対値は n * max|cost| 以下。下限の充足を最優先する。
        penalty = 1 + self._n * max(abs(c) for _, _, _, _, c in self._edges)
        # 閉路があれば元のグラフで下限シフトを続行する。
        g = MCFGraph(self._n + 2, dense=self._graph._dense)
        for u, v, lo, hi, c in self._edges:
            g.add_edge(u, v, hi - lo, c)
        segments = []
        for u, v, lo, _, c in self._edges:
            if lo:
                segments.append(g.add_edge(u, v, lo, c - penalty))
        dual = g._initial_dual(s, t)
        if dual is None:
            return None
        self._graph = g
        return dual, segments, penalty * sum(lo for _, _, lo, _, _ in self._edges)

    def min_cost_bflow(self) -> tuple[bool, int]:
        """最小費用解を構築し (実行可能か, 費用) を返す。実行不能は (False, 0)。"""
        assert not self._solved
        self._solved = True
        n = self._n
        g = self._graph
        need = self._balance.copy()
        initial_cost = self._initial_cost
        segments = []
        dual = None
        balance = self._penalty_balance()
        if balance is not None and sum(map(abs, balance)) < sum(map(abs, need)):
            result = self._try_lower_segments(n, n + 1)
            if result is not None:
                dual, segments, initial_cost = result
                g = self._graph
                need = balance
        unbounded_direction = False
        optional = None
        if self._ranges and all(c == 0 for _, _, _, c in self._ranges):
            optional = self._signed_ranges(need)
            if optional is None:
                return False, 0
        elif self._ranges:
            # 無制限側を頂点ごとの十分大きい値 M_v で置き換える。
            bound = [abs(b) for b in self._balance]
            for src, dst, _, upper, _ in self._edges:
                bound[src] += 2 * upper
                bound[dst] += 2 * upper
            # hi="inf" の範囲の費用の最小値 < lo="-inf" の範囲の費用の最大値なら非有界。
            # 費用が真に小さいので 2 つは別の範囲（両側無制限の 1 つの範囲は対象外）。
            min_up = [None] * n
            max_down = [None] * n
            for v, lo, hi, cost in self._ranges:
                if lo == "-inf":
                    if max_down[v] is None or cost > max_down[v]:
                        max_down[v] = cost
                else:
                    bound[v] += abs(lo)
                if hi == "inf":
                    if min_up[v] is None or cost < min_up[v]:
                        min_up[v] = cost
                else:
                    bound[v] += abs(hi)
            unbounded_direction = any(
                up is not None and down is not None and up < down
                for up, down in zip(min_up, max_down)
            )
            z = g.add_vertex()
            need += [0, 0, 0]
            for v, lo, hi, cost in self._ranges:
                lo = -bound[v] if lo == "-inf" else lo
                hi = bound[v] if hi == "inf" else hi
                # 範囲の下限 lo は v に固定で課し、残り x - lo を辺 z→v で流す。
                need[v] += lo
                initial_cost += lo * cost
                if lo == hi:
                    continue
                if cost < 0 and not self._dag:
                    # add_edge と同様、負費用は上限まで流した状態を基準にして反転する。
                    g.add_edge(v, z, hi - lo, -cost)
                    need[v] += hi - lo
                    initial_cost += (hi - lo) * cost
                else:
                    g.add_edge(z, v, hi - lo, cost)
            need[z] = -sum(need)
        elif sum(need) != 0:
            return False, 0
        source, sink = n, n + 1
        required = 0
        for v, b in enumerate(need):
            if b > 0:
                g.add_edge(source, v, b, 0)
                required += b
            elif b < 0:
                g.add_edge(v, sink, -b, 0)
        if dual is not None:
            # 費用 0 の source→v, v→sink でも縮約費用を非負にする。
            dual[source], dual[sink] = max(dual), min(dual)
            g._dual = dual
        sent, cost = g.flow(source, sink, required)
        if sent != required or any(g._edges[i].cap for i in segments):
            return False, 0
        if unbounded_direction:
            raise AssertionError("unbounded: opposing balance ranges allow unlimited cost reduction")
        # 全必須辺が飽和し、source は出られず sink には入れない。
        # したがって端点を変えても必須需給は保存される。
        if optional and self._dag and any(c < 0 and l < h for _, _, l, h, c in self._edges):
            _, extra = g.min_cost_flow(*optional)
            cost += extra
        self._feasible = True
        balances = [0] * n
        for e in self.edges():
            balances[e.src] += e.flow
            balances[e.dst] -= e.flow
        self._balances = balances
        return True, initial_cost + cost

    def get_edge(self, i: int) -> Edge:
        """成功後、元の辺の始終点・上下限・最適流量・費用を返す。O(1)。"""
        assert self._feasible
        assert 0 <= i < len(self._edges)
        src, dst, lower, upper, cost = self._edges[i]
        x = self._graph.get_edge(i).flow
        flow = upper - x if cost < 0 and not self._dag else lower + x
        return self.Edge(src, dst, lower, upper, flow, cost)

    def edges(self) -> list[Edge]:
        """成功後、元の辺を追加順に返す。補助辺は含めない。O(m)。"""
        assert self._feasible
        return [self.get_edge(i) for i in range(len(self._edges))]

    def potential(self) -> list[int]:
        """成功後、元の頂点の長さ n のポテンシャル p を返す。O(n)。

        元の辺で flow < upper なら cost+p[src]-p[dst] >= 0、
        flow > lower なら cost+p[src]-p[dst] <= 0 を満たす。正規化はしない。
        """
        assert self._feasible
        p = self._graph.potential()[:self._n]
        # min_cost_flow は費用を 2 倍して解く。p[v] <= p[u] + 2*c を 2 で割り、床を取る。
        return [x // 2 for x in p] if self._scaled else p

    def balance(self, v: int) -> int:
        """成功後、最適解での頂点 v の需給（流出量 - 流入量）を返す。O(1)。"""
        assert self._feasible
        assert 0 <= v < self._n
        return self._balances[v]

    def exact_flow(self, s: int, t: int, flow: int) -> tuple[int, int]:
        """指定流量ちょうどで費用を最小化する。"""
        assert s != t and flow >= 0
        self.add_balance(s, flow)
        self.add_balance(t, -flow)
        ok, cost = self.min_cost_bflow()
        return (flow if ok else -1), cost

    def _terminals(self, s, t, limit):
        assert not self._solved and 0 <= s < self._n and 0 <= t < self._n and s != t
        if limit is not None:
            assert limit >= 0
            return limit
        # 基準フローを除いた残余辺から ∂x(s) の上界・∂x(t) の下界を取る。
        a = -self._balance[s]
        b = self._balance[t]
        for e in self._graph.edges():
            if e.src == s:
                a += e.cap
            if e.dst == t:
                b += e.cap
        for v, lo, hi, _ in self._ranges:
            if v == s and a is not None:
                a = None if lo == "-inf" else a - lo
            if v == t and b is not None:
                b = None if hi == "inf" else b + hi
        bounds = [x for x in (a, b) if x is not None]
        if not bounds:
            raise ValueError("specify flow_limit when both terminal balances allow unlimited st-flow")
        return max(0, min(bounds))

    def _plain_st(self):
        return not self._ranges and not any(self._balance) and all(
            lo == 0 and (self._dag or c >= 0) for _, _, lo, _, c in self._edges
        )

    def _direct_st(self, s, t, limit, minimize):
        self._solved = True
        method = self._graph.min_cost_flow if minimize else self._graph.flow
        flow, cost = method(s, t, limit)
        self._feasible = True
        self._balances = [0] * self._n
        self._balances[s] = flow
        self._balances[t] = -flow
        return flow, cost

    def _lower_st(self, s, t, limit, minimize):
        balance = self._penalty_balance()
        if balance is None or any(balance):
            return None
        result = self._try_lower_segments(s, t)
        if result is None:
            return None
        self._solved = True
        dual, segments, offset = result
        self._graph._dual = dual
        g = self._graph
        flow, cost = g.min_cost_flow(s, t, limit)
        if any(g._edges[i].cap for i in segments):
            return -1, 0
        if not minimize and flow < limit:
            # 下限部分を固定。残余辺の削除なのでポテンシャルは引き継げる。
            for i in segments:
                g._edges[i].rev.cap = 0
            extra, delta = g.flow(s, t, limit - flow)
            flow += extra
            cost += delta
        self._feasible = True
        self._balances = [0] * self._n
        self._balances[s] = flow
        self._balances[t] = -flow
        return flow, cost + offset

    def flow(self, s: int, t: int, flow_limit: int | None = None) -> tuple[int, int]:
        """流量を最大化し、その流量で費用最小。"""
        limit = self._terminals(s, t, flow_limit)
        if self._plain_st():
            return self._direct_st(s, t, limit, False)
        result = self._lower_st(s, t, limit, False)
        if result is not None:
            return result
        if self._dag and not self._ranges:
            # ダミー辺を通る単純残余閉路では、実辺の費用の絶対値の和は penalty 未満。
            penalty = 1 + sum(abs(c) for _, _, lo, hi, c in self._edges if lo < hi)
            return self._dummy_flow(s, t, limit, -penalty, 1)
        graph = BFlow(self._n)
        for i in range(len(self._edges)):
            e = self._graph.get_edge(i)
            graph.add_edge(e.src, e.dst, 0, e.cap)
        for v, b in enumerate(self._balance):
            graph.add_balance(v, b)
        for v, lo, hi, _ in self._ranges:
            graph.add_balance_range(v, lo, hi)
        edge = graph.add_edge(t, s, 0, limit)
        if not graph.solve():
            self._solved = True
            return -1, 0
        return self.exact_flow(s, t, graph.maximize_edge(edge))

    def min_cost_flow(self, s: int, t: int, flow_limit: int | None = None) -> tuple[int, int]:
        """0 以上 limit 以下の流量も選んで費用最小。同費用なら流量最小。"""
        limit = self._terminals(s, t, flow_limit)
        if self._plain_st():
            # MCFGraph.min_cost_flow は c >= 0 で打ち切るので同費用なら流量最小。
            return self._direct_st(s, t, limit, True)
        result = self._lower_st(s, t, limit, True)
        if result is not None:
            return result
        # 費用を 2 倍し、F 1 単位ごとに費用 1 を足す。
        # 2 つの解の差は単純閉路に分解でき、各閉路はダミー辺を高々 1 回通る。
        # 実費用が負の閉路は 2c±1 < 0 のまま負なので実費用最小が優先され、
        # 実費用 0 で F を減らす閉路だけが -1 になる。倍率は limit に依存しない。
        self._scaled = True
        self._scale_costs(2)
        return self._dummy_flow(s, t, limit, 1, 2)

    def _dummy_flow(self, s, t, limit, flow_cost, scale):
        # scale * 元費用 + flow_cost * F を最小化する。
        forward = False
        if self._dag:
            adj = [[] for _ in range(self._n)]
            for u, v, lo, hi, _ in self._edges:
                if lo < hi:
                    adj[u].append(v)
            order = topological_sort(adj)
            assert order is not None, "graph must be a DAG"
            forward = order.index(s) < order.index(t)
        if forward:
            # F = limit - x。
            self.add_balance(s, limit)
            self.add_balance(t, -limit)
            u, v, dummy_cost = s, t, -flow_cost
        else:
            # F = x。
            u, v, dummy_cost = t, s, flow_cost
        dummy = self.add_edge(u, v, 0, limit, dummy_cost)
        ok, cost = self.min_cost_bflow()
        self._edges.pop()
        if not ok:
            return -1, 0
        x = self._graph.get_edge(dummy).flow
        self._balances[u] -= x
        self._balances[v] += x
        flow = limit - x if forward else x
        return flow, (cost - dummy_cost * x) // scale

    def _scale_costs(self, k):
        # 求解前に内部の費用を k 倍する。self._edges は元の費用のまま
        # （get_edge が返す費用と、一般グラフの負費用辺の向きの判定は変わらない）。
        for e in self._graph._edges:
            e.cost *= k
            e.rev.cost *= k
        self._ranges = [(v, lo, hi, c * k) for v, lo, hi, c in self._ranges]
        self._initial_cost *= k
