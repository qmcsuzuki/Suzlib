# competitive-verifier: TITLE 木の頂点ランキング（部分木サイズの XOR）
# 参考 https://www.luogu.com.cn/article/2mnmg3kj
# https://qoj.ac/blog/5ab/blog/9431

def tree_ranking(g, root=0, weighted=False):
    """無向木 g の各パスで最大値が一意になるラベルのリスト a を返す。
    g[u] の要素は隣接頂点 v。weighted=True なら (v, 重み) で、重みは無視する。
    root を根とし、a[u] は u 自身と各子の部分木サイズの XOR。時間・空間 O(n)。

    中心 c を通るパスの集計では、親を除き a[v] < a[c] の頂点だけに進む。
    探索中は常に同じ c と比較する。中心を処理する順序は任意。
    a[u].bit_length() でも各パスの最大値は一意で、分解は高々 n.bit_length() 段。
    分割の中心が重心になる保証はない。
    """
    n = len(g)
    par = [-1] * n
    order = [root]
    for u in order:
        for edge in g[u]:
            v = edge[0] if weighted else edge
            if v != par[u]:
                par[v] = u
                order.append(v)

    size = [1] * n
    a = [0] * n
    for u in reversed(order):
        s = size[u]
        a[u] ^= s
        if u != root:
            p = par[u]
            size[p] += s
            a[p] ^= s
    return a
