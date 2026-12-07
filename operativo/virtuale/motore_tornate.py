"""
MOTORE delle TORNATE — UN SOLO processo per tutti i bot di tutte le tornate, per sempre.

I bot si dichiarano in operativo/virtuale/tornate.py e nient'altro. Questo file li fa
vivere: a ogni candela 15-min, per ogni titolo, scarica le candele UNA volta, calcola gli
indicatori e le formule UNA volta, calcola la previsione UNA volta per ogni modello
DISTINTO, e poi lascia che ogni bot applichi la sua soglia e il suo filtro. In più, ogni
60 secondi, lo STOP VERO: la posizione sotto -$6 si chiude a quel prezzo.

## Perché un processo solo (non è eleganza, è la RAM)

Hetzner CPX12: 1.909 MB totali, ~379 liberi, **zero swap**, e un OOM globale è già
avvenuto il 09/10/2026. Girano già 4 motori del progetto (367 + 295 + 248 + 248 MB) più
bot_comandi, tutti con MemoryMax=infinity: in un OOM la vittima la scegli il kernel, e può
essere il motore dei 9 conti in produzione. Il server non si può ridimensionare (perderebbe
un prezzo storico bloccato). Quindi: torch caricato una volta, **ogni modello distinto una
volta sola** e condiviso fra i conti che lo usano (la tornata dic26a: 4 bot, 2 modelli),
e una tornata nuova = righe in più nel registro + un riavvio di QUESTO solo processo. La
RAM non cresce per tornata e i 4 servizi in produzione non si toccano mai.

Dal 07/12/2026 il motore legge due tipi di modello: le reti torch `.pt` della famiglia
`atr` e i pickle di alberi LightGBM `.pkl` della famiglia `gbmfisso`. Lo smistamento sta
tutto in `ModelliCondivisi.carica`, che mette nel dizionario una `stima` già pronta: il
ciclo non sa da che file viene il modello. Il pickle costa +4,6 MiB, ma `import lightgbm`
sopra torch ne costa +67 — una volta sola, in questo processo.

## Perché il confronto appaiato con `formule_atr` sia stretto

`atr_stop_dic26a` è il conto-metro: stesso modello congelato, stessa soglia, nessun
filtro, cambia **solo l'uscita**. È l'unico confronto di questa tornata che può chiudersi
in poche settimane — confrontare due predittori diversi ha dispersione enorme (le
operazioni sono quasi disgiunte, ~9% in comune), mentre fra due conti che fanno le stesse
operazioni la differenza è esattamente zero in ogni trade che non sfonda la soglia. Quel
confronto però è stretto solo se il motore apre **le stesse posizioni sugli stessi
titoli**, quindi qui si ripete alla lettera il giro di motore_virtuale.py, non una sua
variante più elegante:

  • stesso ordine dei titoli (TICKERS_DEFAULT) e apertura DENTRO il ciclo per titolo, mai
    una lista di candidati riordinata: la contesa dei 10 posti è l'ordine dei titoli, e
    riordinare cambierebbe chi prende lo slot (è il motivo per cui `settori` non è
    confrontabile con `formule_atr`). Quanto cambierebbe è misurato, non temuto: dare al
    metro una coda diversa fa smettere di coincidere il 7,3-10,1% delle sue operazioni con
    quelle di `formule_atr`. Per questo la coda si dichiara per bot (`tornate.CODE`) e il
    metro resta sul default: dal 07/12/2026 due bot della dic26a — e solo loro, i due col
    cervello riallenato, che saturavano i 10 posti dentro i primi 13 titoli — assegnano i
    posti dopo il giro, a rotazione. Chi non lo dichiara non cambia una riga;
  • stesse candele (`giorni=35`), stesso `dropna(subset=_SOURCE_COLS)`, stesso cancello
    sul minimo di candele (`config.WINDOW` = 64, quello di EspertiVirtuali.decide: con 30
    un titolo scarso sarebbe giudicato qui e saltato là);
  • stessa TENUTA, stesso STOP_APERTURE_MIN, stesso prezzo d'ingresso e d'uscita
    (`latest_price`, con fallback al close della candela), stessi $1.000 per posizione
    senza reinvestimento.

Resta una differenza inevitabile, ed è l'effetto dello stop, non un artefatto: quando lo
stop chiude una posizione il conto ha uno slot libero che `formule_atr` non ha, e può
riempirlo con un altro titolo. La regola "un titolo fermato dallo stop non si riapre per
quella giornata" serve proprio a tenere quella deriva al minimo — senza di lei lo stop
alle 10:31 e il giro delle 10:45 riaprirebbe la stessa posizione nella stessa direzione.
I due processi girano separati, quindi i prezzi `latest_price` sono campionati in istanti
diversi: le posizioni coincidono, i centesimi no.

## Le due cose da non sbagliare mai

1. il monitor a 60 s qui è una **copia locale** (`monitora_e_attendi`), perché chiama
   anche la chiusura da stop. `motore_virtuale.attendi_prossima_candela_monitorando` NON
   si tocca: è importata dai 4 motori in produzione, e al loro prossimo riavvio
   eseguirebbero il percorso nuovo;
2. questo motore **non chiama mai Telegram**. Il dedup orario è un file condiviso con
   motore_virtuale.py e due processi si scavalcherebbero. I conti delle tornate entrano
   nei messaggi da `extra_nomi` in motore_virtuale.py (che li legge da disco), stesso
   principio già usato per gbm_rank, settori e settori_iex.

    python operativo/virtuale/motore_tornate.py --prove       # prove offline, nessuna rete
    python operativo/virtuale/motore_tornate.py --collaudo    # un giro, nessun ordine reale
    python operativo/virtuale/motore_tornate.py               # live
"""
import os
import sys
import math
import json
import time
import pickle
import logging
import argparse
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")   # torch: vedi operativo/virtuale/esperti.py
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd
import torch

from operativo import broker_alpaca as br
from operativo.archivio_giornaliero import archivia_virtuali_giorni_mancanti
from operativo.virtuale import filtri_tornate, tornate
from operativo.virtuale.conti import ContoVirtuale
# Solo costanti e attese: nessuna logica di giro, nessuna notifica. Stesso tipo di riuso
# dei tre motori separati già in produzione (vedi motore_virtuale_settori_iex.py).
from operativo.virtuale.motore_virtuale import (
    TICKERS_DEFAULT, TENUTA, STOP_APERTURE_MIN, minuti_a_chiusura,
    attendi_prossima_candela, _prossima_candela_ts,
)
from shared.indicators.calculate import add_indicators
from training import config
from training.data.windows import _SOURCE_COLS
from training.predittore.formule.alpha_predittore import alpha_features
from training.predittore.testa import Testa

LOG = ROOT / "logs" / "virtuale_tornate.log"
LOG.parent.mkdir(exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S",
                    handlers=[logging.StreamHandler(), logging.FileHandler(LOG)], force=True)
log = logging.getLogger("virtuale_tornate")

MIN_CANDELE = config.WINDOW     # 64: lo stesso cancello di EspertiVirtuali.decide


# ---------------------------------------------------------------------------
# I modelli — caricati una volta e CONDIVISI
# ---------------------------------------------------------------------------

def _device():
    return "mps" if torch.backends.mps.is_available() else "cpu"


def _carica_pt(f, dev):
    """Una rete torch: 5 teste, mu/sd, cols. Lo stesso blocco di esperti.py e di
    settori.carica_modello — duplicato qui invece di importarli perché EspertiVirtuali
    carica 9 modelli che a questo motore non servono, e settori.py appartiene ai motori
    settoriali.

    `stima` è il percorso di sempre, parola per parola: normalizza con mu/sd e fa la media
    delle 5 teste. Lo usano tutti e quattro i bot della dic26a a ogni candela."""
    ck = torch.load(f, map_location=dev, weights_only=False)
    heads = []
    for sd_ in ck["state_dicts"]:
        h = Testa(len(ck["cols"]), ck["hidden"]).to(dev)
        h.load_state_dict(sd_)
        h.eval()
        heads.append(h)
    mu, sd = ck["mu"], ck["sd"]

    def stima(feat_row):
        x = ((feat_row - mu) / sd).astype(np.float32)
        xb = torch.from_numpy(x).to(dev)
        with torch.no_grad():
            return float(np.mean([float(h(xb).cpu().numpy()) for h in heads]))

    return {"stima": stima, "heads": heads, "mu": mu, "sd": sd, "cols": ck["cols"],
            "soglie": ck.get("soglie"), "soglia_5": ck.get("soglia_5"),
            "fine_addestramento": ck.get("fine_addestramento"), "feed": ck.get("feed")}


def _soglie_dallo_sweep(f):
    """({selettività: soglia}, soglia al 5%) di un modello ad ALBERI.

    Un pickle di LightGBM non porta nessuna soglia dentro di sé: le sue chiavi sono
    esattamente `model, names, horizon, timeframe, target`. La soglia con cui `gbm_fisso`
    gira in produzione sta nello sweep del filtro di confidenza
    (`models/decisione/filtro_<label>.json`), riga `target_% = 5` → 0,0624. Le si rimette
    nel dizionario del modello con le chiavi che `soglia_del_bot` già cerca (`soglie`,
    `soglia_5`), così quella funzione non va toccata: è la stessa furbizia del banco
    (`training/decisione/autopsia/posti._stimatore_pkl`).

    Attenzione, e per questo l'errore è esplicito: `filtro_gbm_15m_h2.json` NON è in git.
    Esiste su questo Mac e su Hetzner, dove `gbm_fisso` ci gira da mesi, ma su un clone
    pulito manca — e senza questo controllo si arriverebbe a `KeyError: 'soglie'` dentro
    `soglia_del_bot`, che non dice quale file serve. Così invece `prepara()` prende
    l'eccezione, il bot finisce fra i SALTATI col motivo nel log, e il resto gira.
    """
    label = f.stem
    label = label[len("predittore_"):] if label.startswith("predittore_") else label
    sweep_f = config.MODELS_DIR / "decisione" / f"filtro_{label}.json"
    if not sweep_f.exists():
        raise FileNotFoundError(
            f"{sweep_f} non esiste: un modello ad alberi non porta nessuna soglia dentro di "
            f"sé, va letta dallo sweep del filtro di confidenza "
            f"(python training/decisione/filtro_confidenza.py). ATTENZIONE: quel file non è "
            f"in git, va copiato dalla macchina su cui lo sweep è stato fatto")
    sweep = json.loads(sweep_f.read_text()).get("sweep") or []
    if not sweep:
        raise ValueError(f"{sweep_f.name}: nessuno sweep dentro, nessuna soglia da leggere")
    soglie = {f'{float(s["target_%"]):.1f}': float(s["soglia"]) for s in sweep}
    if "5.0" not in soglie:
        raise KeyError(f"{sweep_f.name}: nessuna riga con target_% = 5 nello sweep "
                       f"(selettività disponibili: {sorted(soglie)})")
    return soglie, soglie["5.0"]


def _carica_pkl(f):
    """Gli alberi LightGBM di un pickle, nella stessa forma di un checkpoint torch.

    Tre assenze, e nessuna è una dimenticanza:

    • **nessuna normalizzazione mu/sd.** Un albero taglia su soglie dei valori grezzi,
      quindi è invariante a qualunque trasformazione monotòna della scala, e il pickle non
      porta nessun mu/sd da applicare. È quello che fa il motore vero di `gbm_fisso`
      (`esperti.py`: `self.gbm_fisso.predict(last[None])`, niente mu/sd) e il banco
      (`posti._stimatore_pkl`). Aggiungerla qui darebbe un conto che non è `gbm_fisso`.
    • **nessun `fine_addestramento` e nessun `feed`:** il pickle non li ha. `descrivi()`
      scrive "non dichiarata"/"non dichiarato", e l'unica copia di quell'informazione
      (26/07/2026, candele SIP) sta nella `nota` del registro.
    • **nessun controllo sull'ordine delle 29 colonne.** `cols` torna dal file (`names`) e
      il motore calcola `alpha_features`, che le produce in quell'ordine: confrontate
      elemento per elemento il 07/12/2026 contro il `.pt` della famiglia ATR, identiche.
      Quindi la pipeline delle formule non si tocca, cambia solo questa chiamata.

    `predict` su una riga sola e non in blocco sui 77 titoli: in blocco costerebbe 2 ms
    invece di 27, ma vorrebbe dire riscrivere il ciclo — e 25 ms risparmiati su un giro che
    dura 83 secondi non pagano il rischio di spostare un'uscita ai bot già vivi.
    """
    with open(f, "rb") as fh:
        pacco = pickle.load(fh)
    alberi = pacco["model"]
    soglie, soglia_5 = _soglie_dallo_sweep(f)

    def stima(feat_row):
        return float(alberi.predict(feat_row[None])[0])

    return {"stima": stima, "alberi": alberi, "cols": list(pacco["names"]),
            "soglie": soglie, "soglia_5": soglia_5,
            "fine_addestramento": pacco.get("fine_addestramento"),
            "feed": pacco.get("feed")}


class ModelliCondivisi:
    """Cache dei modelli: un file → un solo oggetto in memoria, per sempre.

    È il cuore del vincolo RAM. Due bot che dichiarano lo stesso `modello` in
    tornate.py ricevono LO STESSO dizionario, con le stesse 5 teste torch (o gli stessi
    alberi): nessuna copia, nessun secondo caricamento. Con 4 bot e 2 modelli distinti si
    pagano 2 modelli, non 4 — e una tornata che riusa un modello già caricato costa zero
    RAM in più.

    Due tipi di file, un solo dizionario in uscita: `.pt` (rete torch) e `.pkl` (alberi
    LightGBM). Lo smistamento sta QUI e solo qui, perché mette nel dizionario una `stima`
    già pronta: così il ramo non entra nel ciclo caldo e il resto del motore non sa da che
    file viene il modello. Stessa scelta del banco (`posti.stimatore`).

    Nota sulla RAM del pickle, misurata: il file in sé costa +4,6 MiB, ma `import lightgbm`
    sopra numpy+pandas+torch ne costa **+67**. È la libreria, non il modello — e si paga
    una volta sola in questo processo, al primo pickle caricato.
    """

    def __init__(self):
        self.dev = _device()
        self._cache = {}

    def carica(self, percorso):
        if percorso in self._cache:
            return self._cache[percorso]      # già in RAM: si riusa l'oggetto
        f = config.MODELS_DIR / percorso
        if not f.exists():
            raise FileNotFoundError(f"{f} non esiste")
        if f.suffix not in tornate.SUFFISSI_MODELLO:
            raise ValueError(f"{percorso}: estensione {f.suffix!r} sconosciuta, "
                             f"attese {tornate.SUFFISSI_MODELLO}")
        m = _carica_pkl(f) if f.suffix == ".pkl" else _carica_pt(f, self.dev)
        m["percorso"] = percorso
        m["dev"] = self.dev
        self._cache[percorso] = m
        return m

    def quanti(self):
        return len(self._cache)


