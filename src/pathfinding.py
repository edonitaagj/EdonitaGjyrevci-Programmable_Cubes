"""Rruga më e shkurtër për NJË kub, me kubet e tjerë të palëvizur (BFS).

Gjendja e kërkimit është vetëm pozicioni i kubit që lëviz. Rregullat e
rrotullimit merren drejtpërdrejt nga CubeMoveset.py i ESA-s (nuk kopjohen),
dhe testet vërtetojnë se japin të njëjtat lëvizje si simulatori zyrtar.

Pse mjafton të kontrollohet lidhshmëria vetëm një herë, në fillim:
gjatë rrugës lëviz vetëm ky kub, pra "struktura pa të" mbetet e njëjta dhe e lidhur.

Kompleksiteti: O(S * 6 * 8) ku S është numri i pozicioneve të arritshme
(qelizat e lira në sipërfaqen e strukturës). BFS garanton rrugën me më së paku komanda.
"""
import heapq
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


class Surface:
    """Gjendja e strukturës me KUJTESË për lëvizjet e mundshme nga çdo qelizë.

    Shumë BFS radhazi kalojnë nëpër të njëjtat qeliza të sipërfaqes, dhe midis
    dy lëvizjeve struktura ndryshon vetëm në dy qeliza. Prandaj lëvizjet e
    llogaritura për një qelizë ruhen dhe ripërdoren; kur një kub zhvendoset,
    fshihen vetëm përgjigjet në rrezen 2 rreth qelizës së vjetër dhe të re
    (modelet e rrotullimit shikojnë më së shumti 2 qeliza larg).

    Ndryshimet e përkohshme ("po sikur ky kub të mos ishte këtu / të ishte atje")
    bëhen me `modified`; pranë tyre lëvizjet llogariten nga e para, pa prekur kujtesën.
    Rezultatet janë identike me next_positions, vetëm më të shpejta.
    """

    def __init__(self, cells):
        self.occupied = set(cells)
        self._memo = {}
        self._changed = ()

    def modified(self, removed=(), added=()):
        """Përdoret me `with`: brenda bllokut struktura shihet me këto ndryshime."""
        return _Modified(self, removed, added)

    def moves(self, p):
        """Si next_positions(p, occupied), me kujtesë."""
        x, y, z = p
        for a, b, c in self._changed:
            if -2 <= x - a <= 2 and -2 <= y - b <= 2 and -2 <= z - c <= 2:
                return next_positions(p, self.occupied)        # pranë një ndryshimi: pa kujtesë
        found = self._memo.get(p)
        if found is None:
            found = self._memo[p] = next_positions(p, self.occupied)
        return found

    def move_cube(self, origin, goal):
        """Zhvendosje e përhershme: përditëson strukturën dhe fshin kujtesën përreth."""
        self.occupied.discard(origin)
        self.occupied.add(goal)
        memo = self._memo
        for x, y, z in (origin, goal):
            for a in range(x - 2, x + 3):
                for b in range(y - 2, y + 3):
                    for c in range(z - 2, z + 3):
                        memo.pop((a, b, c), None)

    def bfs(self, start, goals=None, max_len=None):
        """Si funksioni bfs më lart, por mbi këtë sipërfaqe (kubi që lëviz duhet hequr me `modified`)."""
        dist = {start: 0}
        parent = {}
        if goals is not None and start in goals:
            return dist, parent, start
        queue = deque([start])
        moves = self.moves
        while queue:
            p = queue.popleft()
            d = dist[p] + 1
            if max_len is not None and d > max_len:
                break
            for move, q in moves(p):
                if q not in dist:
                    dist[q] = d
                    parent[q] = (p, move)
                    if goals is not None and q in goals:
                        return dist, parent, q
                    queue.append(q)
        return dist, parent, None

    def flood(self, seeds):
        """Të gjitha qelizat që arrihen nga `seeds` (BFS me shumë burime)."""
        seen = set(seeds)
        queue = deque(seeds)
        moves = self.moves
        while queue:
            p = queue.popleft()
            for _, q in moves(p):
                if q not in seen:
                    seen.add(q)
                    queue.append(q)
        return seen

    def reaches_outside(self, start, lo, hi, known=()):
        """A arrihet nga `start` një qelizë jashtë kutisë [lo, hi] (ose një qelizë nga `known`)?

        Kërkim "më i miri së pari": zgjerohet gjithmonë qeliza më afër skajit të kutisë,
        prandaj dalja gjendet shpejt kur ekziston. Kthen (po/jo, qelizat e vizituara).
        """
        def depth(p):
            return min(p[0] - lo[0], hi[0] - p[0], p[1] - lo[1], hi[1] - p[1], p[2] - lo[2], hi[2] - p[2])

        seen = {start}
        heap = [(depth(start), 0, start)]
        tick = 0
        moves = self.moves
        while heap:
            d, _, p = heapq.heappop(heap)
            if d < 0 or p in known:
                return True, seen
            for _, q in moves(p):
                if q not in seen:
                    seen.add(q)
                    tick += 1
                    heapq.heappush(heap, (depth(q), tick, q))
        return False, seen

    def escapes(self, cell, need):
        """A arrihen të paktën `need` qeliza nga `cell`? (BFS që ndalet herët)"""
        seen = {cell}
        queue = deque([cell])
        moves = self.moves
        while queue:
            p = queue.popleft()
            for _, q in moves(p):
                if q not in seen:
                    seen.add(q)
                    if len(seen) >= need:
                        return True
                    queue.append(q)
        return False


class _Modified:
    def __init__(self, surface, removed, added):
        self.s = surface
        self.removed = [c for c in removed if c in surface.occupied]
        self.added = [c for c in added if c not in surface.occupied]

    def __enter__(self):
        s = self.s
        self.before = s._changed
        s.occupied.difference_update(self.removed)
        s.occupied.update(self.added)
        s._changed = self.before + tuple(self.removed) + tuple(self.added)
        return s

    def __exit__(self, *exc):
        s = self.s
        s.occupied.difference_update(self.added)
        s.occupied.update(self.removed)
        s._changed = self.before