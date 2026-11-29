# competitive-verifier: TITLE 一般グラフの区間需給・上下限付き最小費用流

from python.graph.flow.maxflow.BFlow import BFlow
from python.graph.flow.mincostflow.MinCostBFlow import MinCostBFlow
from python.graph.topological_sort import topological_sort


class GeneralMinCostFlow(MinCostBFlow):
    """区間需給 b と st 流量 F を同時に指定できる整数最小費用流。

    元辺の流出量−流入量は b + F(e_s-e_t)。balance(v) は元辺の流出量−流入量。
    辺・需給の登録と解の取得（get_edge / edges / balance）は MinCostBFlow と共通。
    求解は次のいずれか一度のみ。実行不能なら min_cost_bflow は (False, 0)、他は (-1, 0)。
    - min_cost_bflow(): F=0 で費用最小。(実行可能か, 費用)
    - exact_flow(s, t, F): 流量 F ちょうどで費用最小。(F, 費用)
    - flow(s, t, limit): 流量 limit 以下で最大、その中で費用最小。(流量, 費用)
    - min_cost_flow(s, t, limit): 流量 limit 以下で費用最小、同費用なら流量最小。(流量, 費用)
    flow / min_cost_flow の limit は省略可。省略時は s, t の需給と辺容量から上界を取り、
    s の需給の下限と t の需給の上限が両方 "-inf" / "inf" なら ValueError。

    計算量は MinCostBFlow.solve 1 回分（D に F や limit が加わる）。
    DAG で区間需給がない場合の flow はダミー辺を用いて MCF 1 回で解く。
    BFlow を使う経路では、先に実行可能性判定と流量最大化で最大流を高々 2 回求める。
    min_cost_flow は費用を内部で 2 倍するため、
    その後の potential() は不可。

    使用例:
        g = GeneralMinCostFlow(3)
        g.add_edge(0, 1, 0, 2, 1)
        g.add_edge(1, 2, 0, 2, -3)
        g.add_balance_range(1, -1, 0)  # 頂点 1 で 1 単位まで吸収できる
        assert g.min_cost_flow(0, 2) == (2, -4)
    """

    _dag_mode = False

    def __init__(self, n: int, dense: bool = False) -> None:
        super().__init__(n, dense, dag=self._dag_mode)
        self._scaled = False

    def potential(self) -> list[int]:
        """MinCostBFlow.potential と同じ。min_cost_flow の後は不可。"""
        assert not self._scaled, "potential() is unavailable after min_cost_flow()"
        return super().potential()

    def min_cost_bflow(self) -> tuple[bool, int]:
        """指定した需給だけで最小費用を求める。"""
        return self.solve()

    def exact_flow(self, s: int, t: int, flow: int) -> tuple[int, int]:
        """指定流量ちょうどで費用を最小化する。"""
        assert s != t and flow >= 0
        self.add_balance(s, flow)
        self.add_balance(t, -flow)
        ok, cost = self.solve()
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

    def flow(self, s: int, t: int, flow_limit: int | None = None) -> tuple[int, int]:
        """流量を最大化し、その流量で費用最小。"""
        limit = self._terminals(s, t, flow_limit)
        if self._plain_st():
            return self._direct_st(s, t, limit, False)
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
        self._scaled = True
        if self._plain_st():
            # MCFGraph.min_cost_flow は c >= 0 で打ち切るので同費用なら流量最小。
            return self._direct_st(s, t, limit, True)
        # 費用を 2 倍し、F 1 単位ごとに費用 1 を足す。
        # 2 つの解の差は単純閉路に分解でき、各閉路はダミー辺を高々 1 回通る。
        # 実費用が負の閉路は 2c±1 < 0 のまま負なので実費用最小が優先され、
        # 実費用 0 で F を減らす閉路だけが -1 になる。倍率は limit に依存しない。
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
        ok, cost = self.solve()
        self._edges.pop()
        if not ok:
            return -1, 0
        x = self._graph.get_edge(dummy).flow
        self._balances[u] -= x
        self._balances[v] += x
        flow = limit - x if forward else x
        return flow, (cost - dummy_cost * x) // scale

    def _scale_costs(self, k):
        # solve 前に内部の費用を k 倍する。self._edges は元の費用のまま
        # （get_edge が返す費用と、dag=False の負費用辺の向きの判定は変わらない）。
        for e in self._graph._edges:
            e.cost *= k
            e.rev.cost *= k
        self._ranges = [(v, lo, hi, c * k) for v, lo, hi, c in self._ranges]
        self._initial_cost *= k
