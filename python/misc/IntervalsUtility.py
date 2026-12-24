# competitive-verifier: TITLE 区間ユーティリティ

# find 系: https://atcoder.jp/contests/arc190/submissions/61691736

from bisect import bisect_left, bisect_right
from python.data_structure.array1D.FenwickTree import FenwickTree


def _events(A, B, axis, sign):
    # 同じ端点では B の更新を A の照会より先に処理する。
    m = len(B)
    N = len(A) + m
    scale = sign*N
    events = [b[axis]*scale+j for j,b in enumerate(B)]
    events.extend(a[axis]*scale+m+i for i,a in enumerate(A))
    events.sort()
    return events


class IntervalsUtility:
    """非空の半開整数区間の列 A を、同形式の列 B と比較する。
    B 省略時は A 内で i != j のみを扱う。B に A を明示すると自己も含む。
    find は (i,j) を一組、なければ (-1,-1) を返す。
    count は各 i に対する j の個数を返す。wt を指定すると B[j] の重み wt[j] を足す。
    重みは負でもよい。B 省略時の wt は A の添字順に与える。
    N = len(A) + len(B) として、特記のない操作は O(N log N) 時間、O(N) 空間。
    """
    def __init__(self, LR):
        self.n = len(LR)
        self.LRI = [(l,r,i) for i,(l,r) in enumerate(LR)]
        self.L, self.R = zip(*LR) if LR else ((), ())

    def find_non_overlapping_pair(self, B=None):
        """A[i] と B[j] が交わらない組を O(N) 時間で探す。"""
        if B is None: B = self.LRI
        if not self.n or not B: return -1,-1
        i = min(range(self.n), key=self.R.__getitem__)
        j = max(range(len(B)), key=lambda j: B[j][0])
        if self.R[i] <= B[j][0]: return i,j
        i = max(range(self.n), key=self.L.__getitem__)
        j = min(range(len(B)), key=lambda j: B[j][1])
        if B[j][1] <= self.L[i]: return i,j
        return -1,-1

    def find_including_pair(self, B=None):
        """A[i] ⊆ B[j] となる組を探す。"""
        if B is None:
            # 左端順で隣り合う区間を調べる。左端が等しければ必ず一方が他方を含む。
            j = -1
            for v in sorted(l*self.n+i for l,r,i in self.LRI):
                i = v % self.n
                if j != -1:
                    if self.R[i] <= self.R[j]: return i,j
                    if self.L[i] == self.L[j]: return j,i
                j = i
            return -1,-1

        m = len(B)
        j = -1
        for v in _events(self.LRI, B, 0, 1):
            k = v % (self.n+m)
            if k < m:
                if j == -1 or B[k][1] > B[j][1]: j = k
            elif j != -1 and self.R[k-m] <= B[j][1]:
                return k-m,j
        return -1,-1

    def count_non_overlapping_intervals(self, B=None, wt=None):
        """A[i] と交わらない B[j] を数える。"""
        if B is None: B = self.LRI
        if wt is None:
            L = sorted(b[0] for b in B)
            R = sorted(b[1] for b in B)
            return [bisect_right(R,l) + len(B) - bisect_left(L,r) for l,r,i in self.LRI]
        L, left, _ = _prefix(B, wt, 0)
        R, right, _ = _prefix(B, wt, 1)
        return [right[bisect_right(R,l)] + left[-1] - left[bisect_left(L,r)]
                for l,r,i in self.LRI]

    def count_overlapping_intervals(self, B=None, wt=None):
        """A[i] と共通部分を持つ B[j] を数える。"""
        total = self.n if B is None else len(B)
        if wt is not None: total = sum(wt)
        res = self.count_non_overlapping_intervals(B, wt)
        for i in range(self.n):
            res[i] = total - res[i]
            if B is None: res[i] -= 1 if wt is None else wt[i]
        return res

    def count_including_intervals(self, B=None, wt=None):
        """B[j] ⊆ A[i] となる j を数える。"""
        return _count(self.LRI, B, -1, wt)

    def count_included_by_intervals(self, B=None, wt=None):
        """A[i] ⊆ B[j] となる j を数える。"""
        return _count(self.LRI, B, 1, wt)

    def count_crossing_intervals(self, B=None, wt=None):
        """A[i]=[l,r), B[j]=[L,R) で L<l<R<r または l<L<r<R となる j を数える。"""
        if B is None: B = self.LRI
        n, m = self.n, len(B)
        if not n or not m: return [0]*n
        R = sorted(b[1] for b in B)
        ft = FenwickTree(m)
        # 同じ座標では l と r の照会、L の追加、l の再照会の順。
        N = 3*n+m
        events = [b[0]*N+2*n+j for j,b in enumerate(B)]
        for l,r,i in self.LRI:
            events.append(l*N+i)
            events.append(r*N+n+i)
            events.append(l*N+2*n+m+i)
        events.sort()
        res = [0]*n
        total = 0
        for v in events:
            k = v % N
            if k < n:
                # L < l のうち l < R < r を加える。
                res[k] = ft.range_sum(bisect_right(R,self.L[k]), bisect_left(R,self.R[k]))
            elif k < 2*n:
                # L < r のうち R > r を加える。
                i = k-n
                res[i] += total - ft.prefix_sum(bisect_right(R,self.R[i]))
            elif k < 2*n+m:
                j = k-2*n
                w = 1 if wt is None else wt[j]
                ft.add(bisect_left(R,B[j][1]), w)
                total += w
            else:
                # L <= l のうち R > r を引く。
                i = k-2*n-m
                res[i] -= total - ft.prefix_sum(bisect_right(R,self.R[i]))
        return res

    def sum_overlap_lengths(self, B=None, wt=None):
        """各 i に対し A[i] と B[j] の共通部分の長さの総和を返す。wt 指定時は重み付き。"""
        same = B is None
        if same: B = self.LRI
        if wt is None: wt = [1]*len(B)
        res = [0]*self.n
        # 端点 t の寄与は max(r-t,0) - max(l-t,0)。左端なら足し、右端なら引く。
        for axis,sign in ((0,1),(1,-1)):
            X, W, S = _prefix(B, wt, axis, moment=True)
            for l,r,i in self.LRI:
                a, b = bisect_left(X,l), bisect_left(X,r)
                res[i] += sign*(r*W[b]-S[b] - l*W[a]+S[a])
        if same:
            for l,r,i in self.LRI:
                res[i] -= wt[i]*(r-l)
        return res


