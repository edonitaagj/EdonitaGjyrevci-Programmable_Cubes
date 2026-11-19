"""BRKGA mbi rendin e ndërtimit (Biased Random-Key Genetic Algorithm).

Pse ky algoritëm. Hybrid-i e ndërton formën duke mbushur vendet në një renditje të
caktuar (shtresat më të thella së pari). Analiza tregoi se kubet që mbeten pa vend
mbeten sepse renditja i mbylli; ILS-i dhe gërmimi e riparojnë këtë vetëm lokalisht.
Pyetja natyrale: a ka një RENDITJE më të mirë? Ka n! renditje, prandaj ajo kërkohet
me algoritëm gjenetik, ndërsa vetë ndërtimi mbetet ai i hybrid-it.

Kodimi (random keys). Një individ është një vektor numrash në [0,1), një për çdo
qelizë të formës së synuar. Gjeni g(x) e shtyn qelizën x më vonë në renditje:

        prioriteti(x) = shtresa(x) - SPREAD * g(x)      (vlera më e lartë mbushet më parë)

Me g = 0 kudo përftohet saktësisht rendi i shtresave të hybrid-it, prandaj individi 0
i popullatës fillestare është pikënisja e njohur. SPREAD kufizon sa larg mund të shkojë
një qelizë nga shtresa e saj. Me prioritet të barabartë, vendi me më pak hyrje mbushet
i pari (si te hybrid-i).

Dekoderi. Çdo vektor ndërtohet nga _HybridBuilder me këto prioritete. Rezultati është
gjithmonë një varg komandash i vlefshëm. Vlerësimi = 0.9*C/n - 0.1*L/Lmax, si te ESA.
I njëjti vektor jep gjithmonë të njëjtën zgjidhje.

Evolucioni (Gonçalves & Resende, 2011), për çdo brez:
  - ELITA (pe): individët më të mirë kalojnë të pandryshuar.
  - MUTANTËT (pm): individë krejt të rinj, të rastësishëm (ruajnë larminë).
  - Pjesa tjetër: bashkim i një prindi nga elita me një prind nga të tjerët; çdo gjen
    merret nga prindi elitë me probabilitet RHO > 0.5 ("i anuar").

Pas evolucionit, individi më i mirë kalon në kërkimin lokal të hybrid-it (derë/gërmim),
që riparon kubet e fundit.

KURRË MË KEQ SE HYBRID-I: nëse jepet `baseline` (zgjidhja e ruajtur e hybrid-it,
results/<problemi>/hybrid.json), në fund kthehet më e mira nga të dyja. Pra BRKGA
vetëm mund ta përmirësojë rezultatin ekzistues.

Kosto: një vlerësim është një ndërtim i plotë (ISS ~2 s, JWST ~40 s, Enterprise disa
minuta), prandaj vlerësimet e një brezi ekzekutohen paralelisht (`workers`). Për JWST
dhe Enterprise duhet Kaggle.
"""
import multiprocessing as mp
import random
import time

from src.algorithms.hybrid import _HybridBuilder, _improve, peel_layers
from src.connectivity import articulation_points, to_cells
from src.evaluation.fitness import count_correct
from src.simulator import Simulator

_CTX = {}                                         # të dhënat e përbashkëta për proceset punëtore


def _init(data, max_cmds, layer, cells, spread):
    _CTX.update(data=data, max_cmds=max_cmds, layer=layer, cells=cells, spread=spread)


def _builder(genes):
    """Dekoderi: ndërton zgjidhjen që i përgjigjet një vektori gjenesh."""
    c = _CTX
    priority = {x: c["layer"][x] - c["spread"] * g for x, g in zip(c["cells"], genes)}
    b = _HybridBuilder(c["data"], c["max_cmds"], None, priority, "layer")
    b.build()
    return b


def _evaluate(genes):
    b = _builder(genes)
    return b.score(), b.correct(), len(b.moves) // 2


def _next_generation(ranked, rng, n_genes, pe, pm, rho):
    """ranked = [(score, genes, correct, cmds)] nga më i miri. Kthen (elita, gjenet e individëve të rinj)."""
    size = len(ranked)
    n_elite = max(1, int(round(pe * size)))
    n_mutants = max(1, int(round(pm * size)))
    elite, rest = ranked[:n_elite], ranked[n_elite:] or ranked[:n_elite]
    children = [[rng.random() for _ in range(n_genes)] for _ in range(n_mutants)]
    while n_elite + len(children) < size:
        a, b = rng.choice(elite)[1], rng.choice(rest)[1]
        children.append([x if rng.random() < rho else y for x, y in zip(a, b)])
    return elite, children


def _score_of(moves, data, max_cmds):
    """(score, kube të sakta, pozicionet) për një zgjidhje të gatshme, me simulatorin zyrtar."""
    sim = Simulator(data["init_pos"])
    legal = sim.run(moves)
    correct = count_correct(sim.positions, data["init_types"], data["target_pos"], data["target_types"])
    n = len(data["init_types"])
    return 0.9 * correct / n - 0.1 * legal / max_cmds, correct, to_cells(sim.positions)


