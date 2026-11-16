"""Greedy me shikim përpara (lookahead).

Greedy i thjeshtë ngec sepse çdo vendosje e bën pa menduar për pasojat.
Ky algoritëm para çdo vendosjeje shikon një hap përpara, me katër rregulla:

1. VENDI MË I NGUSHTË SË PARI (order="tight"). Vendet e hapura renditen sipas
   numrit të mënyrave për të hyrë në to dhe mbushet së pari ai me më së paku
   hyrje, para se t'i mbyllet edhe e fundit. Është heuristika "më i kufizuari
   i pari" e njohur nga problemet me kufizime. Kubi për atë vend gjendet me BFS
   nga vendi (lëvizjet janë të kthyeshme). Alternativa order="near" zgjedh, si
   greedy, çiftin (kub, vend) me rrugën më të shkurtër.

2. ROJA KUNDËR MBYLLJES. Një vendosje refuzohet nëse do të "mbyllte" një vend
   tjetër të synuar ende të zbrazët, d.m.th. nëse pas saj asnjë kub s'do të mund
   të hynte më aty. Meqë çdo lëvizje ka të kundërtën e vet, "a mund të hyhet në
   qelizën x" është e njëjta pyetje me "a mund të dalë një kub nga x".
   E njëjta mbrojtje u jepet kubeve që rrinë mbi një vend të tipit TJETËR
   ("zaptues"): nuk lejohet të murosen brenda, sepse duhet të largohen më vonë.
   Ka dy variante: guard="local" (BFS i shkurtër rreth vendosjes) dhe
   guard="exact" (a arrihet vërtet pjesa e jashtme e strukturës). Në matje
   varianti lokal doli më i mirë, prandaj është i paracaktuar.

3. PARKIMI. Kur asnjë vendosje s'është e mundur, një kub i lëvizshëm që s'ka ku
   të shkojë (së pari zaptuesit) zhvendoset në një vend neutral mbi pjesën e
   ndërtuar. Kështu lirohet vendi që zinte ose kubi "urë" që mbante pas vetes.

4. VENDOSJA E DETYRUAR. Kur as parkimi s'është i mundur, kryhet vendosja që
   mbyll më së paku vende të tjera.

Të gjitha BFS-të kalojnë nëpër klasën Surface, që i mban mend lëvizjet e
llogaritura dhe i fshin vetëm rreth kubit që sapo lëvizi.
"""
import heapq
import random
import time

import numpy as np
from scipy.spatial.distance import cdist

from src.algorithms.greedy import targets_by_type
from src.connectivity import FACE_STEPS, articulation_points, to_cells
from src.pathfinding import Surface, as_moves, rebuild


def _near(a, b, r):
    return abs(a[0] - b[0]) <= r and abs(a[1] - b[1]) <= r and abs(a[2] - b[2]) <= r