def soglia_del_bot(bot, modello):
    """La soglia che questo bot usa, e un controllo che non sia una soglia inventata.

    Se il registro la dichiara esplicita (il modello in produzione) si usa quella, ma si
    confronta col checkpoint: se non combacia, qualcuno ha riaddestrato il .pt sotto i
    piedi del registro e il log lo urla — la soglia è in unità di ATR e un .pt nuovo con
    la soglia vecchia farebbe un conto che non significa niente.
    Se invece il registro non la dichiara, si prende dal checkpoint: `soglie[chiave]`
    (selettività scelta) o `soglia_5`."""
    dal_ck = None
    if modello["soglie"] and bot.chiave_soglia and bot.chiave_soglia in modello["soglie"]:
        dal_ck = float(modello["soglie"][bot.chiave_soglia])
    elif modello["soglia_5"] is not None:
        dal_ck = float(modello["soglia_5"])

    if bot.soglia is not None:
        if dal_ck is not None and abs(dal_ck - bot.soglia) > 1e-12:
            log.info(f"  ⚠️ {bot.nome}: soglia dichiarata {bot.soglia!r} ma il checkpoint "
                     f"dice {dal_ck!r} — il .pt è cambiato? Uso quella dichiarata")
        return bot.soglia
    if dal_ck is None:
        raise KeyError(f"{bot.nome}: nessuna soglia né nel registro né nel checkpoint "
                       f"(chiave_soglia={bot.chiave_soglia!r}, "
                       f"soglie disponibili: {list((modello['soglie'] or {}).keys())})")
    if bot.chiave_soglia and not (modello["soglie"] and bot.chiave_soglia in modello["soglie"]):
        log.info(f"  ⚠️ {bot.nome}: il checkpoint non ha soglie['{bot.chiave_soglia}'], "
                 f"uso soglia_5 = {dal_ck!r} — DA VERIFICARE col pezzo che lo ha allenato")
    return dal_ck


def previsione(modello, feat_row):
    """La previsione di QUESTO modello sulla riga delle 29 formule, qualunque file sia.

    Una riga sola perché la differenza fra i due tipi di modello sta tutta in `carica`, che
    mette nel dizionario una `stima` già pronta: le 5 teste torch normalizzate con mu/sd per
    un `.pt` (il percorso di sempre, identico), `predict` senza nessuna normalizzazione per
    un `.pkl`. Scritta così invece che con un `if` qui dentro per una ragione precisa:
    questa funzione la chiamano tutti e quattro i bot della dic26a a ogni candela, e un ramo
    in più sul loro percorso è una riga cambiata sotto conti che stanno già misurando."""
    return modello["stima"](feat_row)


# ---------------------------------------------------------------------------
# La CODA: chi vince i posti quando i segnali sono più dei posti
# ---------------------------------------------------------------------------
# Il perché sta nel registro (sopra `tornate.ORDINI`), con i numeri, e lì sta anche
# l'ORDINE di ogni coda: `tornate.CODE` nasce da quel dizionario, così una coda non si può
# dichiarare senza il suo ordine. Qui sta il resto del come, e la cosa da non sbagliare: il ciclo per titolo è CONDIVISO fra tutti i bot (le candele si scaricano
# una volta sola, per tutti), quindi una coda per-bot non può stare dentro il ciclo. I bot
# con la coda "motore" — il default, e i soli che esistevano fino al 07/12/2026 — aprono
# dentro il ciclo come sempre; gli altri raccolgono i candidati durante il ciclo e si
# assegnano i posti dopo, in due tempi.
#
# La differenza fra i due percorsi NON è solo l'ordine: in due tempi un bot vede TUTTE le
# uscite a tempo del giro prima di aprire, quindi ha davanti tutti i posti che si liberano,
# non solo quelli liberati dai titoli già scorsi. È la stessa distinzione che il banco
# chiama "motore" contro "alfabetico" (training/decisione/autopsia/posti.py), misurata
# dentro la banda del caso sulla griglia SIP. Vale per chi la dichiara, e per nessun altro.

def prezzo_usabile(v):
    """Un prezzo si può dividere e moltiplicare: finito E maggiore di zero.

    Due controlli e non uno perché il consumatore a valle è `conti.apri`, che fa
    `int(self.notional / prezzo)`: con NaN alza `ValueError: cannot convert float NaN to
    integer`, con 0 `ZeroDivisionError`. La finitezza da sola non basta — `math.isfinite(0.0)`
    è `True` — e un'assicurazione a metà è peggio di nessuna, perché chi legge il cancello
    conclude che un prezzo malformato non può più fermare il giro."""
    return math.isfinite(v) and v > 0


def offset_coda(quando=None):
    """Da quale titolo parte l'assegnazione dei posti per la coda "rotazione": il numero
    di quarti d'ora dall'epoca, cioè l'OROLOGIO della candela — non un contatore di giri.

    Così l'offset è lo stesso prima e dopo un riavvio del processo a metà giornata (un
    contatore ripartirebbe da zero e rimetterebbe davanti i primi titoli dell'alfabeto
    proprio dopo un riavvio), ed è rifacibile a tavolino da chi legge il log: con l'ora
    della candela si sa chi era davanti.

    Il prezzo di quella scelta, misurato: fra due candele consecutive della stessa seduta
    il passo è +1, ma fra l'ultima candela di un giorno e la prima del giorno dopo sono
    +96, e attraverso il fine settimana +288. Una settimana di borsa fa 672 quarti d'ora,
    e `gcd(672 % 77, 77) = gcd(56, 77) = 7`: il giro d'APERTURA cammina su un reticolo e
    non visita tutti i 77 punti di partenza. Copertura misurata su un calendario di borsa
    vero (feste NYSE e ora legale incluse): **21 punti su 77 in 21 giorni** (il mese di
    vita di un bot), 56 in 77 giorni, 76 in 252. Dentro la giornata invece le 24 candele
    danno 24 partenze diverse, quindi l'accesso intra-giornata è pieno. Per questa tornata
    non morde (il verdetto è a un mese, e a un mese sono 21/77 con qualunque passo); se i
    bot vengono tenuti più a lungo e si vuole la copertura piena, la strada è un offset
    mescolato invece che lineare — non un contatore, che il riavvio azzera.

    Il modulo sul numero di titoli lo fa `ordina_coda`, che è l'unica a sapere quanti sono
    (con `--tickers` la lista è più corta dei 77)."""
    t = quando or datetime.now(timezone.utc)
    return int(t.timestamp()) // 900


def ordina_coda(coda, candidati, n_titoli, offset):
    """I candidati di UN bot nell'ordine in cui si contendono i posti.

    L'ordine vero sta nel registro, in `tornate.ORDINI`, e non qui: `tornate.CODE` — le
    code che un bot può dichiarare — NASCE da quel dizionario, quindi una coda dichiarata
    senza il suo ordine non esiste e questa funzione non può incontrarla. Prima l'ordine
    stava qui e `CODE` era scritta a mano là: due posti da tenere in pari, e il modo in cui
    divergevano era il peggiore possibile (il commento sopra `ORDINI` nel registro racconta
    il danno per intero). Il `ValueError` qui sotto resta come ultima rete, non come
    controllo da tenere in pari: oggi è irraggiungibile, e `_assegna_coda` lo contiene a un
    bot solo in modo che il giro arrivi comunque a `salva()`.

    L'alternativa misurata e scartata è il posto al più convinto: |previsione| sopra
    soglia correla −0,015 col guadagno dell'operazione (agente_posti.md), quindi
    sceglierebbe con una regola che non sa nulla — e cambierebbe la selettività del bot,
    che è la cosa che il bot sta misurando."""
    ordine = tornate.ORDINI.get(coda)
    if ordine is None:
        raise ValueError(
            f"coda {coda!r} senza un ordine in tornate.ORDINI: "
            f"ci sono {', '.join(repr(c) for c in sorted(tornate.ORDINI))}")
    return ordine(candidati, n_titoli, offset)


def _apri_segnale(x, tk, pred, prezzo, ts_segnale):
    """L'apertura di un segnale che ha già passato tutti i cancelli (soglia, posizione già
    aperta, blocco dello stop, filtro).

    Una funzione sola per i due percorsi — dentro il ciclo e dopo il ciclo — perché devono
    aprire nello stesso modo, con lo stesso prezzo e la stessa riga di log. `apri`
    ricontrolla da sé posti liberi, posizione aperta e blocco: è lei il cancello dei 10
    posti, e nessuno dei due percorsi lo duplica. Ritorna None quando i posti sono pieni:
    è il conteggio dei segnali rimasti fuori, l'unica traccia del difetto nel log."""
    direzione = "buy" if pred > 0 else "sell"
    pos = x["conto"].apri(tk, direzione, prezzo, ts_segnale)
    if pos:
        log.info(f"     [{x['bot'].nome}] APRE {tk} {direzione.upper()} @ "
                 f"{prezzo:.2f} | esce fra 30 min (pred {pred:+.3f})")
    return pos


# ---------------------------------------------------------------------------
# Preparazione: dal registro ai bot pronti a girare
# ---------------------------------------------------------------------------

def prepara(giorno=None):
    """[(bot, conto, modello, regola)] per i bot VIVI oggi, più la cache dei modelli.

    Un bot che non si può preparare (il .pt non c'è ancora, il filtro è sparito, la soglia
    non si trova) viene SALTATO e urlato nel log, non fatto girare a metà: un bot "filtro"
    senza filtro è un altro bot, e un bot senza modello non è niente. Gli altri girano."""
    problemi = tornate.verifica()
    if problemi:
        for p in problemi:
            log.info(f"  ⛔ registro: {p}")
        raise SystemExit("registro tornate incoerente: correggi operativo/virtuale/tornate.py")

    modelli = ModelliCondivisi()
    pronti, saltati = [], []
    for bot in tornate.vivi(giorno):
        try:
            modello = modelli.carica(bot.modello)
            soglia = soglia_del_bot(bot, modello)
            regola = None
            if bot.filtro:
                regola = filtri_tornate.carica_filtro(bot.filtro)
                filtri_tornate.verifica_non_divergenza(bot.filtro)
                filtri_tornate.verifica_colonne(bot.filtro)
        except Exception as e:
            saltati.append((bot.nome, f"{type(e).__name__}: {e}"))
            continue
        conto = ContoVirtuale(bot.nome, stop_dollari=bot.stop_dollari)
        pronti.append({"bot": bot, "conto": conto, "modello": modello,
                       "regola": regola, "soglia": soglia})
    return pronti, modelli, saltati


def descrivi(pronti, modelli, saltati):
    """Il blocco di avvio nel log: cosa gira, con cosa, e quanta RAM di modelli costa."""
    log.info(f"  bot vivi: {len(pronti)} · modelli distinti in RAM: {modelli.quanti()} "
             f"(un .pt caricato una volta sola, condiviso fra i conti)")
    for p in pronti:
        b, m = p["bot"], p["modello"]
        fine = m["fine_addestramento"] or "non dichiarata nel checkpoint"
        log.info(f"  💼 {b.nome:22} {b.modello} · soglia {p['soglia']:.6f} · "
                 f"filtro {b.filtro or 'nessuno'} · "
                 f"stop {('$%.2f vero' % b.stop_dollari) if b.stop_dollari else 'nessuno'}"
                 f"{'' if b.riapre_dopo_stop else ' (il titolo fermato non riapre oggi)'}"
                 f" · coda {b.coda}")
        log.info(f"       fine addestramento: {fine} · feed del checkpoint: "
                 f"{m['feed'] or 'non dichiarato'}")
        if b.da_confermare:
            log.info(f"       ⚠️ DA CONFERMARE — {b.nota}")
    for nome, perche in saltati:
        log.info(f"  ⛔ {nome}: SALTATO, non gira ({perche})")


# ---------------------------------------------------------------------------
# Lo stop vero — il monitor a 60 secondi
# ---------------------------------------------------------------------------

def aggiorna_e_chiudi_stop(pronti, feed):
    """Il controllo ogni 60 s: prezzo reale per ogni titolo con posizioni aperte, poi
    `aggiorna_minimo` (che registra anche il P/L al primo campione sotto soglia, su tutti
    i conti) e `chiudi_sotto_stop` (che chiude davvero, solo sui conti con lo stop).

    L'ordine conta: prima si registra il P/L del campione, poi si chiude a quel prezzo —
    così sul conto con lo stop `pnl_primo_sotto_soglia` e il `pnl` del trade coincidono, e
    quella coincidenza è una verifica gratuita del fatto che il numero registrato sui
    conti SENZA stop sia davvero il guadagno che uno stop vero avrebbe portato."""
    con_posizioni = {p["ticker"] for x in pronti for p in x["conto"].stato["posizioni"]}
    fermati = 0
    for tk in sorted(con_posizioni):
        try:
            prezzo = br.latest_price(tk, feed)
        except Exception as e:
            log.info(f"  ⚠️ monitor stop: prezzo {tk} non disponibile ({type(e).__name__}: {e})")
            continue
        if prezzo is None:
            continue
        for x in pronti:
            c = x["conto"]
            blocca = not x["bot"].riapre_dopo_stop
            c.aggiorna_minimo(tk, prezzo)
            for ticker, pr, pnl in c.chiudi_sotto_stop({tk: prezzo}, blocca=blocca):
                fermati += 1
                coda = " — non riapre oggi" if blocca else ""
                log.info(f"     [{x['bot'].nome}] 🛑 STOP {ticker} @ {pr:.2f} "
                         f"({pnl:+.2f}$){coda}")
    for x in pronti:
        x["conto"].salva()
    return fermati


