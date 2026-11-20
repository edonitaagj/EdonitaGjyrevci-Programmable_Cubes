"""Testet e algoritmit BRKGA. Ekzekuto nga rrënja e projektit:  python -m tests.test_brkga"""
import random

from src.algorithms import brkga as B
from src.algorithms.brkga import _next_generation, brkga
from src.algorithms.hybrid import _HybridBuilder, peel_layers
from src.config import get_setup
from src.connectivity import to_cells
from src.data_loader import load_problem
from src.evaluation.fitness import count_correct
from src.simulator import Simulator


def test_decoder_is_deterministic_and_zero_genes_follow_layers():
    """I njëjti vektor jep gjithmonë të njëjtën zgjidhje; g=0 jep rendin e shtresave të hybrid-it."""
    data, setup = load_problem("ISS"), get_setup("ISS")
    layer = peel_layers(to_cells(data["target_pos"]))
    B._init(data, setup["max_cmds"], layer, sorted(layer), 2.0)
    genes = [random.Random(3).random() for _ in range(len(layer))]
    assert B._builder(genes).moves == B._builder(genes).moves
    zero = B._builder([0.0] * len(layer))
    plain = _HybridBuilder(data, setup["max_cmds"], None, layer, "layer")
    plain.build()
    assert zero.moves == plain.moves
    print(f"  g=0: {zero.correct()} kube, {len(zero.moves) // 2} komanda (njësoj si ndërtimi i hybrid-it)")


def test_next_generation_keeps_size_and_elite():
    ranked = [(1.0 - i * 0.1, [i / 10] * 5, 0, 0) for i in range(10)]
    elite, children = _next_generation(ranked, random.Random(0), 5, 0.2, 0.15, 0.7)
    assert [e[1] for e in elite] == [r[1] for r in ranked[:2]]       # elita kalon e pandryshuar
    assert len(elite) + len(children) == 10
    assert all(len(g) == 5 and all(0 <= x < 1 for x in g) for g in children)


def test_brkga_is_valid_and_reproducible():
    data, setup = load_problem("ISS"), get_setup("ISS")
    stats = {}
    kw = dict(seed=5, population=4, generations=2, polish=False)
    moves = brkga(data, setup["max_cmds"], stats=stats, **kw)
    sim = Simulator(data["init_pos"])
    assert sim.run(moves) == len(moves) // 2                          # asnjë komandë e pavlefshme
    correct = count_correct(sim.positions, data["init_types"], data["target_pos"], data["target_types"])
    assert correct == stats["correct"] and len(moves) // 2 == stats["cmds"]
    assert brkga(data, setup["max_cmds"], **kw) == moves             # i njëjti seed, i njëjti rezultat
    print(f"  ISS: {correct} kube, {len(moves) // 2} komanda")


def test_workers_do_not_change_the_result():
    data, setup = load_problem("ISS"), get_setup("ISS")
    kw = dict(seed=1, population=4, generations=2, polish=False)
    assert brkga(data, setup["max_cmds"], workers=2, **kw) == brkga(data, setup["max_cmds"], workers=1, **kw)


def test_never_worse_than_baseline():
    """Një baseline shumë i mirë (i ndërtuar nga një ekzekutim më i gjatë) duhet të mbahet."""
    data, setup = load_problem("ISS"), get_setup("ISS")
    good = brkga(data, setup["max_cmds"], seed=2, population=6, generations=3, polish=False)
    stats = {}
    out = brkga(data, setup["max_cmds"], stats=stats, seed=9, population=2, generations=1,
                polish=False, baseline=good)
    assert stats["source"] in ("brkga", "baseline")
    _, c_out, _ = B._score_of(out, data, setup["max_cmds"])
    s_out, _, _ = B._score_of(out, data, setup["max_cmds"])
    s_good, _, _ = B._score_of(good, data, setup["max_cmds"])
    assert s_out >= s_good - 1e-12
    print(f"  rezultati erdhi nga: {stats['source']} ({c_out} kube, {len(out) // 2} komanda)")


def test_parallel_polish_is_valid_and_not_worse_than_build():
    """Kërkimi lokal mbi disa individë paralelisht jep zgjidhje të vlefshme, jo më të keqe se ndërtimi."""
    data, setup = load_problem("ISS"), get_setup("ISS")
    stats = {}
    moves = brkga(data, setup["max_cmds"], stats=stats, seed=3, population=3, generations=1,
                  workers=2, polish_top=2, polish_time=60)
    sim = Simulator(data["init_pos"])
    assert sim.run(moves) == len(moves) // 2
    correct = count_correct(sim.positions, data["init_types"], data["target_pos"], data["target_types"])
    assert correct == stats["correct"] >= stats["built_correct"]
    print(f"  ndërtimi {stats['built_correct']} kube -> pas kërkimit lokal {correct} kube, {len(moves) // 2} komanda")


if __name__ == "__main__":
    for fn_name, fn in list(globals().items()):
        if fn_name.startswith("test_"):
            print(fn_name)
            fn()
    print("\nTë gjitha testet kaluan.")