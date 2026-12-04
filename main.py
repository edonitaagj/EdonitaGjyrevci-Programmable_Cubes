"""Ekzekuton një algoritëm mbi një ose më shumë probleme dhe ruan rezultatin.

Përdorimi (nga rrënja e projektit):
    python main.py greedy ISS
    python main.py lookahead all
    python main.py lookahead ISS --seeds 20
    python main.py ils all
    python main.py hybrid all
    python main.py brkga ISS --population 16 --generations 40 --workers 2
    python main.py tunnel all
    python main.py tunnel JWST --start hybrid --best-of 10 --seeds 5
"""
import argparse
import json
import os
import time

from src.chromosome import compact, to_chromosome
from src.config import PROBLEM_NAMES, get_setup, results_dir
from src.data_loader import load_problem, load_udp, official_fitness
from src.evaluation.fitness import count_correct, fitness_value
from src.simulator import Simulator


def get_algorithm(name):
    if name == "greedy":
        from src.algorithms.greedy import greedy
        return greedy
    if name == "lookahead":
        from src.algorithms.lookahead import lookahead
        return lookahead
    if name == "ils":
        from src.algorithms.iterated_local_search import iterated_local_search
        return iterated_local_search
    if name == "hybrid":
        from src.algorithms.hybrid import hybrid
        return hybrid
    if name == "brkga":
        from src.algorithms.brkga import brkga
        return brkga
    if name == "tunnel":
        from src.algorithms.tunnel_lns import tunnel_lns
        return tunnel_lns
    raise SystemExit(f"Algoritëm i panjohur: {name}")