def monitora_e_attendi(pronti, feed, intervallo_sec=60):
    """COPIA LOCALE di motore_virtuale.attendi_prossima_candela_monitorando, con una cosa
    in più: chiama anche la chiusura da stop.

    Non è un'importazione e non sarà mai un'importazione: quella funzione è usata dai 4
    motori in produzione e aggiungerci la chiusura significherebbe che al loro prossimo
    riavvio (anche solo un riavvio di sistema) i 9 conti comincerebbero a chiudere le
    posizioni sotto -$6, cambiando la storia di conti che vanno avanti da luglio. Le due
    funzioni condividono solo `_prossima_candela_ts`, cioè quando ci si sveglia."""
    nxt = _prossima_candela_ts()
    while True:
        restante = (nxt - datetime.now(timezone.utc)).total_seconds()
        if restante <= 0:
            return
        time.sleep(min(intervallo_sec, restante))
        try:
            aggiorna_e_chiudi_stop(pronti, feed)
        except Exception as e:
            log.info(f"  ⚠️ monitor stop saltato ({type(e).__name__}: {e})")


# ---------------------------------------------------------------------------
# Il giro a ogni candela
# ---------------------------------------------------------------------------

def _assegna_coda(pronti, in_coda, senza_posto, tickers, offset=None):
    """I posti dei bot che dichiarano una coda, assegnati DOPO il ciclo per titolo.

    Qui ci arrivano solo candidati che hanno già passato tutti i cancelli nel ciclo
    (soglia, nessuna posizione aperta su quel titolo, nessun blocco dello stop, filtro):
    quello che cambia è l'ordine in cui chiedono il posto, e il fatto che a questo punto
    tutte le uscite a tempo del giro sono già avvenute. Ritorna quante posizioni ha
    aperto, e segna in `senza_posto` i candidati che hanno trovato pieno.

    La riga di log dice candidati e aperti: su un bot che satura è la differenza fra i due
    numeri a essere il difetto, e va letta a ogni candela."""
    if not any(in_coda.values()):
        return 0
    off = offset_coda() if offset is None else offset
    n = len(tickers)
    primo = tickers[off % n] if n else "?"
    aperti = 0
    for x in pronti:
        cand = in_coda.get(x["bot"].nome)
        if not cand:
            continue
        # `fatti` e `aperti` li scrive `_posti_di_un_bot` mentre lavora, non li ritorna:
        # se alza a metà, i due numeri sono già qui e il log dice la verità invece di dire
        # 0 aperti e "tutti persi". Il difetto del 07/12 era invisibile esattamente perché
        # il log diceva un numero per un altro.
        conto_coda = {"fatti": 0, "aperti": 0}
        try:
            _posti_di_un_bot(x, cand, n, off, senza_posto, conto_coda)
        except Exception as e:
            # IL GIRO DEVE ARRIVARE A `salva()`. Questa funzione gira in fondo al giro,
            # dopo che le uscite a tempo sono già state fatte IN MEMORIA e prima che il
            # giro salvi: un'eccezione che usciva da qui lasciava quelle chiusure solo in
            # memoria, la posizione restava aperta su disco, e `main()` — che cattura tutto
            # e ritenta fra 60 s — non moriva nemmeno, smetteva solo di salvare, per TUTTI
            # i bot del processo, metro compreso. Il guasto di un bot resta del suo bot:
            # i suoi segnali di questo giro sono persi (lo dice il log), i posti degli
            # altri si assegnano, e il giro arriva a salvare.
            log.error(f"     [{x['bot'].nome}] coda {x['bot'].coda} NON assegnata: {e} "
                      f"— aperte prima del guasto {conto_coda['aperti']} (e salvate), "
                      f"segnali persi {len(cand) - conto_coda['fatti']}, gli altri bot "
                      f"continuano")
        else:
            log.info(f"     [{x['bot'].nome}] coda {x['bot'].coda}: {len(cand)} candidati, "
                     f"{conto_coda['aperti']} aperti, primo della fila {primo}")
        aperti += conto_coda["aperti"]
    return aperti


def _posti_di_un_bot(x, cand, n, off, senza_posto, conto):
    """I posti di UN bot: i suoi candidati nell'ordine della sua coda, finché ci sono
    posti. Separata da `_assegna_coda` perché il suo guasto va contenuto a un bot solo.

    Non ritorna niente: scrive in `conto` (`fatti`, `aperti`) mentre lavora, così i due
    numeri sono leggibili anche se alza a metà — con un `return` andavano persi insieme
    all'eccezione, e il log diceva 0 aperti e tutti i candidati persi quando non era
    vero."""
    for c in ordina_coda(x["bot"].coda, cand, n, off):
        conto["fatti"] += 1
        if x["conto"].ha_posizione(c["tk"]):
            # Succede solo se la lista dei titoli ha un doppione: lo stesso titolo
            # entra in coda due volte e la seconda volta la posizione è già aperta.
            # `apri` lo rifiuterebbe comunque, ma contarlo fra i "senza posto" direbbe
            # che i 10 posti erano pieni, e non è vero.
            continue
        if _apri_segnale(x, c["tk"], c["pred"], c["prezzo"], c["ts"]):
            conto["aperti"] += 1
        else:
            senza_posto[x["bot"].nome] += 1


def giro(pronti, tickers, feed, live, apri_nuove=True, archivia=True, offset=None):
    """Un giro: per ogni titolo, uscite a tempo e poi nuovi segnali per ogni bot.

    Le candele si scaricano una volta per titolo e gli indicatori/le formule si calcolano
    una volta: i bot sono tanti, il lavoro no. La previsione si calcola una volta per
    MODELLO distinto (`per_modello`), non una per bot.

    I bot con la coda "motore" (il default) aprono DENTRO il ciclo per titolo, come
    motore_virtuale.py e i 12 conti in produzione. I bot che dichiarano un'altra coda
    raccolgono qui i candidati e si assegnano i posti in fondo, in `_assegna_coda`:
    nessuno dei due percorsi vede l'altro, e un bot che non dichiara niente non tocca
    nemmeno una riga diversa da prima. `offset` serve solo alle prove (da dove parte la
    rotazione); dal vivo lo decide la candela.

    `archivia=False` in collaudo: l'archivio giornaliero
    (operativo/stato/virtuali/archivio/) è condiviso con i 12 conti in produzione e
    riscrive l'estratto di OGGI per tutti, quindi una prova locale non lo tocca.

    Ritorna il dizionario `prezzi` usato per lo snapshot. Nessun chiamante in produzione lo
    guarda: serve a `_prove_giro`, che controlla che i titoli saltati PRIMA delle uscite non
    ci finiscano dentro — `prezzi` va in `snapshot()` ed `equity()`, quindi un titolo di
    troppo o di meno sposta l'equity di ogni conto."""
    prezzi = {}
    aperti = chiusi = 0
    # un bot per nome (verifica() garantisce che i nomi siano unici): i candidati dei bot
    # con la coda dichiarata, raccolti qui e assegnati dopo il ciclo
    in_coda = {x["bot"].nome: [] for x in pronti if x["bot"].coda != tornate.CODA_MOTORE}
    senza_posto = {x["bot"].nome: 0 for x in pronti}
    # L'offset si fissa QUI, quando il giro comincia, non quando si assegnano i posti in
    # fondo: un giro dura ~83 secondi, ma se la rete di Alpaca rallenta può sforare nella
    # candela dopo, e due giri di fila riceverebbero lo stesso primo della fila — la
    # rotazione si fermerebbe proprio nei giorni in cui il motore fa fatica. Si chiede
    # l'ora solo se un bot con la coda dichiarata esiste: per gli altri non cambia niente.
    if offset is None and in_coda:
        offset = offset_coda()
    for i, tk in enumerate(tickers):
        try:
            # giorni=35 come motore_virtuale.py: stesse candele, stesso contesto. Non
            # servono al modello delle formule, servono alla PARITÀ col conto metro.
            bars = br.recent_bars(tk, giorni=35, feed=feed)
            if bars.empty:
                continue
            # LA CONVERSIONE STA DENTRO QUESTO `try`, non dopo. Fuori, un `close` che non
            # diventa un float (colonna di tipo oggetto con una stringa, un None in una
            # colonna non numerica) alzava e l'eccezione uscita dal ciclo si portava
            # dietro le uscite a tempo dei titoli GIÀ SCORSI, fatte in memoria e non
            # ancora salvate: il danno di sempre, al titolo 40 su 77. Qui l'`except`
            # logga e salta il titolo, che è la semantica giusta — un `close` che non è
            # un numero è un dato non disponibile. Non è plausibile come lo zero (Alpaca
            # manda numeri, e un `null` JSON diventa NaN in pandas, che il cancello
            # prende): il motivo per spostarla è che così si può dire una cosa INTERA —
            # niente, sul percorso del prezzo, può alzare prima delle uscite — invece di
            # una vera per tutto tranne una riga. Il controllo su `bars.empty` viene
            # dentro perché deve stare prima della conversione, e non può alzare.
            chiusura = float(bars["close"].iloc[-1])
        except Exception as e:
            log.info(f"  {tk}: dati non disponibili ({e})"); continue
        # IL PREZZO DAL VIVO È UNA CHIAMATA DI RETE, e la rete è la cosa più probabile
        # che si rompe qui: 77 titoli × 24 candele = 1.848 chiamate al giorno su questa
        # riga, da un VPS. `broker_alpaca._req` cattura `HTTPError` ma NON `URLError` né
        # il timeout di `urlopen(timeout=30)`: una rete caduta, un DNS che non risolve,
        # una connessione rifiutata uscivano da qui e dal ciclo, portandosi dietro le
        # uscite a tempo dei titoli già scorsi — in memoria e non ancora salvate.
        # Si salta il TITOLO, non si ferma il giro, ed è la scelta che fa già
        # `aggiorna_e_chiudi_stop` (il monitor a 60 s) sulla stessa funzione, poche righe
        # sopra. Messaggio suo e non quello delle candele: sono due feed diversi (barre e
        # trade) e nel log devono restare distinguibili.
        # ATTENZIONE: questo riguarda solo il caso in cui `latest_price` ALZA. Se ritorna
        # `None` — nessun trade nel feed — resta il ripiego di sempre sulla chiusura
        # (`dal_vivo or chiusura`), che è il comportamento dei 12 conti e la parità del
        # metro: quello non si tocca.
        if live:
            try:
                dal_vivo = br.latest_price(tk, feed)
            except Exception as e:
                log.info(f"  {tk}: prezzo dal vivo non raggiungibile "
                         f"({type(e).__name__}: {e}), titolo saltato per questo giro")
                continue
        else:
            dal_vivo = None
        prezzo_ora = dal_vivo or chiusura
        if not (prezzo_usabile(chiusura) and prezzo_usabile(prezzo_ora)):
            # UN PREZZO INUTILIZZABILE SALTA IL TITOLO, prima delle uscite e delle
            # aperture. Inutilizzabile = non finito (NaN, inf) OPPURE zero o negativo:
            # sono due guasti diversi del feed e il log li distingue.
            # Il cancello sta QUI e non attorno all'apertura per tre motivi, nell'ordine:
            #  1. è simmetrico per costruzione. Vale per i bot con la coda del motore (che
            #     aprono dentro questo ciclo) e per quelli con la coda dichiarata: non si
            #     può proteggere un percorso e lasciare l'altro scoperto, ed è esattamente
            #     l'asimmetria che il pezzo PROVA ha trovato in questa correzione;
            #  2. copre anche l'USCITA a tempo, che un `try` attorno all'apertura non
            #     tocca: con un prezzo NaN `chiudi()` non alza, scrive un `pnl` NaN nel
            #     trade. Un numero sbagliato in silenzio nel CSV da cui si legge il
            #     verdetto è peggio di un'eccezione, che almeno si vede;
            #  3. non inghiotte gli errori di programmazione: salta un titolo per un
            #     motivo dichiarato, non un bot per un motivo qualsiasi.
            # PERCHÉ LO ZERO E NON SOLO IL NaN. Misurato sui tre DB (7.150.323 candele):
            # zero chiusure NaN in tutti e tre, ma **8 chiusure a zero in
            # market_iex.duckdb** — T il 17-20/05/2021, LOW il 19/05, KO il 07/06, barre
            # di pre-mercato da 25 a 750 azioni (e nello stesso DB 6 `open`, 3 `high`,
            # 10 `low` a zero). Il motore delle tornate legge i DB IEX, quindi è il caso
            # che si è già verificato, non un'ipotesi. E lo zero NON cade sul `or`: `or`
            # scarta lo zero di `dal_vivo` ma `(None or 0.0)` è `0.0`, quindi offline —
            # o quando `latest_price` ritorna None — `prezzo_ora` vale 0.0,
            # `math.isfinite(0.0)` è True e il solo cancello sul finito non scattava.
            # `apri` fa `int(self.notional / prezzo)`: NaN → `ValueError: cannot convert
            # float NaN to integer`, zero → `ZeroDivisionError`. Entrambe in fondo al
            # ciclo, DOPO le uscite fatte in memoria e PRIMA di `salva()`.
            # Una barra con la chiusura a zero è comunque una barra su cui non si apre.
            # Il titolo resta fuori da `prezzi`, come ogni titolo saltato prima delle
            # uscite: `snapshot()` ed `equity()` non devono vedere un NaN.
            # Il log nomina il valore ROTTO, non la provenienza di `prezzo_ora`: nel
            # caso misto (chiusura NaN e `latest_price` buono) dire "da latest_price"
            # manderebbe a guardare il posto sbagliato.
            rotti = []
            if not prezzo_usabile(chiusura):
                rotti.append(f"close dell'ultima candela = {chiusura}")
            if not prezzo_usabile(prezzo_ora):
                rotti.append(f"prezzo d'ora = {prezzo_ora} "
                             f"(da {'latest_price' if dal_vivo else 'close'})")
            log.error(f"  {tk}: prezzo inutilizzabile — {'; '.join(rotti)}. Titolo "
                      f"saltato per questo giro: nessuna uscita, nessuna apertura, per "
                      f"TUTTI i bot")
            continue
        prezzi[tk] = chiusura
        ts_ultima = pd.to_datetime(bars["ts"].iloc[-1])

        # 1) USCITA A TEMPO — la TENUTA di 30 min, identica a tutti gli altri conti.
        #    Prima delle aperture, così uno slot liberato qui è disponibile subito, come
        #    in motore_virtuale.py.
        for x in pronti:
            c = x["conto"]
            for pos in list(c.stato["posizioni"]):
                if pos["ticker"] != tk:
                    continue
                if ts_ultima < pd.to_datetime(pos["ts_entrata"]) + TENUTA:
                    continue
                c.chiudi(pos, prezzo_ora, "30min")
                chiusi += 1
                log.info(f"     [{x['bot'].nome}] CHIUSA {tk} 30min @ {prezzo_ora:.2f} "
                         f"(entrata {pos['entrata']:.2f}, "
                         f"{'LONG' if pos['side'] > 0 else 'SHORT'})")

        if not apri_nuove:
            continue

        # 2) gli ingressi del modello: una sola volta per titolo
        df = add_indicators(bars).dropna(subset=_SOURCE_COLS).reset_index(drop=True)
        if len(df) < MIN_CANDELE:
            continue
        feat = alpha_features(df).to_numpy(np.float32)
        last = feat[-1]
        if not np.isfinite(last).all():
            continue
        ts_segnale = str(df["ts"].iloc[-1])

        # 3) la previsione: una per MODELLO distinto, riusata da tutti i bot che lo usano
        per_modello = {}
        for x in pronti:
            chiave = x["modello"]["percorso"]
            if chiave not in per_modello:
                per_modello[chiave] = previsione(x["modello"], last)

        # 4) i verdetti, bot per bot. Per i bot con la coda "motore" si apre QUI,
        #    NELL'ORDINE DEI TITOLI (vedi il docstring del modulo: per loro la contesa dei
        #    10 posti è l'ordine dei titoli e non si riordina). Per gli altri il candidato
        #    si mette in coda: i cancelli sono gli stessi e nello stesso ordine, cambia
        #    solo QUANDO si chiede il posto.
        for x in pronti:
            bot, c = x["bot"], x["conto"]
            pred = per_modello[x["modello"]["percorso"]]
            # Il cancello nella forma ESATTA della produzione (`esperti._verdetto`:
            # `"agire": abs(pred) >= soglia`, e `motore_virtuale.py`: `if not v["agire"]:
            # continue`), non nella sua negazione. Non è uno stile: scritto come
            # `if abs(pred) < soglia: continue`, una previsione NaN rendeva il confronto
            # False, il bot NON saltava, e `"buy" if pred > 0 else "sell"` apriva uno
            # SHORT. Il conto vivo in quel caso non apre niente, quindi era il motore
            # delle tornate a divergere dalla produzione — e il metro esiste per
            # replicarla alla lettera. I due motori ora dicono la stessa cosa nello stesso
            # modo, così fra sei mesi nessuno si chiede perché sono scritti diversi.
            agire = abs(pred) >= x["soglia"]
            if not agire:
                continue
            if c.ha_posizione(tk) or c.bloccato_oggi(tk):
                continue
            if x["regola"] is not None:
                m = filtri_tornate.MatriceLive(df.iloc[-1], df["ts"].iloc[-1],
                                               previsione=pred)
                if not filtri_tornate.applica(x["regola"], m):
                    continue
            if bot.nome in in_coda:
                in_coda[bot.nome].append({"i": i, "tk": tk, "pred": pred,
                                          "prezzo": prezzo_ora, "ts": ts_segnale})
                continue
            if _apri_segnale(x, tk, pred, prezzo_ora, ts_segnale):
                aperti += 1
            else:
                senza_posto[bot.nome] += 1      # i 10 posti erano pieni

    aperti += _assegna_coda(pronti, in_coda, senza_posto, tickers, offset)
    for x in pronti:
        quanti = senza_posto[x["bot"].nome]
        if quanti:
            # Il difetto del 07/12/2026 era invisibile nel log: un bot che saturava
            # sembrava semplicemente un bot con poche aperture. Questa riga è lo strumento
            # che lo fa vedere il giorno in cui succede, non un mese dopo.
            log.info(f"     [{x['bot'].nome}] ⚠️ {quanti} segnali senza posto "
                     f"({x['conto'].max_posizioni()} posti, tutti occupati)")

    for x in pronti:
        x["conto"].salva()
        x["conto"].snapshot(prezzi)
    if archivia:
        try:
            archivia_virtuali_giorni_mancanti()
        except Exception as e:
            log.info(f"  ⚠️ archiviazione giornaliera saltata ({type(e).__name__}: {e})")
    # NESSUNA notifica Telegram da qui: il dedup orario è un file condiviso con
    # motore_virtuale.py, che manda anche questi conti via extra_nomi leggendoli da disco.
    log.info(f"  riepilogo: {aperti} aperte, {chiusi} chiuse")
    for x in pronti:
        c = x["conto"]
        eq = c.equity(prezzi)
        n_stop = sum(1 for t in c.stato["trade"] if str(t.get("esito", "")).startswith("stop-"))
        log.info(f"  💼 {x['bot'].nome:22}: equity ${eq:,.2f} ({eq - c.capitale:+.2f}) | "
                 f"aperte {c.n_posizioni()} | trade {len(c.stato['trade'])} "
                 f"(di cui {n_stop} fermati dallo stop)")
    return prezzi


