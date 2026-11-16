"""Greedy konstruktiv.

Në çdo hap, nga të gjithë kubet që (a) nuk janë në vend të saktë dhe (b) mund
të lëvizin pa e ndarë strukturën, zgjidhet ai që e ka rrugën BFS MË TË SHKURTËR
deri te një vend i lirë i tipit të vet. Kubi çohet aty dhe procesi përsëritet,
derisa asnjë kub të mos ketë vend të arritshëm.

Zgjedhja është "lakmitare": merret gjithmonë hapi më i lirë i çastit, pa menduar
për pasojat. Prandaj algoritmi është i shpejtë, por mund të ngecë.

Përshpejtimi (vlerësim dembel): kandidatët renditen sipas kufirit të poshtëm
ceil(Manhattan / 2). BFS-ja ndalet sapo kufiri i kandidatit të radhës nuk mund
ta mposhtë më rrugën më të mirë të gjetur, kështu shumica e BFS-ve nuk bëhen fare.

Kompleksiteti: deri në n hapa; hapi më i keq bën O(n) BFS me nga O(S) gjendje,
pra O(n^2 * S) në rastin më të keq, shumë më pak në praktikë falë prerjes.
"""
import time

import numpy as np
from scipy.spatial.distance import cdist

from src.connectivity import articulation_points, to_cells
from src.pathfinding import as_moves, path_to_nearest


def targets_by_type(data):
    """{tip: bashkësia e qelizave të synuara për atë tip}."""
    return {int(t): set(to_cells(data["target_pos"][data["target_types"] == t]))
            for t in np.unique(data["target_types"])}


def greedy(data, max_cmds, stats=None):
    """Kthen listën [kub, komandë, kub, komandë, ...].

    data:     fjalori nga load_problem
    max_cmds: kufiri i komandave të problemit
    stats:    fjalor opsional që mbushet me të dhëna për ekzekutimin
    """
    types = [int(t) for t in data["init_types"]]
    pos = to_cells(data["init_pos"])
    n = len(pos)
    targets = targets_by_type(data)
    moves = []
    placed_order = []
    started = time.perf_counter()

    while True:
        occupied = set(pos)
        blocked = articulation_points(pos)
        open_slots = {t: cells - occupied for t, cells in targets.items()}

        # Kandidatët me kufirin e tyre të poshtëm, të llogaritur për çdo tip përnjëherë
        candidates = []
        for t, slots in open_slots.items():
            cubes = [c for c in range(n)
                     if types[c] == t and not blocked[c] and pos[c] not in targets[t]]
            if not cubes or not slots:
                continue
            nearest = cdist([pos[c] for c in cubes], sorted(slots), metric="cityblock").min(axis=1)
            candidates += [(int(np.ceil(d / 2)), c) for d, c in zip(nearest, cubes)]
        candidates.sort()

        best = None                                   # (kub, cak, komanda)
        for bound, c in candidates:
            if best is not None and bound >= len(best[2]):
                break                                 # askush më poshtë s'mund të jetë më i mirë
            limit = None if best is None else len(best[2]) - 1
            goal, cmds = path_to_nearest(pos[c], open_slots[types[c]], occupied - {pos[c]}, limit)
            if goal is not None:
                best = (c, goal, cmds)

        if best is None or len(moves) // 2 + len(best[2]) > max_cmds:
            break
        c, goal, cmds = best
        pos[c] = goal
        moves += as_moves(c, cmds)
        placed_order.append((c, goal))

    if stats is not None:
        blocked = articulation_points(pos)
        wrong = [c for c in range(n) if pos[c] not in targets[types[c]]]
        stats.update(
            correct=n - len(wrong),
            cmds=len(moves) // 2,
            placed=len(placed_order),
            order=placed_order,
            unplaced=len(wrong),
            unplaced_blocked=int(sum(blocked[c] for c in wrong)),   # janë "ura"
            secs=time.perf_counter() - started,
        )
    return moves