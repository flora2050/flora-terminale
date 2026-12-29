---
tags:
  - flora2050
  - piante
  - terminale
  - leggimi
---

# flora

[Flora2050](https://flora2050.github.io/?lang=it) nel terminale: cerchi una pianta d'Europa per nome italiano, francese, inglese o latino e ne leggi la scheda, con foto, fioritura, esposizione, terreno, carta di diffusione in Francia, Italia ed Europa, clima 2050 e vivai *Végétal local*.

```
flora leccio
flora Quercus             # tutte le querce; funziona anche con la famiglia: flora Fagaceae
flora -l Lecce leccio     # regge il clima di Lecce, oggi e nel 2050?
flora -g                  # in una finestra, con la foto grande
flora --palette           # riapre le palette salvate
```

## Installazione

Servono Linux, Python 3.10 o successivo e [fzf](https://github.com/junegunn/fzf) recente. Le foto si vedono con [chafa](https://hpjansson.org/chafa/) in quasi tutti i terminali, o con `kitten` in Ghostty e kitty.

```
git clone https://github.com/flora2050/flora-terminale.git
mkdir -p ~/.local/bin
ln -s "$PWD/flora-terminale/flora" "$PWD/flora-terminale/palette" ~/.local/bin/
```

Per vedere più foto affiancate serve ImageMagick. La finestra (`flora -g`) richiede anche [PySide6](https://pypi.org/project/PySide6/).

La cartella `~/.local/bin` deve essere nel `PATH`.

## Tasti

`?` mostra tutti i tasti, nel terminale e nella finestra.

| Tasto | Che cosa fa |
|---|---|
| Invio | scheda sul sito |
| Ctrl-N | altre tre foto (di solito ce ne sono una trentina) |
| Ctrl-T | confronta le specie dello stesso genere, una foto ciascuna |
| Ctrl-F | foto grande |
| Ctrl-O | altre schede (RHS, INPN, Floriscope…) |
| Ctrl-G, Ctrl-S | tutte le specie del genere, della famiglia |
| Tab | segna più piante |
| Ctrl-V | vede insieme le piante segnate: foto, calendario delle fioriture, altezze, terreno |
| Ctrl-P | palette con le piante segnate: sul sito o in CSV |

Nella finestra si segna con Ctrl-D e si vede insieme con Ctrl-E.

## Lingue

Italiano, francese e inglese. Il programma segue la lingua del sistema; `flora --lingua fr` la cambia per una volta, il menu in alto a destra nella finestra per sempre.

## Dati

Le piante sono circa 45.000. Quelle di Francia e Italia (9.500) hanno la scheda completa; le altre hanno foto, nomi, diffusione e Wikipedia.

Al primo avvio il programma scarica i dati da Flora2050 (circa 6 MB) e li rinnova ogni 30 giorni. Restano in `~/.cache/flora`, con le foto e le descrizioni già viste.

Le palette si salvano nelle sottocartelle di `~/Progetti`. Per usare un'altra cartella: `export FLORA_PROGETTI=~/Documenti/Giardini`.

Con `-l`, il nome del luogo viene cercato tramite il servizio [Photon](https://photon.komoot.io/). Le fonti botaniche sono elencate su [Flora2050](https://flora2050.github.io/); le foto vengono da Wikimedia Commons e iNaturalist, con autore e licenza sotto ogni immagine, i testi da Wikipedia, la diffusione in Europa da GBIF (elenco delle specie: [10.15468/dl.h5rxpj](https://doi.org/10.15468/dl.h5rxpj)), i nomi comuni che mancano da iNaturalist (`europa.json`).

Roberto dell'Orco, 2026.
