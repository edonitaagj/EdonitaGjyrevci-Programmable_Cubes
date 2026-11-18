"""Hybrid: rendi i çmontimit + lookahead + kërkim lokal me gërmim, me disa pikënisje.

Analiza e rezultateve të mëparshme tregoi se kubet që mbeten pa vend janë pothuajse
gjithmonë në brendësi të formës: vendet e tyre mbyllen nga kube të vendosur më herët,
dhe për t'i hapur sërish duhet të hiqen 9 deri në 15 kube. ILS-i heq më së shumti 2.
Ky algoritëm e sulmon problemin në tri mënyra:

1. RENDI I ÇMONTIMIT (parandalimi). Lëvizjet janë të kthyeshme, prandaj forma e
   synuar "çmontohet" virtualisht nga jashtë brenda: në çdo raund hiqen kubet që kanë
   rrugë daljeje dhe nuk e ndajnë strukturën. Raundi në të cilin hiqet një qelizë është
   SHTRESA e saj. Ndërtimi mbush së pari shtresat më të thella; brenda një shtrese
   përdoret rregulli i lookahead-it (vendi me më së paku hyrje së pari).
   Rendi i kundërt i një çmontimi të vlefshëm do të thotë që, po të mos kishte kube të
   tjerë rreth e rrotull, çdo vend do të kishte hyrje në çastin kur mbushet.

2. GËRMIMI (riparimi). Kërkimi lokal i ILS-it zgjerohet me një perturbim të ri: për një
   vend të mbyllur hiqen me radhë kubet që prekin zgavrën e tij, duke nisur nga shtresa
   më e jashtme, derisa një kub i tipit të duhur të mund të hyjë (deri në 4, 8, 14 ose
   24 kube). Pas gërmimit provohen dy mënyra rindërtimi: (a) lookahead-i sipas
   shtresave, (b) mbushja e vendit të thellë dhe kthimi i kubeve të gërmuara në vendet
   e tyre në rendin e kundërt. Ndryshimi pranohet vetëm nëse fitness-i rritet.

3. DISA PIKËNISJE (portofoli). Asnjë rend nuk është më i miri për çdo formë: ISS është
   i hollë dhe del më mirë me rendin e lookahead-it, JWST dhe Enterprise kanë brendësi
   të thella dhe dalin më mirë me rendin e shtresave. Pikënisjet alternohen midis dy
   rendeve; pas dy të parave, barazimet zgjidhen rastësisht (si te GRASP-i).
   Mbahet zgjidhja me fitness-in më të mirë.

Ky skedar nuk ndryshon asgjë te algoritmet e tjerë: trashëgon gjendjen e ndërtimit
nga iterated_local_search.py dhe përdor bërthamën (Surface, Tarjan) siç është.
"""
import random
import time

import numpy as np

from src.algorithms.iterated_local_search import _Resumable
from src.connectivity import FACE_STEPS, articulation_points, to_cells
from src.pathfinding import Surface, rebuild

FAR = 10 ** 6                                    # qeliza "larg" ku zhvendosen kubet e hequr virtualisht


def _near(a, b, r):
    return abs(a[0] - b[0]) <= r and abs(a[1] - b[1]) <= r and abs(a[2] - b[2]) <= r


