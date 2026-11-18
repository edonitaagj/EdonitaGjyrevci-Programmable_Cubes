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

##  Lookahead

`python main.py lookahead <problemi>` — të verifikuara me fitness-in zyrtar.

| Problemi          | Greedy  | Lookahead | Kube të sakta | Komanda | Koha    |
|-------------------|---------|-----------|---------------|---------|---------|
| ISS (30 rinisje)  | -0.8097 | -0.9812   | 147 / 148     | 500     | 109 s   |
| JWST              | -0.6368 | -0.8179   | 558 / 643     | 2531    | 254 s   |
| Enterprise        | -0.7505 | -0.9026   | 1371 / 1472   | 5879    | 1518 s  |

**Çka u zbulua:** urat ishin pasojë, jo shkak. Shkaqet e vërteta:
- vende të synuara që mbylleshin nga kubet përreth para se të mbusheshin;
- kube "zaptues" (mbi një vend të tipit tjetër) që muroseshin brenda.

**Çka shton lookahead mbi greedy:**
1. roja kundër mbylljes: refuzon vendosjet që mbyllin një vend tjetër;
2. parkimi i kubeve që s'kanë ku të shkojnë;
3. vendosja e detyruar kur gjithçka tjetër dështon.

**Rinisjet në ISS (30 seed-e):** nga 136 deri në 147 kube të sakta.
Rezultati varet shumë nga zgjedhja kur dy kube kanë rrugë të barabartë.

**Probleme të hapura:**
- JWST është më i dobëti (85 kube pa vend).
- Enterprise zgjat 25 minuta për një ekzekutim, shumë për rinisje.
- Lookahead përdor më shumë komanda se greedy (parkimet).
##  Lookahead, versioni 2

Verifikuar me fitness-in zyrtar.

| Problemi         | Versioni 1 | Versioni 2 | Kube të sakta | Komanda | Koha  |
|------------------|------------|------------|---------------|---------|-------|
| ISS (40 seed-e)  | -0.9812    | -0.9866    | 148 / 148     | 617     | 209 s |
| JWST (8 seed-e)  | -0.8179    | -0.8891    | 595 / 643     | 3119    | 330 s |
| Enterprise       | -0.9026    | -0.9312    | 1405 / 1472   | 6809    | 95 s  |

**Ndryshimet:**
1. Klasa Surface te pathfinding.py: kujtesë për lëvizjet, fshihet vetëm rreth
   kubit që lëvizi. Rezultate identike, Enterprise nga 25 minuta në 95 sekonda.
2. Vendi më i ngushtë së pari ("më i kufizuari i pari"): vendet renditen sipas
   numrit të hyrjeve dhe mbushet së pari ai me më së paku.

**Shpërndarja e rinisjeve:**
- ISS, 40 seed-e: nga 144 deri në 148 kube; 3 nga 40 arritën 148.
- JWST, 8 seed-e: nga 578 deri në 595 kube.

**Vëzhgime:**
- Roja "e saktë" (a arrihet vendi nga jashtë strukturës) doli më keq se roja
  lokale: më së shumti 145 kube në ISS. Shkaku ende i panjohur.
- Komandat u shtuan (ISS: 617 kundrejt 500), sepse kubi nuk merret më nga më i afërti.
- Kubet e mbetura në JWST dhe Enterprise vijnë nga vendosjet e detyruara,
  që mbyllin vende në brendësi të formës.

**Hapi tjetër:** ILS, që heq kube të vendosur dhe e rindërton pjesën.

##  Iterated Local Search

`python -m tests.test_ils` — të gjitha testet kaluan.
`python main.py ils all` — të verifikuara me fitness-in zyrtar.

| Problemi   | Nisi nga (lookahead) | Pas ILS-it  | Fitness | Komanda | Prova të pranuara | Koha  |
|------------|----------------------|-------------|---------|---------|-------------------|-------|
| ISS        | 145 kube             | 148 / 148   | -0.9858 | 651     | 2 nga 3           | 4 s   |
| JWST       | 591 kube             | 607 / 643   | -0.9087 | 4055    | 16 nga 251        | 408 s |
| Enterprise | 1405 kube            | 1434 / 1472 | -0.9542 | 8550    | 26 nga 276        | 593 s |

**Si punon:** nis nga zgjidhja e lookahead-it; hap një derë (largon një kub të
vendosur pranë një vendi të pambushur), riparon me rregullat e lookahead-it,
dhe e mban ndryshimin vetëm nëse fitness-i përmirësohet. Përndryshe kthehet prapa.

**Vëzhgime:**
- Në ISS, 3 prova mjaftuan për 148 kube; lookahead-it iu deshën 40 rinisje.
- Fitness-i i ISS-it është pak nën lookahead-in me rinisje (-0.9858 kundrejt
  -0.9866), sepse përdor 34 komanda më shumë.
- Kostoja në komanda është e lartë: në JWST rreth 60 komanda për çdo kub të fituar.
- Asnjë nga kubet e mbetur në JWST dhe Enterprise nuk është "urë": vendet e tyre
  mbeten të paarritshme edhe pasi hapet një derë me një ose dy kube.
- Vetëm 6% (JWST) dhe 9% (Enterprise) e provave u pranuan.

**Hapi tjetër:** hybrid, për të ulur numrin  e kubave te parregulluar.

## Hybrid: rendi i çmontimit + gërmimi + disa pikënisje

`python -m tests.test_hybrid` — të gjitha testet kaluan.
`python main.py hybrid ISS`, `python main.py hybrid JWST`,
`python main.py hybrid Enterprise --iterations 3` — të verifikuara me fitness-in zyrtar.

| Problemi   | Fitness | Kube të sakta | Komanda | Koha    |
|------------|---------|---------------|---------|---------|
| ISS        | -0.9857 | 148 / 148     | 659     | 26 s    |
| JWST       | -0.9626 | 635 / 643     | 4485    | 2039 s  |
| Enterprise | -0.9696 | 1453 / 1472   | 9498    | 2241 s  |

**Analiza që e motivoi:**
- Kubet vlejnë shumë më tepër se komandat. Me të gjitha kubet në vend dhe
  numrin aktual të komandave, Enterprise do të dilte rreth -0.988.
- Kubet e mbetura pas ILS-it ishin në brendësi të formës. Për t'i arritur
  duhej të hiqeshin 9 deri në 15 kube; ILS-i heq më së shumti 2.

**Si punon:**
1. Rendi i çmontimit: forma e synuar çmontohet virtualisht nga jashtë
   brenda dhe çdo qelizë merr një shtresë (ISS 11, JWST 13, Enterprise 42).
   Ndërtimi mbush së pari shtresat më të thella.
2. Gërmimi: perturbim i ri në kërkimin lokal; heq 4, 8, 14 ose 24 kube rreth
   një vendi të mbyllur derisa një kub i tipit të duhur të mund të hyjë,
   pastaj e rindërton zonën.
3. Disa pikënisje: alternohen rendi i shtresave dhe rendi i lookahead-it;
   mbahet më e mira.

**Vëzhgime:**
- Vetëm rendi i shtresave e ngriti ndërtimin e JWST-it nga 591 në 610 kube,
  pa asnjë kërkim lokal.
- Rendi i shtresave del më mirë në JWST dhe Enterprise (brendësi të thella);
  rendi i lookahead-it del më mirë në ISS (formë e hollë).
- Për vendet e fundit, gërmimi e bën vendin të arritshëm, por pasi mbushet,
  kubet e gërmuara rreth tij nuk kanë hapësirë për t'u kthyer.
- Hybrid-i shton komanda: JWST 4485, Enterprise 9498.

**Krah