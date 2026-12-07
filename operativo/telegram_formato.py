"""
Come SI LEGGONO i messaggi Telegram di questo progetto: etichette, tabelle, blocchi.

Perché un modulo a parte, e non la formattazione sparsa nei tre file che mandano i
messaggi (`notifiche_telegram.py`, `resoconti_periodici.py`, `virtuale/bot_comandi.py`):

1. **Si può provare senza rete.** Qui dentro non c'è una sola chiamata a Telegram, quindi
   `python operativo/prova_telegram.py` stampa tutti i messaggi veri da stato vero senza
   poter mandare niente a nessuno. Prima, per vedere come veniva un messaggio, bisognava
   mandarlo — e in locale `TELEGRAM_ATTIVO` è spento proprio per non farlo.
2. **Una copia sola della larghezza.** Le tabelle vanno lette sullo schermo di un telefono:
   oltre ~38 caratteri Telegram manda a capo in mezzo ai numeri e la tabella diventa
   illeggibile. `LARGHEZZA_MAX` sta qui e la prova la verifica su ogni messaggio.
3. **Una copia sola della lettura dell'equity.** `<nome>_equity.csv` lo leggevano due file
   con due implementazioni diverse (una con `time.mktime`, una con `datetime`): due letture
   dello stesso file sono due occasioni di dare due numeri diversi per la stessa cosa.

Regola che vale per ogni funzione qui: **nessun numero stimato**. Tutto viene da quello che
`ContoVirtuale` ha già scritto su disco (`<nome>.json`, `<nome>_equity.csv`). Dove servirebbe
un controfattuale ("quanto avrebbe reso senza lo stop?") non si inventa niente: si appaiano
le operazioni con il conto di riferimento (`virtuale/confronto_tornate.py`).
"""
import csv
import html
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATO = ROOT / "operativo" / "stato" / "virtuali"
# Attenzione a chi sposta questo STATO per una prova: ce ne sono DUE da spostare insieme —
# questo (da cui si leggono gli `<nome>_equity.csv`) e `conti.STATO` (da cui vengono i
# `<nome>.json`). E `conti.CSV_DIR` si calcola all'import, quindi spostare `conti.STATO`
# non lo segue: va riassegnato a mano, altrimenti una prova scrive i suoi CSV finti nella
# cartella vera. È già successo in questa stessa cartella — vedi operativo/prova_telegram.py,
# che li riassegna tutti e tre e poi verifica con un'impronta md5 di non aver toccato nulla.

# Oltre questa larghezza Telegram spezza le righe di <pre> sul telefono: una tabella che va
# a capo in mezzo a un numero è peggio di nessuna tabella. Non è una costante documentata da
# Telegram — dipende da schermo e font — quindi è una soglia PRUDENTE, scelta guardando le
# tabelle sul telefono; chi la fa rispettare su ogni messaggio è operativo/prova_telegram.py.
# Vale solo dentro <pre>: la prosa fuori va a capo fra le parole e può essere più larga.
LARGHEZZA_MAX = 38

# Etichette corte dei 12 conti di produzione: nel messaggio ci sta una colonna di ~12
# caratteri, e "consenso_grafici_formule" da solo ne prende 24. Il nome tecnico resta
# comunque scritto (è quello del comando), ma non è lui a dettare la larghezza.
ETICHETTE = {
    "occhio_predittore": "occhio",
    "formule_curate": "curate",
    "formule_scoperte": "scoperte",
    "formule_atr": "ATR",
    "formule_res": "RES",
    "consenso_grafici_formule": "consenso",
    "gbm_barriera": "GBM barriera",
    "gbm_fisso": "GBM fisso",
    "gbm_rank": "GBM rank",
    "settori": "settori",
    "formule_atr_iex": "ATR iex",
    "settori_iex": "settori iex",
}

# I bot delle tornate si chiamano `<famiglia>_<leva>_<tornata>`: l'etichetta è la leva, così
# una tornata nuova non va aggiunta a mano da nessuna parte. "stop" diventa METRO perché lo
# stop ce l'hanno tutti: quello lì è il conto che serve a leggere gli altri.
#
# Qui NON si aggiungono leve che nessun bot usa: il test è `pezzi[1] in LEVE`, quindi una
# voce in più non fa nascere niente ma mette in `ORDINE_LEVE` una posizione per un bot che
# non esiste, e in `LEGENDA_LEVE` la descrizione di una leva mai provata. Si aggiunge la
# riga quando si aggiunge il bot.
LEVE = {"stop": "METRO", "filtro": "FILTRO", "cervello": "CERVELLO", "doppio": "DOPPIO"}
ORDINE_LEVE = ["stop", "filtro", "cervello", "doppio"]

# RIPIEGO generico di `legenda_di`, per un bot che il registro non conosce più (una tornata
# chiusa, una tastiera vecchia). La descrizione VERA di un bot sta nel suo `legenda` nel
# registro, dove il bot è dichiarato: queste righe devono essere vere per QUALUNQUE
# tornata. Qui c'era scritto `filtro = "solo con lo stocastico alto"`, cioè lo stoch_alto
# della dic26a: appena un'altra tornata usa un altro filtro quella riga è una bugia
# stampata nel modulo di impaginazione — esattamente ciò che il commento sopra vieta per le
# date e le soglie.
# Larghezza: la prima colonna del blocco è l'etichetta della leva (CERVELLO, 8 caratteri),
# quindi la descrizione sta in 29 caratteri — il tetto che `tornate.LEGENDA_MAX` fa
# rispettare alle descrizioni vere del registro.
LEGENDA_LEVE = {"stop": "nient'altro",
                "filtro": "un filtro sui segnali",
                "cervello": "predittore riallenato",
                "doppio": "cervello + filtro insieme"}

MESI = ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio",
        "agosto", "settembre", "ottobre", "novembre", "dicembre")
GIORNI = ("lun", "mar", "mer", "gio", "ven", "sab", "dom")


# ---------------------------------------------------------------------------
# Nomi
# ---------------------------------------------------------------------------

def _famiglie():
    """I prefissi di famiglia dichiarati nel registro — `{"atr", "gbmfisso"}`.

    Protetto come ogni altro accesso al registro, con ripiego sulla famiglia storica: un
    errore qui passerebbe per `leva()`, che sta in quasi ogni riga di questo modulo, e
    spegnerebbe TUTTI i messaggi dell'ora, comprese le 12 schede dei conti di produzione
    che del registro non sanno nulla (è già successo, vedi `_data`)."""
    try:
        reg = _registro()
        return set(reg.famiglie()) if reg else {"atr"}
    except Exception:                                   # pragma: no cover
        return {"atr"}


def leva(nome):
    """'filtro' da 'atr_filtro_dic26a'; None se non è un bot di tornata.

    La famiglia (il primo pezzo) la dichiara il registro: era `== "atr"` scritto qui, e con
    una seconda famiglia tutti i suoi bot uscivano col nome tecnico intero — tabella a 47
    caratteri contro un tetto di 38 — e cadevano nel gruppo '?' di `per_tornata`, due
    esperimenti in una tabella sola."""
    pezzi = str(nome).split("_")
    return (pezzi[1] if len(pezzi) == 3 and pezzi[0] in _famiglie() and pezzi[1] in LEVE
            else None)


def tornata_di(nome):
    """'dic26a' da 'atr_filtro_dic26a'; None se non è un bot di tornata."""
    pezzi = str(nome).split("_")
    return pezzi[2] if leva(nome) else None