# ---------------------------------------------------------------- 1. rendi i çmontimit
def peel_layers(target_cells):
    """Çmontimi virtual i formës së synuar. Kthen {qelizë: shtresa}; 1 = më e jashtmja.

    Në çdo raund: (a) gjenden qelizat e arritshme nga jashtë për një kub që lëviz në
    sipërfaqe; (b) shënohen kubet që nuk janë pika artikulimi dhe kanë një lëvizje drejt
    asaj zone; (c) hiqen me radhë, duke kontrolluar sërish që struktura mbetet e lidhur.
    Kompleksiteti: O(R * V) kontrolle lidhshmërie, ku R është numri i raundeve.
    """
    alive = set(target_cells)
    surface = Surface(target_cells)
    layer = {}
    rnd = 0
    while alive:
        rnd += 1
        cells = np.array(sorted(alive))
        lo, hi = cells.min(axis=0), cells.max(axis=0)
        seeds = set()
        for x, y, z in alive:                        # qelizat menjëherë jashtë kubeve skajorë
            for axis, v in enumerate((x, y, z)):
                for edge, step in ((lo[axis], -1), (hi[axis], 1)):
                    if v == edge:
                        q = [x, y, z]
                        q[axis] += step
                        seeds.add(tuple(q))
        outside = surface.flood(seeds - surface.occupied)

        current = sorted(alive)
        blocked = articulation_points(current)
        exits = []
        for c, is_bridge in zip(current, blocked):
            if is_bridge:
                continue
            with surface.modified(removed=(c,)):
                if any(q in outside for _, q in surface.moves(c)):
                    exits.append(c)
        removed = 0
        for c in exits:                               # vetëm ata që kishin dalje në fillim të raundit
            current = sorted(alive)
            if len(current) > 2 and articulation_points(current)[current.index(c)]:
                continue
            layer[c] = rnd
            alive.discard(c)
            surface.move_cube(c, (FAR + len(layer), FAR, FAR))
            removed += 1
        if removed == 0:                              # s'ka më dalje: pjesa e mbetur është bërthama
            for c in alive:
                layer[c] = rnd
            break
    return layer


