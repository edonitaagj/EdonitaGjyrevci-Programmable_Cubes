"""Testet e algoritmit hybrid. Ekzekuto nga rrënja e projektit:  python -m tests.test_hybrid"""
import random

from src.algorithms.hybrid import _HybridBuilder, hybrid, peel_layers
from src.config import PROBLEM_NAMES, get_setup
from src.connectivity import is_connected, to_cells
from src.data_loader import load_problem
from src.evaluation.fitness import count_correct
from src.simulator import Simulator


def test_peel_layers_are_a_valid_disassembly():
    """Çdo qelizë merr shtresë, dhe pas heqjes së çdo shtrese pjesa e mbetur mbetet e lidhur."""
    for name in PROBLEM_NAMES:
        cells = to_cells(load_problem(name)["target_pos"])
        layer = peel_layers(cells)
        assert set(layer) == set(cells)
        deepest = max(layer.values())
        for k in range(1, deepest):
            rest = [c for c in cells if layer[c] > k]
            assert is_connected(rest), (name, k)
        sizes = [sum(v == k for v in layer.values()) for k in range(1, deepest + 1)]
        print(f"  {name}: {deepest} shtresa, nga jashtë brenda: {sizes}")


def test_dig_and_rollback_leave_no_trace():
    """Gërmimi dhe rindërtimi kthehen prapa saktësisht kur nuk pranohen."""
    data, setup = load_problem("JWST"), get_setup("JWST")
    cells = to_cells(data["target_pos"])
    b = _HybridBuilder(data, setup["max_cmds"], seed=None, layer=peel_layers(cells), order="layer")
    b.build()
    placed = {b.pos[c] for c in range(b.n) if b.is_placed(c)}
    unfilled = sorted(b.all_targets - placed)
    rng = random.Random(0)
    dug_total = 0
    for x in rng.sample(unfilled, min(6, len(unfilled))):
        before = (list(b.pos), list(b.moves), b.score())
        b.begin()
        dug_total += b.dig(x, 8)
        b.refill(x)
        b.build()
        b.rollback()
        assert (list(b.pos), list(b.moves), b.score()) == before
        assert b.surface.occupied == set(b.pos)
    assert dug_total > 0
    print(f"  6 gërmime me rindërtim u kthyen prapa pa gjurmë ({dug_total} kube të gërmuar gjithsej)")


def test_hybrid_is_valid():
    data, setup = load_problem("ISS"), get_setup("ISS")
    stats = {}
    moves = hybrid(data, setup["max_cmds"], stats=stats, iterations=2)
    sim = Simulator(data["init_pos"])
    assert sim.run(moves) == len(moves) // 2                      # asnjë komandë e pavlefshme
    correct = count_correct(sim.positions, data["init_types"], data["target_pos"], data["target_types"])
    assert correct == stats["correct"] and len(moves) // 2 == stats["cmds"]
    print(f"  ISS: {correct} kube, {len(moves) // 2} komanda")


def test_same_seed_same_result():
    data, setup = load_problem("ISS"), get_setup("ISS")
    assert hybrid(data, setup["max_cmds"], seed=2, iterations=3) == hybrid(data, setup["max_cmds"], seed=2, iterations=3)


if __name__ == "__main__":
    for fn_name, fn in list(globals().items()):
        if fn_name.startswith("test_"):
            print(fn_name)
            fn()
    print("\nTë gjitha testet kaluan.")