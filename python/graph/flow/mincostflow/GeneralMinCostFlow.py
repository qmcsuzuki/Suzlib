# competitive-verifier: TITLE 一般グラフの区間需給・上下限付き最小費用流

from python.graph.flow.maxflow.BFlow import BFlow
from python.graph.flow.mincostflow.MinCostBFlow import MinCostBFlow
from python.graph.topological_sort import topological_sort


class GeneralMinCostFlow(MinCostBFlow):
    """区間需給 b と st 流量 F を同時に指定できる整数最小費用流。

    元辺の流出量−流入量は b + F(e_s-e_t)。balance(v) は元辺の流出量−流入量。
    b-flow は (実行可能か, 費用)、st-flow は (F, 費用)、実行不能なら (-1, 0)。
    求解は一度のみ。辺・需給の登録と解の取得は MinCostBFlow と共通。
    """

    _dag_mode = False

    def __init__(self, n: int, dense: bool = False) -> None:
        super().__init__(n, dense, dag=self._dag_mode)

    def min_cost_bflow(self):
        """指定した需給だけで最小費用を求める。"""
        return self.solve()

    def min_cost_flow(self, s, t, flow):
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

    def min_cost_max_flow(self, s, t, flow_limit=None):
        """流量を最大化し、その流量で費用最小。最大流計算の後に固定需給を解く。"""
        limit = self._terminals(s, t, flow_limit)
        if self._plain_st():
            return self._direct_st(s, t, limit, False)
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
        return self.min_cost_flow(s, t, graph.maximize_edge(edge))

    def min_cost_st_flow(self, s, t, flow_limit=None):
        """0 以上の流量も自由に選んで費用最小。同費用の流量は任意。"""
        limit = self._terminals(s, t, flow_limit)
        if self._plain_st():
            return self._direct_st(s, t, limit, True)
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
            self.add_balance(s, limit)
            self.add_balance(t, -limit)
            dummy = self.add_edge(s, t, 0, limit, 0)
        else:
            dummy = self.add_edge(t, s, 0, limit, 0)
        ok, cost = self.solve()
        self._edges.pop()
        if not ok:
            return -1, 0
        x = self._graph.get_edge(dummy).flow
        u, v = (s, t) if forward else (t, s)
        self._balances[u] -= x
        self._balances[v] += x
        return (limit - x if forward else x), cost
