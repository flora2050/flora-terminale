"""Parti comuni a flora e funga: lingua, foto, Wikipedia, carta e numeri dell'Europa."""
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict
from hashlib import sha1
from urllib.parse import quote

CACHE = os.path.expanduser("~/.cache/flora/")
SCELTA_LINGUA = os.path.expanduser("~/.config/flora/lingua")
LINGUE = {"it": "italiano", "fr": "français", "en": "English"}
MESI = {"it": "gen feb mar apr mag giu lug ago set ott nov dic", "fr": "jan fév mar avr mai jun jul aoû sep oct nov déc",
        "en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec"}


# --- lingua --------------------------------------------------------------

def trova_lingua():
    """Opzione --lingua, poi quella scelta nella finestra, poi quella del sistema."""
    if (x := os.environ.get("SCHEDE_LINGUA")) in LINGUE:
        return x
    try:
        with open(SCELTA_LINGUA) as f:
            if (x := f.read().strip()) in LINGUE:
                return x
    except OSError:
        pass
    x = (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "")[:2]
    return x if x in LINGUE else "en"


LINGUA = trova_lingua()
TESTI, _cerca = {}, None


def traduzioni(testo):
    """Righe «italiano | français | English»; ogni programma aggiunge le sue."""
    global _cerca
    for r in testo.strip().splitlines():
        it, fr, en = (x.strip() for x in r.split("|"))
        TESTI[it] = {"fr": fr, "en": en}
    _cerca = re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, sorted(TESTI, key=len, reverse=True))) + r")(?!\w)")


def T(t):
    """Traduce le frasi note dentro un testo; il resto (nomi, numeri) passa com'è."""
    return t if LINGUA == "it" or not t else _cerca.sub(lambda m: TESTI[m[0]][LINGUA], t)


traduzioni("""
Invio | Entrée | Enter
Esc | Échap | Esc
foto | photos | photos
foto grande | grande photo | large photo
altra foto | autre photo | next photo
altre | autres fiches | more
altre schede | autres fiches | more pages
genere | genre | genus
famiglia | famille | family
segna | marque | mark
sito | site | website
apri | ouvrir | open
indietro | retour | back
più d'una | plusieurs | several
(foto non raggiungibile) | (photo inaccessible) | (photo unavailable)
(dati non raggiungibili) | (données inaccessibles) | (data unavailable)
In Europa | En Europe | In Europe
nessuna osservazione in GBIF | aucune observation dans GBIF | no observations in GBIF
osservazioni | observations | observations
osservazioni (GBIF) | observations (GBIF) | observations (GBIF)
Paesi | Pays | Countries
Altre schede (Ctrl-O) | Autres fiches (Ctrl-O) | More pages (Ctrl-O)
Foto su Commons | Photos sur Commons | Photos on Commons
(in francese) | (en français) | (in French)
(in inglese) | (en anglais) | (in English)
(in italiano) | (en italien) | (in Italian)
oggi | aujourd'hui | today
Confronto: le specie di | Comparaison : les espèces de | Compare: the species of
altre specie | autres espèces | more species
torna alla scheda | retour à la fiche | back to the page
confronta con le specie simili | comparer avec les espèces proches | compare with related species
Invio: apri | Entrée : ouvrir | Enter: open
Tasti | Raccourcis | Keys
?: tasti | ? : raccourcis | ?: keys
altre foto | autres photos | more photos
altre tre foto | trois autres photos | three more photos
foto successiva | photo suivante | next photo
confronta le specie dello stesso genere: una foto ciascuna; di nuovo per tornare | compare les espèces du même genre : une photo chacune ; encore pour revenir | compares the species of the same genus: one photo each; again to go back
apre le foto in grande | ouvre les photos en grand | opens the photos full size
apre la foto grande | ouvre la grande photo | opens the large photo
tutte le specie del genere | toutes les espèces du genre | all species of the genus
tutte le specie della famiglia | toutes les espèces de la famille | all species of the family
scheda sul sito Flora2050 | fiche sur le site Flora2050 | page on the Flora2050 website
pagina di Wikipedia | page Wikipédia | Wikipedia page
scheda RHS | fiche RHS | RHS page
altre schede: scegli quale aprire | autres fiches : choisir laquelle ouvrir | more pages: choose which to open
segna o toglie il segno a una pianta | marque ou démarque une plante | marks or unmarks a plant
vede insieme le piante segnate | montre ensemble les plantes marquées | shows the marked plants together
palette con le piante segnate: sito o CSV | palette des plantes marquées : site ou CSV | palette of the marked plants: website or CSV
scorre la scheda | fait défiler la fiche | scrolls the page
svuota la ricerca | vide la recherche | clears the search
esce | quitte | quits
Spazio | Espace | Space
Maiusc-↑↓ | Maj-↑↓ | Shift-↑↓
Invio: sito | Entrée : site | Enter: website
Invio: Wikipedia | Entrée : Wikipédia | Enter: Wikipedia
Ctrl-N: altra foto | Ctrl-N : autre photo | Ctrl-N: next photo
Ctrl-T: foto del genere | Ctrl-T : photos du genre | Ctrl-T: genus photos
Ctrl-F: foto grande | Ctrl-F : grande photo | Ctrl-F: large photo
Ctrl-O: altre schede | Ctrl-O : autres fiches | Ctrl-O: more pages
Ctrl-G: genere | Ctrl-G : genre | Ctrl-G: genus
Ctrl-S: famiglia | Ctrl-S : famille | Ctrl-S: family
Tab: segna | Tab : marquer | Tab: mark
Ctrl-V: vedi insieme | Ctrl-V : voir ensemble | Ctrl-V: view together
Parigi | Paris | Paris
Tolosa | Toulouse | Toulouse
Strasburgo | Strasbourg | Strasbourg
Lione | Lyon | Lyon
""")