class _Builder:
    def __init__(self, data, radius, max_park, park_len, seed):
        self.types = [int(t) for t in data["init_types"]]
        self.pos = to_cells(data["init_pos"])
        self.n = len(self.pos)
        self.targets = targets_by_type(data)
        self.all_targets = set().union(*self.targets.values())
        self.radius = radius
        self.reach_len = 40
        self.guard, self.escape_cells = "local", 40
        self.max_park, self.park_len = max_park, park_len
        self.rng = None if seed is None else random.Random(seed)
        self.surface = Surface(self.pos)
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
    def survey(self):
        """Një herë për hap: cilat qeliza të lira arrihen nga jashtë strukturës."""
        cells = np.array(self.pos)
        self.lo, self.hi = cells.min(axis=0).tolist(), cells.max(axis=0).tolist()
        occ = self.surface.occupied
        seeds = set()
        for x, y, z in self.pos:                       # qelizat menjëherë jashtë kubeve skajorë
            for axis, v in enumerate((x, y, z)):
                for edge, step in ((self.lo[axis], -1), (self.hi[axis], 1)):
                    if v == edge:
                        q = [x, y, z]
                        q[axis] += step
                        seeds.add(tuple(q))
        self.outside = self.surface.flood(seeds - occ)
        self.exits = {}                                # zaptues -> a ka dalje tani

    def has_exit(self, cube_cell, cut=()):
        """A mund të dalë kubi në `cube_cell` drejt pjesës së hapur?"""
        with self.surface.modified(removed=(cube_cell,)):
            return any(q in self.outside and q not in cut for _, q in self.surface.moves(cube_cell))

    def seals(self, goal, origin, open_cells, squatters):
        return self.count_sealed(goal, origin, open_cells, squatters, stop_at=1) > 0

    def count_sealed(self, goal, origin, open_cells, squatters, stop_at=None):
        if self.guard == "local":
            return self.count_sealed_local(goal, origin, open_cells, squatters, stop_at)
        return self.count_sealed_exact(goal, origin, open_cells, squatters, stop_at)

    def count_sealed_local(self, goal, origin, open_cells, squatters, stop_at=None):
        """Roja lokale (e përafërt): një qelizë pranë `goal` quhet e hapur nëse një kub
        nga ajo arrin të paktën `escape_cells` qeliza të tjera. E lirë, por mund të
        mashtrohet nga zgavra të mëdha të mbyllura."""
        s, need = self.surface, self.escape_cells
        count = 0
        for x in list(open_cells) + list(squatters):
            if x == goal or x == origin or not _near(x, goal, self.radius):
                continue
            with s.modified(removed=(origin, x)):
                open_before = s.escapes(x, need)
            if not open_before:
                continue
            with s.modified(removed=(origin, x), added=(goal,)):
                open_after = s.escapes(x, need)
            if not open_after:
                count += 1
                if stop_at is not None and count >= stop_at:
                    break
        return count

    def count_sealed_exact(self, goal, origin, open_cells, squatters, stop_at=None):
        """Sa vende të hapura (ose zaptues) do të mbylleshin nga një kub i vendosur te `goal`.

        Vendosja mund të presë rrugë vetëm pranë vetes, prandaj mjafton të kontrollohen
        qelizat e hapura në rrezen 2 rreth `goal`: nëse ndonjëra s'e arrin më pjesën e
        jashtme, gjithë zona që ajo arrin është mbyllur.
        """
        s = self.surface
        cut, safe = set(), set()
        gx, gy, gz = goal
        with s.modified(removed=(origin,), added=(goal,)):
            for a in range(gx - 2, gx + 3):
                for b in range(gy - 2, gy + 3):
                    for c in range(gz - 2, gz + 3):
                        cell = (a, b, c)
                        if cell == goal or cell not in self.outside or cell in safe or cell in cut:
                            continue
                        ok, seen = s.reaches_outside(cell, self.lo, self.hi, safe)
                        (safe if ok else cut).update(seen)
            count = len(cut & open_cells)
            if stop_at is not None and count >= stop_at:
                return count
            for x in squatters:
                if x == origin or not _near(x, goal, 3):
                    continue
                if x not in self.exits:
                    self.exits[x] = self.has_exit(x)
                if self.exits[x] and not self.has_exit(x, cut):
                    count += 1
        return count

    def forget_around(self, *cells):
        """Pas një lëvizjeje, përgjigjet e ruajtura pranë saj nuk vlejnë më."""
        r = self.radius + 2
        for x in [x for x in self.sealing if any(_near(x, q, r) for q in cells)]:
            del self.sealing[x]

    # ---------- zgjedhja e vendosjes ----------
    def best_placement(self, occupied, blocked, open_slots, open_cells, squatters):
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
        banned = {s for s, bad in self.sealing.items() if bad}
        allowed_by_type = {t: slots - banned for t, slots in open_slots.items()}

        while heap:
            key, estimate, tie, c, goal, cmds = heapq.heappop(heap)
            allowed = allowed_by_type[self.types[c]]
            if estimate:
                # BFS vetëm aq thellë sa duhet për t'u krahasuar me konkurrentin e radhës
                limit = max(heap[0][0], key + 4, 2 * key) if heap else None
                with self.surface.modified(removed=(self.pos[c],)):
                    dist, parent, goal = self.surface.bfs(self.pos[c], allowed, limit)
                if goal is not None:
                    cmds = rebuild(parent, goal)
                    heapq.heappush(heap, (len(cmds), 0, tie, c, goal, cmds))
                elif limit is not None and max(dist.values()) >= limit:
                    # BFS u ndal te kufiri (jo sepse mbaroi): provo më thellë më vonë
                    heapq.heappush(heap, (limit + 1, 1, tie, c, None, None))
                continue
            if goal not in self.sealing:
                self.sealing[goal] = self.seals(goal, self.pos[c], open_cells, squatters)
            if not self.sealing[goal]:
                return c, goal, cmds
            self.refused += 1
            allowed_by_type[self.types[c]].discard(goal)
            heapq.heappush(heap, (key, 1, tie, c, None, None))            # kërko një vend tjetër
        return None

    def tight_placement(self, occupied, blocked, open_slots, open_cells, squatters):
        """Vendi më i ngushtë së pari (heuristika "më i kufizuari i pari").

        Vendet e hapura renditen sipas numrit të mënyrave për të hyrë në to; ai me më
        së paku hyrje mbushet i pari, para se t'i mbyllet edhe hyrja e fundit. Kubi
        gjendet me BFS nga VENDI (lëvizjet janë të kthyeshme), pastaj rruga e tij
        vërtetohet me BFS nga kubi.
        """
        s = self.surface
        first_step = {}                                # qelizë -> kubet që e arrijnë me një lëvizje
        for c in range(self.n):
            if blocked[c] or self.is_placed(c):
                continue
            with s.modified(removed=(self.pos[c],)):
                for _, q in s.moves(self.pos[c]):
                    first_step.setdefault(q, []).append(c)
        slot_type = {x: t for t, slots in open_slots.items() for x in slots}
        order = sorted((len(s.moves(x)), self.tie(i), x) for i, x in enumerate(sorted(open_cells))
                       if not self.sealing.get(x))
        for _, _, x in order:
            t = slot_type[x]
            dist, _, _ = s.bfs(x, None, self.reach_len)
            cubes = sorted({(d, c) for q, d in dist.items() for c in first_step.get(q, ()) if self.types[c] == t})
            for d, c in cubes[:3]:
                with s.modified(removed=(self.pos[c],)):
                    _, parent, goal = s.bfs(self.pos[c], {x}, d + 5)
                if goal is None:
                    continue
                if x not in self.sealing:
                    self.sealing[x] = self.seals(x, self.pos[c], open_cells, squatters)
                if self.sealing[x]:
                    self.refused += 1
                    break
                return c, x, rebuild(parent, x)
        return None

    def forced_placement(self, occupied, blocked, open_slots, open_cells, squatters, tries=8):
        """Kur çdo vendosje mbyll diçka: merr atë që mbyll më së paku (pastaj më të shkurtrën)."""
        options = []
        for c in range(self.n):
            slots = open_slots[self.types[c]]
            if blocked[c] or self.is_placed(c) or not slots:
                continue
            with self.surface.modified(removed=(self.pos[c],)):
                dist, parent, goal = self.surface.bfs(self.pos[c], slots)
            if goal is not None:
                options.append((dist[goal], c, goal, parent))
        best = None
        for d, c, goal, parent in sorted(options, key=lambda o: o[:2])[:tries]:
            cost = (self.count_sealed(goal, self.pos[c], open_cells, squatters), d)
            if best is None or cost < best[0]:
                best = (cost, c, goal, rebuild(parent, goal))
        return None if best is None else best[1:]

    # ---------- parkimi ----------
    def best_parking(self, occupied, blocked, open_cells, squatters):
        placed = {self.pos[c] for c in range(self.n) if self.is_placed(c)}
        stuck = [c for c in range(self.n)
                 if not blocked[c] and not self.is_placed(c) and self.parked[c] < self.max_park]
        stuck.sort(key=lambda c: self.pos[c] not in self.all_targets)     # zaptuesit së pari
        for c in stuck:
            occ = occupied - {self.pos[c]}
            with self.surface.modified(removed=(self.pos[c],)):
                dist, parent, _ = self.surface.bfs(self.pos[c], None, self.park_len)
            spots = []
            for q, d in dist.items():
                if d == 0 or q in self.all_targets:
                    continue
                around = [(q[0] + a, q[1] + b, q[2] + e) for a, b, e in FACE_STEPS]
                # vend neutral: prek pjesën e ndërtuar dhe asnjë kub të pavendosur
                if any(x in placed for x in around) and not any(x in occ and x not in placed for x in around):
                    spots.append((d, q))
            for d, q in sorted(spots)[:6]:
                if not self.seals(q, self.pos[c], open_cells, squatters):
                    return c, q, rebuild(parent, q)
        return None

    def apply(self, c, goal, cmds):
        self.forget_around(self.pos[c], goal)
        self.surface.move_cube(self.pos[c], goal)
        self.pos[c] = goal
        self.moves += as_moves(c, cmds)


