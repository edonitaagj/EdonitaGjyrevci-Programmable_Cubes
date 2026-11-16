"""Greedy me shikim përpara (lookahead).

Greedy i thjeshtë ngec sepse çdo vendosje e bën pa menduar për pasojat.
Ky algoritëm e mban të njëjtën bazë (rruga BFS më e shkurtër), por para se ta
kryejë një vendosje shikon një hap përpara dhe shton dy rregulla:

1. ROJA KUNDËR MBYLLJES. Një vendosje refuzohet nëse do të "mbyllte" një vend
   tjetër të synuar ende të zbrazët, d.m.th. nëse pas saj asnjë kub s'do të mund
   të hynte më aty. Meqë çdo lëvizje ka të kundërtën e vet, "a mund të hyhet në
   qelizën x" është e njëjta pyetje me "a mund të dalë një kub nga x", dhe kjo
   kontrollohet me një BFS të shkurtër nga x.
   E njëjta mbrojtje u jepet kubeve që rrinë mbi një vend të tipit TJETËR
   ("zaptues"): nuk lejohet të murosen brenda, sepse duhet të largohen më vonë.

2. PARKIMI. Kur asnjë vendosje s'është e mundur, një kub i lëvizshëm që s'ka ku
   të shkojë (së pari zaptuesit) zhvendoset në një vend neutral mbi pjesën e
   ndërtuar. Kështu lirohet vendi që zinte ose kubi "urë" që mbante pas vetes.

Zgjedhja e vendosjes bëhet me radhë prioriteti (heap) dhe vlerësim dembel:
çdo kandidat hyn me kufirin e poshtëm ceil(Manhattan / 2) dhe BFS-ja e tij
bëhet vetëm kur ai kufi arrin në krye të radhës.
"""
import heapq
import random
import time
from collections import deque

import numpy as np
from scipy.spatial.distance import cdist

from src.algorithms.greedy import targets_by_type
from src.connectivity import FACE_STEPS, articulation_points, to_cells
from src.pathfinding import as_moves, bfs, next_positions, rebuild


def escapes(cell, occupied, need):
    """A mund të arrijë një kub nga `cell` të paktën `need` qeliza të ndryshme?

    BFS që ndalet herët. Nëse po, qeliza quhet e hapur (arrihet nga jashtë).
    """
    seen = {cell}
    queue = deque([cell])
    while queue:
        p = queue.popleft()
        for _, q in next_positions(p, occupied):
            if q not in seen:
                seen.add(q)
                if len(seen) >= need:
                    return True
                queue.append(q)
    return False


def _near(a, b, r):
    return abs(a[0] - b[0]) <= r and abs(a[1] - b[1]) <= r and abs(a[2] - b[2]) <= r