def brkga(data, max_cmds, stats=None, seed=None, population=12, generations=10, time_limit=None,
          elite=0.2, mutants=0.15, rho=0.7, spread=2.0, workers=1, polish=True, polish_time=None,
          baseline=None, verbose=False):
    """Kthen listën [kub, komandë, ...] të zgjidhjes më të mirë.

    population, generations: madhësia e popullatës dhe numri i brezave
    time_limit:   sekonda për evolucionin (kontrollohet pas çdo brezi); None = pa kufi
    elite, mutants, rho: pjesa e elitës, e mutantëve dhe anësia e bashkimit (vlerat standarde)
    spread:       sa shtresa mund ta zhvendosë një gjen një qelizë në renditje
    workers:      sa procese për vlerësimin paralel (1 = pa multiprocessing)
    polish:       kërkimi lokal i hybrid-it mbi individin më të mirë
    polish_time:  sekonda për kërkimin lokal (None = pa kufi)
    baseline:     zgjidhje ekzistuese [kub, komandë, ...]; kthehet ajo nëse është më e mirë
    """
    started = time.perf_counter()
    rng = random.Random(0 if seed is None else seed)
    layer = peel_layers(to_cells(data["target_pos"]))
    cells = sorted(layer)
    n_genes = len(cells)
    init = (data, max_cmds, layer, cells, spread)
    _init(*init)                                   # edhe në procesin kryesor (për rindërtimin e fundit)

    pool = None
    if workers > 1:
        # Linux/Kaggle: "fork" (i shpejtë); Windows nuk e ka, prandaj përdoret "spawn"
        method = "fork" if "fork" in mp.get_all_start_methods() else "spawn"
        pool = mp.get_context(method).Pool(workers, initializer=_init, initargs=init)
    evaluate = (lambda batch: pool.map(_evaluate, batch, chunksize=1)) if pool else \
               (lambda batch: [_evaluate(g) for g in batch])

    def out_of_time():
        return time_limit is not None and time.perf_counter() - started > time_limit

    history = []                                   # (brezi, score më i mirë, mesatarja, kube, komanda)
    best_gen = 0
    try:
        batch = [[0.0] * n_genes] + [[rng.random() for _ in range(n_genes)] for _ in range(population - 1)]
        ranked = []                                # (score, genes, correct, cmds), më i miri i pari
        for gen in range(generations):
            results = evaluate(batch)
            ranked = sorted(ranked + [(s, g, c, l) for g, (s, c, l) in zip(batch, results)],
                            key=lambda r: -r[0])[:population]
            if gen > 0 and ranked[0][0] > history[-1][1] + 1e-12:
                best_gen = gen
            mean = sum(r[0] for r in ranked) / len(ranked)
            history.append((gen, ranked[0][0], mean, ranked[0][2], ranked[0][3]))
            if verbose:
                print(f"  brezi {gen}: më i miri {ranked[0][2]} kube / {ranked[0][3]} komanda "
                      f"(score {ranked[0][0]:.5f}, mesatarja {mean:.5f}) | "
                      f"{time.perf_counter() - started:.0f} s", flush=True)
            if gen == generations - 1 or out_of_time():
                break
            kept, batch = _next_generation(ranked, rng, n_genes, elite, mutants, rho)
            ranked = list(kept)
    finally:
        if pool:
            pool.close()
            pool.join()

    best = ranked[0]
    b = _builder(best[1])                          # rindërtim i individit më të mirë
    assert (b.correct(), len(b.moves) // 2) == (best[2], best[3]), "dekoderi nuk është i përcaktuar"
    built = (b.correct(), len(b.moves) // 2)
    trials = accepted = 0
    if polish and built[0] < b.n:
        polish_started = time.perf_counter()
        trials, accepted = _improve(
            b, random.Random(rng.random()), rounds=8, doors=2, digs=(4, 8, 14, 24),
            out_of_time=lambda: polish_time is not None and time.perf_counter() - polish_started > polish_time)
        if verbose:
            print(f"  kërkimi lokal: {built[0]} -> {b.correct()} kube, {built[1]} -> {len(b.moves) // 2} "
                  f"komanda ({accepted} nga {trials} prova)", flush=True)

    moves, positions, correct, source = list(b.moves), list(b.pos), b.correct(), "brkga"
    if baseline:
        base_score, base_correct, base_pos = _score_of(baseline, data, max_cmds)
        if verbose:
            print(f"  krahasimi: brkga {correct} kube / {len(moves) // 2} komanda (score {b.score():.5f}) "
                  f"| baseline {base_correct} kube / {len(baseline) // 2} komanda (score {base_score:.5f})",
                  flush=True)
        if base_score > b.score() + 1e-12:
            moves, positions, correct, source = list(baseline), base_pos, base_correct, "baseline"

    if stats is not None:
        blocked = articulation_points(positions)
        types = data["init_types"]
        targets = {}
        for p, t in zip(to_cells(data["target_pos"]), data["target_types"]):
            targets.setdefault(int(t), set()).add(p)
        wrong = [c for c in range(len(positions)) if positions[c] not in targets[int(types[c])]]
        stats.update(correct=correct, cmds=len(moves) // 2, iterations=len(history),
                     best_iteration=best_gen, history=history, built_correct=built[0], built_cmds=built[1],
                     polish_trials=trials, polish_accepted=accepted, source=source,
                     unplaced=len(wrong), unplaced_blocked=int(sum(blocked[c] for c in wrong)),
                     positions=positions, secs=time.perf_counter() - started)
    return moves