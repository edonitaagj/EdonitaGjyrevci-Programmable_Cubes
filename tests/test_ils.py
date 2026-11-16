"""Testet e ILS-it. Ekzekutohet nga rrënja e projektit:  python -m tests.test_ils"""
import random

from src.algorithms.iterated_local_search import _Resumable, iterated_local_search
from src.algorithms.lookahead import lookahead
from src.config import get_setup
from src.data_loader import load_problem
from src.evaluation.fitness import count_correct, fitness_value
from src.simulator import Simulator


def test_rollback_restores_everything():
    """Pas çdo prove të refuzuar, gjendja është saktësisht ajo e mëparshmja."""
    data, setup = load_problem("ISS"), get_setup("ISS")
    b = _Resumable(data, setup["max_cmds"], None, "tight", "local")
    b.build()
    rng = random.Random(0)
    placed = {b.pos[c] for c in range(b.n) if b.is_placed(c)}
    slots = sorted(b.all_targets)
    tried = 0
    for x in rng.sample(slots, 25):
        before = (list(b.pos), list(b.moves), list(b.parked), b.score())
        b.begin()
        if b.open_door(x, rng):
            tried += 1
            b.build()
        b.rollback()
        assert (list(b.pos), list(b.moves), list(b.parked), b.score()) == before
        assert b.surface.occupied == set(b.pos)
        assert b.journal is None
    assert {b.pos[c] for c in range(b.n) if b.is_placed(c)} == placed
    print(f"  25 prova u kthyen prapa pa mbetur gjurmë ({tried} me derë të hapur)")


def test_ils_is_valid_and_not_worse_than_lookahead():
    data, setup = load_problem("ISS"), get_setup("ISS")
    base = {}
    lookahead(data, setup["max_cmds"], stats=base)
    stats = {}
    moves = iterated_local_search(data, setup["max_cmds"], stats=stats)
    assert (stats["start_correct"], stats["start_cmds"]) == (base["correct"], base["cmds"])   # nis nga lookahead

    sim = Simulator(data["init_pos"])
    assert sim.run(moves) == len(moves) // 2                      # asnjë komandë e pavlefshme
    correct = count_correct(sim.positions, data["init_types"], data["target_pos"], data["target_types"])
    assert correct == stats["correct"]
    f_base = fitness_value(base["correct"], base["cmds"], setup)
    f_ils = fitness_value(correct, len(moves) // 2, setup)
    assert f_ils <= f_base                                        # negativ më i madh = më mirë
    print(f"  lookahead {base['correct']} kube ({f_base:.4f}) -> ILS {correct} kube ({f_ils:.4f}), "
          f"{stats['accepted']} nga {stats['trials']} prova u pranuan")


def test_same_seed_same_result():
    data, setup = load_problem("ISS"), get_setup("ISS")
    assert (iterated_local_search(data, setup["max_cmds"], seed=5)
            == iterated_local_search(data, setup["max_cmds"], seed=5))


if __name__ == "__main__":
    for fn_name, fn in list(globals().items()):
        if fn_name.startswith("test_"):
            print(fn_name)
            fn()
    print("\nTë gjitha testet kaluan.")