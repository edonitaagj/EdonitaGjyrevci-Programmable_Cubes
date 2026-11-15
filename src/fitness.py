"""Fitness-i i llogaritur vetë (i shpejtë, pa UDP), i barabartë me atë zyrtar.

F(x) = 0.9 * C/Cmax + 0.1 * (1 - L/Lmax);   f(x) = -(F - F0) / (1 - F0)
"""
import numpy as np

from src.config import ALPHA, BETA


def _keys(pos):
    """Kthen çdo (x, y, z) në një numër të vetëm, për krahasime të shpejta."""
    p = np.asarray(pos, dtype=np.int64) + 512
    return (p[:, 0] << 40) | (p[:, 1] << 20) | p[:, 2]


def correct_mask(pos, types, target_pos, target_types):
    """Për çdo kub: a ndodhet në një vend të synuar të TIPIT TË VET?"""
    k, tk = _keys(pos), _keys(target_pos)
    mask = np.zeros(len(k), dtype=bool)
    for t in np.unique(types):
        mine = types == t
        mask[mine] = np.isin(k[mine], tk[target_types == t])
    return mask


def count_correct(pos, types, target_pos, target_types):
    return int(correct_mask(pos, types, target_pos, target_types).sum())


def fitness_value(num_correct, num_cmds, setup):
    """Fitness-i zyrtar nga numri i kubeve të sakta dhe numri i komandave."""
    F = BETA * num_correct / setup["num_cubes"] + ALPHA * (1 - num_cmds / setup["max_cmds"])
    return -(F - setup["fitness_offset"]) / (1 - setup["fitness_offset"])


def cmds_worth_one_cube(setup):
    """Sa komanda 'vlen' një kub i saktë: nën këtë kosto, vendosja e tij ia vlen."""
    return BETA / setup["num_cubes"] / (ALPHA / setup["max_cmds"])