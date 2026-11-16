"""Iterated Local Search (ILS): prish një pjesë të zgjidhjes dhe rindërtoje.

Lookahead nuk e prek kurrë një kub pasi e ka vendosur. Prandaj, kur një vend i
synuar mbetet i mbyllur pas kubeve të vendosur, ai nuk mund ta mbushë më.
ILS e nis nga zgjidhja e lookahead-it dhe përsërit tre hapa:

  1. PERTURBIMI ("hap një derë"): zgjedh një vend të pambushur dhe largon 1 ose
     më shumë kube të vendosur pranë tij, duke i parkuar aty afër.
  2. KËRKIMI LOKAL (riparimi): vazhdon ndërtimin me rregullat e lookahead-it,
     derisa të mos ketë më hapa të mundshëm.
  3. PRANIMI: nëse fitness-i u përmirësua, gjendja e re mbahet; përndryshe
     gjithçka kthehet saktësisht si ishte para perturbimit.

Zgjidhja është gjithmonë një varg komandash i vlefshëm: perturbimi dhe riparimi
janë lëvizje të vërteta që shtohen në fund, dhe kthimi prapa thjesht i heq ato.
Kështu çdo provë kushton vetëm punën lokale, jo një ndërtim nga fillimi.

Forca e perturbimit rritet (1, 2, ... kube) kur dera me një kub nuk mjafton.
Kërkimi ndalet kur një kalim i plotë nëpër vendet e pambushura s'jep përmirësim.

Ky skedar nuk ndryshon asgjë te lookahead.py: e trashëgon gjendjen e tij të
ndërtimit dhe i shton vetëm ditarin për kthim prapa.
"""
import random
import time

from src.algorithms.lookahead import _Builder
from src.connectivity import FACE_STEPS, articulation_points
from src.pathfinding import rebuild


