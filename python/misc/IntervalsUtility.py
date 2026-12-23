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
    find は (i,j) を一組、なければ (-1,-1) を返す。count は各 i に対する j の個数を返す。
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

    def count_non_overlapping_intervals(self, B=None):
        """A[i] と交わらない B[j] の個数を返す。"""
        if B is None: B = self.LRI
        L = sorted(b[0] for b in B)
        R = sorted(b[1] for b in B)
        return [bisect_right(R,l) + len(B) - bisect_left(L,r) for l,r,i in self.LRI]

    def count_including_intervals(self, B=None):
        """B[j] ⊆ A[i] となる j の個数を返す。"""
        return _count(self.LRI, B, -1)

    def count_included_by_intervals(self, B=None):
        """A[i] ⊆ B[j] となる j の個数を返す。"""
        return _count(self.LRI, B, 1)


def _count(A, B, sign):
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
            ft.add(rank[i], 1)
        else:
            res[A[i-m][2]] = ft.prefix_sum(rank[i]) - same
    return res


def intervals_including(LRI):
    """(l,r,i) の列について、区間 i が含む他の区間数を添字順に返す。"""
    return _count(LRI, None, -1)


def intervals_included_by(LRI):
    """(l,r,i) の列について、区間 i を含む他の区間数を添字順に返す。"""
    return _count(LRI, None, 1)
