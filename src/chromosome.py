"""Kalimi midis listës së lëvizjeve dhe kromozomit në formatin e ESA-s,
plus pastrimi i lëvizjeve të kota (çdo komandë e tepërt e ul fitness-in)."""
import numpy as np

from src.simulator import REVERSE, Simulator


def to_chromosome(moves, max_cmds):
    """[kub, komandë, ...] -> vektori me gjatësi 2*max_cmds+1, i mbushur me -1."""
    moves = np.asarray(moves, dtype=int)
    if len(moves) % 2:
        raise ValueError("Lista e lëvizjeve duhet të ketë gjatësi çift")
    if len(moves) > 2 * max_cmds:
        raise ValueError(f"Shumë komanda: {len(moves) // 2} > {max_cmds}")
    if len(moves) and (moves[0::2].min() < 0 or moves[1::2].min() < 0 or moves[1::2].max() > 5):
        raise ValueError("Indeks kubi negativ ose komandë jashtë 0..5")
    x = np.full(2 * max_cmds + 1, -1, dtype=int)
    x[:len(moves)] = moves
    return x


def to_moves(x):
    """Pjesa para -1-it të parë NË VEND KUBI (pozicion çift), si në kodin e ESA-s."""
    x = np.asarray(x)
    stops = np.where(x == -1)[0]
    end = 2 * (int(stops[0]) // 2) if len(stops) else len(x) - len(x) % 2
    return [int(v) for v in x[:end]]


def drop_illegal(moves, init_pos):
    """Luan sekuencën dhe mban vetëm lëvizjet që u kryen vërtet.

    Komandat e pavlefshme nuk e ndryshojnë strukturën, por numërohen në L(x),
    pra heqja e tyre e përmirëson fitness-in pa e prekur rezultatin.
    """
    sim = Simulator(init_pos)
    out = []
    for i in range(0, len(moves), 2):
        if sim.step(moves[i], moves[i + 1]):
            out += [int(moves[i]), int(moves[i + 1])]
    return out


def cancel_pairs(legal_moves):
    """Heq çiftet fqinje që anulojnë njëra-tjetrën (lëvizje + e kundërta e saj).

    KUJDES: e saktë vetëm kur TË GJITHA lëvizjet janë të vlefshme, prandaj
    thirret pas drop_illegal. Nëse lëvizja e parë e çiftit do të ishte e
    pavlefshme, heqja e të dyjave do ta ndryshonte rezultatin.
    """
    out = []
    for i in range(0, len(legal_moves), 2):
        c, m = legal_moves[i], legal_moves[i + 1]
        if out and out[-2] == c and out[-1] == REVERSE[m]:
            del out[-2:]
        else:
            out += [c, m]
    return out


def compact(moves, init_pos):
    """Pastrim i plotë dhe i sigurt: gjendja përfundimtare mbetet e njëjtë."""
    return cancel_pairs(drop_illegal(moves, init_pos))