class _Resumable(_Builder):
    """Gjendja e ndërtimit të lookahead-it, me mundësi vazhdimi dhe kthimi prapa."""

    def __init__(self, data, max_cmds, seed, order, guard):
        super().__init__(data, radius=2, max_park=1, park_len=10, seed=seed)
        self.guard, self.order, self.max_cmds = guard, order, max_cmds
        self.journal = None                    # kub -> pozicioni para provës

    # ---------- ndërtimi (i njëjti cikël si te funksioni lookahead) ----------
    def build(self):
        while True:
            occupied = set(self.pos)
            blocked = articulation_points(self.pos)
            open_slots = {t: cells - occupied for t, cells in self.targets.items()}
            squatters = {self.pos[c] for c in range(self.n)
                         if self.pos[c] in self.all_targets and not self.is_placed(c)}
            self.survey()
            open_cells = set().union(*open_slots.values())
            if self.guard == "exact" or self.order == "tight":
                open_cells &= self.outside

            choose = self.tight_placement if self.order == "tight" else self.best_placement
            step = choose(occupied, blocked, open_slots, open_cells, squatters)
            if step is not None:
                self.placements += 1
            else:
                step = self.best_parking(occupied, blocked, open_cells, squatters)
                if step is not None:
                    self.parked[step[0]] += 1
                    self.parkings += 1
                else:
                    step = self.forced_placement(occupied, blocked, open_slots, open_cells, squatters)
                    if step is None:
                        return
                    self.forced += 1
            if len(self.moves) // 2 + len(step[2]) > self.max_cmds:
                return
            self.apply(*step)

    def apply(self, c, goal, cmds):
        if self.journal is not None:
            self.journal.setdefault(c, self.pos[c])
        super().apply(c, goal, cmds)

    # ---------- vlerësimi ----------
    def correct(self):
        return sum(self.is_placed(c) for c in range(self.n))

    def score(self):
        """Pjesa e fitness-it që ndryshon: më e lartë = më mirë (0.9 * C/Cmax - 0.1 * L/Lmax)."""
        return 0.9 * self.correct() / self.n - 0.1 * (len(self.moves) // 2) / self.max_cmds

    # ---------- prova dhe kthimi prapa ----------
    def begin(self):
        self.journal = {}
        self._saved = (len(self.moves), list(self.parked),
                       self.placements, self.parkings, self.refused, self.forced)

    def commit(self):
        self.journal = None

    def rollback(self):
        """Kthen kubet, komandat dhe numëruesit saktësisht si ishin te begin()."""
        journal, self.journal = self.journal, None
        now = [self.pos[c] for c in journal]
        occupied = self.surface.occupied
        occupied.difference_update(now)              # së pari hiqen të gjithë, pastaj kthehen:
        occupied.update(journal.values())            # kështu s'prishet gjë kur dy kube kanë ndërruar vende
        for c, old in journal.items():
            self.pos[c] = old
        touched = now + list(journal.values())
        memo = self.surface._memo                    # kujtesa e lëvizjeve rreth qelizave të prekura
        for x, y, z in touched:
            for a in range(x - 2, x + 3):
                for b in range(y - 2, y + 3):
                    for c in range(z - 2, z + 3):
                        memo.pop((a, b, c), None)
        self.forget_around(*touched)
        length, self.parked, self.placements, self.parkings, self.refused, self.forced = self._saved
        del self.moves[length:]

    # ---------- perturbimi ----------
    def open_door(self, x, rng):
        """Largon një kub të vendosur pranë vendit `x`. Kthen True nëse u largua ndonjë.

        Parapëlqehen kubet heqja e të cilëve e bën `x` të arritshëm.
        """
        blocked = articulation_points(self.pos)
        cube_at = {p: c for c, p in enumerate(self.pos)}
        placed = {self.pos[c] for c in range(self.n) if self.is_placed(c)}
        s = self.surface
        candidates = []
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for e in (-1, 0, 1):
                    c = cube_at.get((x[0] + a, x[1] + b, x[2] + e))
                    if c is None or blocked[c] or not self.is_placed(c):
                        continue
                    with s.modified(removed=(self.pos[c], x)):
                        opens = s.escapes(x, self.escape_cells)
                    touches = abs(a) + abs(b) + abs(e) == 1
                    candidates.append((not opens, not touches, rng.random(), c))
        for _, _, _, c in sorted(candidates):
            origin = self.pos[c]
            with s.modified(removed=(origin,)):
                dist, parent, _ = s.bfs(origin, None, self.park_len)
            occ = s.occupied - {origin}
            spots = []
            for q, d in dist.items():
                if d == 0 or q in self.all_targets or max(abs(q[0] - x[0]), abs(q[1] - x[1]), abs(q[2] - x[2])) <= 2:
                    continue                          # jo mbi target dhe jo para derës
                around = [(q[0] + i, q[1] + j, q[2] + k) for i, j, k in FACE_STEPS]
                if any(p in placed and p != origin for p in around) and not any(p in occ and p not in placed for p in around):
                    spots.append((d, q))
            if spots:
                d, q = min(spots)
                self.apply(c, q, rebuild(parent, q))
                return True
        return False


def iterated_local_search(data, max_cmds, stats=None, seed=None, rounds=3, max_strength=2,
                          time_limit=None, order="tight", guard="local", reset_parking=True):
    """Kthen listën [kub, komandë, ...].

    seed:         None = sjellje e përcaktuar; numër = zgjedhje të rastësishme të përsëritshme
    rounds:       sa kalime të plota nëpër vendet e pambushura (ndalet më herët pa përmirësim)
    max_strength: sa kube më së shumti largohen në një perturbim
    time_limit:   sekonda; None = pa kufi
    order, guard: parametrat e lookahead-it për ndërtimin dhe riparimin
    """
    started = time.perf_counter()
    rng = random.Random(0 if seed is None else seed)
    b = _Resumable(data, max_cmds, seed, order, guard)
    b.build()                                          # zgjidhja fillestare = lookahead
    start_correct, start_cmds = b.correct(), len(b.moves) // 2
    best = b.score()
    trials = accepted = 0
    history = [(0, start_correct, start_cmds)]         # (prova, kube të sakta, komanda) pas çdo pranimi

    def out_of_time():
        return time_limit is not None and time.perf_counter() - started > time_limit

    for _ in range(rounds):
        improved = False
        placed_cells = {b.pos[c] for c in range(b.n) if b.is_placed(c)}
        unfilled = sorted(b.all_targets - placed_cells)
        rng.shuffle(unfilled)
        for x in unfilled:
            if out_of_time():
                break
            if any(b.pos[c] == x and b.is_placed(c) for c in range(b.n)):
                continue                               # u mbush gjatë një riparimi të mëparshëm
            for strength in range(1, max_strength + 1):
                trials += 1
                b.begin()
                opened = 0
                for _ in range(strength):
                    opened += b.open_door(x, rng)
                if opened:
                    if reset_parking:
                        b.parked = [0] * b.n           # riparimi mund të parkojë sërish çdo kub
                    b.build()
                if opened and b.score() > best + 1e-12:
                    best = b.score()
                    b.commit()
                    accepted += 1
                    improved = True
                    history.append((trials, b.correct(), len(b.moves) // 2))
                    break
                b.rollback()
        if not improved or out_of_time():
            break

    if stats is not None:
        blocked = articulation_points(b.pos)
        wrong = [c for c in range(b.n) if not b.is_placed(c)]
        stats.update(correct=b.n - len(wrong), cmds=len(b.moves) // 2,
                     start_correct=start_correct, start_cmds=start_cmds,
                     trials=trials, accepted=accepted, history=history,
                     unplaced=len(wrong), unplaced_blocked=int(sum(blocked[c] for c in wrong)),
                     positions=list(b.pos), secs=time.perf_counter() - started)
    return b.moves