"""Zarf rreth klasës ProgrammableCubes të ESA-s.

Të gjitha rregullat e lëvizjes vijnë nga kodi zyrtar; këtu shtohen vetëm
mjete praktike: zhbërja, shikimi i një lëvizjeje pa e kryer, numërimi.
"""
import numpy as np

from src.config import ensure_esa_path

NUM_MOVES = 6

# Komanda e kundërt: rrotullim rreth të njëjtit bosht, drejtim të kundërt.
# E verifikuar në tests/: pas një lëvizjeje të vlefshme, e kundërta e kthen
# kubin gjithmonë saktësisht aty ku ishte.
REVERSE = {0: 1, 1: 0, 2: 3, 3: 2, 4: 5, 5: 4}


class Simulator:
    def __init__(self, init_pos):
        ensure_esa_path()
        import programmable_cubes_UDP as esa
        self._esa = esa
        self.cubes = esa.ProgrammableCubes(init_pos)   # reset() e kopjon vetë tabelën
        self.num_cubes = len(self.cubes.cube_position)
        self.steps = 0                                  # lëvizje të vlefshme të kryera

    # ---------- leximi i gjendjes ----------
    @property
    def positions(self):
        """Kopje e pozicioneve (e sigurt për t'u ruajtur ose ndryshuar)."""
        return self.cubes.cube_position.copy()

    def pos_of(self, cube):
        return self.cubes.cube_position[int(cube)].copy()

    # ---------- lëvizjet ----------
    def step(self, cube, move):
        """True nëse lëvizja ishte e vlefshme dhe u aplikua."""
        ok = self.cubes.apply_single_update_step(int(cube), int(move)) == 1
        self.steps += ok
        return ok

    def undo(self, cube, move):
        """Zhbën një lëvizje TË VLEFSHME me komandën e kundërt."""
        ok = self.cubes.apply_single_update_step(int(cube), REVERSE[int(move)]) == 1
        if not ok:
            raise RuntimeError(f"undo dështoi për kubin {cube}, komandën {move}: "
                               "lëvizja origjinale nuk ishte e fundit ose nuk ishte e vlefshme")
        self.steps -= 1

    def can_leave(self, cube):
        """A mund të hiqet kubi pa e ndarë strukturën (kushti 1 i ESA-s)?"""
        return bool(self._esa.check_connectivity_of_cubes(self.cubes.cube_neighbours, int(cube)))

    def peek(self, cube, move):
        """Ku do të përfundonte kubi me këtë komandë, PA e lëvizur.

        Kthen pozicionin e ri (tabelë me 3 numra) ose None nëse lëvizja s'lejohet.
        Përdor të njëjtat funksione si apply_single_update_step i ESA-s.
        """
        cube, move = int(cube), int(move)
        if not self.can_leave(cube):
            return None
        return self._destination(cube, move)

    def legal_moves(self, cube):
        """Lista e (komandë, pozicion i ri) për të gjitha lëvizjet e lejuara të kubit."""
        cube = int(cube)
        if not self.can_leave(cube):        # lidhshmëria kontrollohet një herë, jo 6 herë
            return []
        out = []
        for move in range(NUM_MOVES):
            dest = self._destination(cube, move)
            if dest is not None:
                out.append((move, dest))
        return out

    def _destination(self, cube, move):
        c, ms = self.cubes, self.cubes.moveset
        axis, direction = move // 2, move % 2
        around = c.cube_position[c.cube_surroundings[cube]]
        occupied = self._esa.scan_surrounding(
            c.cube_position[cube], ms.diffs_to_surrounding[axis], around)
        legal, which = self._esa.check_if_move_is_valid(
            direction, occupied, ms.move_pattern_mapping,
            ms.move_patterns_occupied, ms.move_patterns_empty)
        if not legal:
            return None
        return c.cube_position[cube] + np.asarray(ms.displacements[axis * ms.number_moves + which])

    def run(self, moves):
        """Aplikon [kub, komandë, ...] dhe kthen sa lëvizje ishin të vlefshme."""
        if len(moves) % 2:
            raise ValueError("Lista e lëvizjeve duhet të ketë gjatësi çift")
        ok = 0
        for i in range(0, len(moves), 2):
            ok += self.step(moves[i], moves[i + 1])
        return ok