"""Tuneli me kosto minimale: LNS (Large Neighborhood Search) për vendet e mbyllura thellë.

Problemi. Pas hybrid-it/BRKGA-s mbeten disa vende bosh thellë brenda formës. Gërmimi i
hybrid-it heq kube RRETH zgavrës sipas shtresave, pa ditur cili prej tyre hap rrugë, dhe
shpesh dështon edhe pas 24 kubesh. Provat treguan se kjo familje kërkimesh ndalet në një
tavan (JWST: 635 kube me tri metoda të ndryshme).

Ideja. Gjej rrugën nga jashtë deri te vendi bosh që kërkon të hiqen SA MË PAK KUBE:

  * graf: qelizat ku mund të jetë kubi që lëviz; brinjët: lëvizjet e pivotimit të ESA-s
    (rregullat merren nga CubeMoveset.py përmes pathfinding._move_table);
  * kosto e një brinje = sa qeliza që DUHET të jenë të lira (përfshirë destinacionin)
    janë sot të zëna, pra sa kube duhen hequr që lëvizja të lejohet (0, 1, 2, ...);
  * qelizat-mbështetje që lëvizja i kërkon të zëna duhet të jenë të zëna sot;
  * Dijkstra nga vendi bosh drejt çdo qelize "jashtë" (lëvizjet janë të kthyeshme, prandaj
    rruga nga jashtë brenda është e njëjta e kthyer).

Rezultati është TUNELI: bashkësia minimale (sipas kësaj kostoje) e kubeve që e bllokojnë.

LNS (shkatërro -> riparo), si te ILS-i me kthim prapa:
  1. SHKATËRRO: kubet e tunelit parkohen jashtë, nga jashtë brenda (vetëm ata që nuk e
     ndajnë strukturën; të tjerët provohen sërish pas çdo heqjeje).
  2. RIPARO: një kub i lirë i tipit të duhur hyn te vendi bosh; kubet e tunelit kthehen
     në vendet e tyre në rendin e kundërt (hybrid.refill); pastaj ndërtimi vazhdon me
     rregullat e hybrid-it për çdo gjë që mbeti.
  3. PRANO vetëm nëse fitness-i rritet; përndryshe gjithçka kthehet saktësisht si ishte.

ZINXHIRI. Pas mbushjes së vendit, kubi i fundit i tunelit shpesh nuk kthehet dot (kubi i
ri ia zë hapësirën e rrotullimit), pra vrima zhvendoset një qelizë më afër sipërfaqes.
Procedura përsëritet mbi vrimën e re, derisa ajo të mbushet. Pranohet vetëm rezultati
përfundimtar, nëse fitness-i rritet.

PROVAT E RASTËSISHME. Në "xhepa" (vende fqinje që bllokojnë njëri-tjetrin) zinxhiri i
përcaktuar sillet gjithmonë në të njëjtin rreth. Prandaj për çdo vend bosh provohen edhe
`attempts` zinxhirë me vendime të rastësishme: tunel alternativ me të njëjtën kosto, kub
tjetër për mbushje, renditje tjetër e vrimave. (JWST: 640 -> 643 në 10 s.)

TUNELI I BURIMIT. Ndonjëherë vendi bosh është i hapur, por kubi i lirë i tipit të duhur
është vetë i mbyllur brenda strukturës. Atëherë hapet tuneli i tij drejt jashtë, kubi
shkon te vendi bosh dhe kubet e tunelit kthehen. (Enterprise: 1470 -> 1472.)

Zinxhiri i plotë: BRKGA (renditja) -> hybrid (vendet afër sipërfaqes) -> tuneli (vendet e
thella). Ky skedar nis nga zgjidhja më e mirë e ruajtur dhe nuk e ul kurrë rezultatin.
"""
import heapq
import random
import time

from src.algorithms.hybrid import _HybridBuilder, peel_layers
from src.connectivity import articulation_points, to_cells
from src.pathfinding import _move_table, rebuild
from src.simulator import Simulator


def resume(data, max_cmds, layer, moves):
    """Ndërtues hybrid-i në gjendjen që lë zgjidhja `moves` (pa ndryshuar asnjë komandë)."""
    b = _HybridBuilder(data, max_cmds, None, layer, "layer")
    sim = Simulator(data["init_pos"])
    i = 0
    while i < len(moves):
        c, cmds = moves[i], []
        while i < len(moves) and moves[i] == c:
            if not sim.step(c, moves[i + 1]):
                raise ValueError("zgjidhja ka komanda të pavlefshme")
            cmds.append(moves[i + 1])
            i += 2
        b.apply(c, tuple(int(v) for v in sim.pos_of(c)), cmds)
    assert b.moves == list(moves)
    return b


