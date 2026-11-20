"""Testet e tunelit LNS. Ekzekutimi nga rrënja e projektit:  python -m tests.test_tunnel"""
from src.algorithms.hybrid import _HybridBuilder, peel_layers
from src.algorithms.tunnel_lns import find_tunnel, resume, tunnel_lns
from src.config import get_setup
from src.connectivity import to_cells
from src.data_loader import load_problem
from src.evaluation.fitness import count_correct
from src.simulator import Simulator


def _start(name):
    """Një zgjidhje fillestare e shpejtë: ndërtimi i hybrid-it me rendin e shtresave (pa kërkim lokal)."""
    data, setup = load_problem(name), get_setup(name)
    layer = peel_layers(to_cells(data["target_pos"]))
    b = _HybridBuilder(data, setup["max_cmds"], None, layer, "layer")
    b.build()
    return data, setup, layer, b


def test_resume_rebuilds_the_same_state():
    """Rileximi i një zgjidhjeje jep saktësisht të njëjtat pozicione dhe komanda."""
    data, setup, layer, b = _start("ISS")
    r = resume(data, setup["max_cmds"], layer, b.moves)
    assert r.pos == b.pos and r.moves == b.moves and r.surface.occupied == set(b.pos)


def test_tunnel_cost_and_frozen_cells():
    """Tuneli i një vendi bosh kalon nëpër kube të zënë; qelizat e ngrira nuk përdoren kurrë."""
    data, setup, layer, b = _start("ISS")
    b.survey()
    placed = {b.pos[c] for c in range(b.n) if b.is_placed(c)}
    unfilled = sorted(b.all_targets - placed)
    found = [(x, find_tunnel(b.surface.occupied, x, b.outside, 40)) for x in unfilled]
    found = [(x, t) for x, t in found if t and t[1]]
    assert found, "të paktën një vend bosh duhet të ketë tunel"
    x, (cost, cells) = found[0]
    assert cost >= len(cells) > 0 and all(c in b.surface.occupied for c in cells)
    again = find_tunnel(b.surface.occupied, x, b.outside, 40, frozen=set(cells))
    assert again is None or not set(again[1]) & set(cells)
    print(f"  vendi {x}: tunel me {len(cells)} kube; me ato të ngrira: "
          f"{'s’ka tunel' if again is None else f'{len(again[1])} kube të tjerë'}")


def test_tunnel_lns_is_valid_and_never_worse():
    for name in ("ISS", "JWST"):
        data, setup, _, b = _start(name)
        start_score = b.score()
        stats = {}
        moves = tunnel_lns(data, setup["max_cmds"], stats=stats, start=b.moves, time_limit=120)
        sim = Simulator(data["init_pos"])
        assert sim.run(moves) == len(moves) // 2                     # asnjë komandë e pavlefshme
        correct = count_correct(sim.positions, data["init_types"], data["target_pos"], data["target_types"])
        assert correct == stats["correct"] and len(moves) // 2 == stats["cmds"]
        score = 0.9 * correct / b.n - 0.1 * (len(moves) // 2) / setup["max_cmds"]
        assert score >= start_score - 1e-12
        print(f"  {name}: {stats['start_correct']} -> {correct} kube, "
              f"{stats['start_cmds']} -> {len(moves) // 2} komanda")


if __name__ == "__main__":
    for fn_name, fn in list(globals().items()):
        if fn_name.startswith("test_"):
            print(fn_name)
            fn()
    print("\nTë gjitha testet kaluan.")