# ---------------------------------------------------------------- gjendja e ndërtimit
class _HybridBuilder(_Resumable):
    def __init__(self, data, max_cmds, seed, layer, order):
        super().__init__(data, max_cmds, seed, "tight", "local")
        self.layer = layer
        self.mode = order                             # "layer" ose "tight"
        self.slot_type = {x: t for t, cells in self.targets.items() for x in cells}
        self.dug = []                                 # (kub, qeliza e tij) të hequr nga gërmimi i fundit

    def tight_placement(self, occupied, blocked, open_slots, open_cells, squatters):
        """Me order="tight" është lookahead-i i pastër. Me "layer" mbush së pari shtresën
        më të thellë, dhe brenda saj vendin me më së paku hyrje. Pjesa tjetër është e
        njëjtë me lookahead.py (roja kundër mbylljes, 3 kubet më të afërt)."""
        if self.mode == "tight":
            return super().tight_placement(occupied, blocked, open_slots, open_cells, squatters)
        s = self.surface
        first_step = {}
        for c in range(self.n):
            if blocked[c] or self.is_placed(c):
                continue
            with s.modified(removed=(self.pos[c],)):
                for _, q in s.moves(self.pos[c]):
                    first_step.setdefault(q, []).append(c)
        order = sorted(((-self.layer[x], len(s.moves(x)), self.tie(i)), x)
                       for i, x in enumerate(sorted(open_cells)) if not self.sealing.get(x))
        for _, x in order:
            t = self.slot_type[x]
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

    # ------------------------------------------------------------ 2. gërmimi
    def reachable_cube(self, x):
        """A ka një kub të lirë të tipit të duhur që mund të arrijë te x?"""
        t = self.slot_type[x]
        s = self.surface
        blocked = articulation_points(self.pos)
        for c in range(self.n):
            if self.types[c] != t or self.is_placed(c) or blocked[c]:
                continue
            with s.modified(removed=(self.pos[c],)):
                _, _, goal = s.bfs(self.pos[c], {x}, 60)
            if goal is not None:
                return True
        return False

    def park(self, c, avoid):
        """Zhvendos kubin c në një vend neutral jashtë `avoid`. Kthen True nëse u zhvendos."""
        s = self.surface
        origin = self.pos[c]
        placed = {self.pos[i] for i in range(self.n) if self.is_placed(i)}
        with s.modified(removed=(origin,)):
            dist, parent, _ = s.bfs(origin, None, 14)
        occupied = s.occupied - {origin}
        spots = []
        for q, d in dist.items():
            if d == 0 or q in self.all_targets or q in avoid:
                continue
            around = [(q[0] + i, q[1] + j, q[2] + k) for i, j, k in FACE_STEPS]
            # vend neutral: prek pjesën e ndërtuar dhe asnjë kub të pavendosur
            if any(p in placed and p != origin for p in around) and \
                    not any(p in occupied and p not in placed for p in around):
                spots.append((d, q))
        if not spots:
            return False
        _, q = min(spots)
        self.dug.append((c, origin))
        self.apply(c, q, rebuild(parent, q))
        return True

    def dig(self, x, limit):
        """Heq deri në `limit` kube të vendosur rreth zgavrës së x, nga shtresa më e jashtme,
        derisa një kub i tipit të duhur të arrijë te x. Kthen sa kube u hoqën."""
        s = self.surface
        self.dug = []
        while len(self.dug) < limit:
            if self.reachable_cube(x):
                break
            cavity = set(s.bfs(x, None, 30)[0])            # ku mund të lëvizë një kub i vendosur te x
            blocked = articulation_points(self.pos)
            candidates = []
            for c, p in enumerate(self.pos):
                if self.is_placed(c) and not blocked[c] and any(_near(p, q, 1) for q in cavity):
                    distance = abs(p[0] - x[0]) + abs(p[1] - x[1]) + abs(p[2] - x[2])
                    candidates.append((self.layer.get(p, 0), -distance, c))
            avoid = cavity | {(x[0] + a, x[1] + b, x[2] + e)
                              for a in range(-2, 3) for b in range(-2, 3) for e in range(-2, 3)}
            for _, _, c in sorted(candidates):
                if self.park(c, avoid):
                    break
            else:
                break                                       # asnjë kub s'mund të largohet më
        return len(self.dug)

    def refill(self, x):
        """Mbush x me kubin më të afërt të tipit të duhur, pastaj ktheji kubet e gërmuara
        në vendet e tyre, në rendin e kundërt të heqjes."""
        s = self.surface
        blocked = articulation_points(self.pos)
        best = None
        for c in range(self.n):
            if self.types[c] != self.slot_type[x] or self.is_placed(c) or blocked[c]:
                continue
            with s.modified(removed=(self.pos[c],)):
                _, parent, goal = s.bfs(self.pos[c], {x}, None if best is None else len(best[1]) - 2)
            if goal is not None:
                path = rebuild(parent, x)
                if best is None or len(path) < len(best[1]):
                    best = (c, path)
        if best is not None:
            self.apply(best[0], x, best[1])
        for c, origin in reversed(self.dug):
            if origin in s.occupied or articulation_points(self.pos)[c]:
                continue
            with s.modified(removed=(self.pos[c],)):
                _, parent, goal = s.bfs(self.pos[c], {origin})
            if goal is not None:
                self.apply(c, origin, rebuild(parent, origin))


def _improve(b, rng, rounds, doors, digs, out_of_time, log=None):
    """Kërkimi lokal: për çdo vend të pambushur provohen me radhë perturbimet
    derë(1..doors), gërmim(k) dhe gërmim(k) me kthim, për çdo k në `digs`.
    E para që e rrit fitness-in pranohet; të tjerat kthehen prapa. Kthen (prova, të pranuara)."""
    best = b.score()
    trials = accepted = 0
    plan = [("derë", k) for k in range(1, doors + 1)] + \
           [(kind, k) for k in digs for kind in ("gërmim", "gërmim+kthim")]
    for _ in range(rounds):
        improved = False
        placed_cells = {b.pos[c] for c in range(b.n) if b.is_placed(c)}
        unfilled = sorted(b.all_targets - placed_cells)
        rng.shuffle(unfilled)
        for x in unfilled:
            if out_of_time():
                break
            if any(b.pos[c] == x and b.is_placed(c) for c in range(b.n)):
                continue                                    # u mbush gjatë një riparimi të mëparshëm
            for kind, strength in plan:
                trials += 1
                b.begin()
                if kind == "derë":
                    opened = sum(b.open_door(x, rng) for _ in range(strength))
                else:
                    opened = b.dig(x, strength)
                    if opened and kind == "gërmim+kthim":
                        b.refill(x)
                if opened:
                    b.parked = [0] * b.n                    # riparimi mund të parkojë sërish çdo kub
                    b.build()
                if opened and b.score() > best + 1e-12:
                    best = b.score()
                    b.commit()
                    accepted += 1
                    improved = True
                    if log:
                        log(f"      {kind} {strength}: {b.correct()} kube, {len(b.moves) // 2} komanda")
                    break
                b.rollback()
        if not improved or out_of_time():
            break
    return trials, accepted