def _prefix(B, wt, axis, moment=False):
    """端点の昇順列と重みの累積和を返す。moment 指定時は端点×重みも累積する。"""
    m = len(B)
    X = sorted(b[axis]*m+j for j,b in enumerate(B))
    W = [0]
    S = [0]
    for k,v in enumerate(X):
        x,j = divmod(v,m)
        X[k] = x
        W.append(W[-1]+wt[j])
        if moment: S.append(S[-1]+x*wt[j])
    return X, W, S


def _count(A, B, sign, wt=None):
    # sign = 1 なら左端昇順・右端降順。逆の包含は両方の向きを反転する。
    same = B is None
    if same: B = A
    m = len(B)
    N = len(A) + m
    rank = [0]*N
    # B には右端順の連番、A には右端の条件を満たす B の個数を割り当てる。
    k = 0
    for v in _events(A, B, 1, -sign):
        i = v % N
        rank[i] = k
        if i < m: k += 1

    ft = FenwickTree(m)
    res = [0]*len(A)
    for v in _events(A, B, 0, sign):
        i = v % N
        if i < m:
            ft.add(rank[i], 1 if wt is None else wt[i])
        else:
            j = A[i-m][2]
            res[j] = ft.prefix_sum(rank[i])
            if same: res[j] -= 1 if wt is None else wt[j]
    return res


def intervals_including(LRI):
    """(l,r,i) の列について、区間 i が含む他の区間数を添字順に返す。"""
    return _count(LRI, None, -1)


def intervals_included_by(LRI):
    """(l,r,i) の列について、区間 i を含む他の区間数を添字順に返す。"""
    return _count(LRI, None, 1)