# --- rete, con copia locale ----------------------------------------------

def scarica(url, file, attesa=12):
    """Scrive prima un file provvisorio: fzf interrompe spesso l'anteprima a metà."""
    req = urllib.request.Request(url, headers={"User-Agent": "flora-terminale/2.0"})
    with urllib.request.urlopen(req, timeout=attesa) as r:
        dati = r.read()
    os.makedirs(CACHE, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=CACHE)
    with os.fdopen(fd, "wb") as f:
        f.write(dati)
    os.replace(tmp, file)


def pulito(v):
    """Toglie i caratteri di controllo dai testi arrivati dalla rete: nel terminale sarebbero comandi."""
    if isinstance(v, str):
        return "".join(c if c.isprintable() or c == "\n" else " " for c in v)
    if isinstance(v, list):
        return [pulito(x) for x in v]
    return {k: pulito(x) for k, x in v.items()} if isinstance(v, dict) else v


def conserva(url, giorni=90):
    """Una risposta JSON, dalla copia locale se non è troppo vecchia. Errori di rete: OSError."""
    file = f"{CACHE}{sha1(url.encode()).hexdigest()[:20]}.json"
    if not os.path.exists(file) or time.time() - os.path.getmtime(file) > giorni * 86400:
        try:
            scarica(url, file)
        except OSError:
            if not os.path.exists(file):
                raise
    with open(file, encoding="utf-8") as f:
        return pulito(json.load(f))


# --- foto ----------------------------------------------------------------
# Una foto è [indirizzo, crediti]; l'indirizzo è un file di Commons («commons:Nome.jpg») o di iNaturalist.
MISURE = {"piccola": (250, "small"), "media": (500, "medium"), "grande": (1280, "large")}


def immagine(indirizzo, misura="media"):
    """Percorso locale della foto, scaricata se serve; None se non si raggiunge."""
    if indirizzo[0] == "/":                                    # un mosaico già pronto
        return indirizzo
    larga, nome = MISURE[misura]
    if indirizzo.startswith("commons:"):
        url = f"https://commons.wikimedia.org/wiki/Special:FilePath/{quote(indirizzo[8:])}?width={larga}"
    else:
        url = re.sub(r"/square\.", f"/{nome}.", indirizzo)
        url = url.replace("/images/thumb/", f"/images/{ {'piccola': 320, 'media': 640, 'grande': 1280}[misura]}/")
    file = f"{CACHE}{sha1(indirizzo.encode()).hexdigest()[:16]}-{larga}.jpg"
    try:
        if not os.path.exists(file):
            scarica(url, file)
        return file
    except OSError:
        return None