def famiglia_di(nome):
    """'gbmfisso' da 'gbmfisso_stop_dic26b'; None se non è un bot di tornata.

    Serve a raggruppare: due famiglie vanno in due messaggi, anche se per caso nascessero
    nella stessa tornata — sono due esperimenti su due conti diversi."""
    pezzi = str(nome).split("_")
    return pezzi[0] if leva(nome) else None


def etichetta(nome):
    l = leva(nome)
    if l:
        return LEVE[l]
    return ETICHETTE.get(nome, nome)


def riferimento_di(nome):
    """(conto di riferimento, etichetta corta) di questo bot, dal registro; None se non si
    sa. È la risposta a "contro chi va appaiato questo bot": con due famiglie vive non è
    più `formule_atr` per tutti."""
    try:
        reg = _registro()
        return reg.riferimento_di(nome) if reg else None
    except Exception:                                   # pragma: no cover
        return None


def riferimento_del_gruppo(nomi):
    """Il riferimento condiviso da questi bot, None se non è uno solo.

    None su un gruppo misto è voluto: due famiglie in una tabella sola con UN riferimento
    è il confronto sbagliato presentato come IL numero, e chi chiama deve ripiegare in modo
    esplicito invece di ricevere il riferimento del primo bot della lista."""
    valori = {riferimento_di(n) for n in nomi}
    valori.discard(None)
    return valori.pop() if len(valori) == 1 else None


def riferimenti_dichiarati():
    """I conti di riferimento dichiarati nel registro. Serve a `bot_comandi` per validare un
    `callback_data` prima di usarlo come nome di file."""
    try:
        reg = _registro()
        return set(reg.riferimenti()) if reg else set()
    except Exception:                                   # pragma: no cover
        return set()


def etichetta_riferimento(nome_conto):
    """L'etichetta CORTA della riga `<etichetta> (rif)` nelle tabelle della tornata.

    Perché non `etichetta()`: la larghezza di quelle tabelle la decide la prima colonna, e
    la sua cella più lunga è proprio quella del riferimento. Misurato coi numeri di
    produzione (saldo a cinque cifre, 10.480 operazioni, 120 stop): `ATR (rif)` dà 37
    caratteri, `GBM (rif)` 37, `GBMf (rif)` 38 (il limite esatto), `GBM fisso (rif)` **43**,
    cioè la tabella va a capo sul telefono in mezzo ai numeri. Quindi la famiglia si dice
    nella prosa della testa del blocco, che non ha tetto, e qui ci va una sigla da al
    massimo 4 caratteri, dichiarata nel registro accanto al conto."""
    try:
        reg = _registro()
        for f in (reg.FAMIGLIE.values() if reg else ()):
            if f["riferimento"] == nome_conto:
                return f["corta"]
    except Exception:                                   # pragma: no cover
        pass
    return ETICHETTE.get(nome_conto, nome_conto)


def legenda_di(nome):
    """Cos'ha di diverso QUESTO bot, in chiaro. Dal REGISTRO, dove il bot è dichiarato: il
    menù e il riepilogo di un singolo bot leggono lo stesso campo, quindi non possono
    descriverlo in due modi diversi, e una tornata nuova con un altro filtro non lascia
    indietro la descrizione di quello vecchio dentro questo modulo."""
    try:
        reg = _registro()
        b = reg.trova(nome) if reg else None
        if b is not None and getattr(b, "legenda", ""):
            return b.legenda
    except Exception:                                   # pragma: no cover
        pass
    return LEGENDA_LEVE.get(leva(nome), "nessuna leva dichiarata")


def legenda(nomi, soglia=None):
    """Il promemoria "quale bot è quale", tabellato. Senza di lui METRO/FILTRO/CERVELLO
    restano quattro sigle e il messaggio si legge solo sapendo già tutto.

    La prima riga dice che lo stop ce l'hanno TUTTI: è la base comune della tornata, e senza
    quella riga "METRO: nient'altro oltre allo stop" si legge come "lo stop è la leva di
    METRO" — contraddetto dalla tabella sopra, dove anche gli altri hanno chiusure da stop."""
    righe = [(etichetta(n), legenda_di(n)) for n in ordina_tornata(nomi)]
    if not righe:
        return ""
    quanto = f"-${soglia:g}" if soglia else "vero"
    return f"tutti con stop {quanto}, più:\n" + coppie(righe, numeri=False)


def per_tornata(nomi):
    """{(famiglia, tornata): [nomi]} — un gruppo = un messaggio.

    Le tornate si sovrappongono (una nuova ogni due settimane, ognuna viva un mese), quindi
    i bot in giro appartengono a tornate diverse e vanno raccontati a gruppi: due tornate in
    una tabella sola sarebbero due esperimenti letti come uno.

    Si raggruppa per famiglia **e** tornata, non per tornata sola, per due motivi: due
    famiglie hanno due conti di riferimento diversi e la riga `(rif)` ne può portare uno
    solo; e le etichette dei bot sono le leve (METRO, FILTRO…), quindi due famiglie nella
    stessa tabella darebbero due righe con lo stesso nome. In due messaggi `FILTRO` non è
    ambiguo. Ordine: il gruppo più recente per ultimo, come sono nati."""
    gruppi = {}
    for n in nomi:
        gruppi.setdefault((famiglia_di(n) or "?", tornata_di(n) or "?"), []).append(n)
    # Per NASCITA, non per nome: "dic26a" < "dic26b" per puro caso alfabetico, ma "gen27a"
    # viene prima di "dic26b" in alfabeto e dopo nella realtà. La data la sa solo il registro.
    nascita = {}
    for t, ns in gruppi.items():
        d = [x for x in (_nato_il(x) for x in ns) if x]
        nascita[t] = min(d) if d else "9999-99-99"
    ordine = sorted(gruppi, key=lambda t: (nascita[t], t))
    return {t: ordina_tornata(gruppi[t]) for t in ordine}


def _nato_il(nome):
    """La data di nascita dal registro, None se non si sa."""
    try:
        reg = _registro()
        b = reg.trova(nome) if reg else None
    except Exception:                                   # pragma: no cover
        return None
    return b.nato_il if b else None


def _data(iso):
    """Una data ISO dal registro, None se non è una data.

    Il registro è un file scritto a mano: `nato_il="05/12/2026"` (il formato che i messaggi
    stessi stampano) è l'errore di battitura naturale, e `date.fromisoformat` su quella
    stringa alza. Chiamata dentro l'impaginazione del blocco, quell'eccezione risaliva fino
    a `notifica_ora_se_serve`, che la inghiotte: risultato, **zero messaggi quell'ora** —
    comprese le 12 schede dei conti di produzione, che del registro non sanno nulla — e un
    telefono muto senza niente che dica perché, ogni ora, finché il registro non si sistema.
    """
    if not iso:
        return None
    try:
        return date.fromisoformat(str(iso))
    except (ValueError, TypeError):                     # pragma: no cover
        return None


def _vita_tornata(nomi):
    """(nato_il, verdetto_il) della tornata di questi bot: il primo nato, l'ultimo verdetto.
    Protetta come tutto il resto — qui `reg.trova` è l'unico accesso che restava scoperto, e
    una prova con un registro che alza su `nomi()` non lo scopre, perché senza nomi non si
    arriva nemmeno a chiamarla."""
    try:
        reg = _registro()
        if reg is None:
            return None, None
        bots = [reg.trova(n) for n in nomi]
        nascite = [b.nato_il for b in bots if b and b.nato_il]
        verdetti = [b.verdetto_il for b in bots if b and b.verdetto_il]
    except Exception:                                   # pragma: no cover
        return None, None
    return (min(nascite) if nascite else None), (max(verdetti) if verdetti else None)