def find_tunnel(occupied, x, outside, max_cost=40, margin=3, frozen=(), rng=None):
    """Dijkstra nga x drejt pjesës së jashtme; kosto = kube që duhen hequr.

    occupied: qelizat e zëna (pa kubin që lëviz); outside: qelizat e arritshme nga jashtë.
    frozen:   qeliza që NUK lejohet të lirohen (p.sh. vendet që zinxhiri sapo i mbushi).
    rng:      nëse jepet, barazimet zgjidhen rastësisht (tunele alternative me të njëjtën kosto).
    Kthen (kosto, lista e qelizave të zëna për t'u liruar, nga jashtë brenda) ose None.
    """
    xs = [p[0] for p in occupied]
    ys = [p[1] for p in occupied]
    zs = [p[2] for p in occupied]
    lo = (min(xs) - margin, min(ys) - margin, min(zs) - margin)
    hi = (max(xs) + margin, max(ys) + margin, max(zs) + margin)
    table = _move_table()
    best = {x: 0}
    parent = {}
    heap = [(0, 0, x)]
    tick = 0
    while heap:
        cost, _, p = heapq.heappop(heap)
        if cost > best.get(p, 1 << 30):
            continue
        if p != x and p in outside:
            cells = []                                   # qelizat për t'u liruar, nga brenda jashtë
            q = p
            while q in parent:
                q, removed = parent[q]
                cells.extend(removed)
            seen, order = set(), []
            for c in reversed(cells):                    # nga jashtë brenda, pa përsëritje
                if c not in seen:
                    seen.add(c)
                    order.append(c)
            return cost, order
        px, py, pz = p
        for options in table:
            for full, free, (dx, dy, dz) in options:
                if any((px + a, py + b, pz + c) not in occupied for a, b, c in full):
                    continue
                blocked = tuple((px + a, py + b, pz + c) for a, b, c in free
                                if (px + a, py + b, pz + c) in occupied)
                if frozen and any(c in frozen for c in blocked):
                    continue
                q = (px + dx, py + dy, pz + dz)
                if not all(lo[i] <= q[i] <= hi[i] for i in range(3)):
                    continue
                nc = cost + len(blocked)
                if nc <= max_cost and nc < best.get(q, 1 << 30):
                    best[q] = nc
                    parent[q] = (p, blocked)
                    tick += 1
                    heapq.heappush(heap, (nc, rng.random() if rng else tick, q))
    return None


def excavate(b, cells, x, depth=2, frozen=()):
    """Parkon kubet në `cells` (nga jashtë brenda). Kthen (sa u hoqën, sa mbetën); b.dug i mban mend.

    Nëse një kub i tunelit nuk lëviz dot (edhe ai është i bllokuar), gjendet NËN-TUNELI i tij
    me të njëjtin Dijkstra dhe hapet së pari (rekursivisht, deri në `depth` nivele).
    """
    if depth == 2:
        b.dug = []
    cube_at = {p: c for c, p in enumerate(b.pos)}
    todo = [cube_at[p] for p in cells if p in cube_at]
    avoid = set(cells) | {x} | {(x[0] + a, x[1] + e, x[2] + f)
                                for a in range(-2, 3) for e in range(-2, 3) for f in range(-2, 3)}
    progress = True
    while todo and progress:
        progress = False
        blocked = articulation_points(b.pos)
        for c in list(todo):
            if blocked[c]:
                continue
            if b.park(c, avoid):
                todo.remove(c)
                progress = True
                break                                    # struktura ndryshoi: rillogarit urat
        if not progress and depth > 0:                   # asnjë s'lëviz: hap nën-tunelin e të parit
            for c in todo:
                p = b.pos[c]
                b.survey()
                with b.surface.modified(removed=(p,)):
                    sub = find_tunnel(b.surface.occupied, p, b.outside, 6,
                                      frozen=set(frozen) | {x} | set(cells))
                if sub and sub[1]:
                    before = len(b.dug)
                    excavate(b, sub[1], p, depth - 1, frozen=set(frozen) | set(cells))
                    if len(b.dug) > before:
                        progress = True
                        break
    return len(b.dug), len(todo)