# ---------------------------------------------------------------- 3. portofoli
def hybrid(data, max_cmds, stats=None, seed=None, iterations=4, time_limit=None,
           rounds=8, doors=2, digs=(4, 8, 14, 24), verbose=False):
    """Kthen listën [kub, komandë, ...] të zgjidhjes më të mirë.

    seed:        numri bazë për rastësinë (None = 0); i njëjti seed jep të njëjtin rezultat
    iterations:  sa pikënisje; çiftet përdorin rendin e shtresave, tekët rendin e lookahead-it.
                 Dy të parat janë pa rastësi; nga e treta barazimet zgjidhen rastësisht.
    time_limit:  sekonda për gjithë algoritmin; None = pa kufi
    rounds:      sa kalime të kërkimit lokal për çdo pikënisje
    doors, digs: forcat e perturbimeve (sa kube hiqen)
    verbose:     shkruan rezultatin e çdo pikënisjeje
    """
    started = time.perf_counter()
    base = 0 if seed is None else seed

    def out_of_time():
        return time_limit is not None and time.perf_counter() - started > time_limit

    layer = peel_layers(to_cells(data["target_pos"]))
    best = None
    log = []
    for it in range(iterations):
        if it > 0 and out_of_time():
            break
        order = "layer" if it % 2 == 0 else "tight"
        b = _HybridBuilder(data, max_cmds, seed=None if it < 2 else base * 1000 + it, layer=layer, order=order)
        b.build()
        built = (b.correct(), len(b.moves) // 2)
        trials, accepted = _improve(b, random.Random(base * 1000 + it), rounds, doors, digs, out_of_time,
                                    log=print if verbose == "all" else None)
        score = b.score()
        is_best = best is None or score > best[0] + 1e-12
        if is_best:
            best = (score, list(b.moves), list(b.pos), it, b)
        log.append({"iteration": it, "order": order, "built_correct": built[0], "built_cmds": built[1],
                    "correct": b.correct(), "cmds": len(b.moves) // 2, "trials": trials, "accepted": accepted,
                    "best": is_best})
        if verbose:
            print(f"  pikënisja {it} ({'shtresat' if order == 'layer' else 'lookahead'}): "
                  f"ndërtimi {built[0]} kube / {built[1]} komanda -> pas kërkimit {b.correct()} kube / "
                  f"{len(b.moves) // 2} komanda ({accepted} nga {trials} prova)"
                  + ("  <- më e mira deri tani" if is_best else ""), flush=True)

    _, moves, positions, best_it, bb = best
    if stats is not None:
        blocked = articulation_points(positions)
        wrong = [c for c in range(bb.n) if positions[c] not in bb.targets[bb.types[c]]]
        stats.update(correct=bb.n - len(wrong), cmds=len(moves) // 2,
                     iterations=len(log), best_iteration=best_it, log=log, layers=max(layer.values()),
                     unplaced=len(wrong), unplaced_blocked=int(sum(blocked[c] for c in wrong)),
                     positions=positions, secs=time.perf_counter() - started)
    return moves