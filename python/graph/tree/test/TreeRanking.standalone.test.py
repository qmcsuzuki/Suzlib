# competitive-verifier: STANDALONE

from random import Random
from python.graph.tree.TreeRanking import tree_ranking


def count_paths(g, a, k):
    """重みの和が k となる異なる頂点の非順序対を数える。"""
    ans = 0
    for c in range(len(g)):
        cnt = {0: 1}
        for v, w in g[c]:
            if a[v] >= a[c]:
                continue
            distances = []
            stack = [(v, c, w)]
            while stack:
                u, p, d = stack.pop()
                ans += cnt.get(k-d, 0)
                distances.append(d)
                for x, cost in g[u]:
                    if x != p and a[x] < a[c]:
                        stack.append((x, u, d+cost))
            # 同じ枝の頂点同士を数えないよう、枝ごとにまとめて登録する。
            for d in distances:
                cnt[d] = cnt.get(d, 0) + 1
    return ans


if __name__ == "__main__":
    rng = Random(9431)
    for n in [1, 2, 3, 7, 8, 9, 31, 64, 127]:
        for shape in range(12):
            g = [[] for _ in range(n)]
            for v in range(1, n):
                p = v-1 if shape == 0 else 0 if shape == 1 else rng.randrange(v)
                w = rng.randrange(-3, 4)
                g[p].append((v, w))
                g[v].append((p, w))
            root = rng.randrange(n)
            plain = [[v for v, w in row] for row in g]
            a = tree_ranking(g, root, weighted=True)
            assert a == tree_ranking(plain, root)
            if shape == 0:
                assert tree_ranking(plain) == [s ^ (s-1) for s in range(n, 0, -1)]

            h = [x.bit_length() for x in a]
            assert min(h) >= 1 and max(h) <= n.bit_length()
            # 全パスで最高位の一意性を調べ、重みごとの個数を直接数える。
            freq = {}
            for s in range(n):
                stack = [(s, -1, 0, h[s])]
                while stack:
                    u, p, d, high = stack.pop()
                    if s < u:
                        freq[d] = freq.get(d, 0) + 1
                    for v, w in g[u]:
                        if v != p:
                            assert h[v] != high
                            stack.append((v, u, d+w, max(high, h[v])))
            for k in range(-5, 6):
                assert count_paths(g, a, k) == freq.get(k, 0)