def refill(b, x, rng=None):
    """Mbush x dhe pastaj ktheji kubet e tunelit në vendet e tyre, në rendin e kundërt.

    Ndryshe nga hybrid.refill, x mbushet me një kub të lirë që NUK është nga tuneli:
    përndryshe kubi i tunelit (shpesh më i afërti) futet te x dhe menjëherë del prej
    andej për t'u kthyer në vendin e vet, dhe asgjë nuk ndryshon. Vetëm nëse s'ka kub
    tjetër, përdoret një kub i tunelit (dhe ai nuk kthehet më).
    """
    s = b.surface
    dug = dict(b.dug)
    blocked = articulation_points(b.pos)
    best = None
    for c in range(b.n):
        if b.types[c] != b.slot_type[x] or b.is_placed(c) or blocked[c]:
            continue
        with s.modified(removed=(b.pos[c],)):
            _, parent, goal = s.bfs(b.pos[c], {x}, None if best is None else len(best[2]) + 4)
        if goal is None:
            continue
        path = rebuild(parent, x)
        key = (c in dug, len(path) + (rng.randint(0, 4) if rng else 0))   # jashtë tunelit së pari
        if best is None or key < best[0]:
            best = (key, c, path)
    if best is None:
        best = _free_trapped_source(b, x, rng)
    if best is None:
        return False
    _, used, path = best
    b.apply(used, x, path)
    for c, origin in reversed(b.dug):
        if c == used or origin in s.occupied or articulation_points(b.pos)[c]:
            continue
        with s.modified(removed=(b.pos[c],)):
            _, parent, goal = s.bfs(b.pos[c], {origin})
        if goal is not None:
            b.apply(c, origin, rebuild(parent, origin))
    return True


def _free_trapped_source(b, x, rng=None, max_cost=12):
    """TUNELI I BURIMIT. Kur asnjë kub i lirë i tipit të duhur nuk arrin te x, shpesh kubi i
    lirë është vetë i mbyllur brenda strukturës. Për secilin kub të tillë gjendet tuneli i tij
    drejt jashtë (i njëjti Dijkstra), kubet e tunelit parkohen (shtohen te b.dug, që të
    kthehen më pas), dhe provohet sërish rruga drejt x. Kthen (çelës, kubi, rruga) ose None."""
    s = b.surface
    sources = [c for c in range(b.n) if b.types[c] == b.slot_type[x] and not b.is_placed(c)]
    if rng:
        rng.shuffle(sources)
    for c in sources:
        p = b.pos[c]
        b.survey()
        with s.modified(removed=(p,)):
            found = find_tunnel(s.occupied, p, b.outside, max_cost, frozen={x}, rng=rng)
        if not found or not found[1]:
            continue
        excavate(b, found[1], p, depth=1)                # shton te b.dug: kthehen pas mbushjes
        if articulation_points(b.pos)[c]:
            continue
        with s.modified(removed=(b.pos[c],)):
            _, parent, goal = s.bfs(b.pos[c], {x}, None)
        if goal is not None:
            return (True, 0), c, rebuild(parent, x)
    return None


def _open_and_fill(b, x, max_cost, frozen=(), rng=None):
    """Një hap: hap tunelin te x, mbush x, kthe kubet e tunelit.

    Kthen (u bë ndryshim?, vrimat e reja) ku vrimat e reja janë vendet e kubeve të tunelit
    që nuk u kthyen dot (zakonisht një, ngjitur me x, pra një qelizë më afër sipërfaqes).
    """
    s = b.surface
    b.survey()
    found = find_tunnel(s.occupied, x, b.outside, max_cost, frozen=frozen, rng=rng)
    if found is None:
        return False, []
    _, cells = found
    if x in s.occupied:                                  # një kub i tipit të gabuar e zë vendin
        cells = cells + [x]
    removed, left = excavate(b, cells, x)
    if left and not b.reachable_cube(x):
        return removed > 0, []
    dug = list(b.dug)
    if not refill(b, x, rng):
        return removed > 0, []
    # vrimë = vend i synuar që mbeti bosh (kubet e tunelit që s'ishin në vend të synuar nuk lënë vrimë)
    holes = [o for c, o in dug if b.pos[c] != o and o not in s.occupied and o in b.all_targets]
    return True, holes