# ---------------------------------------------------------------------------
# Le prove — offline, senza rete, senza toccare nessuno stato reale
# ---------------------------------------------------------------------------

def _prove_conto(fai):
    """Lo stop vero, la non-riapertura e la registrazione del P/L, su conti finti.

    Le prove scrivono in una cartella TEMPORANEA: `conti.STATO` e `conti.CSV_DIR` vengono
    spostati per la durata delle prove, così nessun file di operativo/stato/virtuali/ —
    né dei 12 conti in produzione né dei conti delle tornate — viene toccato."""
    import shutil
    import tempfile
    from operativo.virtuale import conti as mod_conti

    stato_vero, csv_vero = mod_conti.STATO, mod_conti.CSV_DIR
    tmp = Path(tempfile.mkdtemp(prefix="prove_tornate_"))
    mod_conti.STATO, mod_conti.CSV_DIR = tmp, tmp / "csv"
    try:
        # --- 1) un conto nasce da solo, senza nessuno script di inizializzazione
        c = mod_conti.ContoVirtuale("atr_collaudo_dic26a", stop_dollari=6.0)
        fai("un conto nuovo non ha ancora un file di stato", not c.path.exists())
        c.apri("AAPL", "buy", 100.0, "2026-12-05T14:30:00")
        c.salva()
        fai("dopo il primo salva() il file di stato esiste", c.path.exists())
        fai("e il CSV leggibile esiste", (tmp / "csv" / "atr_collaudo_dic26a.csv").exists())

        # --- 2) lo stop chiude AL PREZZO OSSERVATO e scrive il pnl vero in entrambe le
        #        colonne (qty = int(1000/100) = 10 → a 99,36 il P/L è -6,40)
        c.aggiorna_minimo("AAPL", 99.36)
        fermati = c.chiudi_sotto_stop({"AAPL": 99.36})
        fai("lo stop ha chiuso la posizione", len(fermati) == 1 and c.n_posizioni() == 0)
        t = c.stato["trade"][-1]
        fai(f"chiusa al prezzo osservato 99,36 (non a -6,00 esatti): uscita {t['uscita']}",
            t["uscita"] == 99.36)
        fai(f"pnl reale -6,40: {t['pnl']}", t["pnl"] == -6.40)
        fai(f"guadagno_stop_loss = pnl reale, NON -6,00: {t['guadagno_stop_loss']}",
            t["guadagno_stop_loss"] == -6.40)
        fai(f"esito nuovo 'stop-6': {t['esito']}", t["esito"] == "stop-6")
        fai("il P/L del primo campione sotto soglia coincide col pnl del trade "
            f"({t.get('pnl_primo_sotto_soglia')})", t.get("pnl_primo_sotto_soglia") == -6.40)

        # --- 3) il CSV resta a 9 colonne, col guadagno in 7 e lo stop in 8 (gli indici
        #        che legge operativo/archivio_giornaliero.py:97-99)
        import csv as _csv
        righe = list(_csv.reader(open(tmp / "csv" / "atr_collaudo_dic26a.csv")))
        c.salva()
        righe = list(_csv.reader(open(tmp / "csv" / "atr_collaudo_dic26a.csv")))
        fai(f"header a 9 colonne: {righe[0]}", righe[0] == mod_conti.ContoVirtuale.HEADER_CSV
            and len(righe[0]) == 9)
        fai(f"colonna 7 (guadagno_$) = -6.40: {righe[1][7]}", righe[1][7] == "-6.40")
        fai(f"colonna 8 (guadagno_stop_-6$) = -6.40: {righe[1][8]}", righe[1][8] == "-6.40")
        totali = {r[0]: r for r in righe if r and r[0].startswith("TOTALE")}
        fai("TOTALE e TOTALE_STOP_-6$ coincidono sul conto con lo stop vero",
            totali["TOTALE"][7] == "-6.40" and totali["TOTALE_STOP_-6$"][8] == "-6.40")

        # --- 4) un titolo fermato dallo stop non si riapre per quella giornata
        fai("AAPL è segnato come fermato oggi", c.bloccato_oggi("AAPL"))
        fai("riaprire AAPL oggi è rifiutato",
            c.apri("AAPL", "sell", 99.0, "2026-12-05T15:00:00") is None)
        fai("un altro titolo si apre normalmente",
            c.apri("MSFT", "buy", 50.0, "2026-12-05T15:00:00") is not None)
        c.stato["bloccati_stop"]["giorno"] = "2026-12-04"       # finge: era IERI
        fai("domani AAPL torna disponibile", not c.bloccato_oggi("AAPL"))

        # --- 5) con riapre_dopo_stop=True (blocca=False) il titolo NON viene bloccato
        c2 = mod_conti.ContoVirtuale("atr_collaudo2_dic26a", stop_dollari=6.0)
        c2.apri("AAPL", "buy", 100.0, "2026-12-05T14:30:00")
        c2.chiudi_sotto_stop({"AAPL": 99.36}, blocca=False)
        fai("blocca=False: nessun blocco, il titolo si riapre",
            not c2.bloccato_oggi("AAPL")
            and c2.apri("AAPL", "buy", 99.0, "2026-12-05T15:00:00") is not None)

        # --- 6) il conto SENZA stop si comporta come sempre, e registra in più il P/L
        #        del primo campione sotto soglia (la chiave additiva)
        c3 = mod_conti.ContoVirtuale("atr_collaudo3_dic26a")     # stop_dollari=None
        c3.apri("AAPL", "buy", 100.0, "2026-12-05T14:30:00")
        fai("nessuno stop: la posizione resta aperta anche a -6,40",
            c3.chiudi_sotto_stop({"AAPL": 99.36}) == [] and c3.n_posizioni() == 1)
        c3.aggiorna_minimo("AAPL", 99.36)          # primo campione sotto soglia: -6,40
        c3.aggiorna_minimo("AAPL", 98.00)          # peggiore, ma NON il primo: -20,00
        pos = c3.stato["posizioni"][0]
        fai(f"min_pnl_osservato è il peggiore: {pos['min_pnl_osservato']}",
            pos["min_pnl_osservato"] == -20.0)
        fai(f"pnl_primo_sotto_soglia è il PRIMO, non il peggiore: "
            f"{pos['pnl_primo_sotto_soglia']}", pos["pnl_primo_sotto_soglia"] == -6.40)
        fai(f"col prezzo del primo campione: {pos['prezzo_primo_sotto_soglia']}",
            pos["prezzo_primo_sotto_soglia"] == 99.36)
        c3.chiudi(c3.stato["posizioni"][0], 100.50, "30min")
        t3 = c3.stato["trade"][-1]
        fai(f"conto senza stop: pnl reale {t3['pnl']} (uscita a tempo, come sempre)",
            t3["pnl"] == 5.0)
        fai(f"e guadagno_stop_loss resta l'IPOTESI di sempre, -6,00: "
            f"{t3['guadagno_stop_loss']}", t3["guadagno_stop_loss"] == -6.00)
        fai("un conto senza stop non scrive mai la chiave bloccati_stop",
            "bloccati_stop" not in c3.stato)

        # --- 7) i 12 conti esistenti: nessuna chiave in meno, nessun valore cambiato
        #        (la prova completa, trade per trade, sta nello script di confronto —
        #        vedi il resoconto; qui si controlla il contratto delle colonne)
        riga = mod_conti.ContoVirtuale._riga_trade(t3)
        fai(f"la riga CSV di un trade resta a 9 colonne: {len(riga)}", len(riga) == 9)
        fai("indice 7 = guadagno reale, indice 8 = guadagno con stop",
            riga[7] == "+5.00" and riga[8] == "-6.00")
    finally:
        mod_conti.STATO, mod_conti.CSV_DIR = stato_vero, csv_vero
        shutil.rmtree(tmp, ignore_errors=True)


