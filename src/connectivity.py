"""Lidhshmeria e struktures: cilat kube mund të levizin pa e ndare ate.

Struktura shihet si graf: çdo kub është nyje, dy kube janë të lidhur kur
prekën me faqe (distancë 1). Një kub qe, po po hiqet, e ndan grafin në dy
pjesë e cila quhet PIKË ARTIKULIMI dhe sipas rregullit 1 të ESA-s nuk lejohet të lëvizë.

Algoritmi i Tarjan-it i gjen të gjitha pikat e artikulimit me një DFS të vetëm,
në kohë O(V + E). Këtu E <= 3V (çdo kub ka më së shumti 6 fqinj), pra O(V).
Krahasim: kontrolli i ESA-s bën një kërkim të ri për ÇDO kub.
"""
import numpy as np

FACE_STEPS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))


def to_cells(positions):
    """Tabela (n, 3) -> listë me treshe (x, y, z) që mund të futen në set/dict."""
    return [tuple(int(v) for v in p) for p in positions]


def build_neighbours(positions):
    """Për çdo kub, lista e indekseve të kubeve që e prekin me faqe."""
    cells = to_cells(positions)
    index = {c: i for i, c in enumerate(cells)}
    out = []
    for x, y, z in cells:
        row = []
        for dx, dy, dz in FACE_STEPS:
            j = index.get((x + dx, y + dy, z + dz))
            if j is not None:
                row.append(j)
        out.append(row)
    return out


def articulation_points(positions):
    """Tabelë bool: Kthen True për kubet që nuk guxojnë të hiqen (pika artikulimi).

    Tarjan iterativ (pa rekursion, që të mos tejkalohet kufiri i Python-it
    te Enterprise me 1472 kube).
      disc[v] = koha kur DFS e zbuloi nyjen v
      low[v]  = koha më e hershme që arrihet nga nënpema e v me një brinjë prapa
    Nyja v (jo rrënjë) është pikë artikulimi nëse ka fëmijë c me low[c] >= disc[v];
    rrënja është pikë artikulimi nëse ka të paktën 2 fëmijë në pemën DFS.
    """
    nbrs = build_neighbours(positions)
    n = len(nbrs)
    disc = [-1] * n
    low = [0] * n
    is_art = np.zeros(n, dtype=bool)
    timer = 0
    for root in range(n):
        if disc[root] != -1:
            continue
        disc[root] = low[root] = timer
        timer += 1
        root_children = 0
        stack = [(root, -1, 0)]                 # (nyja, prindi, fqinji i radhës)
        while stack:
            v, parent, i = stack.pop()
            if i < len(nbrs[v]):
                stack.append((v, parent, i + 1))
                w = nbrs[v][i]
                if disc[w] == -1:               # brinjë peme: zbrit te w
                    disc[w] = low[w] = timer
                    timer += 1
                    if v == root:
                        root_children += 1
                    stack.append((w, v, 0))
                elif w != parent:               # brinjë prapa
                    low[v] = min(low[v], disc[w])
            elif parent != -1:                  # v u mbarua: përditëso prindin
                low[parent] = min(low[parent], low[v])
                if parent != root and low[v] >= disc[parent]:
                    is_art[parent] = True
        if root_children >= 2:
            is_art[root] = True
    return is_art


def movable_cubes(positions):
    """Indekset e kubeve që plotësojnë rregullin 1 (heqja nuk e ndan strukturën)."""
    return [int(i) for i in np.where(~articulation_points(positions))[0]]


def is_connected(positions):
    """A është e gjithë struktura një copë e vetme? (BFS, O(V))"""
    nbrs = build_neighbours(positions)
    if not nbrs:
        return True
    seen = {0}
    queue = [0]
    for v in queue:
        for w in nbrs[v]:
            if w not in seen:
                seen.add(w)
                queue.append(w)
    return len(seen) == len(nbrs)