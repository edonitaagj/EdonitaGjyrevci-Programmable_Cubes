"""Ekzekuton një algoritëm mbi një ose më shumë probleme dhe ruan rezultatin.

Përdorimi (nga rrënja e projektit):
    python main.py greedy ISS
    python main.py greedy all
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
    raise SystemExit(f"Algoritëm i panjohur: {name}")


def run(algorithm, problem):
    data, setup = load_problem(problem), get_setup(problem)
    stats = {}
    started = time.perf_counter()
    moves = get_algorithm(algorithm)(data, setup["max_cmds"], stats=stats)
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
    with open(out, "w") as f:
        json.dump({"problem": problem, "algorithm": algorithm, "fitness": official,
                   "correct": correct, "num_cubes": setup["num_cubes"], "cmds": cmds,
                   "seconds": round(secs, 2), "moves": moves}, f)
    print(f"{problem:10s} {algorithm}: fitness {official:.4f} | "
          f"{correct}/{setup['num_cubes']} kube të sakta | {cmds} komanda | {secs:.1f} s"
          + (f" | {stats['unplaced_blocked']} nga {stats['unplaced']} të pavendosurit janë 'ura'"
             if "unplaced" in stats else ""))
    print(f"           ruajtur te {os.path.relpath(out)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("algorithm")
    ap.add_argument("problem", help="ISS, JWST, Enterprise ose all")
    args = ap.parse_args()
    for p in (PROBLEM_NAMES if args.problem == "all" else [args.problem]):
        run(args.algorithm, p)