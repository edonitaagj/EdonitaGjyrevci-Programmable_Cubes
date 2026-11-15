"""Ngarkimi i të dhënave dhe i UDP-së zyrtare të ESA-s."""
import os
from contextlib import contextmanager

import numpy as np

from src.config import ensure_esa_path, get_esa_dir, get_setup

FILES = {
    "init_pos":     "Initial_Config.npy",
    "init_types":   "Initial_Cube_Types.npy",
    "target_pos":   "Target_Config.npy",
    "target_types": "Target_Cube_Types.npy",
}


def load_problem(name="ISS"):
    """Katër tabelat e një problemi, me kontrolle që gjithçka përputhet."""
    setup = get_setup(name)
    folder = os.path.join(get_esa_dir(), setup["path"])
    data = {}
    for key, filename in FILES.items():
        path = os.path.join(folder, filename)
        if not os.path.exists(path):
            raise FileNotFoundError("Mungon skedari: " + path)
        data[key] = np.load(path)

    n = setup["num_cubes"]
    for key in ("init_pos", "target_pos"):
        if data[key].shape != (n, 3):
            raise ValueError(f"{name}: {key} ka formë {data[key].shape}, pritej ({n}, 3)")
        # Dy kube s'mund të jenë në të njëjtin vend
        if len(np.unique(data[key], axis=0)) != n:
            raise ValueError(f"{name}: {key} ka pozicione të dyfishta")
    for key in ("init_types", "target_types"):
        if len(data[key]) != n:
            raise ValueError(f"{name}: {key} ka {len(data[key])} elemente, pritej {n}")

    # Çdo tip duhet të ketë po aq kube sa vende të synuara
    a = np.unique(data["init_types"], return_counts=True)
    b = np.unique(data["target_types"], return_counts=True)
    if not (np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])):
        raise ValueError(f"{name}: numri i kubeve për tip nuk përputhet me target-in")
    return data


@contextmanager
def _inside_esa_dir():
    """Kalon përkohësisht në dosjen e ESA-s dhe kthehet prapa në fund.

    UDP-ja i hap skedarët me shtigje relative, por nuk duam që pjesa tjetër
    e projektit (p.sh. ruajtja në results/) të preket nga një os.chdir i përhershëm.
    """
    old = os.getcwd()
    os.chdir(get_esa_dir())
    try:
        yield
    finally:
        os.chdir(old)


def load_udp(name="ISS"):
    """Programi zyrtar i ESA-s që jep fitness-in."""
    ensure_esa_path()
    with _inside_esa_dir():
        from programmable_cubes_UDP import programmable_cubes_UDP
        return programmable_cubes_UDP(name)


def official_fitness(udp, x, init_pos):
    """Fitness-i zyrtar i një kromozomi (negativ = më mirë; -1 është ideali).

    init_pos jepet shprehimisht, kështu që UDP-ja nuk ka nevojë të lexojë
    skedarë nga disku dhe thirrja punon nga cilado dosje.
    """
    x = np.asarray(x, dtype=int)
    if x[-1] != -1:
        raise ValueError("Kromozomi duhet të mbarojë me -1")
    return float(udp.fitness(x, initial_configuration=np.array(init_pos))[0])