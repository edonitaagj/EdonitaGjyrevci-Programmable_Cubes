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

## BRKGA – Biased Random-Key Genetic Algorithm (renditja e ndërtimit)

### Ideja
Kubet që mbeten pa vend mbeten sepse renditja e ndërtimit i mbyll. BRKGA kërkon
renditjen më të mirë me algoritëm gjenetik:
- Individi: një numër në [0,1) për çdo qelizë të formës (random key).
  prioriteti(x) = shtresa(x) - 2 * g(x); individi me g = 0 është renditja e hybrid-it.
- Dekoderi: ndërtuesi i hybrid-it me këtë renditje -> zgjidhje e vlefshme.
- Vlerësimi: 0.9*C/n - 0.1*L/Lmax (si te ESA).
- Çdo brez: elita 20% kalon e pandryshuar, mutantë 15% të rinj, pjesa tjetër
  bashkim elita x tjetër (gjeni merret nga prindi elitë me probabilitet 0.7).
- Në fund: kërkimi lokal i hybrid-it (derë/gërmim) mbi disa ndërtime, paralelisht.
- Krahasohet me zgjidhjen më të mirë të ruajtur (hybrid.json / brkga.json):
  rezultati nuk bie kurrë nën të.

### Versionet e kodit
- v1: kërkimi lokal vetëm mbi individin më të mirë.
- v2: kërkimi lokal paralel mbi 7 individët më të mirë (një për çdo worker).
- v3 (multi-start): kërkimi lokal nga ndërtime TË NDRYSHME nga gjithë evolucioni,
  përfshirë pikënisjen e hybrid-it; main.py krahasohet me më të mirin nga
  hybrid.json dhe brkga.json.
- Windows: proceset paralele me "spawn" (Windows nuk e ka "fork").
- Testet: python -m tests.test_brkga -> 6 teste, të gjitha kaluan.

### Rezultatet (kompjuteri im, 8 bërthama, --workers 7)

ISS (v1)
python main.py brkga ISS --population 16 --generations 40 --workers 7
fitness -0.9872 | 148/148 kube | 587 komanda | 298.6 s
Më e mira në brezin 33 nga 40. Hybrid: 659 komanda -> BRKGA: 587 (-72).
Zgjidhja vjen nga brkga. REZULTATI MË I MIRË PËR ISS.

Enterprise (v2)
python main.py brkga Enterprise --population 7 --generations 12 --workers 7 --time 5400 --polish-time 3600
Ndërtimi më i mirë: 1435 kube (brezi 2).
Kërkimi lokal mbi 7 individë: 1445–1456 kube (më i miri nisi nga ndërtimi 1425!).
fitness -0.9725 | 1455/1472 kube | 8712 komanda | 6906.5 s (~1 orë 55 min)
Hybrid: 1453 / 9498 -> BRKGA: 1455 / 8712. Zgjidhja vjen nga brkga.

JWST (v1)
python main.py brkga JWST --population 14 --generations 20 --workers 7 --time 3600 --polish-time 1800
Ndërtimi më i mirë: 620 kube (hybrid: 610). Kërkimi lokal: 620 -> 632.
632 < 635 -> u mbajt hybrid-i (-0.9626). 3773.6 s.

JWST (v2, 7 kërkime paralele)
Të 7 nisën nga i njëjti ndërtim (620): 628–632 kube.
632 < 635 -> u mbajt hybrid-i (-0.9626). 4175.7 s.

JWST (v3, multi-start)
python main.py brkga JWST --population 14 --generations 10 --workers 7 --time 2100 --polish-top 21 --polish-time 1200
21 kërkime lokale nga 21 ndërtime të ndryshme: 626–635 kube.
Më i miri 635 / 4593 komanda < hybrid 635 / 4485 -> u mbajt hybrid-i (-0.9626). 4116.6 s.
Shënim: results/JWST/brkga.json përmban zgjidhjen e hybrid-it.

### Përfundime
- Pjesa gjenetike gjen renditje më të mira: ndërtimi rritet nga 610 në 620 (JWST)
  dhe ISS arrin 148/148 me 72 komanda më pak.
