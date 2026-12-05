# Programmable Cubes – ESA SpOC 3

Projekt në lëndën **Dizajni dhe Analiza e Algoritmeve**, Fakulteti i Inxhinierisë Elektrike dhe Kompjuterike, Universiteti i Prishtinës.

Zgjidhja e sfidës [SpOC 3: Programmable Cubes](https://optimise.esa.int/challenge/spoc-3-programmable-cubes/About) të Agjencisë Evropiane të Hapësirës (ESA). Një grup kubesh që mund të rrotullohen (pivotojnë) rreth fqinjëve të tyre duhet të rirregullohet, me një komandë në një kohë, në formën e synuar: stacioni hapësinor **ISS** (148 kube), teleskopi **JWST** (643 kube) dhe anija **USS Enterprise** (1472 kube).

## Rezultatet

Të gjitha kubet vendosen saktë në të tri problemet. Çdo rezultat është verifikuar me kodin zyrtar të vlerësimit të ESA-s.

| Problemi   | Fitness  | Kube të sakta | Komanda | Zinxhiri i algoritmeve               | Vendi 1 në ESA |
|------------|----------|---------------|---------|--------------------------------------|----------------|
| ISS        | −0.9872  | 148 / 148     | 587     | BRKGA                                | −0.991         |
| JWST       | −0.9791  | 643 / 643     | 4380    | BRKGA + kërkim lokal + Tunnel LNS    | −0.982         |
| Enterprise | −0.9866  | 1472 / 1472   | 9332    | BRKGA → Tunnel LNS                   | −0.986         |

Fitness-i i ESA-s jep 90% peshë kubeve të sakta dhe 10% numrit të komandave (sa më pak, aq më mirë). Vlera më afër −1 është më e mirë.

![Fitness-i i algoritmeve](results/benchmark.png)

## Algoritmet

| Algoritmi | Skedari | Ideja |
|-----------|---------|-------|
| Greedy | `src/algorithms/greedy.py` | Për çdo vend, kubi më i afërt me BFS. I shpejtë, por mbyll vende që nuk arrihen më. |
| Lookahead | `src/algorithms/lookahead.py` | Mbush së pari vendin më të kufizuar dhe refuzon lëvizjet që mbyllin vende të tjera; parkim dhe vendosje e detyruar. |
| ILS | `src/algorithms/iterated_local_search.py` | Iterated Local Search: hap "dyer" në strukturë, rindërton dhe pranon vetëm përmirësimet. |
| Hybrid | `src/algorithms/hybrid.py` | Ndërtim sipas shtresave (nga brenda jashtë) + ILS + gërmim (LNS). |
| BRKGA | `src/algorithms/brkga.py` | Algoritëm gjenetik (Biased Random-Key) që kërkon renditjen më të mirë të ndërtimit; ndërtuesi i hybrid-it është dekoderi. |
| Tunnel LNS | `src/algorithms/tunnel_lns.py` | Dijkstra / 0-1 BFS gjen tunelin me sa më pak kube për t'u hequr deri te një vend bosh; zinxhir tunelesh, rrëshqitje e vrimës, tunel për kubin e mbyllur. |

Mjetet bazë: pikat e artikulimit me algoritmin e Tarjan-it (`connectivity.py`), BFS dhe rrugët më të shkurtra (`pathfinding.py`), caktimi optimal me algoritmin Hungarez (`assignment.py`).

Përshkrimi i plotë i çdo prove, i rezultateve dhe i eksperimenteve që nuk funksionuan është te [`lab_notebook.md`](lab_notebook.md).

## Instalimi

Kërkohet Python 3.10 ose më i ri.

```
pip install numpy scipy numba matplotlib
```

Kodi i vlerësimit dhe të dhënat e problemeve vijnë nga repozitori zyrtar i ESA-s:

```
git clone https://github.com/esa/SpOC3.git
```

Projekti e gjen vetë dosjen `SpOC3/Challenge 3 Programmable Cubes` nëse ajo është brenda dosjes së projektit, pranë saj ose në dosjen e përdoruesit. Përndryshe vendos rrugën me dorë:

```
# PowerShell (Windows)
$env:ESA_DIR = "C:\rruga\deri\SpOC3\Challenge 3 Programmable Cubes"
# Linux / macOS
export ESA_DIR="/rruga/deri/SpOC3/Challenge 3 Programmable Cubes"
```

## Përdorimi

Çdo algoritëm ekzekutohet me `main.py`. Problemi mund të jetë `ISS`, `JWST`, `Enterprise` ose `all`.

```
python main.py greedy all
python main.py lookahead all
python main.py ils all
python main.py hybrid all
python main.py brkga ISS --population 16 --generations 40 --workers 7
python main.py tunnel all
```

Çdo zgjidhje rilojhet në simulatorin e ESA-s, fitness-i llogaritet me UDP-në e tyre dhe ruhet te `results/<problemi>/<algoritmi>.json`. Një rezultat i ri nuk e mbishkruan kurrë një rezultat më të mirë të ruajtur.

### Riprodhimi i rezultateve më të mira

Kohët janë për një kompjuter me 8 bërthama (`--workers 7`).

```
# ISS (~5 min)
python main.py brkga ISS --population 16 --generations 40 --workers 7

# JWST (~1.5 orë për një seed)
python main.py hybrid JWST
python main.py brkga JWST --population 14 --generations 10 --workers 7 --time 2100 --polish-time 1500 --polish-top 21 --finish-tunnel 10 --seed 23

# Enterprise (~2.5 orë)
python main.py hybrid Enterprise
python main.py brkga Enterprise --population 7 --generations 12 --workers 7 --time 5400 --polish-time 3600
python main.py tunnel Enterprise --start brkga --best-of 10 --seeds 3
```

Opsionet kryesore: `--workers` (procese paralele), `--seed` / `--seeds` (rastësia), `--time` (kufiri i kohës në sekonda), `--finish-tunnel` (BRKGA i plotëson kandidatët me tunel), `--start` dhe `--best-of` (për tunelin). Lista e plotë: `python main.py -h`.

### Krahasimi dhe vizualizimi

```
python -m src.evaluation.benchmark --verify            # tabela + 3 grafikë, verifikim me kodin e ESA-s
python -m src.visualization.visualize all tunnel       # figura PNG të strukturës përfundimtare
python -m src.visualization.viewer                     # shikues 3D interaktiv: results/viewer.html
```

### Testet

```
python -m tests.test_phase1
python -m tests.test_phase2
python -m tests.test_ils
python -m tests.test_hybrid
python -m tests.test_brkga
python -m tests.test_tunnel
```

## Struktura

```
main.py                       ekzekutimi i algoritmeve dhe verifikimi zyrtar
lab_notebook.md               ditari i eksperimenteve
src/
  config.py                   rrugët, problemet, gjetja e kodit të ESA-s
  data_loader.py              leximi i problemeve dhe UDP-ja e ESA-s
  simulator.py                simulatori i lëvizjeve (mbi kodin e ESA-s)
  chromosome.py               zgjidhja si kromozom, heqja e komandave të kota
  connectivity.py             fqinjët, pikat e artikulimit (Tarjan)
  pathfinding.py              BFS, rrugët më të shkurtra, sipërfaqja e lëvizjeve
  assignment.py               caktimi kub -> vend (Hungarez), kufiri i poshtëm
  heuristics.py
  algorithms/                 greedy, lookahead, ILS, hybrid, BRKGA, Tunnel LNS
  evaluation/                 fitness-i, benchmark-u
  visualization/              figurat PNG dhe shikuesi 3D
tests/                        testet e çdo faze dhe algoritmi
results/                      zgjidhjet (.json), figurat dhe tabela e krahasimit
```

## Autorja

Edonita Gjyrevci, Universiteti i Prishtinës, 2026.