def _prove_registro(fai):
    """Il registro: coerenza, date di nascita e di morte."""
    fai("il registro è coerente (nessuna collisione coi 12 conti in produzione)",
        tornate.verifica() == [])
    fai("nessun bot gira il 2026-12-04 (non sono ancora nati)",
        tornate.vivi("2026-12-04") == [])
    fai(f"i 4 bot di dic26a girano il 2026-12-05",
        {b.nome for b in tornate.vivi("2026-12-05")} ==
        {"atr_filtro_dic26a", "atr_cervello_dic26a", "atr_doppio_dic26a", "atr_stop_dic26a"})
    vero = tornate.BOT
    try:                                    # un bot morto non gira, e il suo stato resta
        tornate.BOT = [tornate.Bot(nome="atr_finto_test", modello=tornate.MODELLO_PRODUZIONE,
                                   nato_il="2026-11-01", muore_il="2026-11-30")]
        fai("un bot già morto non gira", tornate.vivi("2026-12-05") == [])
        fai("ma girava mentre era vivo", len(tornate.vivi("2026-11-15")) == 1)
    finally:
        tornate.BOT = vero
    dic26a = [b for b in tornate.BOT if b.nome.endswith("_dic26a")]
    fai(f"dic26a: {len(dic26a)} bot ma solo {len(tornate.modelli_distinti(dic26a))} "
        f"modelli distinti da tenere in RAM",
        len(dic26a) == 4 and len(tornate.modelli_distinti(dic26a)) == 2)
    fai(f"in tutto {len(tornate.BOT)} bot e {len(tornate.modelli_distinti())} modelli "
        f"distinti: un modello condiviso si paga una volta",
        len(tornate.modelli_distinti()) < len(tornate.BOT))

    # --- le famiglie: contro CHI va appaiato ogni bot. Senza questo, i bot di una famiglia
    #     nuova finirebbero appaiati col riferimento della famiglia storica e il numero
    #     sembrerebbe giusto.
    fai("ogni bot dichiarato ha una famiglia riconosciuta e un riferimento",
        all(tornate.riferimento_di(b.nome) for b in tornate.BOT))
    fai("i bot dic26a si appaiano con formule_atr",
        {tornate.riferimento_di(b.nome)[0] for b in dic26a} == {"formule_atr"})
    dic26b = [b for b in tornate.BOT if b.nome.endswith("_dic26b")]
    fai(f"i bot dic26b si appaiano con gbm_fisso, non con formule_atr",
        {tornate.riferimento_di(b.nome)[0] for b in dic26b} == {"gbm_fisso"})
    fai(f"le etichette dei riferimenti stanno in {tornate.CORTA_MAX} caratteri (oltre, la "
        f"tabella Telegram della tornata sfonda i 38 del telefono)",
        all(len(f["corta"]) <= tornate.CORTA_MAX for f in tornate.FAMIGLIE.values()))

    # --- un bot con la data di nascita non ancora decisa non gira e non scrive niente
    da_nascere = [b for b in tornate.BOT if b.nato_il == tornate.NASCITA_DA_DECIDERE]
    fai(f"i bot con nato_il da decidere non girano oggi: "
        f"{[b.nome for b in da_nascere] or 'nessuno'}",
        all(b.nome not in {x.nome for x in tornate.vivi()} for b in da_nascere))
    fai("e sono tutti segnati DA CONFERMARE (il motore lo urla a ogni avvio)",
        all(b.da_confermare for b in da_nascere))


def _prove_filtro(fai):
    """Il filtro live è la regola del banco, non una sua copia."""
    celle, _ = filtri_tornate.verifica_non_divergenza("stoch_alto")
    fai(f"stoch_alto: banco e live identici su {celle} celle (bordi e NaN inclusi)", True)
    fai("stoch_alto chiede solo stoch_k, calcolabile dal vivo",
        filtri_tornate.verifica_colonne("stoch_alto") == ["stoch_k"])
    regola = filtri_tornate.carica_filtro("stoch_alto")
    ts = pd.Timestamp("2026-12-04 19:45:00")        # candela chiusa, 14:45 NY
    def tiene(v):
        m = filtri_tornate.MatriceLive(pd.Series({"stoch_k": v}), ts)
        return filtri_tornate.applica(regola, m)
    # Questa è l'identità del bot atr_filtro_dic26a: se la regola nel banco cambia, questa
    # prova cade — ed è voluto, perché cambierebbe il bot, non solo il codice.
    fai("stoch_k 85 → si apre", tiene(85.0))
    fai("stoch_k 79 → si salta", not tiene(79.0))
    fai("stoch_k 80 esatto → si apre (il bordo della regola)", tiene(80.0))
    fai("stoch_k NaN → non si apre (non so = non apro)", not tiene(float("nan")))
    fai("il minuto del giro è quello del giro, non della candela (14:45 + 15 = 15:00 NY)",
        filtri_tornate.minuto_del_giro(ts) == 15 * 60)


def _prove_modello_pkl(fai):
    """Gli alberi in un pickle: la soglia viene dallo sweep, e la previsione è quella del
    conto in produzione.

    Il bot `gbmfisso_stop_dic26b` non è ancora nato, quindi `prepara()` non lo tocca: il
    suo modello si carica qui a mano. È il posto in cui si spunta la casella «soglia_del_bot
    incrocia la soglia dichiarata con filtro_gbm_15m_h2.json» — una funzione che NON è stata
    modificata, perché le basta trovare `soglie` e `soglia_5` nel dizionario."""
    bot = tornate.trova("gbmfisso_stop_dic26b")
    if bot is None:
        fai("gbmfisso_stop_dic26b non è nel registro: niente da provare", False)
        return
    if not (config.MODELS_DIR / bot.modello).exists():
        fai(f"{bot.modello} non esiste su questa macchina: prova saltata", True)
        return
    m = ModelliCondivisi().carica(bot.modello)
    fai(f"il pickle porta 29 colonne, le stesse formule del .pt ATR: {len(m['cols'])}",
        len(m["cols"]) == 29)
    fai("nessun mu/sd: gli alberi tagliano sui valori grezzi, come in esperti.py",
        "mu" not in m and "sd" not in m)
    fai(f"soglie dallo sweep del filtro di confidenza: {m['soglie']}",
        m["soglie"] == {"20.0": 0.0191, "10.0": 0.0376, "5.0": 0.0624,
                        "2.0": 0.1136, "1.0": 0.169})
    fai(f"soglia_5 = la riga al 5% di selettività, quella del conto vero: {m['soglia_5']}",
        m["soglia_5"] == 0.0624)
    fai(f"soglia_del_bot incrocia la dichiarata con lo sweep e torna {bot.soglia}",
        soglia_del_bot(bot, m) == bot.soglia == 0.0624)
    fai("fine_addestramento e feed NON sono nel pickle (stanno nella nota del registro: "
        "26/07/2026, candele SIP)",
        m["fine_addestramento"] is None and m["feed"] is None)
    fai(f"277 alberi, non i 1000 richiesti (best_iteration_): "
        f"{m['alberi'].booster_.num_trees()}", m["alberi"].booster_.num_trees() == 277)
    riga = np.zeros(29, dtype=np.float32)
    fai("`previsione` passa dalla `stima` del dizionario e dà lo stesso numero di "
        "`predict` (il percorso di esperti.py, senza normalizzazione)",
        previsione(m, riga) == float(m["alberi"].predict(riga[None])[0]))

    # E il giorno in cui Marco scrive la data di nascita, il bot si prepara per intero:
    # modello, soglia, conto. `prepara` non scrive niente su disco (lo stato nasce al primo
    # `salva()`, dentro `giro`), ma la cartella si dirotta comunque.
    import shutil
    import tempfile
    from operativo.virtuale import conti as mod_conti
    stato_vero, csv_vero = mod_conti.STATO, mod_conti.CSV_DIR
    tmp = Path(tempfile.mkdtemp(prefix="prove_pkl_"))
    mod_conti.STATO, mod_conti.CSV_DIR = tmp, tmp / "csv"
    try:
        domani_di_quel_giorno = "2099-01-02"
        pronti, _, saltati = prepara(domani_di_quel_giorno)
        suo = [x for x in pronti if x["bot"].nome == bot.nome]
        fai(f"col nato_il arrivato, {bot.nome} si prepara (modello + soglia + conto) e non "
            f"finisce fra i SALTATI: {[n for n, _ in saltati] or 'nessuno'}",
            len(suo) == 1 and suo[0]["soglia"] == 0.0624 and suo[0]["regola"] is None)
        fai("e non ha scritto nessun file di stato (lo stato nasce dentro `giro`)",
            not any(tmp.glob("*.json")))

        # E se lo sweep delle soglie non c'è (quel JSON NON è in git: su un clone pulito
        # manca), il bot deve finire fra i SALTATI con il nome del file nel motivo — non
        # girare a metà e non far cadere gli altri. Si finge l'assenza invece di spostare
        # un file di produzione.
        globale = globals()
        vera = globale["_soglie_dallo_sweep"]
        def manca(f):
            raise FileNotFoundError(f"filtro_x.json non esiste: ... non è in git")
        globale["_soglie_dallo_sweep"] = manca
        try:
            pronti2, _, saltati2 = prepara(domani_di_quel_giorno)
            motivi = dict(saltati2)
            fai(f"senza lo sweep delle soglie il bot è SALTATO con il motivo nel log: "
                f"{motivi.get(bot.nome, 'NON saltato')}",
                bot.nome in motivi and "non è in git" in motivi[bot.nome])
            fai(f"e gli altri bot girano comunque: "
                f"{sorted(x['bot'].nome for x in pronti2)}",
                len(pronti2) == len(pronti) - 1)
        finally:
            globale["_soglie_dallo_sweep"] = vera
    finally:
        mod_conti.STATO, mod_conti.CSV_DIR = stato_vero, csv_vero
        shutil.rmtree(tmp, ignore_errors=True)


def _prove_modelli(fai):
    """Due conti che condividono lo stesso .pt lo caricano UNA VOLTA SOLA."""
    import shutil
    import tempfile
    from operativo.virtuale import conti as mod_conti

    stato_vero, csv_vero = mod_conti.STATO, mod_conti.CSV_DIR
    tmp = Path(tempfile.mkdtemp(prefix="prove_tornate_"))
    mod_conti.STATO, mod_conti.CSV_DIR = tmp, tmp / "csv"
    try:
        pronti, modelli, saltati = prepara("2026-12-05")
        per_nome = {x["bot"].nome: x for x in pronti}
        if "atr_filtro_dic26a" in per_nome and "atr_stop_dic26a" in per_nome:
            a, b = per_nome["atr_filtro_dic26a"], per_nome["atr_stop_dic26a"]
            fai("atr_filtro e atr_stop condividono LO STESSO oggetto modello in RAM",
                a["modello"] is b["modello"])
            fai("e le stesse teste torch (nessuna copia)",
                a["modello"]["heads"] is b["modello"]["heads"])
            fai(f"soglia identica al modello in produzione: {a['soglia']!r}",
                a["soglia"] == tornate.SOGLIA_PRODUZIONE == b["soglia"])
        fai(f"modelli caricati: {modelli.quanti()} per {len(pronti)} bot pronti",
            modelli.quanti() <= len(pronti))
        fai(f"i bot senza .pt sono SALTATI, non fatti girare a metà: "
            f"{[n for n, _ in saltati] or 'nessuno'}",
            all(x["modello"] is not None for x in pronti))
        for nome, perche in saltati:
            log.info(f"       (saltato {nome}: {perche})")
    finally:
        mod_conti.STATO, mod_conti.CSV_DIR = stato_vero, csv_vero
        shutil.rmtree(tmp, ignore_errors=True)


def _candele_finte(n=300, seme=1, base=100.0, passo=0.25):
    """Candele 15-min sintetiche, deterministiche, con le stesse colonne che
    `broker_alpaca.recent_bars` restituisce (vwap compresa: sta in `_SOURCE_COLS`, e senza
    di lei il `dropna` del ciclo alza KeyError).

    300 candele perché dopo `add_indicators().dropna(_SOURCE_COLS)` ne restano 101 — sopra
    le 64 di `MIN_CANDELE`, così il cancello non scatta per caso invece che per il motivo
    che si sta provando. Costano 30 ms a titolo: le prove restano offline e istantanee."""
    r = np.random.RandomState(seme)
    ts = pd.date_range("2026-11-02 14:30:00", periods=n, freq="15min")
    close = base + r.normal(0, passo, n).cumsum()
    ap = close + r.normal(0, passo / 5, n)
    hi = np.maximum(ap, close) + np.abs(r.normal(0, passo / 2, n))
    lo = np.minimum(ap, close) - np.abs(r.normal(0, passo / 2, n))
    return pd.DataFrame({"ts": ts, "open": ap, "high": hi, "low": lo, "close": close,
                         "volume": r.randint(10_000, 50_000, n).astype(float),
                         "vwap": (hi + lo + close) / 3.0})


