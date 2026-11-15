"""Caktimi kub -> vend i synuar dhe kufiri i poshtëm i numrit të lëvizjeve."""
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


def assign_goals(pos, types, target_pos, target_types):
    """Matching optimal (algoritmi hungarez) brenda çdo tipi.

    Kthen (goal, total): goal[i] është vendi i synuar i kubit i, total është
    shuma minimale e distancave Manhattan. Kompleksiteti: O(k^3) për tip me k kube.
    """
    pos = np.asarray(pos)
    goal = np.zeros_like(pos)
    total = 0
    for t in np.unique(types):
        cubes = np.where(types == t)[0]
        slots = np.where(target_types == t)[0]
        cost = cdist(pos[cubes], target_pos[slots], metric="cityblock")
        r, c = linear_sum_assignment(cost)
        goal[cubes[r]] = target_pos[slots[c]]
        total += cost[r, c].sum()
    return goal, int(round(total))


def lower_bound(total_distance):
    """Kufi i poshtëm për një zgjidhje të përsosur.

    Një lëvizje zhvendos një kub me më së shumti 2 njësi Manhattan (rrotullimi
    180° në CubeMoveset.py jep (±1, ±1)), dhe matching-u jep shumën minimale të
    mundshme të distancave, pra duhen të paktën ceil(total / 2) lëvizje.
    """
    return int(np.ceil(total_distance / 2))