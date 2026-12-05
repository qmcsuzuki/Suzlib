# competitive-verifier: TITLE 置換のサイクル分解


def CycleDecomposition(P):
    """0, ..., n-1 の置換 P の (cycles, group_id) を返す。時間・空間 O(n)。

    cycles[group_id[v]] が v を含むサイクル。各サイクルは最小要素から
    P をたどる順に並び、固定点は長さ 1 のサイクルになる。
    """
    group_id = [-1] * len(P)
    cycles = []
    for i in range(len(P)):
        if group_id[i] != -1:
            continue
        gid = len(cycles)
        cycle = []
        j = i
        while group_id[j] == -1:
            group_id[j] = gid
            cycle.append(j)
            j = P[j]
        cycles.append(cycle)
    return cycles, group_id
