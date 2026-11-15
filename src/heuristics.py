"""Masa të thjeshta distance që përdoren nga algoritmet."""
import numpy as np


def manhattan(a, b):
    return np.abs(np.asarray(a) - np.asarray(b)).sum(axis=-1)


def total_distance(pos, goal):
    return int(manhattan(pos, goal).sum())


def cubes_by_distance(pos, goal):
    """Indekset e kubeve që s'janë në vend, nga më i largëti te më i afërti."""
    d = manhattan(pos, goal)
    order = np.argsort(-d, kind="stable")      # 'stable' = rend i njëjtë në çdo ekzekutim
    return [int(i) for i in order if d[i] > 0]