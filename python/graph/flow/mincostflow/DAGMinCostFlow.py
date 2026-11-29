# competitive-verifier: TITLE DAG の区間需給・上下限付き最小費用流

from python.graph.flow.mincostflow.GeneralMinCostFlow import GeneralMinCostFlow


class DAGMinCostFlow(GeneralMinCostFlow):
    """DAG 上で負費用辺を反転せず、初期ポテンシャルをトポロジカル順に計算する。

    登録・求解・復元 API は GeneralMinCostFlow と共通。
    upper > lower の元辺全体が DAG であることを仮定する。
    """

    _dag_mode = True