class _Builder:
    def __init__(self, data, escape_cells, radius, max_park, park_len, seed):
        self.types = [int(t) for t in data["init_types"]]
        self.pos = to_cells(data["init_pos"])
        self.n = len(self.pos)
        self.targets = targets_by_type(data)
        self.all_targets = set().union(*self.targets.values())
        self.escape_cells, self.radius = escape_cells, radius
        self.max_park, self.park_len = max_park, park_len
        self.rng = None if seed is None else random.Random(seed)
        self.moves = []
        self.parked = [0] * self.n
        self.sealing = {}            # vend -> a do të mbyllte diçka (kujtesë midis hapave)
        self.placements = self.parkings = self.refused = self.forced = 0

    def tie(self, c):
        """Kush fiton kur dy kandidatë kanë rrugë të barabartë: indeksi, ose rastësia (me seed)."""
        return c if self.rng is None else self.rng.random()

    def is_placed(self, c):
        return self.pos[c] in self.targets[self.types[c]]

    # ---------- roja kundër mbylljes ----------
    def seals(self, goal, origin, occupied, watch):
        """A do ta mbyllte ndonjë qelizë të vëzhguar vendosja e një kubi te `goal`?"""
        return self.count_sealed(goal, origin, occupied, watch, stop_at=1) > 0

    def count_sealed(self, goal, origin, occupied, watch, stop_at=None):
        """Sa qeliza të vëzhguara do të mbylleshin nga një kub i vendosur te `goal`."""
        before = occupied - {origin}
        after = before | {goal}
        count = 0
        for x in watch:
            if x == goal or x == origin or not _near(x, goal, self.radius):
                continue
            if escapes(x, before - {x}, self.escape_cells) and not escapes(x, after - {x}, self.escape_cells):
                count += 1
                if stop_at is not None and count >= stop_at:
                    break
        return count

    def forget_around(self, *cells):
        """Pas një lëvizjeje, përgjigjet e ruajtura pranë saj nuk vlejnë më."""
        r = self.radius + 2
        for x in [x for x in self.sealing if any(_near(x, q, r) for q in cells)]:
            del self.sealing[x]

    # ---------- zgjedhja e vendosjes ----------
    def best_placement(self, occupied, blocked, open_slots, watch):
        """(kub, vend, komanda) me rrugën më të shkurtër që nuk mbyll asgjë, ose None."""
        heap = []                    # (çelësi, 0 = i saktë / 1 = kufi, barazimi, kubi, vendi, komandat)
        for t, slots in open_slots.items():
            cubes = [c for c in range(self.n)
                     if self.types[c] == t and not blocked[c] and not self.is_placed(c)]
            if not cubes or not slots:
                continue
            nearest = cdist([self.pos[c] for c in cubes], sorted(slots), metric="cityblock").min(axis=1)
            for d, c in zip(nearest, cubes):
                heap.append((int(np.ceil(d / 2)), 1, self.tie(c), c, None, None))
        heapq.heapify(heap)

        while heap:
            key, estimate, tie, c, goal, cmds = heapq.heappop(heap)
            allowed = open_slots[self.types[c]] - {s for s, bad in self.sealing.items() if bad}
            if estimate:
                # BFS vetëm aq thellë sa duhet për t'u krahasuar me konkurrentin e radhës
                limit = max(heap[0][0], key + 4, 2 * key) if heap else None
                dist, parent, goal = bfs(self.pos[c], occupied - {self.pos[c]}, allowed, limit)
                if goal is not None:
                    cmds = rebuild(parent, goal)
                    heapq.heappush(heap, (len(cmds), 0, tie, c, goal, cmds))
                elif limit is not None and max(dist.values()) >= limit:
                    # BFS u ndal te kufiri (jo sepse mbaroi): provo më thellë më vonë
                    heapq.heappush(heap, (limit + 1, 1, tie, c, None, None))
                continue
            if goal not in self.sealing:
                self.sealing[goal] = self.seals(goal, self.pos[c], occupied, watch)
            if not self.sealing[goal]:
                return c, goal, cmds
            self.refused += 1
            heapq.heappush(heap, (key, 1, tie, c, None, None))            # kërko një vend tjetër
        return None

    def forced_placement(self, occupied, blocked, open_slots, watch, tries=8):
        """Kur çdo vendosje mbyll diçka: merr atë që mbyll më së paku (pastaj më të shkurtrën)."""
        options = []
        for c in range(self.n):
            slots = open_slots[self.types[c]]
            if blocked[c] or self.is_placed(c) or not slots:
                continue
            dist, parent, goal = bfs(self.pos[c], occupied - {self.pos[c]}, slots)
            if goal is not None:
                options.append((dist[goal], c, goal, parent))
        best = None
        for d, c, goal, parent in sorted(options, key=lambda o: o[:2])[:tries]:
            cost = (self.count_sealed(goal, self.pos[c], occupied, watch), d)
            if best is None or cost < best[0]:
                best = (cost, c, goal, rebuild(parent, goal))
        return None if best is None else best[1:]

    # ---------- parkimi ----------
    def best_parking(self, occupied, blocked, watch):
        placed = {self.pos[c] for c in range(self.n) if self.is_placed(c)}
        stuck = [c for c in range(self.n)
                 if not blocked[c] and not self.is_placed(c) and self.parked[c] < self.max_park]
        stuck.sort(key=lambda c: self.pos[c] not in self.all_targets)     # zaptuesit së pari
        for c in stuck:
            occ = occupied - {self.pos[c]}
            dist, parent, _ = bfs(self.pos[c], occ, None, self.park_len)
            spots = []
            for q, d in dist.items():
                if d == 0 or q in self.all_targets:
                    continue
                around = [(q[0] + a, q[1] + b, q[2] + e) for a, b, e in FACE_STEPS]
                # vend neutral: prek pjesën e ndërtuar dhe asnjë kub të pavendosur
                if any(x in placed for x in around) and not any(x in occ and x not in placed for x in around):
                    spots.append((d, q))
            for d, q in sorted(spots)[:6]:
                if not self.seals(q, self.pos[c], occupied, watch):
                    return c, q, rebuild(parent, q)
        return None

    def apply(self, c, goal, cmds):
        self.forget_around(self.pos[c], goal)
        self.pos[c] = goal
        self.moves += as_moves(c, cmds)


def lookahead(data, max_cmds, stats=None, escape_cells=40, radius=2, max_park=1, park_len=10, park_first=True, seed=None):
    """Kthen listën [kub, komandë, ...].

    escape_cells: sa qeliza duhet të arrijë BFS-ja që një vend të quhet i hapur
    radius:       sa larg vendosjes kontrollohen vendet e tjera për mbyllje
    max_park:     sa herë lejohet të parkohet i njëjti kub
    park_len:     gjatësia maksimale e një rruge parkimi
    seed:         None = barazimet zgjidhen sipas indeksit; numër = rastësisht (për rinisje)
    park_first:   kur ngec, provo së pari parkimin (True) apo vendosjen e detyruar (False)
    """
    b = _Builder(data, escape_cells, radius, max_park, park_len, seed)
    started = time.perf_counter()
    while True:
        occupied = set(b.pos)
        blocked = articulation_points(b.pos)
        open_slots = {t: cells - occupied for t, cells in b.targets.items()}
        squatters = {b.pos[c] for c in range(b.n)
                     if b.pos[c] in b.all_targets and not b.is_placed(c)}
        watch = set().union(*open_slots.values()) | squatters

        step = b.best_placement(occupied, blocked, open_slots, watch)
        if step is not None:
            b.placements += 1
        else:
            first, second = ("park", "force") if park_first else ("force", "park")
            for action in (first, second):
                if action == "park":
                    step = b.best_parking(occupied, blocked, watch)
                    if step is not None:
                        b.parked[step[0]] += 1
                        b.parkings += 1
                else:
                    step = b.forced_placement(occupied, blocked, open_slots, watch)
                    if step is not None:
                        b.forced += 1
                if step is not None:
                    break
            if step is None:
                break
        if len(b.moves) // 2 + len(step[2]) > max_cmds:
            break
        b.apply(*step)

    if stats is not None:
        blocked = articulation_points(b.pos)
        wrong = [c for c in range(b.n) if not b.is_placed(c)]
        stats.update(correct=b.n - len(wrong), cmds=len(b.moves) // 2,
                     placements=b.placements, parkings=b.parkings, refused=b.refused, forced=b.forced,
                     unplaced=len(wrong), unplaced_blocked=int(sum(blocked[c] for c in wrong)),
                     secs=time.perf_counter() - started)
    return b.moves