def crediti(nome):
    """«autore (licenza)» di una foto di Commons."""
    try:
        m = conserva("https://commons.wikimedia.org/w/api.php?action=query&prop=imageinfo&iiprop=extmetadata&format=json&formatversion=2"
                     f"&iiextmetadatafilter=Artist%7CLicenseShortName&titles={quote('File:' + nome, safe='')}", 3650)
        m = m["query"]["pages"][0]["imageinfo"][0]["extmetadata"]
        chi, licenza = (" ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.get(c, {}).get("value", ""))).split())
                        for c in ("Artist", "LicenseShortName"))
        return pulito(f"{chi[:80] or 'Wikimedia Commons'} ({licenza})")
    except (OSError, ValueError, KeyError, IndexError):
        return "Wikimedia Commons"


def mushroom_observer(latino, quante=8):
    """Le foto con il voto migliore su Mushroom Observer, una per ritrovamento."""
    try:
        v = conserva(f"https://mushroomobserver.org/api2/images?name={quote(latino)}&detail=high&format=json").get("results", [])
    except (OSError, ValueError):
        return []
    out, visti = [], set()
    for x in sorted(v, key=lambda x: -(x.get("quality") or 0)):
        chi, licenza = x.get("copyright_holder") or "", x.get("license") or ""
        if (chi, x.get("date")) in visti or not x.get("ok_for_export") or (x.get("quality") or 0) < 2:
            continue
        if "Creative Commons" in licenza:
            licenza = "CC BY-NC-SA" if "Non-commercial" in licenza else "CC BY-SA"
        elif "Public Domain" not in licenza:
            continue
        visti.add((chi, x.get("date")))
        out.append([f"https://mushroomobserver.org/images/thumb/{x['id']}.jpg", f"{chi[:80]} ({licenza}, Mushroom Observer)"])
    return out[:quante]


def galleria(latino, commons=None, chi=None, funghi=False):
    """Tutte le foto di una specie: Commons, iNaturalist e, per i funghi, Mushroom Observer (solo licenze Creative Commons)."""
    out, altre = [[f"commons:{commons}", chi or crediti(commons)]] if commons else [], []
    try:
        trovati = conserva(f"https://api.inaturalist.org/v1/taxa?per_page=10&q={quote(latino)}")["results"]
        t = next((x for x in trovati if x["name"] == latino), None) or next((x for x in trovati if x.get("matched_term") == latino), None)
        if t:
            for x in conserva(f"https://api.inaturalist.org/v1/taxa/{t['id']}")["results"][0]["taxon_photos"]:
                p = x["photo"]
                if p.get("license_code"):
                    out.append(inaturalist(p["square_url"], p))
    except (OSError, ValueError, KeyError, IndexError):
        pass
    try:                                                       # le osservazioni europee più apprezzate, una foto ciascuna
        v = conserva(f"{INATURALIST}/observations?taxon_name={quote(latino)}&place_id=97391&quality_grade=research&order_by=votes&per_page=30"
                     "&photo_license=cc0,cc-by,cc-by-nc,cc-by-sa,cc-by-nc-sa&fields=(photos:(url:!t,license_code:!t,attribution:!t))")
        for x in v["results"]:
            if p := next((p for p in x["photos"] if p.get("license_code")), None):
                altre.append(inaturalist(p["url"], p))
    except (OSError, ValueError, KeyError):
        pass
    out += (mushroom_observer(latino) if funghi else []) + altre
    return list({re.sub(r"\?.*", "", x[0]): x for x in out}.values())


INATURALIST = "https://api.inaturalist.org/v2"


def inaturalist(indirizzo, p, prima=""):
    autore = re.sub(r"^\(c\) |, (some|no) rights reserved.*$", "", p.get("attribution") or "")
    return [indirizzo, f"{prima}{autore[:80]} ({p['license_code'].upper()}, iNaturalist)"]


def galleria_genere(genere):
    """Una foto per ogni specie del genere osservata in Europa, dalla più comune; i crediti iniziano con il nome latino."""
    try:
        v = conserva(f"{INATURALIST}/observations/species_counts?taxon_name={quote(genere)}&place_id=97391&quality_grade=research&per_page=100"
                     "&fields=(taxon:(name:!t,default_photo:(square_url:!t,license_code:!t,attribution:!t)))")["results"]
    except (OSError, ValueError, KeyError):
        return []
    voci = [(x["taxon"]["name"], x["taxon"].get("default_photo") or {}) for x in v]
    return [inaturalist(p["square_url"], p, f"{n} · ") for n, p in voci if n.startswith(genere + " ") and p.get("license_code")]