def _prove_giro(fai):
    """IL CICLO, su candele finte e conti in cartella temporanea: nessuna rete, nessun
    modello vero, nessuno stato reale.

    Perché questa prova esiste. `giro` è lo strumento di misura dei bot delle tornate già
    vivi, e fino al 07/12/2026 non aveva **nessun** test: `prove()` provava registro,
    filtro, conto e cache dei modelli, cioè tutto tranne il ciclo. L'unico modo di "vederlo
    funzionare" era `--collaudo`, che scrive uno stato per ogni bot vivo (`salva()` +
    `snapshot()` in fondo al giro) — ed è così che il 05/12 sono nati gli stati fantasma.

    Cosa controlla, nell'ordine in cui il ciclo le fa:
      1. i tre cancelli che saltano un titolo, e **dove** cadono rispetto alle uscite:
         `recent_bars` che alza e il dataframe vuoto saltano tutto e NON scrivono `prezzi`;
         le candele insufficienti lasciano passare le uscite e fermano solo le aperture;
      2. l'uscita a tempo prima delle aperture: lo slot liberato è disponibile subito, nello
         stesso giro e sullo stesso titolo (un conto a uno slot lo dimostra);
      3. la soglia, il verso della previsione, e il filtro come terzo cancello;
      4. una previsione per MODELLO DISTINTO, non una per bot;
      5. i due tipi di modello nello stesso giro: il dizionario porta una `stima` e il ciclo
         non sa se dietro c'è una rete o un albero.
    """
    import shutil
    import tempfile
    from operativo.virtuale import conti as mod_conti

    stato_vero, csv_vero = mod_conti.STATO, mod_conti.CSV_DIR
    bars_vero, prezzo_vero = br.recent_bars, br.latest_price
    tmp = Path(tempfile.mkdtemp(prefix="prove_giro_"))
    mod_conti.STATO, mod_conti.CSV_DIR = tmp, tmp / "csv"
    chiamate = {}

    # Un titolo per caso da provare. I nomi dicono cosa fa ciascuno.
    PANNELLI = {
        "NORM": _candele_finte(seme=1),                  # tutto regolare
        "GIU": _candele_finte(seme=2),                   # tutto regolare, previsione < 0
        "SOTTO": _candele_finte(seme=3),                 # previsione sotto la soglia
        "NAN": _candele_finte(seme=5),                   # previsione NaN: non si apre
        "CORTO": _candele_finte(n=200, seme=4),          # 1 riga dopo il dropna: < 64
        "VUOTO": pd.DataFrame(),                         # il feed non ha niente
        "ROTTO": None,                                   # recent_bars alza
    }
    PREVISIONI = {"NORM": 0.9, "GIU": -0.9, "SOTTO": 0.1, "CORTO": 0.9,
                  "NAN": float("nan")}

    def recent_bars_finto(tk, giorni=35, feed=None):
        if PANNELLI[tk] is None:
            raise RuntimeError("feed non disponibile (finto)")
        return PANNELLI[tk].copy()

    br.recent_bars = recent_bars_finto
    br.latest_price = lambda tk, feed=None: None        # live=False: non viene chiamata
    try:
        # --- i modelli finti: due oggetti distinti, uno condiviso da due bot. `stima`
        #     legge una colonna delle formule per sapere di che titolo si tratta: il ciclo
        #     passa solo la riga, quindi la si marca sul prezzo (dist_ema200 non serve, il
        #     valore del close basta — i pannelli hanno basi diverse? no: si usa un indice
        #     che il ciclo incrementa, cioè l'ordine dei titoli).
        ordine = []

        def fai_modello(nome):
            def stima(feat_row):
                chiamate[nome] = chiamate.get(nome, 0) + 1
                return PREVISIONI[ordine[-1]]
            return {"percorso": nome, "stima": stima, "cols": [], "soglie": None,
                    "soglia_5": None, "fine_addestramento": None, "feed": None,
                    "dev": "cpu"}

        rete, alberi = fai_modello("finto.pt"), fai_modello("finto.pkl")

        class RegolaFinta:
            NOME = "mai"
            @staticmethod
            def tiene(d, m):
                return np.zeros(m.forma(), dtype=bool)

        def bot(nome, soglia, modello, regola=None, stop=6.0, capitale=10_000.0):
            b = tornate.Bot(nome=nome, modello=modello["percorso"], soglia=soglia,
                            stop_dollari=stop, nato_il="2026-01-01")
            c = mod_conti.ContoVirtuale(nome, capitale=capitale, stop_dollari=stop)
            return {"bot": b, "conto": c, "modello": modello, "regola": regola,
                    "soglia": soglia}

        a = bot("atr_stop_finto", 0.5, rete)                 # il percorso dei .pt
        b = bot("atr_doppio_finto", 0.5, rete, RegolaFinta)  # stesso modello + filtro
        g = bot("gbmfisso_stop_finto", 0.5, alberi)          # il percorso dei .pkl
        uno = bot("atr_filtro_finto", 0.5, rete, capitale=1_000.0)   # UN solo slot
        pronti = [a, b, g, uno]

        # una posizione vecchia su NORM nel conto a uno slot: l'uscita a tempo deve
        # chiuderla e lo slot liberato deve bastare a riaprirla nello stesso giro
        uno["conto"].apri("NORM", "buy", 100.0, "2026-11-02 14:30:00")

        tickers = ["NORM", "GIU", "SOTTO", "NAN", "CORTO", "VUOTO", "ROTTO"]

        def avanza(tk):
            ordine.append(tk)
        # il ciclo non dice al modello quale titolo sta guardando, quindi lo si segue
        # dall'esterno avvolgendo `recent_bars`
        def recent_bars_tracciato(tk, giorni=35, feed=None):
            avanza(tk)
            return recent_bars_finto(tk, giorni, feed)
        br.recent_bars = recent_bars_tracciato

        prezzi = giro(pronti, tickers, "sip", live=False, archivia=False)

        # --- 1) i cancelli e il dizionario dei prezzi
        fai(f"i titoli senza candele non entrano in `prezzi` (snapshot ed equity li "
            f"userebbero): {sorted(prezzi)}",
            sorted(prezzi) == ["CORTO", "GIU", "NAN", "NORM", "SOTTO"])
        fai("un titolo con meno di 64 candele non apre niente",
            not any(p["ticker"] == "CORTO" for p in a["conto"].stato["posizioni"]))

        # --- 2) soglia e verso
        posizioni = {p["ticker"]: p for p in a["conto"].stato["posizioni"]}
        fai(f"apre solo dove |previsione| >= soglia: {sorted(posizioni)}",
            sorted(posizioni) == ["GIU", "NORM"])
        fai("previsione positiva → LONG", posizioni["NORM"]["side"] == 1)
        fai("previsione negativa → SHORT", posizioni["GIU"]["side"] == -1)
        fai("`SOTTO` (previsione 0,1 contro soglia 0,5) non è stato aperto",
            "SOTTO" not in posizioni)
        # Il cancello è scritto come lo scrive la produzione (`agire = abs(pred) >=
        # soglia`) proprio per questo caso: con `if abs(pred) < soglia: continue` il
        # confronto con NaN era False, il bot non saltava e apriva uno SHORT, mentre il
        # conto vivo non apre niente. Se qualcuno rigira quel cancello, questa prova cade.
        fai("una previsione NaN non apre NIENTE, né long né short (come fa il conto vivo: "
            "`abs(NaN) >= soglia` è False e si salta)",
            not any(p["ticker"] == "NAN" for x in pronti
                    for p in x["conto"].stato["posizioni"])
            and not any(t["ticker"] == "NAN" for x in pronti
                        for t in x["conto"].stato["trade"]))

        # --- 3) il filtro è il terzo cancello, dopo soglia e posizione già aperta
        fai("un filtro che non tiene mai lascia il conto a zero posizioni",
            b["conto"].n_posizioni() == 0 and b["conto"].stato["trade"] == [])

        # --- 4) l'uscita a tempo viene PRIMA delle aperture, e lo slot si riusa subito
        t = uno["conto"].stato["trade"]
        fai(f"la posizione vecchia è stata chiusa a tempo: {[x['esito'] for x in t]}",
            len(t) == 1 and t[0]["esito"] == "30min" and t[0]["ticker"] == "NORM")
        fai("e lo slot liberato è bastato a riaprire NORM nello stesso giro "
            "(uscite prima delle aperture, su un conto a UN solo slot)",
            uno["conto"].n_posizioni() == 1
            and uno["conto"].stato["posizioni"][0]["ticker"] == "NORM")

        # --- 5) una previsione per modello distinto, non una per bot
        fai(f"una previsione per MODELLO distinto, non per bot: {chiamate}",
            chiamate == {"finto.pt": 4, "finto.pkl": 4})
        fai("il ciclo ha fatto girare insieme una rete (.pt) e degli alberi (.pkl) senza "
            "sapere la differenza",
            sorted(p["ticker"] for p in g["conto"].stato["posizioni"]) == ["GIU", "NORM"])

        # --- 6) niente è finito fuori dalla cartella temporanea
        fuori = [x["conto"].nome for x in pronti
                 if (stato_vero / f"{x['conto'].nome}.json").exists()]
        fai(f"nessuno stato dei conti finti nella cartella vera: {fuori or 'nessuno'}",
            not fuori)
        fai("gli stati finti sono nella cartella temporanea",
            (tmp / "atr_stop_finto.json").exists()
            and (tmp / "atr_stop_finto_equity.csv").exists())
    finally:
        mod_conti.STATO, mod_conti.CSV_DIR = stato_vero, csv_vero
        br.recent_bars, br.latest_price = bars_vero, prezzo_vero
        shutil.rmtree(tmp, ignore_errors=True)


