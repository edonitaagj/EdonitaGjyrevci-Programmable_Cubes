"""Testet e fazës 2 (lidhshmëria dhe rrugët). Ekzekuto nga rrënja e projektit:
    python -m tests.test_phase2"""
import random
import time

import numpy as np

from src.config import PROBLEM_NAMES
from src.connectivity import articulation_points, is_connected, movable_cubes
from src.data_loader import load_problem
from src.pathfinding import (Surface, as_moves, next_positions, occupied_without,
                             path_to_nearest, reachable, shortest_path)
from src.simulator import Simulator

_cache = {}


def setup(name):
    if name not in _cache:
        d = load_problem(name)
        _cache[name] = (d, Simulator(d["init_pos"]))
    return _cache[name]


def test_articulation_equals_esa():
    """Tarjan-i ynë pajtohet me kontrollin e ESA-s për ÇDO kub, në të tri problemet."""
    for name in PROBLEM_NAMES:
        d, sim = setup(name)
        assert is_connected(d["init_pos"]) and is_connected(d["target_pos"])
        t = time.perf_counter()
        art = articulation_points(d["init_pos"])
        ms = 1000 * (time.perf_counter() - t)
        for cube in range(sim.num_cubes):
            assert sim.can_leave(cube) == (not art[cube]), (name, cube)
        print(f"  {name}: {int((~art).sum())} nga {len(art)} kube mund të lëvizin "
              f"(Tarjan: {ms:.1f} ms)")


def test_moves_equal_esa():
    """next_positions jep saktësisht lëvizjet e simulatorit zyrtar."""
    for name in PROBLEM_NAMES:
        d, sim = setup(name)
        cubes = movable_cubes(d["init_pos"])
        if name != "ISS":                       # mostër, që testi të mbetet i shpejtë
            cubes = random.Random(0).sample(cubes, 150)
        total = 0
        for cube in cubes:
            start, occ = occupied_without(d["init_pos"], cube)
            ours = sorted(next_positions(start, occ))
            esa = sorted((m, tuple(int(v) for v in p)) for m, p in sim.legal_moves(cube))
            assert ours == esa, (name, cube)
            total += len(ours)
        print(f"  {name}: {len(cubes)} kube të kontrolluara, {total} lëvizje identike")


def test_paths_replay_in_official_simulator():
    """Rrugët e BFS-së janë të vlefshme në simulatorin e ESA-s dhe mbarojnë te caku."""
    for name in PROBLEM_NAMES:
        d, _ = setup(name)
        rng = random.Random(1)
        cubes = rng.sample(movable_cubes(d["init_pos"]), 12)
        lengths, cells, secs = [], [], 0.0
        for cube in cubes:
            start, occ = occupied_without(d["init_pos"], cube)
            t = time.perf_counter()
            dist = reachable(start, occ)
            secs += time.perf_counter() - t
            cells.append(len(dist))
            goal = rng.choice(sorted(dist))
            cmds = shortest_path(start, goal, occ)
            assert len(cmds) == dist[goal]
            manhattan = sum(abs(a - b) for a, b in zip(start, goal))
            assert len(cmds) >= (manhattan + 1) // 2          # kufiri i poshtëm
            sim = Simulator(d["init_pos"])
            assert sim.run(as_moves(cube, cmds)) == len(cmds)  # asnjë komandë e refuzuar
            assert tuple(int(v) for v in sim.pos_of(cube)) == goal
            assert is_connected(sim.positions)
            lengths.append(len(cmds))
        print(f"  {name}: mesatarisht {np.mean(cells):.0f} qeliza të arritshme, "
              f"rrugë deri {max(lengths)} komanda, BFS i plotë {1000 * secs / len(cubes):.1f} ms")


def test_nearest_goal():
    d, _ = setup("ISS")
    cube = movable_cubes(d["init_pos"])[0]
    start, occ = occupied_without(d["init_pos"], cube)
    dist = reachable(start, occ)
    goals = random.Random(2).sample(sorted(dist), 5)
    goal, cmds = path_to_nearest(start, goals, occ)
    assert len(cmds) == min(dist[g] for g in goals) == dist[goal]
    assert shortest_path(start, (999, 999, 999), occ) is None  # cak i paarritshëm



def test_surface_cache_equals_plain_bfs():
    """Surface (me kujtesë) jep të njëjtat distanca si BFS-ja e thjeshtë, edhe pasi lëvizin kube."""
    d, _ = setup("ISS")
    cells = [tuple(int(v) for v in p) for p in d["init_pos"]]
    surface = Surface(cells)
    rng = random.Random(3)
    moved = 0
    for _ in range(40):
        cube = rng.choice(movable_cubes(cells))
        start, occ = occupied_without(cells, cube)
        plain = reachable(start, occ)
        with surface.modified(removed=(start,)):
            cached = surface.bfs(start)[0]
        assert cached == plain
        assert surface.occupied == set(cells)                 # ndryshimi i përkohshëm u kthye
        far = [q for q, dist in plain.items() if dist > 0]
        if far:                                               # zhvendose kubin dhe vazhdo
            goal = rng.choice(sorted(far))
            surface.move_cube(start, goal)
            cells[cube] = goal
            moved += 1
    print(f"  40 BFS të krahasuara, {moved} kube të zhvendosur ndërkohë")


if __name__ == "__main__":
    for fn_name, fn in list(globals().items()):
        if fn_name.startswith("test_"):
            print(fn_name)
            fn()
    print("\nTë gjitha testet kaluan.")