"""Rruga më e shkurtër për nje kub, me kubet e tjerë të palëvizur (BFS).

Gjendja e kërkimit është vetëm pozicioni i kubit që lëviz. Rregullat e
rrotullimit merren drejtpërdrejt nga CubeMoveset.py i ESA-s (pra kjo dmth qe nuk kopjohen),
dhe testet vërtetojnë se japin të njëjtat lëvizje si simulatori zyrtar.

Pse mjafton të kontrollohet lidhshmëria vetëm një herë, në fillim:
gjatë rrugës lëviz vetëm ky kub, pra "struktura pa të" mbetet e njëjta dhe e lidhur.

Kompleksiteti: O(S * 6 * 8) ku S është numri i pozicioneve të arritshme
(qelizat e lira në sipërfaqen e strukturës). BFS garanton rrugën me më së paku komanda.
"""
from collections import deque
from functools import lru_cache

from src.config import ensure_esa_path
from src.connectivity import to_cells


@lru_cache(maxsize=1)
def _move_table():
    """Për secilën nga 6 komandat: lista e (qeliza që duhet të jenë të zëna,
    qeliza që duhet të jenë të lira, zhvendosja), në rendin e ESA-s."""
    ensure_esa_path()
    import CubeMoveset as M
    table = []
    for move in range(6):
        axis, direction = move // 2, move % 2
        around = [tuple(int(v) for v in d) for d in M.diffs_to_surrounding[axis]]
        options = []
        for k in M.move_pattern_mapping[direction]:
            k = int(k)
            options.append((
                tuple(around[i] for i in M.move_patterns_occupied[k]),
                tuple(around[i] for i in M.move_patterns_empty[k]),
                tuple(int(v) for v in M.displacements[axis * M.number_moves + k]),
            ))
        table.append(tuple(options))
    return tuple(table)


def occupied_without(positions, cube):
    """Bashkësia e qelizave të zëna nga të gjithë kubet PËRVEÇ atij që do të lëvizë."""
    cells = to_cells(positions)
    start = cells[int(cube)]
    occupied = set(cells)
    occupied.discard(start)
    return start, occupied


def next_positions(pos, occupied):
    """Lista e (komandë, pozicion i ri) për një kub në `pos`.

    `occupied` NUK duhet ta përmbajë vetë kubin që lëviz.
    """
    x, y, z = pos
    out = []
    for move, options in enumerate(_move_table()):
        for must_be_full, must_be_free, (dx, dy, dz) in options:
            ok = True
            for a, b, c in must_be_full:
                if (x + a, y + b, z + c) not in occupied:
                    ok = False
                    break
            if not ok:
                continue
            for a, b, c in must_be_free:
                if (x + a, y + b, z + c) in occupied:
                    ok = False
                    break
            if ok:
                out.append((move, (x + dx, y + dy, z + dz)))
                break                            # ESA merr modelin e parë që përputhet
    return out


def bfs(start, occupied, goals=None, max_len=None):
    """BFS nga `start`.

    goals:   None -> eksploron gjithçka; përndryshe bashkësi qelizash dhe
             kërkimi ndalet te e para që arrihet (më e afërta).
    max_len: mos shko më larg se kaq komanda.
    Kthen (dist, parent, found):
      dist[q]   = numri minimal i komandave nga start te q
      parent[q] = (qeliza paraprake, komanda) për ta rindërtuar rrugën
      found     = qeliza-cak e arritur, ose None
    """
    dist = {start: 0}
    parent = {}
    if goals is not None and start in goals:
        return dist, parent, start
    queue = deque([start])
    while queue:
        p = queue.popleft()
        d = dist[p] + 1
        if max_len is not None and d > max_len:
            break
        for move, q in next_positions(p, occupied):
            if q not in dist:
                dist[q] = d
                parent[q] = (p, move)
                if goals is not None and q in goals:
                    return dist, parent, q
                queue.append(q)
    return dist, parent, None


def rebuild(parent, goal):
    """Komandat nga fillimi deri te `goal`, duke ndjekur parent prapa."""
    cmds = []
    q = goal
    while q in parent:
        q, move = parent[q]
        cmds.append(move)
    cmds.reverse()
    return cmds


def shortest_path(start, goal, occupied, max_len=None):
    """Lista e komandave (0..5) që e çon kubin nga start te goal, ose None."""
    goal = tuple(int(v) for v in goal)
    _, parent, found = bfs(start, occupied, {goal}, max_len)
    return None if found is None else rebuild(parent, found)


def path_to_nearest(start, goals, occupied, max_len=None):
    """(cak, komanda) për cakun më të afërt nga `goals`, ose (None, None)."""
    _, parent, found = bfs(start, occupied, set(goals), max_len)
    if found is None:
        return None, None
    return found, rebuild(parent, found)


def reachable(start, occupied, max_len=None):
    """Fjalor {qelizë: distancë në komanda} për gjithçka që kubi mund të arrijë."""
    return bfs(start, occupied, None, max_len)[0]


def as_moves(cube, cmds):
    """Komandat e një kubi -> formati [kub, komandë, kub, komandë, ...]."""
    out = []
    for m in cmds:
        out += [int(cube), int(m)]
    return out