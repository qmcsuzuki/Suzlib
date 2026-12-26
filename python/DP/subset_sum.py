# competitive-verifier: TITLE 部分和の全列挙と復元
# 参考 https://codeforces.com/blog/entry/160077

class SubsetSum:
    """非負整数列 A の部分和を時間・空間 O(len(A) + sum(A) + 1) で前計算する。

    dp[x] は和 x を初めて作れるようになった要素の添字（0 始まり）。
    dp[0] = -1、到達不能なら len(A)。先頭 i 個で作れる条件は dp[x] < i。
    """

    def __init__(self, A):
        self.A = list(A)
        n = len(self.A)
        dp = [n] * (sum(self.A) + 1)
        dp[0] = -1
        old = [0]
        b = M = 0
        for i, a in enumerate(self.A):
            assert a >= 0
            if a == 0:
                continue
            M += a
            new = []
            # 前回の新規和 p と補集合の対称性から、公差 b の列の先頭候補を得る。
            for p in old:
                for x in (p + b, M - p):
                    while a <= x <= M and dp[x] == n and dp[x-a] < i:
                        dp[x] = i
                        new.append(x)
                        x += b
            old, b = new, a
        self.dp = dp

    def __contains__(self, x):
        """和 x を作れるかを O(1) で返す。"""
        return 0 <= x < len(self.dp) and self.dp[x] < len(self.A)

    def restore(self, x):
        """和 x を作る添字の昇順リストを O(選択数 + 1) で返す。解なしは None。"""
        if x not in self:
            return None
        res = []
        while x:
            i = self.dp[x]
            res.append(i)
            x -= self.A[i]
        res.reverse()
        return res


class SubsetSumBySize:
    """整数列 A の部分和を選択個数別に前計算する。負の値も可。

    n = len(A), S = sum(a - min(A) for a in A) として時間・空間 O((n+1)(S+1))。
    (k, x) in ss で、ちょうど k 個の和を x にできるか判定する。
    """

    def __init__(self, A):
        A = list(A)
        self.base = min(A, default=0)
        self.width = sum(a - self.base for a in A) + 1
        # k 個の和 x は k * width + (x - k * base) に対応し、下位の和は繰り上がらない。
        self.ss = SubsetSum(self.width + a - self.base for a in A)

    def _encode(self, k, x):
        s = x - k * self.base
        return k * self.width + s if 0 <= s < self.width else -1

    def __contains__(self, pair):
        """ちょうど k 個の和 x が作れるかを O(1) で返す。"""
        k, x = pair
        return self._encode(k, x) in self.ss

    def restore(self, k, x):
        """和 x を作る k 個の添字を昇順で返す。解なしは None。時間 O(k+1)。"""
        return self.ss.restore(self._encode(k, x))