def _prove_coda(fai):
    """LA CODA: chi vince i posti quando i segnali sono più dei posti.

    Il difetto che queste prove inchiodano è del 07/12/2026: `atr_cervello_dic26a` ha
    riempito tutti e 10 i posti dentro i primi 13 titoli di una lista di 77 in ordine
    alfabetico, e non ha mai guardato i restanti 64. Finché i bot non saturavano l'ordine
    di lista era cosmetico; su un bot che satura è il vero selettore.

    Si provano quattro cose, nell'ordine in cui il motore le fa (la quarta è la rete:
    `CODE` nasce da `ORDINI`, quindi una coda senza ordine non si dichiara, e se
    l'assegnazione di un bot alza comunque il giro arriva a `salva()`):
      1. l'offset della rotazione: deterministico, uno per candela, e in `n` candele ogni
         titolo è primo della fila esattamente una volta (è l'accesso pari, l'unica cosa
         che questa correzione promette);
      2. il ciclo con un bot SATURO: con la coda del motore apre sempre gli stessi primi
         titoli, con la rotazione li tocca tutti — e il bot accanto con la coda del motore
         non si accorge di niente (i due percorsi non si vedono);
      3. i candidati rimasti senza posto si CONTANO: era il numero che mancava nel log.
    """
    import shutil
    import tempfile
    from operativo.virtuale import conti as mod_conti

    # --- 1) l'offset della fila
    t0 = datetime(2026, 12, 7, 14, 30, tzinfo=timezone.utc)
    off = offset_coda(t0)
    fai(f"l'offset lo decide la candela, non un contatore in memoria: {off} a ogni "
        f"chiamata (un riavvio a metà giornata non rimette davanti l'alfabeto)",
        offset_coda(t0) == off)
    fai("avanza di uno a ogni candela da 15 minuti",
        offset_coda(t0 + pd.Timedelta(minutes=15)) == off + 1
        and offset_coda(t0 + pd.Timedelta(minutes=30)) == off + 2)
    fai("dentro la stessa candela non si muove (il monitor a 60 s non cambia la fila)",
        offset_coda(t0 + pd.Timedelta(minutes=14, seconds=59)) == off)
    n77 = len(TICKERS_DEFAULT)
    fai(f"in {n77} candele CONSECUTIVE (dentro la seduta, dove il passo è +1) ognuno dei "
        f"{n77} titoli è primo della fila esattamente una volta",
        sorted((off + k) % n77 for k in range(n77)) == list(range(n77)))
    # Fra una seduta e l'altra il passo NON è +1: l'orologio avanza anche di notte, quindi
    # +96 fra due giorni, +288 nel fine settimana, +384 sui ponti. Il giro d'APERTURA
    # cammina su un reticolo (una settimana = 672 quarti d'ora, gcd(672 % 77, 77) = 7) e
    # non vede tutti i punti di partenza: 21 su 77 nel mese di vita di questi bot, 56 su
    # 77 in 77 giorni. Il conto sta in `offset_coda`; qui si inchioda che non è +1.
    g = datetime(2026, 12, 7, 20, 45, tzinfo=timezone.utc)      # ultima candela del lunedì
    fai("fra una seduta e l'altra il passo non è +1: +71 dall'ultima candela di oggi alla "
        "prima di domani, +96 fra la stessa candela di due giorni di fila (l'orologio "
        "corre anche di notte) — il giro d'apertura cammina su un reticolo",
        offset_coda(g + pd.Timedelta(hours=17, minutes=45)) - offset_coda(g) == 71
        and offset_coda(g + pd.Timedelta(days=1)) - offset_coda(g) == 96)

    # --- 2) l'ordine dei candidati
    cinque = [{"i": i} for i in range(5)]
    fai("rotazione con offset 0 = l'ordine di lista",
        [c["i"] for c in ordina_coda(tornate.CODA_ROTAZIONE, cinque, 5, 0)]
        == [0, 1, 2, 3, 4])
    fai("rotazione con offset 3: parte dal quarto e gira in tondo",
        [c["i"] for c in ordina_coda(tornate.CODA_ROTAZIONE, cinque, 5, 3)]
        == [3, 4, 0, 1, 2])
    fai("offset oltre il numero di titoli: conta il resto, non alza",
        [c["i"] for c in ordina_coda(tornate.CODA_ROTAZIONE, cinque, 5, 5 * 1000 + 2)]
        == [2, 3, 4, 0, 1])
    try:
        ordina_coda("convinzione", cinque, 5, 0)
        fai("una coda sconosciuta alza invece di aprire con l'alfabeto", False)
    except ValueError:
        fai("una coda sconosciuta alza invece di aprire con l'alfabeto in silenzio", True)
    vero = tornate.BOT
    try:
        tornate.BOT = [tornate.Bot(nome="atr_finto_test", modello=tornate.MODELLO_PRODUZIONE,
                                   nato_il="2026-01-01", coda="convinzione")]
        problemi = tornate.verifica()
        fai(f"e il registro la rifiuta all'avvio: {problemi}",
            any("coda" in p and "sconosciuta" in p for p in problemi))
    finally:
        tornate.BOT = vero
    fai(f"ogni coda dichiarabile ha il suo ordine: CODE {tornate.CODE} nasce da ORDINI "
        f"{tuple(tornate.ORDINI)} + {tornate.CODA_MOTORE!r}, non è scritta a mano — "
        f"questa prova cade se qualcuno riscrive CODE aggiungendo una coda senza ordine",
        set(tornate.CODE) - {tornate.CODA_MOTORE} == set(tornate.ORDINI)
        and tornate.CODA_MOTORE not in tornate.ORDINI)
    fai("la rotazione la dichiarano SOLO i due bot col cervello riallenato, gli unici che "
        "saturano: tutti gli altri hanno la coda del motore, bit per bit come i 12 conti",
        {b.nome for b in tornate.BOT if b.coda != tornate.CODA_MOTORE}
        == {"atr_cervello_dic26a", "atr_doppio_dic26a"})

    # --- 3) il ciclo, su candele finte e conti in cartella temporanea
    stato_vero, csv_vero = mod_conti.STATO, mod_conti.CSV_DIR
    bars_vero, prezzo_vero = br.recent_bars, br.latest_price
    tmp = Path(tempfile.mkdtemp(prefix="prove_coda_"))
    mod_conti.STATO, mod_conti.CSV_DIR = tmp, tmp / "csv"
    TITOLI = ["AAA", "BBB", "CCC", "DDD"]
    pannelli = {tk: _candele_finte(seme=10 + i) for i, tk in enumerate(TITOLI)}
    br.recent_bars = lambda tk, giorni=35, feed=None: pannelli[tk].copy()
    br.latest_price = lambda tk, feed=None: None        # live=False: non viene chiamata
    try:
        modello = {"percorso": "finto.pt", "stima": lambda riga: 0.9, "cols": [],
                   "soglie": None, "soglia_5": None, "fine_addestramento": None,
                   "feed": None, "dev": "cpu"}

        def bot(nome, coda, capitale=2000.0):
            """Un bot finto con `capitale/1000` posti: 2.000 = DUE posti contro quattro
            titoli tutti sopra soglia, cioè un bot saturo come il cervello riallenato."""
            b = tornate.Bot(nome=nome, modello="finto.pt", soglia=0.5, coda=coda,
                            stop_dollari=6.0, nato_il="2026-01-01")
            c = mod_conti.ContoVirtuale(nome, capitale=capitale, stop_dollari=6.0)
            return {"bot": b, "conto": c, "modello": modello, "regola": None,
                    "soglia": 0.5}

        visti_motore, visti_rotazione = set(), set()
        for k in range(len(TITOLI)):
            m = bot(f"atr_motore_k{k}", tornate.CODA_MOTORE)
            r = bot(f"atr_rotazione_k{k}", tornate.CODA_ROTAZIONE)
            giro([m, r], TITOLI, "sip", live=False, archivia=False, offset=k)
            apm = sorted(p["ticker"] for p in m["conto"].stato["posizioni"])
            apr = sorted(p["ticker"] for p in r["conto"].stato["posizioni"])
            fai(f"candela {k}: la coda del motore apre {apm} — i primi due di lista, "
                f"sempre gli stessi", apm == TITOLI[:2])
            fai(f"candela {k}: la rotazione parte da {TITOLI[k]} e apre {apr}",
                apr == sorted(TITOLI[(k + j) % len(TITOLI)] for j in range(2)))
            visti_motore |= set(apm)
            visti_rotazione |= set(apr)
        fai(f"in {len(TITOLI)} candele la coda del motore ha toccato solo "
            f"{sorted(visti_motore)}: i titoli in fondo alla lista non entrano MAI — è il "
            f"difetto del 07/12 in piccolo", visti_motore == set(TITOLI[:2]))
        fai(f"la rotazione li ha toccati tutti: {sorted(visti_rotazione)}",
            visti_rotazione == set(TITOLI))

        # il bot con la coda del motore non si accorge di avere accanto un bot con la
        # rotazione: è la prova che i 12 conti in produzione non c'entrano niente
        solo = bot("atr_motore_solo", tornate.CODA_MOTORE)
        giro([solo], TITOLI, "sip", live=False, archivia=False, offset=2)
        insieme = bot("atr_motore_insieme", tornate.CODA_MOTORE)
        accanto = bot("atr_rotazione_accanto", tornate.CODA_ROTAZIONE)
        giro([insieme, accanto], TITOLI, "sip", live=False, archivia=False, offset=2)
        fai("un bot con la coda del motore apre le stesse posizioni da solo e accanto a "
            "un bot con la rotazione: i due percorsi non si vedono",
            [p["ticker"] for p in solo["conto"].stato["posizioni"]]
            == [p["ticker"] for p in insieme["conto"].stato["posizioni"]])

        # in DUE TEMPI il bot vede tutte le uscite del giro prima di aprire: il posto
        # liberato dall'ultimo titolo della lista può andare al primo
        for coda, atteso in ((tornate.CODA_MOTORE, "DDD"), (tornate.CODA_ROTAZIONE, "AAA")):
            x = bot(f"atr_duetempi_{coda}", coda, capitale=1000.0)     # UN posto
            x["conto"].apri("DDD", "buy", 100.0, "2026-11-02 14:30:00")
            giro([x], TITOLI, "sip", live=False, archivia=False, offset=0)
            aperte = [p["ticker"] for p in x["conto"].stato["posizioni"]]
            fai(f"coda {coda}: il posto liberato dall'uscita su DDD (ultimo della lista) "
                f"va a {aperte}, atteso [{atteso}]", aperte == [atteso])

        # la combinazione di `atr_doppio_dic26a`: rotazione E filtro. Il filtro resta il
        # terzo cancello DENTRO il giro (si valuta sulla candela, non sui posti), quindi
        # in coda ci vanno solo i titoli che lo passano.
        class SopraCento:
            """Un filtro vero, che passa da `filtri_tornate.applica` come `stoch_alto`:
            tiene solo i titoli con l'ultima chiusura sopra 95. Sui quattro pannelli finti
            passano AAA (103,12), BBB (99,98) e DDD (96,51), non CCC (87,71)."""
            NOME = "sopra_95"
            @staticmethod
            def tiene(d, m):
                return m("close") > 95.0

        preso = []
        for k, atteso in enumerate(["AAA", "BBB", "DDD", "DDD"]):
            f = bot(f"atr_doppio_finto_k{k}", tornate.CODA_ROTAZIONE, capitale=1000.0)
            f["regola"] = SopraCento
            giro([f], TITOLI, "sip", live=False, archivia=False, offset=k)
            aperte = [p["ticker"] for p in f["conto"].stato["posizioni"]]
            preso.append((aperte, atteso))
        fai(f"coda rotazione + filtro (la combinazione di atr_doppio): in coda entrano "
            f"solo i titoli che passano il filtro, e la rotazione gira su quelli — "
            f"{[a for a, _ in preso]} con offset 0..3 (CCC, filtrato, non entra mai)",
            all(a == [atteso] for a, atteso in preso))

        # i candidati che trovano pieno si contano
        x = bot("atr_conta", tornate.CODA_ROTAZIONE)                   # due posti
        cand = {"atr_conta": [{"i": i, "tk": tk, "pred": 0.9, "prezzo": 100.0,
                               "ts": "2026-11-02 14:30:00"}
                              for i, tk in enumerate(TITOLI)]}
        senza = {"atr_conta": 0}
        quanti = _assegna_coda([x], cand, senza, TITOLI, offset=0)
        fai(f"due posti e quattro candidati: {quanti} aperti e {senza['atr_conta']} "
            f"contati senza posto (nel log, a ogni candela)",
            quanti == 2 and senza["atr_conta"] == 2)

        # un titolo DOPPIO nella lista non deve far dire al contatore che i posti erano
        # pieni: la seconda volta la posizione è già aperta, che è un'altra cosa
        d = bot("atr_doppione", tornate.CODA_ROTAZIONE)                # due posti
        doppi = {"atr_doppione": [{"i": i, "tk": tk, "pred": 0.9, "prezzo": 100.0,
                                   "ts": "2026-11-02 14:30:00"}
                                  for i, tk in enumerate(["AAA", "AAA"])]}
        senza_d = {"atr_doppione": 0}
        quanti_d = _assegna_coda([d], doppi, senza_d, ["AAA", "AAA"], offset=0)
        fai(f"lista con un titolo doppio: {quanti_d} apertura e {senza_d['atr_doppione']} "
            f"segnali senza posto (il doppione non è un posto pieno)",
            quanti_d == 1 and senza_d["atr_doppione"] == 0
            and d["conto"].n_posizioni() == 1)

        # IL CONTENIMENTO. Un bot con una coda che il motore non sa assegnare non deve
        # portarsi dietro gli altri, e soprattutto non deve impedire a `salva()` di
        # arrivare su disco: è la forma di danno peggiore, perché l'uscita a tempo è già
        # stata fatta in memoria e su disco la posizione resterebbe aperta per sempre
        # (`main()` cattura tutto e ritenta fra 60 s: il processo non muore, smette solo
        # di salvare). Oggi `tornate.CODE` nasce da `ORDINI`, quindi questa coda non si
        # può nemmeno dichiarare — la prova resta perché la rete deve tenere comunque.
        rotto = bot("atr_coda_rotta", "convinzione", capitale=1000.0)      # UN posto
        rotto["conto"].apri("DDD", "buy", 100.0, "2026-11-02 14:30:00")
        sano = bot("atr_coda_sana", tornate.CODA_ROTAZIONE, capitale=1000.0)
        giro([rotto, sano], TITOLI, "sip", live=False, archivia=False, offset=0)
        da_disco = mod_conti.ContoVirtuale("atr_coda_rotta", capitale=1000.0,
                                           stop_dollari=6.0)
        fai("un bot con una coda senza ordine non fa alzare il giro: l'uscita a tempo "
            f"arriva su disco ({da_disco.n_posizioni()} posizioni aperte nel file, "
            f"{len(da_disco.stato['trade'])} trade chiuso) e il bot accanto apre il suo "
            f"posto ({[q['ticker'] for q in sano['conto'].stato['posizioni']]})",
            rotto["conto"].n_posizioni() == 0 and da_disco.n_posizioni() == 0
            and len(da_disco.stato["trade"]) == 1
            and sano["conto"].n_posizioni() == 1)

        # IL CONTEGGIO DOPO UN GUASTO A METÀ. Quattro candidati, il terzo con un prezzo
        # NaN (`apri` fa `int(notional / prezzo)` e alza): i due aperti prima del guasto
        # devono essere CONTATI e i persi devono essere 2, non 4. Il numero non sposta un
        # conto, ma è il numero che si legge per capire cosa è successo.
        # Quattro POSTI, così il candidato guasto viene raggiunto davvero: con due posti
        # il conto era pieno prima di arrivarci e il guasto non scattava (prima versione
        # di questa prova: passava senza provare niente).
        mezzo = bot("atr_mezzo", tornate.CODA_ROTAZIONE, capitale=4000.0)
        rotti = {"atr_mezzo": [{"i": i, "tk": tk, "pred": 0.9,
                                "prezzo": float("nan") if tk == "CCC" else 100.0,
                                "ts": "2026-11-02 14:30:00"}
                               for i, tk in enumerate(TITOLI)]}
        senza_m = {"atr_mezzo": 0}
        quanti_m = _assegna_coda([mezzo], rotti, senza_m, TITOLI, offset=0)
        fai(f"guasto a metà dei candidati (il terzo di quattro ha un prezzo NaN): "
            f"{quanti_m} aperture CONTATE invece di 0, le due posizioni restano in "
            f"memoria ({mezzo['conto'].n_posizioni()}) e DDD, che veniva dopo il guasto, "
            f"non è stato aperto",
            quanti_m == 2 and mezzo["conto"].n_posizioni() == 2
            and not mezzo["conto"].ha_posizione("DDD"))

        # IL CANCELLO SUL PREZZO, e il fatto che valga per i DUE percorsi. Innesco vero:
        # una candela con `close` NaN (il feed che manda una barra senza `c`). Prima del
        # cancello, `apri` alzava in fondo al ciclo per titolo — dove i bot con la coda
        # del motore aprono e dove NIENTE li contiene — e l'uscita a tempo scriveva un
        # `pnl` NaN nel trade senza alzare.
        # Il perimetro del cancello, valore per valore. La chiusura più bassa nei tre DB
        # è 10,93: tutto quello che sta sotto lo zero compreso non è un prezzo.
        fai("prezzo_usabile: NaN, ±inf, 0 e i negativi non sono prezzi; 10,93 (la "
            "chiusura più bassa dei tre DB) e 0,01 sì",
            not prezzo_usabile(float("nan")) and not prezzo_usabile(float("inf"))
            and not prezzo_usabile(float("-inf")) and not prezzo_usabile(0.0)
            and not prezzo_usabile(-1.0) and prezzo_usabile(10.93)
            and prezzo_usabile(0.01))

        # Due guasti, non uno. Il NaN è l'ipotesi; lo ZERO è il caso che si è già
        # verificato: 8 chiusure a zero in market_iex.duckdb (T 17-20/05/2021, LOW 19/05,
        # KO 07/06), barre di pre-mercato da 25 a 750 azioni. Il DB IEX è quello che il
        # motore legge. E lo zero non cade sul `or`: `(None or 0.0)` è `0.0`, quindi un
        # cancello sul solo `isfinite` lo lasciava passare e `apri` alzava
        # ZeroDivisionError. Misura del pezzo che coordina, su una strada dove il mio
        # argomento diceva «qui non serve guardare».
        for etichetta, valore, errore in (("NaN", float("nan"), "ValueError"),
                                          ("zero", 0.0, "ZeroDivisionError")):
            sporco = {tk: d.copy() for tk, d in pannelli.items()}
            sporco["BBB"].loc[sporco["BBB"].index[-1], "close"] = valore
            br.recent_bars = lambda tk, giorni=35, feed=None: sporco[tk].copy()
            try:
                for coda in (tornate.CODA_MOTORE, tornate.CODA_ROTAZIONE):
                    nome = f"atr_{etichetta}close_{coda}"
                    y = bot(nome, coda, capitale=4000.0)
                    y["conto"].apri("BBB", "buy", 100.0, "2026-11-02 14:30:00")
                    prezzi = giro([y], TITOLI, "sip", live=False, archivia=False, offset=0)
                    tenute = [q["ticker"] for q in y["conto"].stato["posizioni"]]
                    pnl = [t.get("pnl") for t in y["conto"].stato["trade"]]
                    da_disco = mod_conti.ContoVirtuale(nome, capitale=4000.0,
                                                       stop_dollari=6.0)
                    # Tre cose, non una. (1) il giro non muore; (2) BBB non entra in
                    # `prezzi`, altrimenti un 0 o un NaN finirebbe in `snapshot()` ed
                    # `equity()`; (3) i titoli DIETRO BBB in fila — CCC e DDD — vengono
                    # aperti tutti: sul percorso in rotazione il contenimento salvava il
                    # giro ma perdeva i candidati che venivano dopo il guasto, e il
                    # cancello deve rendere quella perdita impossibile, non contenerla.
                    dietro = sorted(t for t in tenute if t != "BBB")
                    fai(f"coda {coda}: una chiusura {etichetta} su BBB salta il titolo e "
                        f"non ferma il giro (senza il cancello: {errore}) — BBB fuori da "
                        f"prezzi ({sorted(prezzi)}), quindi fuori da equity e snapshot; "
                        f"la posizione su BBB NON chiusa a un prezzo {etichetta} (trade: "
                        f"{pnl or 'nessuno'}); e i titoli dietro in fila aperti TUTTI "
                        f"({dietro}), nessuno perso dietro il guasto; tutto su disco "
                        f"({da_disco.n_posizioni()} posizioni)",
                        "BBB" not in prezzi and "BBB" in tenute and not pnl
                        and dietro == ["AAA", "CCC", "DDD"]
                        and da_disco.n_posizioni() == y["conto"].n_posizioni() == 4)
            finally:
                br.recent_bars = lambda tk, giorni=35, feed=None: pannelli[tk].copy()

        # NIENTE, SUL PERCORSO DEL PREZZO, PUÒ ALZARE PRIMA DELLE USCITE. Il cancello
        # guarda un numero; questa prova guarda il passo prima, la conversione in numero.
        # Un `close` che non diventa un float (colonna di tipo oggetto con una stringa)
        # alzava fuori dal `try` e l'eccezione si portava dietro le uscite a tempo dei
        # titoli già scorsi: il titolo rotto è CCC, il terzo, e la posizione da chiudere
        # sta su AAA, il primo — se l'uscita di AAA non arriva su disco, la frase intera
        # è falsa. DDD, che viene dopo il rotto, deve aprirsi comunque.
        stringa = {tk: d.copy() for tk, d in pannelli.items()}
        stringa["CCC"]["close"] = stringa["CCC"]["close"].astype(object)
        stringa["CCC"].loc[stringa["CCC"].index[-1], "close"] = "n/d"
        v = bot("atr_stringa", tornate.CODA_MOTORE, capitale=4000.0)
        v["conto"].apri("AAA", "buy", 100.0, "2026-11-02 14:30:00")
        br.recent_bars = lambda tk, giorni=35, feed=None: stringa[tk].copy()
        try:
            prezzi = giro([v], TITOLI, "sip", live=False, archivia=False, offset=0)
        finally:
            br.recent_bars = lambda tk, giorni=35, feed=None: pannelli[tk].copy()
        da_disco = mod_conti.ContoVirtuale("atr_stringa", capitale=4000.0,
                                           stop_dollari=6.0)
        usciti = [t["ticker"] for t in da_disco.stato["trade"]]
        fai(f"un close che non è un numero («n/d» su CCC) salta il titolo e non alza: CCC "
            f"fuori da prezzi ({sorted(prezzi)}), l'uscita a tempo di AAA — titolo già "
            f"scorso quando il guasto arriva — è SU DISCO ({usciti}), e DDD, che viene "
            f"dopo il rotto, si apre comunque "
            f"({sorted(q['ticker'] for q in da_disco.stato['posizioni'])})",
            "CCC" not in prezzi and usciti == ["AAA"]
            and da_disco.ha_posizione("DDD"))

        # LA RETE CHE CADE SUL PREZZO DAL VIVO. È la causa più probabile delle quattro:
        # 1.848 chiamate al giorno su quella riga (77 titoli × 24 candele), e
        # `broker_alpaca._req` cattura `HTTPError` ma NON `URLError` né il timeout di
        # `urlopen(timeout=30)`. Guasto sul TERZO titolo con un'uscita pendente sul
        # PRIMO: è la forma che cade se le uscite già fatte non arrivano su disco.
        import urllib.error
        guasti = (("URLError", urllib.error.URLError(OSError("Network is unreachable"))),
                  ("TimeoutError", TimeoutError("timed out")))
        for nome_guasto, eccezione in guasti:
            def prezzo_che_cade(tk, feed=None, _e=eccezione):
                if tk == "CCC":
                    raise _e
                return 101.0
            br.latest_price = prezzo_che_cade
            try:
                for coda in (tornate.CODA_MOTORE, tornate.CODA_ROTAZIONE):
                    nome = f"atr_rete_{nome_guasto}_{coda}"
                    r2 = bot(nome, coda, capitale=4000.0)
                    r2["conto"].apri("AAA", "buy", 100.0, "2026-11-02 14:30:00")
                    prezzi = giro([r2], TITOLI, "sip", live=True, archivia=False, offset=0)
                    da_disco = mod_conti.ContoVirtuale(nome, capitale=4000.0,
                                                       stop_dollari=6.0)
                    usciti = [t["ticker"] for t in da_disco.stato["trade"]]
                    aperte = sorted(q["ticker"] for q in da_disco.stato["posizioni"])
                    fai(f"coda {coda}: {nome_guasto} sul prezzo dal vivo di CCC (il terzo) "
                        f"salta il titolo e NON ferma il giro — l'uscita a tempo di AAA, "
                        f"già fatta quando il guasto arriva, è su disco ({usciti}), CCC "
                        f"fuori da prezzi ({sorted(prezzi)}) e DDD, dopo il rotto, è "
                        f"aperto ({aperte})",
                        usciti == ["AAA"] and "CCC" not in prezzi
                        and "DDD" in aperte and "CCC" not in aperte)
            finally:
                br.latest_price = lambda tk, feed=None: None

        # IL CANCELLO RINVIA L'USCITA, NON LA CANCELLA. È la promessa che distingue
        # "salto il titolo" da "perdo la posizione", e senza una prova nessuno la
        # protegge: chi un domani decidesse di chiudere comunque, al prezzo vecchio, non
        # farebbe cadere niente. Giro 1 col feed rotto, giro 2 col feed guarito; si
        # comporta come il ramo "dati non disponibili" che c'era già.
        sporco = {tk: d.copy() for tk, d in pannelli.items()}
        sporco["BBB"].loc[sporco["BBB"].index[-1], "close"] = 0.0
        w = bot("atr_rinvio", tornate.CODA_MOTORE, capitale=4000.0)
        w["conto"].apri("BBB", "buy", 100.0, "2026-11-02 14:30:00")
        br.recent_bars = lambda tk, giorni=35, feed=None: sporco[tk].copy()
        try:
            giro([w], TITOLI, "sip", live=False, archivia=False, offset=0)
            tenuta = w["conto"].ha_posizione("BBB") and not w["conto"].stato["trade"]
        finally:
            br.recent_bars = lambda tk, giorni=35, feed=None: pannelli[tk].copy()
        giro([w], TITOLI, "sip", live=False, archivia=False, offset=0)
        chiusi_30 = [t for t in w["conto"].stato["trade"]
                     if t["ticker"] == "BBB" and t.get("esito") == "30min"]
        fai(f"il cancello RINVIA l'uscita, non la cancella: col feed rotto la posizione su "
            f"BBB resta aperta e nessun trade viene scritto ({tenuta}), col feed guarito "
            f"si chiude 30min a {chiusi_30[0]['uscita'] if chiusi_30 else '?'} con "
            f"pnl {chiusi_30[0]['pnl'] if chiusi_30 else '?'}",
            tenuta and len(chiusi_30) == 1
            and math.isfinite(float(chiusi_30[0]["pnl"])))

        # IL CASO MISTO: chiusura rotta e `latest_price` buono. Il cancello deve prendere
        # comunque, perché la chiusura rotta finisce in `prezzi` (e da lì in `snapshot()`
        # ed `equity()`) anche quando l'apertura userebbe il prezzo dal vivo.
        sporco = {tk: d.copy() for tk, d in pannelli.items()}
        sporco["BBB"].loc[sporco["BBB"].index[-1], "close"] = 0.0
        br.recent_bars = lambda tk, giorni=35, feed=None: sporco[tk].copy()
        br.latest_price = lambda tk, feed=None: 99.0
        try:
            z = bot("atr_misto", tornate.CODA_MOTORE, capitale=4000.0)
            prezzi = giro([z], TITOLI, "sip", live=True, archivia=False, offset=0)
            fai(f"caso misto (chiusura 0 e latest_price 99): il titolo salta comunque — "
                f"BBB fuori da prezzi ({sorted(prezzi)}) e nessuna apertura su BBB "
                f"({sorted(q['ticker'] for q in z['conto'].stato['posizioni'])})",
                "BBB" not in prezzi and not z["conto"].ha_posizione("BBB")
                and z["conto"].n_posizioni() == 3)
        finally:
            br.recent_bars = lambda tk, giorni=35, feed=None: pannelli[tk].copy()
            br.latest_price = lambda tk, feed=None: None

        fuori = [f.name for f in stato_vero.glob("atr_*_k0.json")]
        fai(f"nessuno stato dei conti finti nella cartella vera: {fuori or 'nessuno'}",
            not fuori)
    finally:
        mod_conti.STATO, mod_conti.CSV_DIR = stato_vero, csv_vero
        br.recent_bars, br.latest_price = bars_vero, prezzo_vero
        shutil.rmtree(tmp, ignore_errors=True)


