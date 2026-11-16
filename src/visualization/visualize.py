"""Vizatimi 3D i strukturave dhe i rezultatit të një algoritmi.

Ekzekutimi behet nga rrënja e projektit):
    python -m src.visualization.visualize ISS greedy
    python -m src.visualization.visualize all greedy

Krijon results/<problemi>/<algoritmi>.png me katër pamje:
fillimi, targeti, rezultati, dhe gabimet e rezultatit.
"""
import json
import os
import sys

import matplotlib
import numpy as np

from src.config import PROBLEM_NAMES, get_setup, results_dir
from src.data_loader import load_problem
from src.evaluation.fitness import correct_mask
from src.simulator import Simulator

OK_COLOUR = "#2e9e5b"        # kub në vend të saktë
WRONG_COLOUR = "#d1495b"     # kub jo në vend
MISSING_COLOUR = "#9aa0a6"   # vend i synuar ende i zbrazët


def _draw(ax, groups, lo, hi, title):
    """groups: listë e (pozicione, ngjyrë, tejdukshmëri). Çdo kub vizatohet si voxel."""
    shape = tuple(hi - lo + 1)
    for cells, colour, alpha in groups:
        cells = np.asarray(cells).reshape(-1, 3)
        if len(cells) == 0:
            continue
        filled = np.zeros(shape, dtype=bool)
        idx = cells - lo
        filled[idx[:, 0], idx[:, 1], idx[:, 2]] = True
        ax.voxels(filled, facecolors=colour, edgecolor="#333333", linewidth=0.2, alpha=alpha)
    ax.set_box_aspect(shape)                 # kubet të duken kube, jo të shtrirë
    ax.set_title(title, fontsize=11)
    ax.set_axis_off()
    ax.view_init(elev=22, azim=-55)


def _by_type(positions, types, colours):
    return [(positions[types == t], colours[int(t)], 0.9) for t in np.unique(types)]


def plot_result(problem, algorithm, show=False):
    """Vizaton katër pamjet dhe i ruan si PNG. Kthen shtegun e skedarit."""
    if not show:
        matplotlib.use("Agg")                # vizatim pa dritare, vetëm në skedar
    import matplotlib.pyplot as plt

    data, setup = load_problem(problem), get_setup(problem)
    folder = results_dir(problem)
    with open(os.path.join(folder, algorithm + ".json")) as f:
        result = json.load(f)

    sim = Simulator(data["init_pos"])
    sim.run(result["moves"])
    final = sim.positions
    types, colours = data["init_types"], setup["colours"]

    ok = correct_mask(final, types, data["target_pos"], data["target_types"])
    filled = {tuple(p) for p in final}
    missing = np.array([p for p in data["target_pos"] if tuple(p) not in filled]).reshape(-1, 3)

    everything = np.vstack([data["init_pos"], data["target_pos"], final])
    lo, hi = everything.min(axis=0), everything.max(axis=0)

    fig = plt.figure(figsize=(13, 11))
    panels = [
        (_by_type(data["init_pos"], types, colours), "Fillimi"),
        (_by_type(data["target_pos"], data["target_types"], colours), "Targeti"),
        (_by_type(final, types, colours),
         f"Rezultati: {algorithm} ({result['cmds']} komanda)"),
        ([(final[ok], OK_COLOUR, 0.9), (final[~ok], WRONG_COLOUR, 0.9), (missing, MISSING_COLOUR, 0.25)],
         f"Të sakta {int(ok.sum())} (gjelbër), jo në vend {int((~ok).sum())} (kuqe), "
         f"vende të zbrazëta {len(missing)} (hiri)"),
    ]
    for i, (groups, title) in enumerate(panels, start=1):
        _draw(fig.add_subplot(2, 2, i, projection="3d"), groups, lo, hi, title)
    fig.suptitle(f"{problem}: fitness {result['fitness']:.4f}, "
                 f"{result['correct']}/{result['num_cubes']} kube të sakta", fontsize=14)
    fig.tight_layout()

    out = os.path.join(folder, algorithm + ".png")
    fig.savefig(out, dpi=130)
    if show:
        plt.show()
    plt.close(fig)
    return out


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("Përdorimi: python -m src.visualization.visualize <ISS|JWST|Enterprise|all> <algoritmi>")
    names = PROBLEM_NAMES if sys.argv[1] == "all" else [sys.argv[1]]
    for name in names:
        print("ruajtur te", os.path.relpath(plot_result(name, sys.argv[2], show="--show" in sys.argv)))