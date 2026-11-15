"""Konfigurimi qendror: shtigjet dhe parametrat e tri problemeve.

Parametrat (numri i kubeve, komandat maksimale, offset-i i fitness-it) lexohen
drejtpërdrejt nga skedarët JSON të ESA-s, që të mos mbajmë kopje që mund të
dalin jashtë sinkronizimit me kodin zyrtar.
"""
import json
import os
import sys
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_DIR = os.path.join(ROOT, "results")

PROBLEM_NAMES = ("ISS", "JWST", "Enterprise")

ALPHA = 0.1          # pesha e numrit të komandave në fitness (si në UDP-në e ESA-s)
BETA = 1 - ALPHA     # pesha e kubeve të sakta


@lru_cache(maxsize=1)
def get_esa_dir():
    """Gjen dosjen e ESA-s: variabla mjedisore ESA_DIR, pastaj vendet e zakonshme."""
    sub = os.path.join("SpOC3", "Challenge 3 Programmable Cubes")
    candidates = [
        os.environ.get("ESA_DIR"),
        os.path.join("/kaggle/working", sub),
        os.path.join(ROOT, sub),
        os.path.join(os.path.dirname(ROOT), sub),
        os.path.join(os.path.expanduser("~"), sub),
    ]
    for c in candidates:
        if c and os.path.isfile(os.path.join(c, "programmable_cubes_UDP.py")):
            return c
    raise FileNotFoundError(
        "Nuk u gjet dosja e ESA-s. Shkarko https://github.com/esa/SpOC3 ose "
        "vendos variablën mjedisore ESA_DIR.")


def ensure_esa_path():
    """Që Python të gjejë kodin e ESA-s (ProgrammableCubes, UDP)."""
    esa = get_esa_dir()
    if esa not in sys.path:
        sys.path.insert(0, esa)
    return esa


@lru_cache(maxsize=None)
def get_setup(name):
    """Parametrat zyrtarë të një problemi, nga problems/<emri>.json i ESA-s.

    Çelësat kryesorë: num_cubes, max_cmds, num_cube_types, fitness_offset, path.
    """
    if name not in PROBLEM_NAMES:
        raise ValueError(f"Problem i panjohur: {name!r}. Zgjidh nga {PROBLEM_NAMES}")
    with open(os.path.join(get_esa_dir(), "problems", name + ".json")) as f:
        return json.load(f)


def results_dir(name):
    """Dosja ku ruhen rezultatet e një problemi (krijohet nëse mungon)."""
    path = os.path.join(RESULTS_DIR, name)
    os.makedirs(path, exist_ok=True)
    return path