def vista_genere(k, cambia=False):
    """Vero se per la specie k si guardano le foto del genere; con cambia=True passa dall'una all'altra vista."""
    file = CACHE + os.path.basename(sys.argv[0]) + "-vista-genere"
    try:
        with open(file) as f:
            attiva = f.read() == str(k)
    except OSError:
        attiva = False
    if cambia:
        attiva = not attiva
        os.makedirs(CACHE, exist_ok=True)
        with open(file, "w") as f:
            f.write(str(k) if attiva else "")
        scelta_foto("", 1)                                     # si riparte dalla prima foto
    return attiva


def foto_viste(k, latino, *resto):
    """Le foto da mostrare nel terminale: della specie, oppure del suo genere."""
    return vista_genere(k) and galleria_genere(latino.split()[0]) or galleria(latino, *resto)


def mosaico(voci, lato="360x270", taglia=True):
    """Un'immagine sola con le foto affiancate e il nome sotto; voci = [(nome, file)]. None se manca ImageMagick."""
    voci = [(n, f) for n, f in voci if f][:24]
    if not voci or not shutil.which("montage"):
        return None
    file = f"{CACHE}mosaico-{sha1(repr((voci, lato, taglia)).encode()).hexdigest()[:16]}.jpg"
    if not os.path.exists(file):
        n = len(voci)
        colonne = n if n < 4 else 3 if n in (5, 6, 9) else 4 if n <= 12 else 6
        subprocess.run(["montage", "-limit", "memory", "256MiB", "-limit", "map", "512MiB", "-background", "white", "-pointsize", "20",
                        *(x for nome, f in voci for x in ((("-label", nome.replace("%", "%%")) if nome else ()) + (f,))),
                        *(["-resize", lato + "^", "-gravity", "center", "-extent", lato] if taglia else ["-resize", lato]), "-geometry", "+6+6", "-tile", f"{colonne}x", file],
                       stderr=subprocess.DEVNULL)
    return file if os.path.exists(file) else None


def scelta_foto(k, passo=0):
    """Quale foto della specie k si sta guardando; con passo=1 va alla successiva. Vale per l'ultima specie aperta."""
    file = CACHE + os.path.basename(sys.argv[0]) + "-foto-scelta"
    try:
        with open(file) as f:
            chi, n = f.read().split()
    except (OSError, ValueError):
        chi, n = "", "0"
    n = int(n) if chi == str(k) else 0
    if passo:
        os.makedirs(CACHE, exist_ok=True)
        with open(file, "w") as f:
            f.write(f"{k} {n + passo}")
    return n + passo