def soglia_di(nomi):
    """La soglia dello stop condivisa dai bot indicati, None se non si sa o se non è una
    sola. Scritta nel registro — qui dentro non c'è nessun "-$6": la tornata dopo potrebbe
    provare -$4, e un numero copiato a mano nell'impaginazione diventerebbe una bugia che
    nessuno rilegge."""
    try:
        reg = _registro()
        if reg is None:
            return None
        valori = {b.stop_dollari for b in (reg.trova(n) for n in nomi)
                  if b is not None and b.stop_dollari}
    except Exception:                                   # pragma: no cover
        return None
    return valori.pop() if len(valori) == 1 else None


def ordina_tornata(nomi):
    """METRO, FILTRO, CERVELLO, DOPPIO: il metro per primo perché è lui il riferimento
    interno alla tornata — gli altri tre si leggono per differenza da lui."""
    def chiave(n):
        l = leva(n)
        return (ORDINE_LEVE.index(l) if l in ORDINE_LEVE else len(ORDINE_LEVE), n)
    return sorted(nomi, key=chiave)


# ---------------------------------------------------------------------------
# Numeri e date, scritti come si leggono
# ---------------------------------------------------------------------------

def soldi(x, segno=True):
    """'+431.22$' / '-12.40$'. Il simbolo dopo, come nei CSV del progetto."""
    return f"{x:+,.2f}$" if segno else f"{x:,.2f}$"


def soldi_tondo(x, segno=True):
    """Soldi al dollaro, senza centesimi: `+12,346$`.

    Solo per la colonna del saldo nelle tabelle della tornata, che hanno CINQUE colonne e
    quindi nessun margine. Con i centesimi, un bot tenuto oltre il verdetto (saldo a cinque
    cifre, oltre 10.000 operazioni) portava la tabella a 40 caratteri: andava a capo sul
    telefono proprio sui numeri più grossi. I centesimi di un saldo accumulato in mesi non
    dicono niente; quelli della media dello stop sì, ed è l'unica colonna che li tiene.
    """
    return f"{x:{'+' if segno else ''},.0f}$"


def soldi_colonna(valori):
    """Sceglie come scrivere UNA colonna di soldi: coi centesimi finché ci stanno.

    Tondo sempre butterebbe via l'informazione dove serve (`+11,50$` nei primi giorni di una
    tornata diventa `+12$`); coi centesimi sempre, un saldo a cinque cifre porta una tabella
    di cinque colonne a 40 caratteri e il telefono la manda a capo. Quindi: la scelta è della
    colonna, presa sul suo valore più grande, così dentro una tabella il formato è uno solo e
    oltre i mille dollari — dove i centesimi non dicono niente — la riga resta intera.
    """
    grosso = any(abs(v) >= 1000 for v in valori if v is not None)
    return soldi_tondo if grosso else soldi


def pct(x):
    return f"{x:+.2f}%"


def dovrebbe_scrivere(adesso=None):
    """Se adesso è un momento in cui il motore DOVREBBE aver scritto nell'ultima ora.

    L'avviso "nessun aggiornamento da un'ora" ha senso solo a mercato aperto: di sabato i
    motori non scrivono perché non c'è niente da scrivere, e un ⚠️ che compare ogni fine
    settimana su tutti e 12 i conti insegna solo a ignorarlo.

    Approssimazione dichiarata: giorno feriale e orario di New York fra le 9:30 e le 16:05.
    Le feste di borsa non le sa (servirebbe il calendario di Alpaca, cioè la rete, che qui
    dentro non entra), quindi a Natale può avvisare a torto per qualche ora. Senza fuso
    orario disponibile risponde True: meglio un avviso di troppo che un guasto taciuto.
    """
    try:
        from zoneinfo import ZoneInfo
        ny = (adesso or datetime.now()).astimezone(ZoneInfo("America/New_York"))
    except Exception:                                   # pragma: no cover
        return True
    if ny.weekday() >= 5:
        return False
    return (9, 30) <= (ny.hour, ny.minute) <= (16, 5)


def giorni_feriali(da: date, a: date):
    """Quanti giorni feriali sono passati DOPO `da`, fino ad `a` compreso.

    Perché non i giorni di calendario: il mercato chiude il venerdì sera e riapre il lunedì,
    quindi ogni sabato tutti e 12 i conti avrebbero scritto "⚠️ fermo da 1 giorno" e ogni
    domenica "da 2" — un allarme che suona sempre smette di essere un allarme, ed è peggio
    di non averlo. Così invece il venerdì→sabato fa 0, il venerdì→lunedì sera fa 1.

    Le feste di borsa non le conosce (per saperle servirebbe il calendario di Alpaca, cioè
    la rete, e qui dentro non entra): il giorno dopo il Ringraziamento dirà "1 giorno
    feriale senza aggiornamenti", che è letteralmente vero anche se la borsa era chiusa.
    """
    giorni = 0
    g = da + timedelta(days=1)
    while g <= a:
        if g.weekday() < 5:
            giorni += 1
        g += timedelta(days=1)
    return giorni


def giorno_lungo(g: date):
    return f"{GIORNI[g.weekday()]} {g.day} {MESI[g.month - 1]}"


def giorno_corto(g: date):
    return f"{g.day:02d}/{g.month:02d}"


def mese_lungo(g: date):
    return f"{MESI[g.month - 1]} {g.year}"


# ---------------------------------------------------------------------------
# Tabelle monospaziate
# ---------------------------------------------------------------------------

def tabella(intestazione, righe, riga_finale=None):
    """Tabella allineata: prima colonna a sinistra, le altre a destra (sono numeri).

    `riga_finale` (un totale, o il conto di riferimento) viene separata da una riga di
    tratti: è la differenza fra "un'altra riga" e "la riga con cui si confrontano le altre".
    I tratti sono ASCII di proposito — i caratteri di cornice unicode non hanno larghezza
    fissa in tutti i font di Telegram e sfalsano le colonne che dovrebbero allineare.
    """
    tutte = [intestazione] + list(righe) + ([riga_finale] if riga_finale else [])
    larg = [max(len(str(r[i])) for r in tutte) for i in range(len(intestazione))]

    def componi(r):
        return " ".join(str(v).ljust(larg[i]) if i == 0 else str(v).rjust(larg[i])
                        for i, v in enumerate(r)).rstrip()

    linea = "-" * (sum(larg) + len(larg) - 1)
    out = [componi(intestazione), linea] + [componi(r) for r in righe]
    if riga_finale:
        out += [linea, componi(riga_finale)]
    return "\n".join(out)


def pre(testo):
    return f"<pre>{html.escape(testo)}</pre>"


def larghezza_tabelle(testo):
    """La riga più lunga DENTRO i blocchi <pre>: è quella che decide se sul telefono la
    tabella sta in una schermata o si sfalsa.

    La prosa fuori dai <pre> non conta: Telegram la manda a capo fra le parole, e una frase
    su due righe si legge. Una tabella mandata a capo in mezzo a un numero, no — per questo
    il tetto si misura solo qui dentro."""
    import re
    dentro = re.findall(r"<pre>(.*?)</pre>", testo, re.S)
    righe = [r for blocco in dentro for r in html.unescape(blocco).splitlines()]
    return max((len(r) for r in righe), default=0)


def larghezza_prosa(testo):
    """La riga di prosa più lunga, solo per sapere quanto va a capo: non è un vincolo."""
    import re
    fuori = re.sub(r"<pre>.*?</pre>", "", testo, flags=re.S)
    nudo = re.sub(r"<[^>]+>", "", fuori)
    return max((len(r) for r in html.unescape(nudo).splitlines()), default=0)


