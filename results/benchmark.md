# Krahasimi i algoritmeve

| Algoritmi | ISS fitness | ISS kube | ISS komanda | JWST fitness | JWST kube | JWST komanda | Enterprise fitness | Enterprise kube | Enterprise komanda |
|---|---|---|---|---|---|---|---|---|---|
| Greedy | -0.8097 | 125/148 | 358 | -0.6368 | 465/643 | 1512 | -0.7505 | 1195/1472 | 3931 |
| Lookahead | -0.9866 | 148/148 | 617 | -0.8891 | 595/643 | 3119 | -0.9312 | 1405/1472 | 6809 |
| ILS | -0.9858 | 148/148 | 651 | -0.9087 | 607/643 | 4055 | -0.9542 | 1434/1472 | 8550 |
| Hybrid | -0.9857 | 148/148 | 659 | -0.9626 | 635/643 | 4485 | -0.9696 | 1453/1472 | 9498 |
| BRKGA | **-0.9872** | 148/148 | 587 | **-0.9791** | 643/643 | 4380 | -0.9725 | 1455/1472 | 8712 |
| Tunnel LNS | **-0.9872** | 148/148 | 587 | -0.9765 | 643/643 | 4933 | **-0.9866** | 1472/1472 | 9332 |
| Vendi 1 në ESA | -0.991 | – | – | -0.982 | – | – | -0.986 | – | – |

- ISS: më i miri BRKGA — fitness -0.9872, 148/148 kube, 587 komanda (vendi 1 në ESA: -0.991)
- JWST: më i miri BRKGA — fitness -0.9791, 643/643 kube, 4380 komanda (vendi 1 në ESA: -0.982)
- Enterprise: më i miri Tunnel LNS — fitness -0.9866, 1472/1472 kube, 9332 komanda (vendi 1 në ESA: -0.986)
