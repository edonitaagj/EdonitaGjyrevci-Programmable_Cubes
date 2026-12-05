"""Testet e fazës 1. Ekzekutimi behetnga rrënja e projektit:  python -m tests.test_phase1
(ose: pytest tests/)"""
import os
import random

import numpy as np

from src.assignment import assign_goals, lower_bound
from src.chromosome import cancel_pairs, compact, drop_illegal, to_chromosome, to_moves
from src.config import PROBLEM_NAMES, get_setup
from src.data_loader import load_problem, load_udp, official_fitness
from src.evaluation.fitness import cmds_worth_one_cube, count_correct, fitness_value
from src.simulator import REVERSE, Simulator


def random_moves(n_cubes, k, seed):
    rng = random.Random(seed)
    out = []
    for _ in range(k):
        out += [rng.randrange(n_cubes), rng.randrange(6)]
    return out


def test_data_and_offset():
    """Të dhënat ngarkohen dhe F0 ynë përputhet me fitness_offset të ESA-s."""
    for name in PROBLEM_NAMES:
        d, s = load_problem(name), get_setup(name)
        c0 = count_correct(d["init_pos"], d["init_types"], d["target_pos"], d["target_types"])
        assert abs(fitness_value(c0, 0, s)) < 1e-12, name
        print(f"  {name}: {s['num_cubes']} kube, {c0} të sakta në fillim, "
              f"1 kub = {cmds_worth_one_cube(s):.0f} komanda")


def test_udp_does_not_move_cwd():
    before = os.getcwd()
    load_udp("ISS")
    assert os.getcwd() == before


def test_our_fitness_equals_official():
    d, s, udp = load_problem("ISS"), get_setup("ISS"), load_udp("ISS")
    for seed in range(3):
        moves = random_moves(s["num_cubes"], 400, seed)
        x = to_chromosome(moves, s["max_cmds"])
        sim = Simulator(d["init_pos"])
        sim.run(moves)
        c = count_correct(sim.positions, d["init_types"], d["target_pos"], d["target_types"])
        assert abs(fitness_value(c, len(moves) // 2, s) - official_fitness(udp, x, d["init_pos"])) < 1e-12


def test_peek_and_undo():
    """peek parashikon saktë step-in; undo e kthen kubin aty ku ishte."""
    d = load_problem("ISS")
    sim, rng, legal = Simulator(d["init_pos"]), random.Random(1), 0
    for _ in range(3000):
        cube, move = rng.randrange(sim.num_cubes), rng.randrange(6)
        before, dest = sim.pos_of(cube), sim.peek(cube, move)
        ok = sim.step(cube, move)
        assert ok == (dest is not None)
        if ok:
            legal += 1
            assert np.array_equal(sim.pos_of(cube), dest)
            assert np.abs(dest - before).sum() <= 2          # baza e lower_bound
            if rng.random() < 0.5:
                sim.undo(cube, move)
                assert np.array_equal(sim.pos_of(cube), before)
    assert legal > 100 and sim.steps > 0
    print(f"  {legal} lëvizje të vlefshme nga 3000 të rastësishme")


def test_chromosome_roundtrip():
    s = get_setup("ISS")
    moves = random_moves(s["num_cubes"], 50, 2)
    x = to_chromosome(moves, s["max_cmds"])
    assert len(x) == 2 * s["max_cmds"] + 1 and x[-1] == -1
    assert to_moves(x) == moves


def test_compact_keeps_final_state():
    d, s = load_problem("ISS"), get_setup("ISS")
    for seed in range(3):
        moves = random_moves(s["num_cubes"], 1500, seed)
        a, b = Simulator(d["init_pos"]), Simulator(d["init_pos"])
        a.run(moves)
        short = compact(moves, d["init_pos"])
        assert b.run(short) == len(short) // 2               # të gjitha të vlefshme
        assert np.array_equal(a.positions, b.positions)
        print(f"  compact: {len(moves) // 2} -> {len(short) // 2} komanda")


def test_cancel_alone_is_unsafe_on_illegal_moves():
    """Pse compact duhet të heqë së pari lëvizjet e pavlefshme."""
    d = load_problem("ISS")
    sim = Simulator(d["init_pos"])
    for cube in range(sim.num_cubes):
        for m in range(6):
            if sim.peek(cube, m) is None and sim.peek(cube, REVERSE[m]) is not None:
                moves = [cube, m, cube, REVERSE[m]]          # e pavlefshme, pastaj e vlefshme
                assert cancel_pairs(moves) == []             # i heq të dyja -> gabim!
                assert drop_illegal(moves, d["init_pos"]) == [cube, REVERSE[m]]
                return
    raise AssertionError("nuk u gjet shembull")


def test_assignment_and_bound():
    for name in PROBLEM_NAMES:
        d = load_problem(name)
        goal, total = assign_goals(d["init_pos"], d["init_types"], d["target_pos"], d["target_types"])
        for t in np.unique(d["init_types"]):                 # çdo vend i synuar përdoret 1 herë
            got = {tuple(g) for g in goal[d["init_types"] == t]}
            assert got == {tuple(p) for p in d["target_pos"][d["target_types"] == t]}
        print(f"  {name}: distanca totale {total}, kufiri i poshtëm {lower_bound(total)} lëvizje")


if __name__ == "__main__":
    for fn_name, fn in list(globals().items()):
        if fn_name.startswith("test_"):
            print(fn_name)
            fn()
    print("\nTë gjitha testet kaluan.")