def disegna(file, colonne, righe):
    dim = f"{colonne}x{righe}"
    out = b""
    if os.environ.get("TERM") in ("xterm-ghostty", "xterm-kitty") and not os.environ.get("TMUX") and shutil.which("kitten"):
        # stream: fzf ridisegna il riquadro più volte e rimanda ogni volta l'immagine intera;
        # con «memory» il terminale può leggerla solo la prima volta, poi sparisce.
        # Un numero fisso per foto evita che due anteprime vicine si cancellino a vicenda.
        numero = int(sha1(os.path.basename(file).encode()).hexdigest()[:6], 16) or 1
        out = subprocess.run(["kitten", "icat", "--transfer-mode=stream", f"--image-id={numero}", "--unicode-placeholder", "--stdin=no",
                              "--align=left", f"--place={dim}@0x0", file],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
    if not out and shutil.which("chafa"):
        out = subprocess.run(["chafa", "--format=symbols", "--animate=off", "-s", dim, file],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout
    sys.stdout.flush()
    sys.stdout.buffer.write(out.rstrip(b"\n") + b"\033[m\n")
    sys.stdout.flush()


def gruppo_foto(k, foto, misura="media"):
    """(immagine, voci, numero della prima): tre foto affiancate, sei con il nome per il genere, una se manca ImageMagick."""
    genere = vista_genere(k)
    n = (6 if genere else 3) if shutil.which("montage") else 1
    inizio = scelta_foto(k) % max(1, -(-len(foto) // n)) * n
    voci = foto[inizio:inizio + n]
    with ThreadPoolExecutor(3) as rete:
        coppie = [(x[1].split(" · ")[0] if genere else "", f) for x, f in zip(voci, rete.map(lambda x: immagine(x[0], misura), voci)) if f]
    file = [f for _, f in coppie]
    if len(file) < 2:
        return (file or [None])[0], voci, inizio
    lato = "1000x1000" if misura == "grande" else "360x270"
    return mosaico(coppie, lato, misura != "grande") or file[0], voci, inizio


def mostra_foto(k, f_galleria):
    """Tre foto affiancate con i loro crediti; f_galleria è il Future di galleria()."""
    if os.environ.get("SENZA_FOTO"):                           # la finestra le mostra da sé
        return
    larga, alta = (int(os.environ.get(f"FZF_PREVIEW_{x}", y)) for x, y in (("COLUMNS", 80), ("LINES", 40)))
    if not (foto := f_galleria.result()):
        return
    file, voci, inizio = gruppo_foto(k, foto)
    genere = voci[0][1].split()[0] if vista_genere(k) else ""
    if genere:
        print(f"\n\033[1;33m{T('Confronto: le specie di')} {genere}\033[0m", flush=True)
    if file:
        disegna(file, min(larga, 130 if len(voci) > 1 else 70), max(8, min(26 if genere else 18, alta * (2 if genere else 1) // (3 if genere else 2))))
        fine = inizio + len(voci)
        conto = f"{inizio + 1}–{fine}/{len(foto)}" if len(voci) > 1 else f"{fine}/{len(foto)}"
        altre = f" · Ctrl-N: {T('altre specie' if genere else 'altre foto')}" if len(foto) > len(voci) else ""
        tasti = f"{altre} · Ctrl-T: {T('torna alla scheda' if genere else 'confronta con le specie simili')}"
        print("\033[2m" + "\n".join(chi for _, chi in voci) + f"\n{conto}{tasti}\033[0m", flush=True)
    else:
        print(f"\033[2m{T('(foto non raggiungibile)')}\033[0m", flush=True)


def wikipedia(latino):
    """(lingua, riassunto, indirizzo): nella lingua scelta, altrimenti in un'altra."""
    for lingua in [LINGUA, *(x for x in ("en", "fr", "it") if x != LINGUA)]:
        file = f"{CACHE}{sha1(latino.encode()).hexdigest()[:16]}-{lingua}.json"
        try:
            if not os.path.exists(file):
                try:
                    scarica(f"https://{lingua}.wikipedia.org/api/rest_v1/page/summary/{quote(latino.replace(' ', '_'), safe='')}", file)
                except urllib.error.HTTPError as e:
                    if e.code != 404:
                        raise
                    os.makedirs(CACHE, exist_ok=True)
                    with open(file, "w") as f:
                        f.write("{}")          # voce inesistente: non richiederla ogni volta
            with open(file, encoding="utf-8") as f:
                v = pulito(json.load(f))
        except (OSError, ValueError):
            continue
        if v.get("type") == "standard" and v.get("extract"):
            testo = " ".join("".join(c if c.isprintable() else " " for c in v["extract"]).split())
            return lingua, testo, f"https://{lingua}.wikipedia.org/wiki/{quote(v['title'].replace(' ', '_'))}"
    return None


CAPITOLI = (("Descrizione", r"Descri[zp]tion|Descrizione|Morfologia|Morphologie|Caratteristiche|Caractéristiques"),
            ("Habitat", r"(Distribuzione e )?[Hh]abitat|Distribuzione|Écologie|Répartition|Distribution|Ecology|(Range|Habitat) and"))


def capitoli(w, massimo=1800):
    """[(nome, testo)]: descrizione e habitat dalla voce di Wikipedia, se è nella lingua scelta. Mai la commestibilità."""
    if not w or w[0] != LINGUA:
        return []
    try:
        titolo_voce = w[2].rsplit("/", 1)[1]
        t = conserva(f"https://{w[0]}.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&format=json&formatversion=2&titles={titolo_voce}")
        pezzi = re.split(r"^== (.+?) ==$", t["query"]["pages"][0]["extract"], flags=re.M)
    except (OSError, ValueError, KeyError, IndexError):
        return []
    out = []
    for nome, forma in CAPITOLI:
        testo = " ".join(pezzi[i + 1] for i in range(1, len(pezzi) - 1, 2) if re.match(forma, pezzi[i]))
        righe, voce = [], ""
        for x in (" ".join(x.split()) for x in testo.splitlines()):
            x = x.strip("= ")
            if not x:
                continue
            if len(x) < 28 and not re.search(r"[.:;,]$", x):   # sottotitoli come «Cappello», «Carne»: in testa al loro paragrafo
                voce = x
                continue
            righe.append((f"\033[1m{voce}\033[0m: " if voce else "") + x)
            voce = ""
        testo = "\n".join(righe)
        if len(testo) > massimo:
            testo = re.sub(r"(?s)(?<=[a-zà-ù0-9)]{2}\.)\s(?!.*[a-zà-ù0-9)]{2}\.\s).*", " […]", testo[:massimo])
        if testo:
            out.append((nome, testo))
    return out


def stampa_wikipedia(w):
    if w:
        nota = {"it": "(in italiano)", "fr": "(in francese)", "en": "(in inglese)"}[w[0]] if w[0] != LINGUA else ""
        print(f"\n\033[1;33mWikipedia {T(nota)}\033[0m\n{w[1]}")


# --- Europa --------------------------------------------------------------
# Griglia di 108 × 96 puntini, da 25° O a 45° E e da 72° a 34° N. Terre emerse da Natural Earth (pubblico dominio).
LARGA, ALTA, OVEST, NORD, PASSO_X, PASSO_Y = 108, 96, -25, 72, 70 / 108, 38 / 96
TERRE = (
    'c-no`O>Pr06ae5iIMR$nBuA{eh{ioamRVFCj*=sEM;EB$sEb*q2VlWL5SprpF5w79Ahx(5k%5l<c>Wy^LX4CsU;OOn=bzz_KVqgj{dz*5b%e1|ED9U?Dgy>='
    '3V<R8BBn5SPHK}B(i7w0wN+UK^;V+FBb#NAcB)c3#K)#O*(G&{r*F_{Byq)m`YZ+&a?Q1$kk#RV<k}E59*$hKK6y(;7_LQ-8^;%@Q5dI?pu|ZAuO~^&)&H&H'
    'KiVg)NafX#jma0eN;RhJq+!Y~u=pKx!+>M)7}Qg}=+@BcBd1NNegvr!c19j2U5+x&rDrphu&t9Mhf9(4io*p<dRxP$_!@P74i`%dlHv^Xw@EMEhJ{GcO3Z|}'
    'lc=~)nYx(@)LB2kUzucUauvDk0%p3INze2>SDa<cH<OuZ_@~A!Lqn%79e8ZkxkQ~rd&vz(eI~7w?&usWOc?Xt3I?l%#=Fi+b2qWWp4+SGM1M;fkU{U;_(}|P'
    'FJx40?@Um+x>CqQ5Q9-;*M@$u(hqjQgSP6}h0|(U*z{knL+z$nZlsE$x5tURWl?km<-VNSKuVtaQHhX5*YixqezxQ-FylpKy*N!$Ha|6ga5|OlCG_llT(fZL'
    't#-5zcAR&<A6o6;-j9iSB&qS;`5$5vRd)')
PAESI = {
    "it": "AL Albania AD Andorra AT Austria BY Bielorussia BE Belgio BA Bosnia-Erzegovina BG Bulgaria HR Croazia CY Cipro CZ Cechia "
          "DK Danimarca EE Estonia FI Finlandia FR Francia DE Germania GR Grecia HU Ungheria IS Islanda IE Irlanda IT Italia LV Lettonia "
          "LI Liechtenstein LT Lituania LU Lussemburgo MK Macedonia_del_Nord MT Malta MD Moldavia MC Monaco ME Montenegro NL Paesi_Bassi "
          "NO Norvegia PL Polonia PT Portogallo RO Romania RU Russia RS Serbia SK Slovacchia SI Slovenia ES Spagna SE Svezia CH Svizzera "
          "TR Turchia UA Ucraina GB Regno_Unito XK Kosovo",
    "fr": "AL Albanie AD Andorre AT Autriche BY Biélorussie BE Belgique BA Bosnie-Herzégovine BG Bulgarie HR Croatie CY Chypre CZ Tchéquie "
          "DK Danemark EE Estonie FI Finlande FR France DE Allemagne GR Grèce HU Hongrie IS Islande IE Irlande IT Italie LV Lettonie "
          "LI Liechtenstein LT Lituanie LU Luxembourg MK Macédoine_du_Nord MT Malte MD Moldavie MC Monaco ME Monténégro NL Pays-Bas "
          "NO Norvège PL Pologne PT Portugal RO Roumanie RU Russie RS Serbie SK Slovaquie SI Slovénie ES Espagne SE Suède CH Suisse "
          "TR Turquie UA Ukraine GB Royaume-Uni XK Kosovo",
    "en": "AL Albania AD Andorra AT Austria BY Belarus BE Belgium BA Bosnia_and_Herzegovina BG Bulgaria HR Croatia CY Cyprus CZ Czechia "
          "DK Denmark EE Estonia FI Finland FR France DE Germany GR Greece HU Hungary IS Iceland IE Ireland IT Italy LV Latvia "
          "LI Liechtenstein LT Lithuania LU Luxembourg MK North_Macedonia MT Malta MD Moldova MC Monaco ME Montenegro NL Netherlands "
          "NO Norway PL Poland PT Portugal RO Romania RU Russia RS Serbia SK Slovakia SI Slovenia ES Spain SE Sweden CH Switzerland "
          "TR Turkey UA Ukraine GB United_Kingdom XK Kosovo"}


def codice_gbif(latino, regno):
    """Il numero GBIF di una specie, dal nome."""
    try:
        m = conserva(f"https://api.gbif.org/v1/species/match?name={quote(latino)}&kingdom={regno}", 3650)
        return m.get("speciesKey") or m.get("usageKey") if m.get("matchType") in ("EXACT", "FUZZY") else None
    except (OSError, ValueError):
        return None


def protobuf(b):
    """Campi di un messaggio protobuf: (numero, valore). Basta per le mappe vettoriali di GBIF."""
    i = 0

    def varint():
        nonlocal i
        v = s = 0
        while True:
            c = b[i]
            i += 1
            v |= (c & 127) << s
            s += 7
            if c < 128:
                return v
    while i < len(b):
        chiave = varint()
        if chiave & 7 == 0:
            yield chiave >> 3, varint()
        elif chiave & 7 == 2:
            n = varint()
            yield chiave >> 3, b[i:i + n]
            i += n
        else:                                                   # numeri fissi: non servono
            i += 8 if chiave & 7 == 1 else 4


def numeri(b):
    """Una lista di varint compatti."""
    v = s = 0
    for c in b:
        v |= (c & 127) << s
        s += 7
        if c < 128:
            yield v
            v = s = 0


def punti_europa(k):
    """I puntini della griglia in cui GBIF ha osservazioni della specie."""
    qui = set()
    for tx in (1, 2):                                           # due riquadri di 90°: 90 O–0 e 0–90 E, emisfero nord
        url = f"https://api.gbif.org/v2/map/occurrence/density/1/{tx}/0.mvt?taxonKey={k}&srs=EPSG:4326&bin=square&squareSize=16"
        file = f"{CACHE}europa-{k}-{tx}.mvt"
        if not os.path.exists(file) or time.time() - os.path.getmtime(file) > 90 * 86400:
            scarica(url, file, 20)
        with open(file, "rb") as f:
            strati = [v for n, v in protobuf(f.read()) if n == 3]
        for strato in strati:
            campi = list(protobuf(strato))
            lato = next((v for n, v in campi if n == 5), 4096)
            for forma in (v for n, v in campi if n == 2):
                g = list(numeri(next(v for n, v in protobuf(forma) if n == 4)))
                x, y = ((v >> 1) ^ -(v & 1) for v in g[1:3])     # il primo angolo del quadratino
                gradi = 90 / lato
                centro = 8 * 4096 / 512 / 4096 * lato            # metà di un quadratino di 16 pixel su 512
                lon, lat = -180 + tx * 90 + (x + centro) * gradi, 90 - (y + centro) * gradi
                a, b = int((lon - OVEST) // PASSO_X), int((NORD - lat) // PASSO_Y)
                if 0 <= a < LARGA and 0 <= b < ALTA:
                    qui.add((a, b))
    return qui


def carta_europa(qui, segno=None):
    """L'Europa in braille; arancione dove la specie è osservata. segno: (lat, lon) di un luogo da indicare."""
    terra = zlib.decompress(base64.b85decode(TERRE))
    bit = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))
    passo = (LARGA + 7) // 8
    fondo, sopra = defaultdict(int), defaultdict(int)
    for y in range(ALTA):
        for x in range(LARGA):
            if terra[y * passo + x // 8] >> x % 8 & 1:
                fondo[y // 4, x // 2] |= bit[y % 4][x % 2]
    for x, y in qui:
        sopra[y // 4, x // 2] |= bit[y % 4][x % 2]
    punto = segno and (int((NORD - segno[0]) // PASSO_Y) // 4, int((segno[1] - OVEST) // PASSO_X) // 2)
    righe = []
    for y in range(ALTA // 4):
        t, colore = "", ""
        for x in range(LARGA // 2):
            nuovo, c = (("1;31", "●") if (y, x) == punto else ("0;38;2;224;140;50", chr(0x2800 + sopra[y, x])) if sopra[y, x]
                        else ("0;38;2;105;115;105", chr(0x2800 + fondo[y, x])))
            t += (f"\033[{nuovo}m" if nuovo != colore else "") + c
            colore = nuovo
        righe.append(t + "\033[0m")
    return righe


def europa(k):
    """(osservazioni, mesi, [(paese, osservazioni)], puntini) da GBIF; None senza rete."""
    if not k:
        return None
    try:
        v = conserva(f"https://api.gbif.org/v1/occurrence/search?taxonKey={k}&continent=EUROPE&limit=0"
                     "&facet=month&facet=country&facetLimit=60")
        voci = {x["field"]: {c["name"]: c["count"] for c in x["counts"]} for x in v["facets"]}
        nomi = PAESI[LINGUA].split()
        nomi = dict(zip(nomi[::2], (n.replace("_", " ") for n in nomi[1::2])))
        paesi = sorted(((nomi.get(c, c), n) for c, n in voci.get("COUNTRY", {}).items()), key=lambda x: -x[1])
        return v["count"], [voci.get("MONTH", {}).get(str(m), 0) for m in range(1, 13)], paesi, punti_europa(k)
    except (OSError, ValueError, KeyError, StopIteration):
        return None


def stampa_europa(e, segno=None, mesi=True):
    titolo("In Europa")
    if e is None:
        return print(f"\033[2m{T('(dati non raggiungibili)')}\033[0m")
    n, per_mese, paesi, qui = e
    if not n:
        return print(T("nessuna osservazione in GBIF"))
    print("\n".join(carta_europa(qui, segno)))
    print(f"\033[2m{n} {T('osservazioni (GBIF)')}\033[0m")
    altri = f" + {len(paesi) - 14}" if len(paesi) > 14 else ""
    riga("Paesi", ", ".join(f"{p} {q}" for p, q in paesi[:14]) + altri, traduci=False)
    if mesi and n >= 10:
        istogramma(per_mese)


# --- testo ---------------------------------------------------------------

def stampa_tasti(tasti):
    """La guida di «?»: righe «tasto: cosa fa», una riga vuota separa i gruppi."""
    print(f"\033[1;32m{T('Tasti')}\033[0m\n")
    for r in tasti.strip().splitlines():
        tasto, _, cosa = r.partition(": ")
        print(f"  \033[1m{T(tasto):<10}\033[0m {T(cosa)}" if cosa else "")


def titolo(t):
    print(f"\n\033[1;33m{T(t)}\033[0m")


def riga(nome, testo, traduci=True):
    if testo:
        print(f"\033[1m{T(nome):<14}\033[0m{T(testo) if traduci else testo}")


def istogramma(mesi):
    if alto := max(mesi):
        print(" ".join((" ▁▂▃▄▅▆▇█"[max(1, round(8 * n / alto))] if n else "·") * 3 for n in mesi))
        print(f"\033[2m{MESI[LINGUA]}\033[0m")


def link(testo, url):
    return f"\033]8;;{url}\033\\\033[4m{testo}\033[24m\033]8;;\033\\"


def lancia(dest):
    subprocess.Popen(["xdg-open", dest], start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