# ---------------------------------------------------------------------------
# Letture dei file dei conti — l'unica copia
# ---------------------------------------------------------------------------

def leggi_equity(nome):
    """[(datetime, equity)] da <nome>_equity.csv, in ordine cronologico (append-only)."""
    path = STATO / f"{nome}_equity.csv"
    if not path.exists():
        return []
    righe = []
    for row in csv.reader(open(path)):
        if len(row) < 2 or row[0] == "ts":
            continue
        try:
            righe.append((datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S"), float(row[1])))
        except ValueError:
            continue
    return righe


def equity_prima_di(nome, giorno: date, capitale: float):
    """Ultima equity nota PRIMA di `giorno`. Se non c'è storia (conto appena nato) il
    capitale iniziale: è il solo valore che non inventa niente."""
    candidati = [eq for ts, eq in leggi_equity(nome) if ts.date() < giorno]
    return candidati[-1] if candidati else capitale


def equity_ultima(nome, capitale: float):
    """L'ultima equity scritta in `<nome>_equity.csv`, `capitale` se il file non c'è.

    Da preferire `equity_da_disco(nome, conto)`: quando il file manca, il capitale iniziale
    è un ripiego che può contraddire le righe sotto nello stesso messaggio
    ("da sempre +0.00$" accanto a "3 fermati dallo stop").
    """
    righe = leggi_equity(nome)
    return righe[-1][1] if righe else capitale


def equity_da_disco(nome, conto):
    """L'equity di un conto senza prezzi di adesso: l'ultima scritta, o il JSON.

    Perché due fonti e non una: `<nome>_equity.csv` lo scrive il motore a ogni giro, ed è il
    valore che include le posizioni ancora aperte. Ma per un conto che non ha ancora un
    equity.csv — un bot nato oggi, uno stato ripescato dall'archivio, un conto costruito a
    mano per una prova — il ripiego giusto NON è il capitale iniziale: scriverebbe
    "da sempre +0.00$" sopra una riga che dice "3 fermati dallo stop, media -6,83$", cioè
    due numeri che si smentiscono nello stesso messaggio. Il JSON i trade chiusi ce li ha.
    """
    righe = leggi_equity(nome)
    return righe[-1][1] if righe else conto.equity({})


def ora_ultima_equity(nome):
    righe = leggi_equity(nome)
    return righe[-1][0] if righe else None


def variazione_ultima_ora(nome, equity_attuale):
    """% fra l'equity attuale e quella di ~60 minuti fa. None se la storia non basta —
    mai uno zero al posto di "non lo so"."""
    righe = leggi_equity(nome)
    if len(righe) < 2:
        return None
    limite = datetime.now() - timedelta(hours=1)
    if righe[-1][0] <= limite:
        # Nessuno snapshot nell'ultima ora: non e' "non si e' mosso niente", e' "non lo so".
        # Scrivere +0.00% qui era il modo piu' semplice di leggere un conto fermo da ore
        # come un conto tranquillo (capita in locale, e su Hetzner se un motore si blocca).
        return None
    prima = [eq for ts, eq in righe if ts <= limite]
    if not prima or prima[-1] == 0:
        return None
    return (equity_attuale / prima[-1] - 1.0) * 100.0


def trade_dal(conto, giorno: date):
    soglia = giorno.isoformat()
    return [t for t in conto.stato["trade"] if t.get("chiusa_il", "")[:10] >= soglia]


def riga_classifica(nome, conto, dal: date):
    """I numeri di un conto in un periodo, nella forma che vogliono le classifiche.

    `var_doll` è la variazione di equity dall'ultimo valore noto PRIMA dell'inizio del
    periodo: è la sola che si può misurare da file già scritti, senza ricostruire nulla.
    """
    base = equity_prima_di(nome, dal, conto.capitale)
    ora = equity_da_disco(nome, conto)
    trade = trade_dal(conto, dal)
    fermati = fermati_dallo_stop(trade)
    quando = ora_ultima_equity(nome)
    return {"nome": nome, "equity": ora, "capitale": conto.capitale,
            "var_doll": ora - base,
            "var_pct": (ora / base - 1.0) * 100.0 if base else 0.0,
            "n_trade": len(trade),
            "n_stop": len(fermati),
            # a quanto ha venduto lo stop nel periodo: il conteggio da solo non dice se lo
            # stop ha venduto alla soglia o molto sotto, che è la cosa che si sta misurando
            "medio_stop": (sum(t["pnl"] for t in fermati) / len(fermati)
                           if fermati else None),
            # "fermo_da": l'ultimo dato è vecchio. Un conto che non si aggiorna da ore
            # compare in classifica a +0,00$ esattamente come uno che ha operato e chiuso in
            # pari: senza questo campo un motore bloccato non si distingue da una giornata
            # tranquilla, ed è il guasto più facile da non vedere.
            "fermo_da": quando if quando and dovrebbe_scrivere()
            and quando <= datetime.now() - timedelta(hours=1)
                        else None}


def fermati_dallo_stop(trade):
    """Le operazioni chiuse dallo STOP VERO: `esito` 'stop-6'. Sui 12 conti di sempre non
    esiste nessun trade così (lì lo stop non c'è), quindi la colonna resta a zero e non
    racconta una chiusura che non è avvenuta."""
    return [t for t in trade if str(t.get("esito", "")).startswith("stop-")]


def coppie(righe, numeri=True):
    """Blocco "etichetta → valore" allineato: niente intestazione e niente tratti, perché
    non è una classifica ma una scheda.

    `numeri=True`: i valori a destra, come si incolonnano i numeri. `numeri=False`: tutto a
    sinistra, come si legge una legenda — una frase allineata a destra si legge male."""
    larg = [max(len(str(r[i])) for r in righe) for i in range(len(righe[0]))]
    return "\n".join(
        " ".join(str(v).ljust(larg[i]) if i == 0 or not numeri else str(v).rjust(larg[i])
                 for i, v in enumerate(r)).rstrip()
        for r in righe)


def conto_in_lettura(nome):
    """Un `ContoVirtuale` aperto in sola lettura per i messaggi, con lo stop giusto.

    Perché non basta `ContoVirtuale(nome)`: il costruttore ha `stop_dollari=None` come
    default, e un bot di tornata aperto così si descriverebbe da sé come un conto senza
    stop. Il riepilogo gli stamperebbe sotto "stop: ipotesi, non misura" proprio sul bot
    il cui stop è l'unica cosa vera della tornata. La soglia si legge dal registro, che è il
    solo posto in cui è dichiarata.
    """
    from operativo.virtuale.conti import ContoVirtuale
    try:
        reg = _registro()
        b = reg.trova(nome) if reg else None
    except Exception:                                   # pragma: no cover
        b = None
    if b is not None and b.stop_dollari is not None:
        return ContoVirtuale(nome, stop_dollari=b.stop_dollari)
    return ContoVirtuale(nome)


def nomi_di_tornata():
    """I nomi dichiarati nel registro delle tornate, [] se il registro non risponde.

    Protetto sull'INTERA chiamata, non solo sull'import: `bot_comandi` la esegue a livello di
    modulo, quindi un'eccezione qui — un registro con due bot omonimi, una data scritta male —
    impedirebbe l'avvio del servizio dei comandi e farebbe perdere al digest orario tutti e
    12 i messaggi dei conti di produzione, che del registro non sanno nulla."""
    try:
        reg = _registro()
        return list(reg.nomi()) if reg else []
    except Exception:                                   # pragma: no cover
        return []


def tornate_vive(nomi, giorno=None):
    """Solo i bot che appartengono a una tornata con almeno uno **vivo oggi**.

    Serve al digest orario: le tornate si sovrappongono e ognuna vive un mese, quindi senza
    questo filtro una tornata conclusa continuerebbe a mandare il suo messaggio ogni ora per
    sempre. In `/tornate`, invece, le tornate chiuse devono restare: a richiesta si vuole
    anche come è finita. Se il registro non è raggiungibile non si filtra niente: meglio un
    messaggio di troppo che nessun messaggio.
    """
    try:
        reg = _registro()
        vivi = {b.nome for b in reg.vivi(giorno)} if reg else None
    except Exception:                                   # pragma: no cover
        vivi = None
    if vivi is None:
        return list(nomi)
    fuori = []
    for gruppo in per_tornata(nomi).values():
        if any(n in vivi for n in gruppo):
            fuori.extend(gruppo)
    return fuori


def _registro():
    """Il registro delle tornate, se raggiungibile. Import protetto: un errore là non deve
    impedire i messaggi dei 12 conti di produzione, che del registro non sanno nulla."""
    try:
        from operativo.virtuale import tornate
        return tornate
    except Exception:                                   # pragma: no cover
        try:
            import tornate
            return tornate
        except Exception:
            return None


# ---------------------------------------------------------------------------
# I messaggi
# ---------------------------------------------------------------------------
def messaggio_conto(nome, conto, prezzi=None):
    """La scheda oraria di UN conto.

    Una riga per domanda diversa: l'ultima ora, oggi, da quando esiste, quanto ha in cassa,
    quante operazioni. La percentuale totale resta accanto al saldo, non su una riga sua:
    su capitale fisso dice quasi la stessa cosa dei dollari, ma era uno dei quattro numeri
    della scheda di prima (`Equity: $10,361.18 (+3.61% tot)`) e toglierla sarebbe stato
    cambiare quello che la scheda dice, non come lo dice.

    Il guasto sta in TESTA e non in fondo: un conto fermo da mesi apre con cinque righe di
    zeri identiche a quelle di un conto vivo che oggi non ha operato, e l'avviso letto dopo
    arriva troppo tardi. La data di inizio della storia sta nella prosa sotto la tabella:
    nell'etichetta "da sempre (03/07)" quella data si legge anche come ultimo
    aggiornamento — il contrario di quello che è — e dentro `<pre>` non c'è spazio per
    scrivere "dal".

    Il nome tecnico è scritto come comando (`/formule_atr`) perché Telegram lo rende
    toccabile: dal messaggio si arriva al CSV in un tocco, che è il motivo per cui questi
    messaggi esistono.
    """
    eq = conto.equity(prezzi) if prezzi is not None else equity_da_disco(nome, conto)
    trade = conto.stato["trade"]
    oggi = date.today()
    var = variazione_ultima_ora(nome, eq)
    storia = leggi_equity(nome)
    righe = [
        ("ultima ora", pct(var) if var is not None else "nessun dato", ""),
        ("oggi", soldi(eq - equity_prima_di(nome, oggi, conto.capitale)), ""),
        ("da sempre", soldi(eq - conto.capitale),
         pct((eq / conto.capitale - 1.0) * 100.0)),
        ("equity", soldi(eq, segno=False), ""),
        ("operazioni", f"{len(trade):,}", ""),
    ]
    fermati = fermati_dallo_stop(trade)
    if fermati:        # solo i conti con lo stop vero: altrove sarebbero due righe che
                       # parlano di chiusure mai avvenute
        media = sum(t["pnl"] for t in fermati) / len(fermati)
        righe.append(("fermati dallo stop", f"{len(fermati):,}", ""))
        righe.append(("media per stop", soldi(media), ""))
    quando = ora_ultima_equity(nome)
    dal = f"storia dal {giorno_corto(storia[0][0].date())}" if storia else ""
    testa = f"💼 <b>{html.escape(etichetta(nome))}</b> — /{nome}"
    guasto_in_testa = False
    fermo_da = giorni_feriali(quando.date(), date.today()) if quando else 0
    if fermo_da >= 1:
        # Fermo da più di un giorno: non è una scheda con un avviso in fondo, è un guasto, e
        # va detto prima dei numeri — che da qui in poi sono storia, non la situazione di ora.
        testa = (f"⚠️ <b>{html.escape(etichetta(nome))}</b> — /{nome} · fermo dal "
                 f"{quando.strftime('%d/%m')}, {fermo_da} giorn"
                 f"{'o feriale' if fermo_da == 1 else 'i feriali'} senza aggiornamenti")
        guasto_in_testa = True
    if guasto_in_testa:
        # già detto in testa: ripeterlo in fondo fa cercare due guasti dove ce n'è uno
        coda = f"ultimo dato {quando.strftime('%d/%m %H:%M')}"
    elif (quando is not None and dovrebbe_scrivere()
          and quando <= datetime.now() - timedelta(hours=1)):
        # Il dato vecchio vince su tutto il resto, anche quando abbiamo i prezzi di adesso:
        # i conti dei motori SEPARATI (gbm_rank, settori, i bot delle tornate) li scrive un
        # altro processo, e i prezzi live arrivano comunque da questo. Senza questa priorità
        # un motore bloccato si leggerebbe come un conto tranquillo — ed è il guasto più
        # facile da non vedere, perché non produce nessun errore.
        coda = f"⚠️ nessun aggiornamento dal {quando.strftime('%d/%m %H:%M')}"
    elif prezzi is not None:
        coda = f"prezzi di adesso, {datetime.now().strftime('%H:%M')}"
    elif quando is None:
        coda = "nessun dato"
    else:
        coda = f"ultimo dato {quando.strftime('%H:%M')}"
    if dal:
        coda = f"{dal} · {coda}"
    return f"{testa}\n{pre(coppie(righe))}\n{coda}"


def _riga_tornata(nome, conto, prezzi, dal):
    # Senza prezzi si legge l'ultima equity scritta, ma se equity.csv non esiste ancora —
    # il caso NORMALE di un bot nato oggi, che il suo motore scrive a parte — il ripiego non
    # è il capitale iniziale: sarebbe un +0,00 accanto a una riga che dice "3 chiusure da
    # stop". Il JSON i trade chiusi ce li ha, e quelli bastano a non scrivere il falso.
    eq = conto.equity(prezzi) if prezzi is not None else equity_da_disco(nome, conto)
    trade = trade_dal(conto, dal) if dal else conto.stato["trade"]
    fermati = fermati_dallo_stop(trade)
    base = equity_prima_di(nome, dal, conto.capitale) if dal else conto.capitale
    pnl_fermati = sum(t["pnl"] for t in fermati)
    return {"nome": nome, "saldo": eq - base, "op": len(trade), "fermati": len(fermati),
            "pnl_fermati": pnl_fermati,
            # a quanto ha venduto lo stop DI QUESTO bot: una media sola sui quattro nascondeva
            # lo sforamento di ciascuno, che è esattamente la cosa che la tornata misura
            "medio": (pnl_fermati / len(fermati)) if fermati else None}


def _riga_stop(righe, soglia):
    """La riga sullo stop: quante chiusure e **a quanto in media**.

    La media è il numero che distingue la misura vera dall'ipotesi dei 12 conti, e per mesi
    non è esistita: là la colonna scrive la soglia esatta, qui lo stop vende al prezzo che il
    controllo a 60 secondi ha trovato, che è sempre un po' sotto. Scrivere solo il totale
    delle chiusure (`-32,50$ in tutto`) si leggeva invece come "lo stop mi è costato 32,50$",
    che da quel numero non si sa: senza stop quelle posizioni potevano perdere di più o
    risalire. Quanto è costato lo dice solo il confronto appaiato.
    """
    n = sum(r["fermati"] for r in righe)
    quanto = f"-${soglia:g}" if soglia else "vero"
    if not n:
        return f"stop {quanto}: nessuna chiusura finora"
    soglia_txt = f"soglia -{soglia:g},00, " if soglia else ""
    return (f"stop = quante posizioni ha chiuso · medio = a quanto ha davvero venduto "
            f"({soglia_txt}controllo ogni 60 s)")


def _riga_appaiata(conti, riferimento, dal):
    """Quanto pesa lo stop, misurato dove si può misurare: sul bot che fa le STESSE
    operazioni del riferimento (il METRO). Senza questa riga la risposta alla domanda per cui
    la tornata esiste stava solo dietro un bottone, e il messaggio orario sembrava darne
    un'altra."""
    metro = [n for n in conti if leva(n) == "stop"]
    if not metro or riferimento is None:
        return None
    from operativo.virtuale import confronto_tornate
    r = confronto_tornate.appaia(conti[metro[0]], riferimento[1], dal)
    if not r["comuni"]:
        return None
    verso = "meno" if r["somma"] < 0 else "più"
    t = r["t"]
    corpo = (f"{etichetta(metro[0])} rende {abs(r['somma']):,.2f}$ in {verso} di "
             f"{etichetta(riferimento[0])} sulle stesse {r['comuni']} operazioni")
    if t is not None and abs(t) >= 2:
        # Il verso scritto come verbo, non come segno: "COSTA" è la risposta alla domanda
        # per cui la tornata esiste, e va letta senza ricostruirla da un numero negativo.
        voce = "COSTA" if r["somma"] < 0 else "RENDE"
        return f"lo stop finora {voce}: {corpo} (t {t:+.2f})"
    coda_t = f" (t {t:+.2f}, sotto 2)" if t is not None else ""
    return f"ancora indistinguibile dal caso: {corpo}{coda_t}"


def blocco_tornata(conti, riferimento=None, prezzi=None, oggi=None, con_legenda=False):
    """Il blocco della tornata: una riga per bot, il conto di riferimento in fondo.

    Lo stesso blocco serve al messaggio orario e al menù `/tornate`: due impaginazioni
    diverse degli stessi numeri sarebbero due occasioni di leggerli in modo diverso.

    `conti`: {nome: ContoVirtuale} dei soli bot di tornata, **di una famiglia sola** (vedi
    `per_tornata`). `riferimento`: (nome, conto) del conto che fa da metro esterno — quello
    della famiglia, dichiarato nel registro, misurato **sugli stessi giorni** della tornata,
    perché un conto che gira da marzo e uno nato ieri non si confrontano sul totale.

    Qual è la famiglia lo dice la testa del blocco, in prosa: fuori dai `<pre>` non c'è
    tetto di larghezza, mentre dentro la tabella un `GBM fisso (rif)` la porterebbe a 43
    caratteri contro i 38 del telefono (vedi `etichetta_riferimento`).
    """
    if not conti:
        return None
    oggi = oggi or date.today()
    nomi = ordina_tornata(conti)
    tornata = tornata_di(nomi[0]) or "?"
    nato, verdetto = _vita_tornata(nomi)
    dal = _data(nato)
    righe = [_riga_tornata(n, conti[n], prezzi, dal) for n in nomi]

    rif = None
    if riferimento:
        nome_rif, conto_rif = riferimento
        rif = _riga_tornata(nome_rif, conto_rif, prezzi, dal)
    scrivi = soldi_colonna([r["saldo"] for r in righe] + ([rif["saldo"]] if rif else []))
    corpo = [(etichetta(r["nome"]), scrivi(r["saldo"]), r["op"], r["fermati"],
              soldi(r["medio"]) if r["medio"] is not None else "—") for r in righe]
    finale = None
    if rif:
        # "—" e non "0": il riferimento non ha lo stop, non è che non sia mai scattato
        finale = (f"{etichetta_riferimento(riferimento[0])} (rif)", scrivi(rif["saldo"]),
                  rif["op"], "—", "—")

    testa = f"🧪 <b>TORNATA {html.escape(tornata)}</b>"
    su = riferimento_del_gruppo(nomi)
    if su:
        # Su quale conto sta sperimentando questa tornata. Dal registro e non dal
        # `riferimento` passato: la famiglia è un fatto del bot, e si dice anche quando il
        # conto di riferimento non ha ancora uno stato da mostrare.
        testa += f" · su {html.escape(etichetta(su[0]))}"
    if dal:
        giorno_n = (oggi - dal).days + 1
        se_finisce = _data(verdetto)
        totale = (se_finisce - dal).days + 1 if se_finisce else None
        if giorno_n < 1:
            # un bot dichiarato in anticipo: "giorno -85" non vuol dire niente
            testa += f" — comincia il {dal.strftime('%d/%m')}"
        elif totale and giorno_n > totale:
            # "giorno 79 di 29" è una frase che non vuol dire niente. Il verdetto è un
            # promemoria, non un cancello: un bot lo supera e continua a girare, e il
            # messaggio deve dirlo così, non fingere una scadenza che non c'è stata.
            testa += f" — giorno {giorno_n}, verdetto scaduto"
        else:
            testa += f" — giorno {giorno_n}" + (f" di {totale}" if totale else "")

    coda = [_riga_stop(righe, soglia_di(nomi))]
    if riferimento:
        coda.append(f"{etichetta_riferimento(riferimento[0])} (rif) è /{riferimento[0]}: le "
                    f"stesse operazioni, senza nessuno stop")
    if _data(verdetto):
        coda.append(f"verdetto il {_data(verdetto).strftime('%d/%m/%Y')}"
                    f" · dettagli /tornate")
    # Lo stesso avviso delle schede dei 12 conti: i bot li scrive motore_tornate.py, un
    # processo a parte, e un suo blocco si leggerebbe come una tornata tranquilla.
    vecchi = [ora_ultima_equity(n) for n in nomi]
    vecchi = [q for q in vecchi if q is not None]
    limite = datetime.now() - timedelta(hours=1)
    if vecchi and dovrebbe_scrivere() and max(vecchi) <= limite:
        coda.append(f"⚠️ nessun aggiornamento dal {max(vecchi).strftime('%d/%m %H:%M')}")
    # La risposta PRIMA della tabella: chi guarda tre secondi vede "METRO -8.00$" e legge
    # "perde poco", mentre il numero che conta è quanto lo stop costa contro il riferimento.
    # Stava in fondo, dopo cinque righe di tabella, e sembrava una nota.
    appaiata = _riga_appaiata(conti, riferimento, dal)
    pezzi = [testa]
    if appaiata:
        pezzi.append(appaiata)
    pezzi.append(pre(tabella(("bot", "saldo", "op", "stop", "medio"), corpo, finale)))
    if con_legenda:
        # subito dopo la tabella, non sotto il piede del messaggio: serve a leggere la
        # tabella, e una legenda che arriva dopo il verdetto si legge a cose fatte
        pezzi.append(pre(legenda(nomi, soglia_di(nomi))))
    pezzi.append("\n".join(coda))
    return "\n".join(pezzi)


TITOLI = {"giorno": "CLASSIFICA DEL GIORNO",
          "settimana": "CLASSIFICA DELLA SETTIMANA",
          "mese": "CLASSIFICA DEL MESE"}


def periodo_scritto(unita, dal: date, al: date):
    """Che periodo copre questo messaggio, in chiaro. Prima c'era scritto '2026-W49', che
    bisogna convertire in testa per sapere di quali giorni si parla."""
    if unita == "giorno":
        return giorno_lungo(al)
    if unita == "settimana":
        return f"{giorno_corto(dal)} → {giorno_corto(al)}"
    return mese_lungo(al)


def _posizioni(ordinate):
    """I numeri di posizione, con i pari merito allo stesso numero.

    Serve perché a mercato appena aperto (o con i conti fermi) la classifica è una colonna di
    `+0.00$`: numerarla 1, 2, 3… fa leggere il primo della lista come un vincitore quando
    nessuno ha fatto niente."""
    fuori, precedente, posto = [], None, 0
    for i, r in enumerate(ordinate, start=1):
        if r["var_doll"] != precedente:
            posto, precedente = i, r["var_doll"]
        fuori.append(posto)
    return fuori


def messaggio_classifica(unita, dal: date, al: date, righe, coda=None):
    """La gara fra i conti nel periodo, ordinata per **guadagno del periodo in dollari**.

    Prima era ordinata per percentuale e mostrava quattro colonne di numeri (equity, var$,
    var%, trade) su una tabella larga 66 caratteri: sul telefono andava a capo e le colonne
    si sfalsavano. I conti partono tutti da $10.000 e non capitalizzano, quindi la
    percentuale diceva quasi la stessa cosa dei dollari occupando una colonna in più.
    """
    ordinate = sorted(righe, key=lambda r: r["var_doll"], reverse=True)
    capofila = max(ordinate, key=lambda r: r["equity"] - r["capitale"])
    vecchi = [r["nome"] for r in ordinate if r.get("fermo_da")]
    if not sum(r["n_trade"] for r in ordinate):
        # Nessuno ha operato: una tabella di dieci "+0.00$" con dieci primi posti occupa
        # tutto lo schermo per dire "niente". La riga che segue lo dice in una riga, e
        # l'unico numero vero del messaggio (chi è in testa da sempre) resta.
        testo = (f"<b>{TITOLI[unita]}</b> — {html.escape(periodo_scritto(unita, dal, al))}\n"
                 f"nessuno dei {len(ordinate)} conti ha operato: niente da classificare.\n"
                 f"in testa da sempre (non in questo periodo): "
                 f"{html.escape(etichetta(capofila['nome']))} "
                 f"{soldi(capofila['equity'] - capofila['capitale'])}")
        if vecchi:
            testo += (f"\n⚠️ {len(vecchi)} cont{'o' if len(vecchi) == 1 else 'i'} senza "
                      f"aggiornamenti da oltre un'ora: "
                      f"{', '.join(etichetta(x) for x in vecchi)}")
        return testo + (f"\n\n{coda}" if coda else "")
    posti = _posizioni(ordinate)
    corpo = [(f"{p:>2}  {etichetta(r['nome'])}", soldi(r["var_doll"]), r["n_trade"])
             for p, r in zip(posti, ordinate)]
    totale = ("    totale", soldi(sum(r["var_doll"] for r in ordinate)),
              sum(r["n_trade"] for r in ordinate))
    testo = (f"<b>{TITOLI[unita]}</b> — {html.escape(periodo_scritto(unita, dal, al))}\n"
             f"{pre(tabella((' #  conto', unita, 'op'), corpo, totale))}")
    # "non in questo periodo" e non "non su questo {unita}": veniva "non su questo
    # settimana" per due unità su tre, e un errore di grammatica in un messaggio di numeri
    # fa dubitare dei numeri.
    testo += (f"\nin testa da sempre (non in questo periodo): "
              f"{html.escape(etichetta(capofila['nome']))} "
              f"{soldi(capofila['equity'] - capofila['capitale'])}")
    if vecchi:
        testo += (f"\n⚠️ {len(vecchi)} cont{'o' if len(vecchi) == 1 else 'i'} senza "
                  f"aggiornamenti da oltre un'ora: {', '.join(etichetta(n) for n in vecchi)}")
    if coda:
        testo += f"\n\n{coda}"
    return testo


def coda_classifica_tornata(unita, righe, riferimento=None):
    """La tornata **fuori** dalla classifica principale.

    Perché fuori: un bot di tre giorni messo in gara con uno che gira da marzo finisce in
    cima o in fondo per il caso, non per bravura, e sposta di posto tutti gli altri. Qui il
    confronto è uno solo e ha senso: `formule_atr` sugli stessi giorni.

    La colonna delle chiusure da stop c'è anche qui: è la cosa che si sta misurando, e nel
    messaggio che arriva ogni giorno a mercato chiuso non può essere l'unica a mancare.
    """
    if not righe:
        return None
    nomi = ordina_tornata([r["nome"] for r in righe])
    per_nome = {r["nome"]: r for r in righe}
    def _medio(r):
        m = r.get("medio_stop")
        return soldi(m) if m is not None else "—"
    scrivi = soldi_colonna([per_nome[n]["var_doll"] for n in nomi]
                           + ([riferimento["var_doll"]] if riferimento else []))
    corpo = [(etichetta(n), scrivi(per_nome[n]["var_doll"]), per_nome[n]["n_trade"],
              per_nome[n].get("n_stop", 0), _medio(per_nome[n])) for n in nomi]
    finale = None
    if riferimento:
        finale = (f"{etichetta_riferimento(riferimento['nome'])} (rif)",
                  scrivi(riferimento["var_doll"]), riferimento["n_trade"], "—", "—")
    tornata = tornata_di(nomi[0]) or "?"
    su = riferimento_del_gruppo(nomi)
    famiglia = f" · su {html.escape(etichetta(su[0]))}" if su else ""
    testo = (f"🧪 <b>TORNATA {html.escape(tornata)}</b>{famiglia} — fuori classifica, "
             f"troppo giovane\n"
             f"{pre(tabella(('bot', unita, 'op', 'stop', 'medio'), corpo, finale))}")
    if riferimento:
        # senza questa riga il lettore trova lo stesso conto due volte nello stesso
        # messaggio (in gara sopra, come riferimento qui) e non sa se sono due cose diverse
        testo += (f"\n{etichetta_riferimento(riferimento['nome'])} (rif) è "
                  f"/{riferimento['nome']}, lo stesso della classifica sopra, senza stop")
    return testo


MARCA = {"tutta": "", "parte": "*"}


def _copertura_stop(trade):
    """"tutta" / "parte" / "" — quante di queste operazioni hanno davvero la colonna dello
    stop ipotetico. `ContoVirtuale.riepilogo_mesi` ripiega sul guadagno vero per quelle che
    non ce l'hanno, quindi senza questo conteggio un mese scoperto scrive due colonne
    identiche e si legge come un mese in cui lo stop non avrebbe cambiato nulla."""
    if not trade:
        return ""
    con = sum(1 for t in trade if "guadagno_stop_loss" in t)
    if con == 0:
        return ""
    return "tutta" if con == len(trade) else "parte"


def riepilogo_conto(conto):
    """Un conto mese per mese.

    Due cose dette per nome, perché la differenza è il senso di tutta la tornata:
    - sui 12 conti di sempre `guadagno_stop_loss` è un'IPOTESI (scrive la soglia esatta,
      mentre lo stop venduto al prezzo del controllo rende in media -$6,68 e il minimo
      davvero toccato è -$10,02: 375 operazioni fermate su 5.568, colonne
      `pnl_stop`/`min_pnl_osservato` di
      data/processed/stop_vero/formule_atr_operazioni_con_stop.csv), e la
      colonna non si mostra affatto: affiancarla al
      guadagno vero come se fossero due misure dello stesso tipo è il modo più rapido di
      credere a un numero che non c'è;
    - sui bot con lo stop vero la colonna c'è, ed è scritto che è una misura — prima
      l'etichetta stava solo sull'ipotesi, cioè l'asimmetria era girata dalla parte sbagliata.
    """
    mesi = list(conto.riepilogo_mesi())
    if not mesi:
        return f"<b>{html.escape(etichetta(conto.nome))}</b> — nessuna operazione chiusa."
    vero = conto.stop_dollari is not None
    soglia = conto.soglia_stop()
    per_mese = conto.mesi()
    corpo = []
    for anno_mese, n, tot, tot_stop, saldo, saldo_stop in mesi:
        riga = (f"{anno_mese[5:7]}/{anno_mese[2:4]}", soldi(tot))
        if vero:
            f_mese = fermati_dallo_stop(per_mese[anno_mese])
            medio = sum(t["pnl"] for t in f_mese) / len(f_mese) if f_mese else None
            riga += (n, len(f_mese), soldi(medio) if medio is not None else "—")
        else:
            # La colonna del CSV (`guadagno_stop_-6$`), messa accanto al guadagno vero perché
            # è lì che si legge: da sola è un numero senza termine di paragone. Resta un'
            # IPOTESI, e la riga sotto la tabella lo dice — ma nasconderla non la rendeva
            # meno ipotesi, la rendeva solo invisibile a chi guarda dal telefono.
            #
            # Il trattino e l'asterisco non sono prudenza: `riepilogo_mesi` ripiega sul
            # guadagno vero per le operazioni che quella colonna non ce l'hanno (è stata
            # aggiunta a ottobre, e luglio 2026 non ne ha nemmeno una). Senza marcarli,
            # luglio scriverebbe due numeri identici, che si leggono "lo stop non avrebbe
            # cambiato niente" — mentre vuol dire "quel mese non lo sappiamo".
            copertura = _copertura_stop(per_mese[anno_mese])
            riga += (soldi(tot_stop) + MARCA[copertura] if copertura else "—", n)
        corpo.append(riga)
    intestazione = (("mese", "guadagno", "op", "stop", "medio") if vero
                    else ("mese", "guadagno", f"se -{soglia:g}$", "op"))
    # Con un mese solo la riga "tutto" ripete la riga sopra, parola per parola: due righe
    # identiche fanno cercare la differenza che non c'è.
    finale = None
    if len(mesi) > 1:
        finale = ("tutto", soldi(sum(m[2] for m in mesi)))
        if vero:
            f_tutti = fermati_dallo_stop(conto.stato["trade"])
            m_tutti = sum(t["pnl"] for t in f_tutti) / len(f_tutti) if f_tutti else None
            finale += (sum(m[1] for m in mesi), len(f_tutti),
                       soldi(m_tutti) if m_tutti is not None else "—")
        else:
            tutta = _copertura_stop(conto.stato["trade"])
            finale += (soldi(sum(m[3] for m in mesi)) + MARCA[tutta] if tutta else "—",
                       sum(m[1] for m in mesi))
    ultimo = mesi[-1][0]
    fine_mese = date.fromisoformat(ultimo + "-01")
    oggi = date.today()
    quando = (f"al {oggi.day} {MESI[oggi.month - 1]}" if (fine_mese.year, fine_mese.month)
              == (oggi.year, oggi.month) else f"a fine {mese_lungo(fine_mese)}")
    f_tutti = fermati_dallo_stop(conto.stato["trade"])
    if vero and f_tutti:
        medio = sum(t["pnl"] for t in f_tutti) / len(f_tutti)
        nota = (f"{len(f_tutti)} stop scattati, venduti in media a {soldi(medio)} "
                f"(soglia -{soglia:g},00, controllo ogni 60 s): questa è una misura, "
                f"non un'ipotesi")
    elif vero:
        nota = (f"stop -${soglia:g} vero: nessuna chiusura finora. Quando scatterà, qui "
                f"comparirà a quanto ha venduto davvero")
    elif leva(conto.nome):
        # un bot di tornata aperto senza la soglia (registro irraggiungibile): non si sa
        # quale sia lo stop, ma si sa che ce l'ha — meglio tacere che dargli l'etichetta
        # dell'ipotesi, che è proprio il contrario del vero
        nota = ""
    else:
        # La colonna c'è: adesso il compito della nota non è giustificare un'assenza, ma
        # impedire che i due numeri si leggano come due misure dello stesso tipo. La cifra
        # del confronto viene dai tick registrati, non da una stima.
        nota = (f"<b>se -{soglia:g}$</b> = ipotesi, non misura: qui il conto tiene le "
                f"posizioni 30 minuti, e la colonna riscrive -{soglia:g},00 esatti su ogni "
                f"posizione scesa sotto. Lo stop vero vende al controllo dei 60 s, più in "
                f"basso: misurato -6,68$ di media, minimo toccato -10,02$. Quello vero "
                f"gira sui bot in prova → /tornate")
        scoperti = [m for m in mesi if not _copertura_stop(per_mese[m[0]])]
        parziali = [m for m in mesi if _copertura_stop(per_mese[m[0]]) == "parte"]
        if scoperti or parziali:
            pezzi = []
            if scoperti:
                pezzi.append("— = la colonna non era ancora registrata ("
                             + ", ".join(f"{m[0][5:7]}/{m[0][2:4]}" for m in scoperti) + ")")
            if parziali:
                pezzi.append("* = mese coperto solo in parte ("
                             + ", ".join(f"{m[0][5:7]}/{m[0][2:4]}" for m in parziali) + ")")
            nota += "\n" + " · ".join(pezzi)
    testa = f"💼 <b>{html.escape(etichetta(conto.nome))}</b> — /{conto.nome}"
    if leva(conto.nome):
        # un bot di tornata non è uno dei 12 conti: stessa emoji del blocco (🧪), e scritto
        # cos'è, perché qui non c'è nessuna legenda accanto
        # "= <riferimento> con lo stop vero": il riferimento viene dal registro. Qui era
        # scritto "ATR" a mano — l'ottavo posto, oltre ai sette noti, in cui una famiglia
        # nuova si sarebbe descritta come un esperimento sul conto di un'altra.
        su = riferimento_di(conto.nome)
        testa = (f"🧪 <b>{html.escape(etichetta(conto.nome))}</b> — /{conto.nome} · bot in "
                 f"prova, tornata {tornata_di(conto.nome) or '?'}\n"
                 f"{etichetta(conto.nome)} = {etichetta(su[0]) if su else 'il riferimento'}"
                 f" con lo stop vero, {legenda_di(conto.nome)}")
    avviso = ""
    ultimo_dato = ora_ultima_equity(conto.nome)
    fermo_da = giorni_feriali(ultimo_dato.date(), date.today()) if ultimo_dato else 0
    if fermo_da >= 1:
        avviso = (f"\n⚠️ ultimo dato: {ultimo_dato.strftime('%d/%m')} — fermo da "
                  f"{fermo_da} giorn{'o feriale' if fermo_da == 1 else 'i feriali'}")
    return (f"{testa}{avviso}\n"
            f"{pre(tabella(intestazione, corpo, finale))}\n"
            f"saldo {quando}: {soldi(mesi[-1][4] - conto.capitale)}"
            + (f"\n{nota}" if nota else ""))