- Rezultati pas kërkimit lokal varet më shumë nga PIKËNISJA sesa nga sa i mirë është
  ndërtimi (Enterprise: 1425 -> 1456). Prandaj u shtua multi-start (v3).
- Në JWST, kërkimi lokal (derë/gërmim) ndalet te 635 kube me çdo pikënisje: ky është
  kufiri i kësaj familjeje kërkimesh. Kjo motivoi algoritmin tjetër: Tunnel LNS.
- Popullata 7 ishte e vogël për Enterprise (evolucioni ngeci pas brezit 2).

## Tunnel LNS – tuneli me kosto minimale + zinxhir

### Ideja
Pas hybrid/BRKGA mbeten vende bosh brenda formës. Dijkstra (kosto 0 për qelizë të
lirë, 1 për çdo kub që duhet hequr, me lëvizjet e vërteta të pivotimit të ESA-s) gjen
tunelin nga jashtë deri te vendi bosh me sa më pak kube për t'u hequr.
LNS: (1) kubet e tunelit parkohen nga jashtë brenda, (2) vendi mbushet me një kub të
lirë që NUK është nga tuneli, (3) kubet e tunelit kthehen në rend të kundërt.
Zinxhiri: nëse kubi i fundit i tunelit s'kthehet dot, vrima zhvendoset një qelizë më
jashtë; procesi përsëritet mbi vrimën e re. Vendet e sapombushura janë "të ngrira"
(tuneli i ri s'kalon nëpër to). Nëse një kub i tunelit është vetë i bllokuar, hapet
nën-tuneli i tij. Pranohet vetëm nëse fitness-i rritet.
Nis nga zgjidhja më e mirë e ruajtur (hybrid/brkga/tunnel).

### Gjetjet gjatë zhvillimit
- Vendet bosh të JWST-së bllokohen nga vetëm 1–4 kube (jo 24 si te gërmimi).
- refill i hybrid-it fuste kubin e tunelit te vendi bosh dhe e nxirrte prapë.
- Pa ngrirje, dy vrima fqinje ndërronin vend pa fund (lëkundje).

### Testet: python -m tests.test_tunnel -> 3 teste kaluan
(JWST nga ndërtimi i thjeshtë: 610 -> 638 kube vetëm me tunel)

### Rezultatet
ISS:        nis nga brkga.json  -> -0.9872 | 148/148   | 587 komanda  | 3.7 s
JWST:       nis nga hybrid.json -> -0.9708 | 640/643   | 4881 komanda | 14.4 s (635 -> 640)
Enterprise: nis nga brkga.json  -> -0.9836 | 1469/1472 | 9543 komanda | 18.2 s (1455 -> 1469)

### Përfundim
Tuneli zgjidhi pikërisht nën-problemin ku ngecnin metodat e tjera (vendet e mbyllura).
Zinxhiri BRKGA (renditja, më pak komanda) -> Tunnel (vendet e thella) dha rezultatin
më të mirë për Enterprise. Enterprise: -0.9836 (vendi i parë i ESA-s: -0.985).

## Tunnel LNS – rregullim (21.11)
Kur një kub i tunelit nuk ishte në vend të synuar (p.sh. kub i parkuar), zinxhiri e
trajtonte qelizën e tij si "vrimë" dhe ndalej me KeyError. Tani si vrima numërohen
vetëm vendet e formës së synuar. Te të dhënat tona rasti nuk ndodhi, prandaj
rezultatet nuk ndryshuan (ISS 148/148, JWST 640/643, Enterprise 1469/1472).
Testet: python -m tests.test_tunnel -> të gjitha kaluan.

## Analiza: ku humbet fitness-i tani
Pas tunelit, komandat kushtojnë më shumë se kubet që mbeten:
- JWST: 3 kube ≈ 0.006 fitness, komandat ≈ 0.023 fitness
- Enterprise: 3 kube ≈ 0.003 fitness, komandat ≈ 0.014 fitness
Komandat e ndërmjetme (parkime, gërmime, tunele):
- JWST: 1140 nga 4881 (23%), 146 kube lëvizin më shumë se një herë
- Enterprise: 2222 nga 10387 (21%), 304 kube lëvizin më shumë se një herë

## Eksperimente që NUK u përdorën (rezultati nuk u përmirësua)

1. bfs_refinement – shkurtimi i çdo segmenti me BFS
   ISS 659 -> 659, JWST 4485 -> 4484, Enterprise 9498 -> 9497 komanda.
   Arsyeja: ndërtuesi i gjen tashmë rrugët më të shkurtra me BFS.

2. Kërkim i thellë me pranim të butë (Threshold Accepting) nga JWST 635
   Pranon edhe ndryshime pak më të këqija, gërmim deri në 60 kube.
   2 procese x 25 min, ~24 000 prova -> 635 kube (asnjë përmirësim).

3. Rindërtimi i zonës rreth 3 kubeve të fundit të JWST-së
   Hiqen të gjithë kubet në rrezen 1, 2, 3 dhe zona rindërtohet nga brenda.
   Rezultati: 640 ose më pak kube, me 200–1500 komanda më shumë.
   Arsyeja: 3 vendet e fundit formojnë një xhep ku vendet bllokojnë njëri-tjetrin.

4. BRKGA + tunel direkt (pa kërkimin lokal të hybrid-it)
   6 ndërtime të rastësishme të JWST-së -> tunel: 634–640 kube, 4969–5765 komanda,
   fitness -0.958 deri -0.968 (më keq se -0.9708).
   Arsyeja: tuneli shton shumë komanda kur nis nga ndërtim i papërpunuar.

5. Heqja e devijimeve (shortcut): kubi shkon direkt te vendi i fundit, pa parkim
   Çdo ndryshim verifikohet duke rilojtur gjithë zgjidhjen në simulatorin e ESA-s.
   JWST: 229 prova, 17 të pranuara, 4881 -> 4851 komanda (+0.0001 fitness) në 8 min.
   Arsyeja: pothuajse të gjitha lëvizjet e ndërmjetme janë të domosdoshme.

## Përfundimi i optimizimit
| Problemi   | Fitness | Kube           | Algoritmi       |
|------------|---------|----------------|-----------------|
| ISS        | -0.9872 | 148/148 (100%) | BRKGA           |
| JWST       | -0.9708 | 640/643 (99.5%)| Hybrid -> Tunnel|
| Enterprise | -0.9836 | 1469/1472 (99.8%)| BRKGA -> Tunnel |
Vendi i parë i ESA-s: ISS -0.991, Enterprise -0.985.

## Tunnel LNS v2 – të gjitha kubet në vend (21.11)

### Çka u përmirësua
Pas v1 mbetën 3 kube në JWST dhe 3 në Enterprise. Analiza tregoi dy shkaqe të ndryshme:

1. XHEPAT (JWST). Vendet e mbetura ishin fqinje dhe bllokonin njëra-tjetrën. Zinxhiri
   merrte gjithmonë të njëjtat vendime (tuneli i parë, kubi më i afërt, vrima e parë),
   prandaj vrima sillej në rreth: (11,7,3) -> (11,6,3) -> (11,7,3) ...
   Zgjidhja: PROVAT E RASTËSISHME. Për çdo vend bosh, pas provës së përcaktuar bëhen
   edhe `attempts` (150) prova me vendime të rastësishme:
   - Dijkstra zgjedh rastësisht midis tuneleve me të njëjtën kosto,
   - kubi që mbush vendin zgjidhet nga disa kandidatë me rrugë të ngjashme,
   - vrima tjetër e zinxhirit zgjidhet rastësisht, gjatësia e zinxhirit 10–30.
   Pranohet vetëm nëse fitness-i rritet.

2. BURIMI I MBYLLUR (Enterprise). Vendet bosh ishin të hapura (tuneli kushtonte 0),
   por 2 kubet e lirë të tipit të duhur, në (19,11,8) dhe (19,9,8), ishin vetë të
   mbyllur brenda strukturës.
   Zgjidhja: TUNELI I BURIMIT. Kur asnjë kub i lirë nuk arrin te vendi bosh, gjendet
   me Dijkstra tuneli i kubit të lirë drejt jashtë, kubet e tij parkohen, kubi shkon
   te vendi bosh, dhe kubet e tunelit kthehen.

main.py: opsioni i ri --attempts (parazgjedhje 150).
Testet: python -m tests.test_tunnel -> të gjitha kaluan
(nga ndërtimi i thjeshtë: ISS 145 -> 146, JWST 610 -> 640).

### Rezultatet (verifikuar me fitness-in zyrtar të ESA-s)
ISS:        -0.9872 | 148/148   | 587 komanda  (pa ndryshim, ishte i plotë)
JWST:       -0.9753 | 643/643   | 5187 komanda | 13.7 s (640 -> 643, me 3 prova të rastësishme)
Enterprise: -0.9860 | 1472/1472 | 9740 komanda | 19.5 s (1469 -> 1472)

### Përfundimi
TË GJITHA KUBET NË VEND NË TË TRE PROBLEMET.
Enterprise -0.9860 është më i mirë se -0.985 i vendit të parë në tabelën e ESA-s.
Zinxhiri përfundimtar:
- ISS:        BRKGA
- JWST:       Hybrid -> Tunnel LNS
- Enterprise: BRKGA -> Tunnel LNS
Fitness-i tani humbet vetëm nga numri i komandave.

## Tunnel LNS v3 – më pak komanda (22.11)

### Çka u përmirësua
Pasi të gjitha kubet u vendosën, fitness-i humbet vetëm nga komandat. Tuneli pranonte
provën e PARË që vendoste një kub, edhe kur ishte e shtrenjtë: i njëjti kub mund të
vendoset me 50 ose me 120 komanda.
- best_of (--best-of 10): për çdo vend bosh mblidhen deri në 10 prova të suksesshme
  dhe zbatohet ajo me fitness-in më të lartë (më pak komanda).
- main.py: --start (nga cili rezultat i ruajtur niset tuneli), --seeds (disa seed,
  mbahet më i miri), dhe një rezultat më i dobët NUK e mbishkruan më të mirin e ruajtur.

### Rezultatet
python main.py tunnel JWST --start hybrid --best-of 10 --seeds 5
python main.py tunnel Enterprise --start brkga --best-of 10 --seeds 5
JWST:       643/643   | 5187 -> 4933 komanda | -0.9753 -> -0.9765
Enterprise: 1472/1472 | 9740 -> 9521 komanda | -0.9860 -> -0.9863
Seed-et japin 4939–4964 (JWST) dhe 9539–9565 (Enterprise): rezultat i qëndrueshëm.

## Analiza: ku shkojnë komandat (22.11)
JWST (4933): ndërtimi ~3450 (70%), kërkimi lokal i hybrid-it ~1030 (21%), tuneli ~450 (9%).
ISS (587): asnjë kub nuk parkohet; 126 kube lëvizin nga një herë, mesatarisht 4.66 komanda.
Kubet që ishin të sakta që në fillim (22) nuk lëvizen.

## Eksperimente që NUK u përdorën (22.11 – 04.12)
1. Ndërtues me caktim global (algoritmi Hungarez).
   Hipoteza: kubet udhëtojnë shumë sepse ndërtuesi zgjedh kubin më të afërt (greedy).
   ISS: distanca Manhattan 750, minimumi Hungarez ~478.
   Rezultati: distanca 750 -> 630 (-16%), por komandat 646 -> 633 (vetëm -2%).
   Edhe brenda BRKGA: 594–600 komanda (më keq se 587).
   Përfundim: komandat varen nga rrugët mbi sipërfaqen e strukturës, jo nga distanca.
2. Ndërtim -> tunel direkt (pa kërkimin lokal të hybrid-it), JWST:
   4947 komanda, kurse me kërkimin lokal në mes 4808. Kërkimi lokal duhet.
3. BRKGA + tunel për ISS: ndërtimet më të mira kanë tashmë 148/148, kështu që tuneli
   s'ka çka të plotësojë. ISS mbetet 587.

## BRKGA me --finish-tunnel (23.11 – 04.12)
### Ideja
Më parë BRKGA zgjidhte kandidatin më të mirë PARA plotësimit; kandidatët me pak më pak
kube por shumë më pak komanda hidheshin poshtë. Tani çdo kandidat plotësohet me Tunnel LNS
dhe krahasohen zgjidhjet e PLOTA.
### Rezultati (JWST)
python main.py brkga JWST --population 14 --generations 10 --workers 7 --time 2100
  --polish-time 1500 --polish-top 21 --finish-tunnel 10
JWST: 4933 -> 4525 komanda | -0.9765 -> -0.9784 (kandidati më i mirë nisi nga 618 kube).

## Tunnel LNS v4 – rrëshqitja e vrimës (04.12)
### Ideja
Plotësimi i kubeve të fundit kushtonte ~46–48 komanda për kub: bllokuesi parkohej jashtë,
kubi i ri vinte nga jashtë, bllokuesi kthehej. Ide e re (si loja me 15 pllaka): nëse kubi
bllokues ka të njëjtin tip si vrima, ai rrëshqet direkt në vrimë (1–2 komanda) dhe vrima
ngjitet një hap drejt sipërfaqes; përsëritet derisa vrima të arrihet nga jashtë.
Tuneli provon planet me dhe pa rrëshqitje dhe zgjedh më të lirin.
### Rezultatet
JWST (nga hybrid, seed 1): 4939 -> 4852 komanda.
Enterprise (nga brkga 1455/8712, --best-of 10 --seeds 3):
  9521 -> 9332 komanda | -0.9863 -> -0.9866 | 1472/1472 | 242 s
  Kostoja e plotësimit: ~48 -> ~36 komanda për kub.

## Rregullime në main.py (04.12)
- --seed: një ekzekutim me seed të caktuar (popullatë e re në BRKGA).
- --seeds nuk e përsërit më seed 0 (ishte kohë e humbur).
- Kur fiton zgjidhja e ruajtur, brkga.json nuk mbishkruhet më (më parë u humb
  brkga.json i Enterprise 1455/8712; u rikthye me "Discard changes" në GitHub Desktop).

## JWST – 4 seed me BRKGA + finish-tunnel (04–05.12)
seed 11: 4572 | seed 23: 4380 (u ruajt) | seed 42: 4566 | seed 99: 4491 komanda
JWST: -0.9784 -> -0.9791 | 643/643 | 4380 komanda.
Seed-et japin 4380–4572: metoda është e qëndrueshme.
Shënim: brezi 4 i seed 23 zgjati 12 orë sepse kompjuteri ra në gjumë
(Sleep ishte 5 minuta; u ndryshua në Never).

## Benchmark (05.12)
python -m src.evaluation.benchmark --verify
Të 18 zgjidhjet u verifikuan me UDP-në zyrtare të ESA-s: të gjitha OK.
Figurat: results/benchmark.png (fitness), benchmark_kubet.png (% kube),
benchmark_komandat.png (komanda); tabela: results/benchmark.md.

## Gjendja përfundimtare dhe renditja në ESA (05.12)
| Problemi   | Fitness | Kube      | Komanda | Zinxhiri                        | Vendi në ESA |
|------------|---------|-----------|---------|---------------------------------|--------------|
| ISS        | -0.9872 | 148/148   | 587     | BRKGA                           | 3 (1: -0.991) |
| JWST       | -0.9791 | 643/643   | 4380    | BRKGA + kërkim lokal + tunel    | 3 (1: -0.982) |
| Enterprise | -0.9866 | 1472/1472 | 9332    | BRKGA -> Tunnel LNS             | 1 (-0.986)    |
Korrigjim i v2: tabela e ESA-s ka tani -0.986 në vendin e parë për Enterprise
(dërguar në tetor 2026), jo -0.985; me -0.9866 jemi mbi të.