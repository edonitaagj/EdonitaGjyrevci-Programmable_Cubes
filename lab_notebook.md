## 15.11.2026 — Faza 1: baza e projektit

**Çka u bë:** ngarkimi i të dhënave, zarfi rreth simulatorit të ESA-s,
formati i kromozomit, fitness-i i llogaritur vetë, caktimi kub -> vend
(algoritmi hungarez) dhe testet.

**Testet:** `python -m tests.test_phase1` — të 8 testet kaluan.

| Problemi   | Kube | Të sakta në fillim | 1 kub vlen   | Kufiri i poshtëm |
|------------|------|--------------------|--------------|------------------|
| ISS        | 148  | 22                 | 365 komanda  | 239 lëvizje      |
| JWST       | 643  | 143                | 420 komanda  | 1070 lëvizje     |
| Enterprise | 1472 | 336                | 611 komanda  | 2246 lëvizje     |

**Vëzhgime:**
- Vetëm 701 nga 3000 lëvizje të rastësishme janë të lejuara (~23%).
- Fitness-i ynë përputhet saktësisht me atë zyrtar.
- `compact` duhet së pari të heqë lëvizjet e pavlefshme, pastaj të anulojë
  çiftet; ndryshe ndryshon gjendja përfundimtare.
- Saktësia e kubeve vlen shumë më tepër se numri i komandave.

**Hapi tjetër:** pikat e artikulimit (connectivity.py) dhe BFS për një kub
(pathfinding.py).