def run(algorithm, problem, seeds=0, options=None):
    data, setup = load_problem(problem), get_setup(problem)
    solve = get_algorithm(algorithm)
    if options:
        base_solve = solve
        solve = lambda *a, **k: base_solve(*a, **options, **k)
    started = time.perf_counter()
    stats = {}
    moves = solve(data, setup["max_cmds"], stats=stats)
    best_seed = None
    # Rinisje me barazime të rastësishme: mbahet zgjidhja me fitness-in më të mirë
    for seed in range(1, seeds + 1):           # seed 0 = ekzekutimi i parë, mos e përsërit
        st = {}
        candidate = solve(data, setup["max_cmds"], stats=st, seed=seed)
        better = (fitness_value(st["correct"], st["cmds"], setup)
                  < fitness_value(stats["correct"], stats["cmds"], setup))
        print(f"  seed {seed}: {st['correct']} kube, {st['cmds']} komanda" + ("  <- më i miri deri tani" if better else ""))
        if better:
            moves, stats, best_seed = candidate, st, seed
    secs = time.perf_counter() - started
    moves = compact(moves, data["init_pos"])

    # Verifikimi me kodin zyrtar të ESA-s
    sim = Simulator(data["init_pos"])
    legal = sim.run(moves)
    correct = count_correct(sim.positions, data["init_types"], data["target_pos"], data["target_types"])
    cmds = len(moves) // 2
    ours = fitness_value(correct, cmds, setup)
    official = official_fitness(load_udp(problem), to_chromosome(moves, setup["max_cmds"]), data["init_pos"])
    assert legal == cmds, "ka komanda të pavlefshme"
    assert abs(ours - official) < 1e-9, "fitness-i ynë nuk përputhet me zyrtarin"

    out = os.path.join(results_dir(problem), algorithm + ".json")
    if stats.get("source") == "baseline":
        print(f"{problem:10s} {algorithm}: asnjë kandidat nuk e kaloi zgjidhjen e ruajtur (fitness {official:.4f}); "
              f"{os.path.relpath(out)} nuk u ndryshua")
        return
    if os.path.exists(out):
        with open(out) as f:
            previous = json.load(f)["fitness"]
        if previous < official - 1e-12:                        # më negativ = më mirë
            print(f"{problem:10s} {algorithm}: fitness {official:.4f} | {correct}/{setup['num_cubes']} kube | "
                  f"{cmds} komanda -> më i dobët se rezultati i ruajtur ({previous:.4f}), nuk u mbishkrua")
            return
    with open(out, "w") as f:
        json.dump({"problem": problem, "algorithm": algorithm, "fitness": official,
                   "correct": correct, "num_cubes": setup["num_cubes"], "cmds": cmds,
                   "seconds": round(secs, 2), "seed": best_seed, "moves": moves}, f)
    print(f"{problem:10s} {algorithm}: fitness {official:.4f} | "
          f"{correct}/{setup['num_cubes']} kube të sakta | {cmds} komanda | {secs:.1f} s"
          + (f" | {stats['unplaced_blocked']} nga {stats['unplaced']} të pavendosurit janë 'ura'"
             if "unplaced" in stats else "")
          + (f" | nisi nga {stats['start_correct']} kube / {stats['start_cmds']} komanda, "
             f"{stats['accepted']} nga {stats['trials']} prova u pranuan"
             if "trials" in stats else "")
          + (f" | zgjidhja vjen nga {stats['source']}" if "source" in stats else "")
          + (f" | më e mira nga përsëritja {stats['best_iteration']} nga {stats['iterations']}"
             if "iterations" in stats else ""))
    print(f"           ruajtur te {os.path.relpath(out)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("algorithm")
    ap.add_argument("problem", help="ISS, JWST, Enterprise ose all")
    ap.add_argument("--seeds", type=int, default=0,
                    help="sa rinisje të rastësishme të provohen (vetëm për algoritmet që pranojnë seed)")
    ap.add_argument("--iterations", type=int, help="hybrid: sa pikënisje")
    ap.add_argument("--time", type=float, help="hybrid/brkga/tunnel: kufiri i kohës në sekonda për një problem")
    ap.add_argument("--population", type=int, help="brkga: madhësia e popullatës")
    ap.add_argument("--generations", type=int, help="brkga: numri i brezave")
    ap.add_argument("--workers", type=int, help="brkga: sa procese paralele")
    ap.add_argument("--polish-time", type=float, help="brkga: sekonda për kërkimin lokal në fund")
    ap.add_argument("--finish-tunnel", type=int, help="brkga: plotëso çdo kandidat me tunel (best-of = kaq)")
    ap.add_argument("--polish-top", type=int, help="brkga: mbi sa ndërtime të ndryshme bëhet kërkimi lokal")
    ap.add_argument("--attempts", type=int, help="tunnel: sa prova të rastësishme për çdo vend bosh")
    ap.add_argument("--best-of", type=int, help="tunnel: zgjidh më të lirën nga kaq prova të suksesshme")
    ap.add_argument("--start", help="tunnel: nis nga ky rezultat i ruajtur (p.sh. hybrid, brkga); "
                                    "parazgjedhje: më i miri")
    ap.add_argument("--seed", type=int, help="brkga/tunnel: seed i rastësisë (ekzekutim i ri, i ndryshëm)")
    ap.add_argument("--no-baseline", action="store_true",
                    help="brkga: mos e krahaso me results/<problemi>/hybrid.json")
    args = ap.parse_args()
    options = {}
    if args.algorithm == "hybrid":
        options["verbose"] = True
        for key, value in (("iterations", args.iterations), ("time_limit", args.time)):
            if value is not None:
                options[key] = value
    if args.seed is not None:
        if args.seeds:
            raise SystemExit("përdor ose --seed ose --seeds, jo të dyja")
        options["seed"] = args.seed
    if args.algorithm == "tunnel":
        options["verbose"] = True
        if args.time is not None:
            options["time_limit"] = args.time
        if args.attempts is not None:
            options["attempts"] = args.attempts
        if args.best_of is not None:
            options["best_of"] = args.best_of
    if args.algorithm == "brkga":
        options["verbose"] = True
        for key, value in (("population", args.population), ("generations", args.generations),
                           ("time_limit", args.time), ("workers", args.workers),
                           ("polish_time", args.polish_time), ("polish_top", args.polish_top),
                           ("finish_tunnel", args.finish_tunnel)):
            if value is not None:
                options[key] = value
    for p in (PROBLEM_NAMES if args.problem == "all" else [args.problem]):
        opts = dict(options)
        if args.algorithm in ("brkga", "tunnel") and not args.no_baseline:
            # brkga: krahasohet me zgjidhjen më të mirë të ruajtur (nuk bie kurrë nën të).
            # tunnel: NIS nga zgjidhja më e mirë e ruajtur dhe vetëm e përmirëson.
            best = None
            names = ("hybrid", "brkga", "tunnel")
            if args.algorithm == "tunnel" and args.start:
                names = (args.start,)
            for name in names:
                saved = os.path.join(results_dir(p), name + ".json")
                if os.path.exists(saved):
                    with open(saved) as f:
                        old = json.load(f)
                    if best is None or old["fitness"] < best[0]["fitness"]:     # më negativ = më mirë
                        best = (old, saved)
            if best is not None:
                opts["baseline" if args.algorithm == "brkga" else "start"] = best[0]["moves"]
                print(f"{p}: {'krahasohet me' if args.algorithm == 'brkga' else 'nis nga'} "
                      f"{os.path.relpath(best[1])} (fitness {best[0]['fitness']:.4f}); "
                      "rezultati nuk bie kurrë nën të")
            elif args.algorithm == "tunnel":
                raise SystemExit(f"{p}: tunnel ka nevojë për një zgjidhje të ruajtur; ekzekuto së pari hybrid ose brkga")
        run(args.algorithm, p, args.seeds, opts)