def lookahead(data, max_cmds, stats=None, radius=2, max_park=1, park_len=10, park_first=True, seed=None, order="tight", reach_len=40, guard="local", escape_cells=40):
    """Kthen listën [kub, komandë, ...].

    order:        "tight" = vendi më i ngushtë së pari; "near" = rruga më e shkurtër së pari
    guard:        "local" ose "exact" (shih më lart)
    escape_cells: për rojën lokale, sa qeliza duhet të arrihen që një vend të quhet i hapur
    radius:       sa larg vendosjes shikon roja lokale
    reach_len:    sa larg një vendi kërkohet kub për ta mbushur
    max_park:     sa herë lejohet të parkohet i njëjti kub
    park_len:     gjatësia maksimale e një rruge parkimi
    seed:         None = barazimet zgjidhen sipas indeksit; numër = rastësisht (për rinisje)
    park_first:   kur ngec, provo së pari parkimin (True) apo vendosjen e detyruar (False)
    """
    b = _Builder(data, radius, max_park, park_len, seed)
    b.reach_len = reach_len
    b.guard, b.escape_cells = guard, escape_cells
    started = time.perf_counter()
    while True:
        occupied = set(b.pos)
        blocked = articulation_points(b.pos)
        open_slots = {t: cells - occupied for t, cells in b.targets.items()}
        squatters = {b.pos[c] for c in range(b.n)
                     if b.pos[c] in b.all_targets and not b.is_placed(c)}
        b.survey()
        open_cells = set().union(*open_slots.values())
        if guard == "exact" or order == "tight":
            open_cells &= b.outside

        choose = b.tight_placement if order == "tight" else b.best_placement
        step = choose(occupied, blocked, open_slots, open_cells, squatters)
        if step is not None:
            b.placements += 1
        else:
            first, second = ("park", "force") if park_first else ("force", "park")
            for action in (first, second):
                if action == "park":
                    step = b.best_parking(occupied, blocked, open_cells, squatters)
                    if step is not None:
                        b.parked[step[0]] += 1
                        b.parkings += 1
                else:
                    step = b.forced_placement(occupied, blocked, open_slots, open_cells, squatters)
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
                     positions=list(b.pos), secs=time.perf_counter() - started)
    return b.moves