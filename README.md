---
tags:
  - flora2050
  - piante
  - terminale
  - leggimi
---

# flora

[Flora2050](https://flora2050.github.io/?lang=it) nel terminale: cerchi una pianta di Francia o Italia per nome italiano, francese o latino e ne leggi la scheda, con foto, fioritura, esposizione, terreno, carta di diffusione, clima 2050 e vivai *Végétal local*.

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

La finestra (`flora -g`) richiede anche [PySide6](https://pypi.org/project/PySide6/).

La cartella `~/.local/bin` deve essere nel `PATH`.

## Tasti

| Tasto | Che cosa fa |
|---|---|
| Invio | scheda sul sito |
| Ctrl-R | scheda RHS |
| Ctrl-F | foto grande |
| Ctrl-W | Wikipedia |
| Ctrl-O | altre schede (INPN, Floriscope…) |
| Ctrl-G | tutte le specie dello stesso genere |
| Ctrl-S | tutte le specie della stessa famiglia |
| Tab | segna più piante |
| Ctrl-P | palette con le piante segnate: sul sito o in CSV |
| Maiusc+frecce | scorre la scheda |

## Dati

Al primo avvio il programma scarica i dati da Flora2050 (circa 6 MB) e li rinnova ogni 30 giorni. Restano in `~/.cache/flora`, con le foto e le descrizioni già viste.

Le palette si salvano nelle sottocartelle di `~/Progetti`. Per usare un'altra cartella: `export FLORA_PROGETTI=~/Documenti/Giardini`.

Con `-l`, il nome del luogo viene cercato tramite il servizio [Photon](https://photon.komoot.io/). Le fonti botaniche sono elencate su [Flora2050](https://flora2050.github.io/); le foto vengono da Wikimedia Commons, con autore e licenza sotto ogni immagine, i testi da Wikipedia.

Roberto dell'Orco, 2026.