def _impronta_stato_reale():
    """md5 di ogni file sotto operativo/stato/virtuali/. Le prove non devono toccarne
    nemmeno uno, e questo è l'unico modo di dimostrarlo invece di supporlo: `conti.STATO` e
    `conti.CSV_DIR` sono DUE variabili, e dirottare solo la prima lascia i CSV finti nella
    cartella vera (è già successo, vedi operativo/prova_telegram.py). Gli stati fantasma del
    05/12/2026 sono nati da una prova che scriveva dove non doveva."""
    import hashlib
    from operativo.virtuale import conti as mod_conti
    fuori = {}
    for f in sorted(mod_conti.STATO.rglob("*")):
        if f.is_file():
            fuori[str(f)] = hashlib.md5(f.read_bytes()).hexdigest()
    return fuori


def prove():
    """`--prove`: tutte le prove automatiche, senza rete e senza scrivere nello stato
    reale. Ritorna True se passano tutte."""
    esiti = []
    impronta_prima = _impronta_stato_reale()

    def fai(cosa, ok):
        esiti.append(bool(ok))
        log.info(f"  {'✅' if ok else '⛔'} {cosa}")

    for titolo, prova in (("il registro delle tornate", _prove_registro),
                          ("il filtro live contro la regola del banco", _prove_filtro),
                          ("il conto, lo stop vero e la non-riapertura", _prove_conto),
                          ("i modelli condivisi in RAM", _prove_modelli),
                          ("gli alberi in un pickle e la loro soglia", _prove_modello_pkl),
                          ("il GIRO: cancelli, uscite, soglie, filtro", _prove_giro),
                          ("la CODA: chi vince i posti quando sono pieni", _prove_coda)):
        log.info(f"\n— {titolo} —")
        try:
            prova(fai)
        except Exception as e:
            esiti.append(False)
            log.info(f"  ⛔ prova interrotta: {type(e).__name__}: {e}")

    log.info("\n— nessuno stato reale toccato —")
    dopo = _impronta_stato_reale()
    cambiati = [f for f, h in dopo.items() if impronta_prima.get(f) != h]
    scomparsi = [f for f in impronta_prima if f not in dopo]
    fai(f"operativo/stato/virtuali/ identico a prima delle prove "
        f"({len(impronta_prima)} file)"
        + (f" — TOCCATI: {', '.join((cambiati + scomparsi)[:4])}" if cambiati or scomparsi
           else ""),
        not cambiati and not scomparsi)

    ok = all(esiti)
    log.info(f"\n{'✅ tutte le prove passate' if ok else '⛔ PROVE FALLITE'} "
             f"({sum(esiti)}/{len(esiti)})")
    return ok


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", default=None, help="lista separata da virgole; vuoto = tutti i 77")
    ap.add_argument("--feed", default="iex", help="iex (gratis, quello di Hetzner) o sip")
    ap.add_argument("--collaudo", action="store_true", help="un giro solo, anche a mercato chiuso")
    ap.add_argument("--prove", action="store_true",
                    help="prove automatiche offline (nessuna rete, nessun modello vero)")
    ap.add_argument("--giorno", default=None,
                    help="finge una data (AAAA-MM-GG) per vedere quali bot sarebbero vivi")
    args = ap.parse_args()

    if args.prove:
        log.info("=" * 70)
        log.info("PROVE del motore delle tornate — nessuna rete, nessuno stato reale toccato")
        raise SystemExit(0 if prove() else 1)

    tickers = ([t.strip().upper() for t in args.tickers.split(",") if t.strip()]
               if args.tickers else list(TICKERS_DEFAULT))
    log.info("=" * 70)
    log.info(f"MOTORE TORNATE — un processo per tutti i bot delle tornate · "
             f"{len(tickers)} titoli · feed {args.feed}")
    pronti, modelli, saltati = prepara(args.giorno)
    descrivi(pronti, modelli, saltati)
    if not pronti:
        log.info("  nessun bot vivo oggi: niente da fare (lo stato su disco non si tocca)")
        return

    if args.collaudo:
        log.info(">> COLLAUDO: un giro, nessun ordine reale, anche a mercato chiuso")
        giro(pronti, tickers, "sip", live=False, archivia=False)
        log.info("=== Fine collaudo ===")
        return

    log.info(">> LIVE: aspetto le candele. Ctrl+C per fermare.")
    giorno_preparato = datetime.now().strftime("%Y-%m-%d")
    while True:
        try:
            # un bot può nascere o morire a mezzanotte: si ri-prepara quando cambia il
            # giorno, senza riavviare il processo (e senza ricaricare i .pt già in RAM se
            # i bot nuovi li riusano — la cache dei modelli è l'unica cosa che si perde,
            # quindi la si ricostruisce solo quando il giorno cambia davvero)
            oggi = datetime.now().strftime("%Y-%m-%d")
            if oggi != giorno_preparato:
                log.info(f"  giorno nuovo ({oggi}): ricontrollo il registro delle tornate")
                pronti, modelli, saltati = prepara(oggi)
                descrivi(pronti, modelli, saltati)
                giorno_preparato = oggi
                if not pronti:
                    attendi_prossima_candela(); continue

            clk = br.clock()
            if not clk.get("is_open"):
                log.info("  mercato chiuso, aspetto la prossima candela…")
                attendi_prossima_candela(); continue
            t0 = time.time()
            apri = minuti_a_chiusura(clk) > STOP_APERTURE_MIN
            if not apri:
                log.info("  vicino alla chiusura: solo uscite, niente nuove aperture")
            giro(pronti, tickers, args.feed, live=True, apri_nuove=apri)
            log.info(f"  (giro in {time.time() - t0:.0f}s) … monitor stop ogni 60s "
                     f"fino alla prossima candela")
            monitora_e_attendi(pronti, args.feed)
        except Exception as e:
            log.info(f"  ⚠️ errore nel giro ({type(e).__name__}: {e}) — forse la rete è "
                     f"caduta. Riprovo tra 60s.")
            time.sleep(60)


if __name__ == "__main__":
    main()
