## Faza 1: baza e projektit perfundoi 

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

## Faza 2 perfundoi

**Çka u bë:** ne kete faze kemi bere gjetjen e rruges me te shkurter per nje kub, me kubet tjera te palevizura ne skripten pathfinding.py, si dhe kemi gjetur se cilat kube mund te levizin permes skriptes connectivity.py

**Testet:** `python -m tests.test_phase2` — të gjitha testet kaluan.

Këtu kemi dhe rezultatet:

  ISS: 62 nga 148 kube mund të lëvizin (Tarjan: 0.5 ms)
  JWST: 268 nga 643 kube mund të lëvizin (Tarjan: 3.2 ms)
  Enterprise: 644 nga 1472 kube mund të lëvizin (Tarjan: 5.0 ms)
test_moves_equal_esa
  ISS: 62 kube të kontrolluara, 219 lëvizje identike
  JWST: 150 kube të kontrolluara, 420 lëvizje identike
  Enterprise: 150 kube të kontrolluara, 469 lëvizje identike
test_paths_replay_in_official_simulator
  ISS: mesatarisht 348 qeliza të arritshme, rrugë deri 23 komanda, BFS i plotë 4.3ms
  JWST: mesatarisht 1264 qeliza të arritshme, rrugë deri 24 komanda, BFS i plotë 16.0 ms
  Enterprise: mesatarisht 2633 qeliza të arritshme, rrugë deri 44 komanda, BFS i plotë 32.4 ms
test_nearest_goal

Të gjitha testet kaluan.

**Hapi tjetër:** krijimi i algortimit greedy dhe testimi se sa efikas ky algoritem eshte.

### Greedy konstruktiv
`python main.py greedy all` — të verifikuara me fitness-in zyrtar.

| Problemi   | Fitness | Kube të sakta | Komanda | Koha   | Të pavendosur | Prej tyre "ura" |
|------------|---------|---------------|---------|--------|---------------|-----------------|
| ISS        | -0.8097 | 125 / 148     | 358     | 6.5 s  | 23            | 16              |
| JWST       | -0.6368 | 465 / 643     | 1512    | 14.9 s | 178           | 118             |
| Enterprise | -0.7505 | 1195 / 1472   | 3931    | 69.4 s | 277           | 185             |

**Vëzhgime:**
- Greedy zgjedh gjithmonë kubin me rrugën më të shkurtër deri te një vend i lirë.
- Rreth dy të tretat e kubeve që mbeten pa u vendosur janë pika artikulimi
  ("ura"): nuk guxojnë të lëvizin sepse do ta ndanin strukturën.
- Pjesa tjetër nuk e arrin dot asnjë vend të lirë të tipit të vet.
- JWST del më dobët se dy të tjerat.