def _try_slot(b, x, max_cost, max_chain=15, rng=None):
    """ZINXHIRI I TUNELEVE. Pas mbushjes së x, kubi i fundit i tunelit shpesh nuk kthehet dot
    sepse kubi i ri ia zë hapësirën e rrotullimit: vrima zhvendoset një qelizë më jashtë.
    Hapi përsëritet mbi vrimën e re derisa ajo të mbushet (ose të arrihet `max_chain`).
    Vendet që zinxhiri i ka mbushur janë "të ngrira": tuneli i ri nuk lejohet të kalojë
    nëpër to, përndryshe dy vrima fqinje do të ndërronin vend pa fund.
    Një hap kushton ~10-25 komanda, kurse një kub vlen qindra, prandaj zinxhiri ia vlen.
    Kthen True nëse u bë ndonjë ndryshim (pranimi vendoset nga thirrësi)."""
    changed, holes = _open_and_fill(b, x, max_cost, rng=rng)
    seen = {x}
    steps = 0
    while changed and holes and steps < max_chain:
        h = rng.choice(holes) if rng else holes[0]
        if h in seen:
            break
        seen.add(h)
        steps += 1
        more, new_holes = _open_and_fill(b, h, max_cost, frozen=seen - {h}, rng=rng)
        if not more:
            break
        holes = new_holes + [o for o in holes if o != h]
    return changed


def tunnel_lns(data, max_cmds, stats=None, seed=None, start=None, time_limit=1800, rounds=5,
               costs=(6, 12, 20, 30, 40), attempts=150, verbose=False):
    """Kthen listën [kub, komandë, ...]; kurrë më keq se `start`.

    start:      zgjidhja fillestare (p.sh. nga results/<problemi>/brkga.json ose hybrid.json)
    time_limit: sekonda gjithsej; None = pa kufi
    rounds:     sa kalime nëpër vendet bosh (ndalet më herët pa përmirësim)
    costs:      kufijtë e kostos së tunelit që provohen me radhë (sa kube lejohen të hiqen)
    attempts:   sa prova SHTESË me vendime të rastësishme për çdo vend bosh (tunel alternativ me
                të njëjtën kosto, kub tjetër për mbushje, renditje tjetër e vrimave). 0 = vetëm
                prova e përcaktuar. Ndihmon te "xhepat", ku zinxhiri i përcaktuar sillet në rreth.
    """
    if not start:
        raise ValueError("tunnel_lns ka nevojë për një zgjidhje fillestare (start)")
    started = time.perf_counter()
    rng = random.Random(0 if seed is None else seed)
    layer = peel_layers(to_cells(data["target_pos"]))
    b = resume(data, max_cmds, layer, list(start))
    start_correct, start_cmds = b.correct(), len(b.moves) // 2
    best = b.score()
    trials = accepted = 0

    def out_of_time():
        return time_limit is not None and time.perf_counter() - started > time_limit

    for rnd in range(rounds):
        improved = False
        placed = {b.pos[c] for c in range(b.n) if b.is_placed(c)}
        unfilled = sorted(b.all_targets - placed)
        rng.shuffle(unfilled)
        for x in unfilled:
            if out_of_time():
                break
            if any(b.pos[c] == x and b.is_placed(c) for c in range(b.n)):
                continue
            plans = [(limit, None) for limit in costs] + \
                    [(rng.choice(costs), random.Random(rng.random())) for _ in range(attempts)]
            for limit, r in plans:
                if out_of_time():
                    break
                trials += 1
                b.begin()
                changed = _try_slot(b, x, limit, max_chain=15 if r is None else r.randint(10, 30), rng=r)
                if changed:
                    b.parked = [0] * b.n
                    b.build()
                if changed and b.score() > best + 1e-12:
                    best = b.score()
                    b.commit()
                    accepted += 1
                    improved = True
                    if verbose:
                        print(f"  tuneli (kufiri {limit}{', i rastësishëm' if r else ''}): {b.correct()} kube, {len(b.moves) // 2} komanda "
                              f"| {time.perf_counter() - started:.0f} s", flush=True)
                    break
                b.rollback()
        if verbose:
            print(f"  kalimi {rnd + 1}: {b.correct()} kube, {len(b.moves) // 2} komanda "
                  f"({accepted} nga {trials} prova u pranuan)", flush=True)
        if not improved or out_of_time():
            break

    if stats is not None:
        blocked = articulation_points(b.pos)
        wrong = [c for c in range(b.n) if not b.is_placed(c)]
        stats.update(correct=b.correct(), cmds=len(b.moves) // 2, start_correct=start_correct,
                     start_cmds=start_cmds, trials=trials, accepted=accepted, unplaced=len(wrong),
                     unplaced_blocked=int(sum(blocked[c] for c in wrong)),
                     positions=list(b.pos), secs=time.perf_counter() - started)
    return b.moves