# competitive-verifier: TITLE DAG の区間需給・上下限付き最小費用流

from python.graph.flow.mincostflow.GeneralMinCostFlow import GeneralMinCostFlow


class DAGMinCostFlow(GeneralMinCostFlow):
    """DAG 上の区間需給・上下限付き最小費用流。API は GeneralMinCostFlow と共通。

    負費用辺も反転せず、全辺を下限まで流した状態を基準にする。
    負費用辺は MCFGraph の初期ポテンシャルで扱い、上限まで流すことはない。
    そのため MinCostBFlow の計算量の D には下限だけが入り、負費用辺の容量は D に影響しない。

    upper > lower の元辺全体が DAG であることを仮定する。
    正容量の負費用辺がある場合は閉路があれば solve で AssertionError。負閉路・負費用の自己ループは不可。
    flow / min_cost_flow は経路によって負費用辺がなくても DAG を assert する。
    cost < 0 の範囲（幅が正）も負費用辺として数える（補助頂点 z は出る辺しか持たないので
    新たな閉路は作らない）。費用ゼロの範囲だけなら、必須需給の後に負費用の任意増流を行う。
    区間需給がなく頂点番号がトポロジカル順なら、初期ポテンシャルの計算は O(n+m) の1パス
    （それ以外も Kahn 法で O(n+m)）。
    """

    _dag_mode = True
