"""
AUTOPSIA di `formule_atr` — I POSTI E LA CODA: quanto ci costa il modo in cui assegniamo
i 10 posti.

Il motore vero, a ogni giro di 15 minuti, scorre i 77 titoli in ORDINE ALFABETICO e per
ognuno prima chiude la posizione scaduta e poi apre il suo segnale. Quando i 10 posti
sono pieni, il posto non va al segnale più convinto: va al titolo che viene prima
nell'alfabeto. Questo file misura quel costo e prova le alternative.

Cosa fa:
  --costruisci   ricalcola la griglia prezzi + previsioni del 2026 (candele IEX, modello
                 SIP congelato, soglia 5%) e la mette in cache (pesa ~100 MB, va nella
                 cartella temporanea di sessione, non nel progetto)
  (default)      rigioca il conto con ordini di priorità, numero di posti, tetti per
                 settore e dimensioni diverse; SCOPERTA gen–giu 2026, CONFERMA lug–ott
                 2026, più il confronto col conto vero nel periodo live

`simula_posti` è una copia adattata di `simula` in training/decisione/confronto_feed/
confronto.py (l'originale non si tocca: serve agli altri agenti). Con ordine="motore"
riproduce l'originale operazione per operazione — il controllo è nel passo 0.

    python training/decisione/autopsia/posti.py --costruisci
    python training/decisione/autopsia/posti.py
"""
import os
import sys
import json
import time
import pickle
import logging
import argparse
from pathlib import Path

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "training" / "decisione" / "settori_schema"))
sys.path.insert(0, str(ROOT / "training" / "decisione" / "confronto_feed"))

LOG = ROOT / "logs" / "autopsia_posti.log"
LOG.parent.mkdir(exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S",
                    handlers=[logging.StreamHandler(), logging.FileHandler(LOG)], force=True)
log = logging.getLogger("posti")

import numpy as np
import pandas as pd

DATI = ROOT / "data" / "processed" / "autopsia"
import tempfile
# la cache pesa ~100 MB: va nella cartella temporanea, non in data/processed (sta in git)
CACHE = Path(os.environ.get("CACHE_POSTI", Path(tempfile.gettempdir()) / "autopsia_griglia_posti.pkl"))

POSTO, N_SLOT, STOP = 1000.0, 10, 6.0
TENUTA_NS = pd.Timedelta(minutes=30).value
ULTIMA_CANDELA_GIRO = 15 * 60 + 30
SCOPERTA = (pd.Timestamp("2026-01-01").date(), pd.Timestamp("2026-06-30").date())
CONFERMA = (pd.Timestamp("2026-07-01").date(), pd.Timestamp("2026-10-15").date())
LIVE = (pd.Timestamp("2026-07-27").date(), pd.Timestamp("2026-10-15").date())


# ---------------------------------------------------------------------------
# 1. la griglia (cache)
# ---------------------------------------------------------------------------

def finestra_db(anno=2026):
    """Da quale DB, e con che filtro di date, nasce la griglia dell'anno.

    Scritto in un posto solo perché `costruisci`, `previsioni` e `impronta_db` devono
    guardare la **stessa** finestra: se divergono, la cache si dichiara fresca contro un
    DB che non è quello da cui è nata.
    """
    from iex.config_iex import DB_IEX, DB_IEX_TEST
    if anno == 2026:
        return DB_IEX_TEST, None, None
    return DB_IEX, pd.Timestamp(f"{anno}-01-01"), pd.Timestamp(f"{anno}-12-31 23:59")


def impronta_db(anno=2026):
    """La finestra che il DB contiene ADESSO: ultima candela e numero di righe.

    L'mtime del file non basterebbe: cambia anche per una scrittura che non aggiunge
    candele, e non dice fin dove si arriva. Due numeri presi dalle righe lo dicono.
    """
    import duckdb
    db, dal, al = finestra_db(anno)
    dove = "" if dal is None else f" WHERE ts BETWEEN '{dal}' AND '{al}'"
    conn = duckdb.connect(str(db), read_only=True)
    try:
        ultima, righe = conn.execute(f"SELECT MAX(ts), COUNT(*) FROM candles{dove}").fetchone()
    finally:
        conn.close()
    return {"db": db.name, "ultima": str(ultima), "righe": int(righe)}


def costruisci(anno=2026, cache=None):
    """Prezzi + previsione del modello congelato, candele IEX. `anno`: 2026 (il DB d'esame,
    mai visto) oppure 2025 (dal DB di addestramento IEX: un periodo indipendente in più
    per il controllo anti-abbaglio)."""
    import duckdb
    import torch
    from confronto import griglie
    from iex.config_iex import (FUSO, PRIMA_CANDELA_SEGNALE,
                                ULTIMA_CANDELA_SEGNALE, APERTURA_REGOLARE)
    db, dal, al = finestra_db(anno)
    cache = CACHE if cache is None else Path(cache)
    from training import config
    from training.data.windows import load_clean_series
    from training.predittore.testa import Testa
    from training.predittore.formule.alpha_predittore import alpha_features, get_device
    from training.predittore.formule.laboratorio.ricette import extra_features
    from shared.config.settings import TICKER_TO_SECTOR

    dev = get_device()
    ck = torch.load(config.MODELS_DIR / "predittore_formule_atr_15m_h2.pt",
                    map_location=dev, weights_only=False)
    heads = []
    for sd_ in ck["state_dicts"]:
        h = Testa(len(ck["cols"]), ck["hidden"]).to(dev)
        h.load_state_dict(sd_); h.eval()
        heads.append(h)
    soglia = float(ck["soglia_5"])

    conn = duckdb.connect(str(db), read_only=True)
    tickers = [r[0] for r in conn.execute("SELECT DISTINCT ticker FROM candles ORDER BY ticker").fetchall()]
    lunghe, volumi = [], []
    for i, tk in enumerate(tickers, 1):
        df = load_clean_series(conn, tk)
        if dal is not None:                       # 20 giorni di riscaldamento per le formule
            df = df[(df["ts"] >= dal - pd.Timedelta(days=20)) & (df["ts"] <= al)]
        df = df.reset_index(drop=True)
        if len(df) < 200:
            continue
        fe = pd.concat([alpha_features(df), extra_features(df)], axis=1)
        X = fe[ck["cols"]].to_numpy(np.float32)
        finite = np.isfinite(X).all(axis=1)
        Xn = np.zeros_like(X)
        Xn[finite] = (X[finite] - ck["mu"]) / ck["sd"]
        with torch.no_grad():
            pred = np.mean([h(torch.from_numpy(Xn).to(dev)).cpu().numpy() for h in heads], axis=0)
        pred[~finite] = np.nan
        lunghe.append(pd.DataFrame({"ticker": tk, "ts": df["ts"], "open": df["open"], "high": df["high"],
                                    "low": df["low"], "close": df["close"], "pred": pred}))
        volumi.append(pd.DataFrame({"ticker": tk, "ts": df["ts"], "volume": df["volume"]}))
        if i % 20 == 0 or i == len(tickers):
            log.info(f"  ...{tk} ({i}/{len(tickers)})")
    conn.close()
    lungo, volumi = pd.concat(lunghe, ignore_index=True), pd.concat(volumi, ignore_index=True)

    idx = pd.date_range(lungo["ts"].min().floor("D"), lungo["ts"].max().ceil("D"), freq="15min", inclusive="left")
    f = griglie(volumi, lungo, idx)
    ny = idx.tz_localize("UTC").tz_convert(FUSO)
    data_ny = np.array(ny.date)
    minuti = np.asarray(ny.hour * 60 + ny.minute)
    feriale = np.asarray(ny.dayofweek) < 5
    giorni_borsa = set(data_ny[(minuti == APERTURA_REGOLARE) & f["presente"].any(axis=1)])
    giro = (np.isin(data_ny, list(giorni_borsa)) & feriale
            & (minuti >= PRIMA_CANDELA_SEGNALE) & (minuti <= ULTIMA_CANDELA_GIRO))
    apre = giro & (minuti <= ULTIMA_CANDELA_SEGNALE)

    # nervosismo del titolo: ampiezza media (high-low)/close delle candele dell'ultimo
    # giorno — calcolabile dal vivo, serve per la dimensione "meno soldi ai nervosi"
    amp = pd.DataFrame((f["H"] - f["L"]) / f["C_grezzo"], index=idx, columns=f["tickers"])
    nervo = amp.rolling(96, min_periods=10).mean().ffill()
    dato = {
        "tickers": f["tickers"], "soglia": soglia,
        "O": f["O"].astype(np.float32), "H": f["H"].astype(np.float32), "L": f["L"].astype(np.float32),
        "C": f["C"].astype(np.float32), "P": f["P"].astype(np.float32),
        "ultima": f["ultima"].astype(np.int32), "nervo": nervo.to_numpy(np.float32),
        "idx_ns": idx.as_unit("ns").asi8, "righe_giro": np.flatnonzero(giro), "apre": apre,
        "data_ny": data_ny, "minuti": minuti,
        "settore": np.array([TICKER_TO_SECTOR[t] for t in f["tickers"]]),
        "giorni_borsa": sorted(giorni_borsa),
        # la finestra del DB da cui questa griglia è nata: la legge `fresca` (vedi A1)
        "impronta_db": impronta_db(anno),
    }
    cache.parent.mkdir(parents=True, exist_ok=True)
    with open(cache, "wb") as fh:
        pickle.dump(dato, fh, protocol=4)
    log.info(f"  griglia {anno} salvata in {cache} · {len(dato['tickers'])} titoli · "
             f"{len(dato['righe_giro']):,} giri · soglia {soglia:.4f} · {len(giorni_borsa)} giorni "
             f"di borsa fino al {dato['giorni_borsa'][-1]} · {dato['impronta_db']}")
    return dato


def fresca(d, anno, cache):
    """La cache contiene la finestra che il DB ha adesso? E su che finestra stiamo giudicando?

    `carica` apriva il pickle se esisteva e lo restituiva: nessun confronto col DB, nessuna
    riga di log sulla finestra. Il DB d'esame è stato riesteso al 04/12/2026 e la cache
    rifatta **a mano**; chi non lo sapeva giudicava su una finestra più corta e ogni numero
    sembrava giusto — nessuna eccezione, nessun avviso. Da qui in poi il confronto si fa da
    sé e, quando non torna, la griglia si rifà.

    Due livelli, di proposito:
      1. l'impronta esatta, se la cache ce l'ha (la scrive `costruisci` dal 07/12/2026);
      2. altrimenti l'ultimo giorno di borsa che la cache contiene DAVVERO contro l'ultima
         candela del DB — così una cache scritta prima non costringe a rifare il lavoro
         quando la finestra è ancora quella giusta.
    Il secondo livello può chiedere un rifacimento di troppo (se l'ultima candela del DB
    cade in un giorno che non è di borsa per la griglia), ma al massimo una volta: il
    rifacimento scrive l'impronta e dopo vale il primo livello.

    Se il DB non è leggibile si TIENE la cache e si dice a che finestra si sta giudicando:
    alzare qui fermerebbe un banco per un motivo che non c'entra col verdetto.
    """
    from iex.config_iex import FUSO
    try:
        adesso = impronta_db(anno)
    except Exception as e:
        log.warning(f"  DB di {anno} non leggibile ({type(e).__name__}: {e}): tengo "
                    f"{cache.name}, giudico fino al {d['giorni_borsa'][-1]}")
        return True
    attesa = d.get("impronta_db")
    if attesa is not None:
        if attesa == adesso:
            log.info(f"  cache {cache.name} fresca · {len(d['giorni_borsa'])} giorni di borsa "
                     f"fino al {d['giorni_borsa'][-1]} · {adesso}")
            return True
        log.warning(f"  cache {cache.name} VECCHIA: dichiara {attesa}, il DB ha {adesso}. La rifaccio.")
        return False
    ultima_db = pd.Timestamp(adesso["ultima"]).tz_localize("UTC").tz_convert(FUSO).date()
    if d["giorni_borsa"][-1] == ultima_db:
        log.info(f"  cache {cache.name} senza impronta ma in pari col DB · "
                 f"{len(d['giorni_borsa'])} giorni di borsa fino al {ultima_db}")
        return True
    log.warning(f"  cache {cache.name} VECCHIA: arriva al {d['giorni_borsa'][-1]}, il DB al "
                f"{ultima_db}. La rifaccio.")
    return False


def carica(anno=2026, cache=None):
    cache = Path(cache) if cache else (CACHE if anno == 2026 else CACHE.with_name(f"{CACHE.stem}_{anno}.pkl"))
    if not cache.exists():
        return costruisci(anno, cache)
    with open(cache, "rb") as fh:
        d = pickle.load(fh)
    return d if fresca(d, anno, cache) else costruisci(anno, cache)


def n_giorni(d, periodo):
    return max(len([g for g in d["giorni_borsa"] if periodo[0] <= g <= periodo[1]]), 1)


# ---------------------------------------------------------------------------
# 1-bis. la stessa griglia, un altro predittore (si ricalcola SOLO `P`)
# ---------------------------------------------------------------------------

SUFFISSI_MODELLO = (".pt", ".pkl")      # rete torch · alberi LightGBM in un pickle


def percorso_modello(modello):
    """Il checkpoint: un nome sotto `models/` oppure un percorso tipo `models/iex/x.pt`.

    Un nome nudo senza estensione resta un `.pt` (era così e non cambia); `.pkl` si scrive
    per esteso, perché un pickle di alberi non ha un default sensato da indovinare.
    """
    p = Path(modello)
    if p.is_absolute() or len(p.parts) > 1:
        p = p if p.is_absolute() else (ROOT / p)
    else:
        from training import config
        p = config.MODELS_DIR / (p.name if p.suffix in SUFFISSI_MODELLO else f"{p.name}.pt")
    if not p.exists():
        raise SystemExit(f"checkpoint inesistente: {p}")
    return p


def soglia_al_5(ck_path):
    """La soglia al 5% di selettività dal banco delle soglie del modello (`filtro_*.json`).

    Un pickle di alberi non porta dentro nessuna soglia: `soglia_5` esiste solo nei
    checkpoint torch, dove è il quantile 95 di |previsione| sulla validazione. Per il GBM
    la stessa cosa sta in `models/decisione/filtro_<label>.json`, nella riga `target_% = 5`
    dello sweep — ed è **esattamente** la soglia con cui il conto gira in produzione.

    Si controlla anche contro `soglia_migliore` (`max` su `netti["0.05%"]`), la funzione che
    il motore vero usa davvero in `operativo/virtuale/esperti.py`: se le due scelgono righe
    diverse il banco misurerebbe a una selettività che nessun conto ha, e lo dice.
    """
    label = ck_path.stem
    label = label[len("predittore_"):] if label.startswith("predittore_") else label
    f = ROOT / "models" / "decisione" / f"filtro_{label}.json"
    if not f.exists():
        raise SystemExit(f"nessuna soglia per {ck_path.name}: manca {f}. Un pickle non la "
                         f"porta dentro, va letta dallo sweep del filtro di confidenza.")
    sweep = json.loads(f.read_text()).get("sweep", [])
    al_5 = [s for s in sweep if float(s.get("target_%", -1)) == 5.0]
    if not al_5:
        raise SystemExit(f"{f.name}: nessuna riga con target_% = 5 nello sweep")
    s5 = float(al_5[0]["soglia"])
    produzione = float(max(sweep, key=lambda s: s["netti"]["0.05%"])["soglia"])
    if abs(produzione - s5) > 1e-12:
        log.info(f"  ⚠️ {f.name}: la soglia al 5% è {s5:.4f} ma il motore vero "
                 f"(soglia_migliore) userebbe {produzione:.4f} — il banco misura al 5%, "
                 f"non alla selettività del conto in produzione")
    else:
        log.info(f"  soglia dal {f.name}: {s5:.4f} (5% di selettività = quella del conto vero)")
    return s5


def _stimatore_pt(ck_path):
    """Le teste torch, e la funzione che stima una matrice di formule. Normalizza con mu/sd."""
    import torch
    from training.predittore.testa import Testa
    from training.predittore.formule.alpha_predittore import get_device

    dev = get_device()
    ck = torch.load(ck_path, map_location=dev, weights_only=False)
    heads = []
    for sd_ in ck["state_dicts"]:
        h = Testa(len(ck["cols"]), ck["hidden"]).to(dev)
        h.load_state_dict(sd_); h.eval()
        heads.append(h)

    def stima(X, finite):
        Xn = np.zeros_like(X)
        Xn[finite] = (X[finite] - ck["mu"]) / ck["sd"]
        with torch.no_grad():
            return np.mean([h(torch.from_numpy(Xn).to(dev)).cpu().numpy() for h in heads], axis=0)
    return stima, ck


def _stimatore_pkl(ck_path):
    """Gli alberi LightGBM di un pickle, e la funzione che stima una matrice di formule.

    **Nessuna normalizzazione**, e non è una dimenticanza: un albero taglia su soglie
    dei valori grezzi, quindi è invariante a qualunque trasformazione monotòna della
    scala. È la stessa cosa che fa il motore vero in `operativo/virtuale/esperti.py`
    (`self.gbm_fisso.predict(last[None])`, senza mu/sd) — e infatti il pickle non porta
    nessun mu/sd da applicare.

    Si stima **solo sulle righe finite**, come il motore vero, che chiama `predict` solo
    dentro `if np.isfinite(last).all()`: LightGBM un NaN lo digerisce e risponde un numero,
    e quel numero sarebbe un segnale che dal vivo non esiste.

    Il `ck` che torna ha la forma di un checkpoint torch — `cols` (da `names`) e `soglia_5`
    (dallo sweep del filtro) — così chi chiama non deve sapere da che file è nato.
    """
    with open(ck_path, "rb") as fh:
        pacco = pickle.load(fh)
    modello = pacco["model"]
    ck = {k: v for k, v in pacco.items() if k != "model"}
    ck["cols"] = list(pacco["names"])
    ck.setdefault("soglia_5", soglia_al_5(ck_path))

    def stima(X, finite):
        pred = np.full(len(X), np.nan, dtype=np.float32)
        if finite.any():
            pred[finite] = np.asarray(modello.predict(X[finite]), dtype=np.float32)
        return pred
    return stima, ck


# ---------------------------------------------------------------------------
# una VISTA SENZA MODELLO: una formula, zero parametri stimati
# ---------------------------------------------------------------------------
# Non c'è nessun file da caricare, quindi non c'è nessuna estensione su cui smistare: si
# scrive `formula:<nome>`. Serve perché una vista a zero parametri non ha un `.pt` né un
# `.pkl` — non c'è niente da addestrare e quindi niente da riaddestrare — ma deve passare
# dallo STESSO percorso canonico del banco, o il suo verdetto non è confrontabile con
# quello di un modello.
#
# Due scelte che decidono se la misura è onesta:
#
# 1. `colonne` sono le 29 del GBM, non la sola colonna che la formula legge. La formula ne
#    usa una, ma la maschera di finitezza resta quella del modello: così la vista è
#    valutata ESATTAMENTE nelle celle in cui `gbm_fisso` ha una previsione, gli stessi
#    candidati si contendono i 10 posti, e la differenza misurata non è "ha operato dove
#    l'altro non poteva".
# 2. `fine_addestramento` non è "nessuna" anche se i parametri stimati sono zero. Quello
#    che conta non è cosa è stato addestrato: è su quali dati la candidata è stata
#    SCELTA. `-dist_vwap` è stata pre-vagliata su `sco26`, quindi `sco26` è sporco e la
#    data è la sua fine. Così `verdetto_griglia` giudica su `con26` e riporta i giorni
#    freschi — che è l'unica finestra che nessuno ha guardato per scegliere.

PREFISSO_FORMULA = "formula:"

FORMULE_VISTA = {
    "dist_vwap_inverso": {
        "colonna": "dist_vwap",
        "segno": -1.0,
        "etichetta": "vista_dist_vwap",
        "espressione": "-dist_vwap = -(close/vwap - 1)",
        "ipotesi": "la candela che chiude lontana dal proprio baricentro ci torna: si vende "
                   "quella che ha chiuso sopra il suo prezzo medio scambiato, si compra "
                   "quella che ha chiuso sotto",
        "parametri_stimati": 0,
        "selezione": "sco26 (2026-01-01 → 2026-06-30), pezzo VISTE della tornata dic26b",
        "fine_addestramento": "2026-06-30",     # la finestra di SCELTA, non di addestramento
        "feed": "iex",
    },
}


def _colonne_del_gbm():
    """Le 29 colonne del pickle in produzione: la maschera di finitezza di `gbm_fisso`."""
    with open(ROOT / "models" / "predittore_gbm_15m_h2.pkl", "rb") as fh:
        return list(pickle.load(fh)["names"])


def _stimatore_formula(nome):
    """Una formula su una colonna sola, senza nessun parametro stimato."""
    if nome not in FORMULE_VISTA:
        raise SystemExit(f"formula '{nome}' inesistente. Disponibili: "
                         f"{', '.join(sorted(FORMULE_VISTA))}")
    spec = FORMULE_VISTA[nome]
    cols = _colonne_del_gbm()
    if spec["colonna"] not in cols:
        raise SystemExit(f"la formula '{nome}' legge '{spec['colonna']}', che non è fra le "
                         f"29 colonne del modello: la maschera di finitezza non combacerebbe")
    i = cols.index(spec["colonna"])
    segno = float(spec["segno"])
    ck = {k: v for k, v in spec.items() if k != "segno"}
    ck["cols"] = cols                      # le 29: stessa maschera di finitezza del GBM
    ck["soglia_5"] = None                  # la decide `previsioni` sulla griglia (vedi lì)

    def stima(X, finite):
        pred = np.full(len(X), np.nan, dtype=np.float32)
        pred[finite] = segno * X[finite, i]
        return pred
    log.info(f"  vista senza modello '{nome}': {spec['espressione']} · "
             f"{spec['parametri_stimati']} parametri stimati · scelta su {spec['selezione']}")
    return stima, ck


def stimatore(modello):
    """Il modello pronto all'uso: `(stima, ck, etichetta)`.

    Tre sorgenti, smistate sul nome: `formula:<nome>` è una vista senza modello, `.pkl`
    alberi LightGBM, tutto il resto una rete torch.

    `stima(X, finite)` prende la matrice delle formule di un titolo (righe × colonne di
    `ck["cols"]`) e la maschera delle righe senza NaN, e ridà un vettore di previsioni.
    `ck` ha sempre `cols`; `soglia_5` è `None` solo per una formula, che non ha un file in
    cui registrarla.
    """
    if str(modello).startswith(PREFISSO_FORMULA):
        nome = str(modello)[len(PREFISSO_FORMULA):]
        stima, ck = _stimatore_formula(nome)
        return stima, ck, f"{PREFISSO_FORMULA}{nome}"
    ck_path = percorso_modello(modello)
    costruttore = _stimatore_pkl if ck_path.suffix == ".pkl" else _stimatore_pt
    stima, ck = costruttore(ck_path)
    return stima, ck, ck_path.name


def previsioni(d, modello, anno=None):
    """La `P` di un ALTRO predittore sulla griglia `d`, cella per cella allineata.

    Perché si ricalcola solo `P` invece di ricostruire la griglia con un parametro
    `modello` in `costruisci`: la griglia del 2026 **cresce** a ogni aggiornamento del DB
    (5.148 → 6.058 giri nel pomeriggio del 5/12/2026). Due griglie costruite in momenti
    diversi non coprono gli stessi giorni, e un confronto appaiato fra loro diventa muto
    senza che nessuno se ne accorga. Qui prezzi, `ultima`, `apre`, `idx_ns`, `righe_giro` e
    `giorni_borsa` restano gli stessi oggetti della `d` passata: l'appaiamento è garantito
    per costruzione, non per disciplina di chi lancia.

    `costruisci` non si tocca (la griglia validata nasce da lì e non si ricompila per un
    esperimento): il codice del modello è ripetuto qui a ragion veduta.

    Ritorna `(P, ck)`. La **soglia non si decide qui**: `ck["soglia_5"]` è il 5% di quel
    modello sulla SUA distribuzione, e fra modelli le soglie non sono confrontabili —
    0,2845 sul modello SIP contro 0,0533 su quello IEX, unità di ATR diverse. Sceglie chi
    chiama: `ck["soglia_5"]` per un confronto a pari selettività, una soglia ricalibrata
    per un confronto a pari numero di operazioni.

    Due formati, un solo giro di formule. `.pt` = rete torch, normalizzata con mu/sd;
    `.pkl` = alberi LightGBM, **senza** normalizzazione (invarianti alla scala). Si smista
    sull'estensione in `stimatore`, e la riga di formule — `alpha_features` + le ricette,
    ristretta a `ck["cols"]` — è la stessa per tutti e due: è l'unica cosa che rende
    confrontabili le due griglie, e per il GBM in produzione le 29 colonne del pickle
    (`["names"]`) sono le stesse del modello ATR, nello stesso ordine.
    """
    import duckdb

    # ricette.py riconfigura il logging al momento dell'import (basicConfig force=True) e
    # porterebbe via i gestori di chi ci ha chiamato: si salvano e si rimettono
    import logging as _lg
    _gestori, _livello = list(_lg.root.handlers), _lg.root.level
    try:
        from training.data.windows import load_clean_series
        from training.predittore.formule.alpha_predittore import alpha_features
        from training.predittore.formule.laboratorio.ricette import extra_features
    finally:
        _lg.root.handlers, _lg.root.level = _gestori, _livello

    anno = anno if anno is not None else max(d["giorni_borsa"]).year
    db, dal, al = finestra_db(anno)
    # le formule importano torch (alpha_predittore, ricette): quando il modello è LightGBM
    # i due stanno nello stesso processo, ed è il caso in cui serve OMP_NUM_THREADS=1 —
    # impostato in testa a questo file, prima di qualunque import di torch
    stima, ck, etichetta = stimatore(modello)

    t0 = time.time()
    conn = duckdb.connect(str(db), read_only=True)
    tickers = [r[0] for r in conn.execute("SELECT DISTINCT ticker FROM candles ORDER BY ticker").fetchall()]
    pezzi = []
    for i, tk in enumerate(tickers, 1):
        df = load_clean_series(conn, tk)
        if dal is not None:                       # 20 giorni di riscaldamento per le formule
            df = df[(df["ts"] >= dal - pd.Timedelta(days=20)) & (df["ts"] <= al)]
        df = df.reset_index(drop=True)
        if len(df) < 200:
            continue
        fe = pd.concat([alpha_features(df), extra_features(df)], axis=1)
        X = fe[ck["cols"]].to_numpy(np.float32)
        finite = np.isfinite(X).all(axis=1)
        pred = np.asarray(stima(X, finite), dtype=np.float32).reshape(-1)
        pred[~finite] = np.nan
        pezzi.append(pd.DataFrame({"ticker": tk, "ts": df["ts"], "pred": pred}))
        if i % 20 == 0 or i == len(tickers):
            log.info(f"  ...{tk} ({i}/{len(tickers)})")
    conn.close()
    lungo = pd.concat(pezzi, ignore_index=True)

    # stesso pivot di confronto.griglie: ffill=False (la previsione non si riporta in
    # avanti qui — ci pensa `ultima` dentro il motore) e colonne nell'ordine di `d`
    idx = pd.to_datetime(d["idx_ns"])
    largo = (lungo.pivot(index="ts", columns="ticker", values="pred")
             .reindex(idx).reindex(columns=d["tickers"]))
    mancanti = [t for t in d["tickers"] if t not in set(lungo["ticker"].unique())]
    if mancanti:
        log.info(f"  ⚠️ {len(mancanti)} titoli della griglia senza previsione: {', '.join(mancanti)}")
    P = largo.to_numpy(np.float32)

    # una formula non ha un file in cui registrare la sua soglia: la si prende dalla griglia
    # stessa, come quantile 95 di |previsione| — è la definizione di `soglia_5` (5% di
    # selettività), la stessa che i checkpoint torch portano scritta. Va detto ad alta voce
    # che è calcolata QUI e non su una validazione indipendente: tocca solo la selettività,
    # non la direzione, e il confronto a pari numero di operazioni la toglie di mezzo del
    # tutto (`banco.calibra_soglia` fa esattamente la stessa cosa su qualunque griglia).
    if ck.get("soglia_5") is None:
        fin = np.isfinite(P)
        ck["soglia_5"] = float(np.quantile(np.abs(P[fin]), 0.95)) if fin.any() else 0.0
        log.info(f"  soglia_5 della formula calcolata sulla griglia {anno}: "
                 f"{ck['soglia_5']:.5f} (quantile 95 di |previsione| su "
                 f"{int(fin.sum()):,} celle) — NON una validazione indipendente")

    log.info(f"  previsioni di {etichetta} su {anno}: {len(pezzi)} titoli · "
             f"soglia_5 {float(ck['soglia_5']):.5f} · {time.time() - t0:.0f}s")
    return P, ck


# ---------------------------------------------------------------------------
# 2. il motore, con la coda da provare
# ---------------------------------------------------------------------------

def simula_posti(d, *, n_slot=N_SLOT, posto=POSTO, ordine="motore", soglia=None,
                 tetto_settore=None, scala=None, seme=0, taglia_min=0.0):
    """Rigioca il conto. `ordine`:
         motore       esattamente come oggi: alfabetico, chiusura e apertura intrecciate
         alfabetico   alfabetico ma in due tempi (prima tutte le chiusure, poi le aperture)
         convinzione  il posto al |previsione| più alto
         casuale      sorteggio (metro del caso, con `seme`)
         nervosi_no   il posto al |previsione|/nervosismo più alto
       `scala`: matrice (righe × titoli) di moltiplicatori della dimensione, o None.
       `tetto_settore`: massimo di posizioni aperte nello stesso settore.
    """
    O, H, L, C, P, ultima = d["O"], d["H"], d["L"], d["C"], d["P"], d["ultima"]
    idx_ns, apre, data_ny = d["idx_ns"], d["apre"], d["data_ny"]
    soglia = d["soglia"] if soglia is None else soglia
    tickers, settore, nervo = d["tickers"], d["settore"], d["nervo"]
    n = len(tickers)
    rng = np.random.default_rng(seme)
    aperte, trade, conta_sett = {}, [], {}
    picco = 0.0

    def chiudi(j, p, r, prezzo):
        d_, qty = p["dir"], p["qty"]
        pnl = d_ * (prezzo - p["entrata"]) * qty
        lo = np.nanmin(np.concatenate([L[p["riga"] + 1:r + 1, j], [p["entrata"], prezzo]]))
        hi = np.nanmax(np.concatenate([H[p["riga"] + 1:r + 1, j], [p["entrata"], prezzo]]))
        peggiore = min(d_ * ((lo if d_ > 0 else hi) - p["entrata"]) * qty, pnl)
        trade.append({"ticker": tickers[j], "col": j, "settore": settore[j], "dir": d_, "qty": qty,
                      "entrata": p["entrata"], "uscita": float(prezzo), "pred": p["pred"],
                      "ts_entrata": pd.Timestamp(p["ts_entrata"]), "riga": p["riga"],
                      "giorno_entrata": data_ny[p["riga"]], "giorno": data_ny[r],
                      "capitale": p["entrata"] * qty,
                      "pnl": round(pnl, 2), "pnl_stop": round(pnl if peggiore > -STOP else -STOP, 2)})

    def apri(j, r, u, prezzo, pred):
        mult = 1.0 if scala is None else float(scala[r, j])
        if mult * posto < taglia_min:
            return False
        qty = max(1, int(posto * mult / prezzo))
        aperte[j] = {"dir": 1 if pred > 0 else -1, "qty": qty, "entrata": float(prezzo),
                     "ts_entrata": idx_ns[u], "riga": r, "pred": float(pred)}
        conta_sett[settore[j]] = conta_sett.get(settore[j], 0) + 1
        return True

    for r in d["righe_giro"]:
        u_r, O1 = ultima[r], O[r + 1]
        if ordine in ("motore", "motore_rotazione"):        # replica esatta di confronto.simula
            # "motore_rotazione": identico, ma il giro parte ogni volta da un titolo diverso
            # (una riga sola nel motore vero); chiusura e apertura restano intrecciate
            giro_titoli = range(n) if ordine == "motore" else ((i + r) % n for i in range(n))
            for j in giro_titoli:
                u = u_r[j]
                if u < 0:
                    continue
                prezzo = O1[j] if np.isfinite(O1[j]) else C[r, j]
                p = aperte.get(j)
                if p is not None and idx_ns[u] >= p["ts_entrata"] + TENUTA_NS:
                    chiudi(j, p, r, prezzo)
                    conta_sett[settore[j]] -= 1
                    del aperte[j]
                    p = None
                if apre[r] and p is None and len(aperte) < n_slot:
                    pred = P[u, j]
                    if np.isfinite(pred) and abs(pred) >= soglia and np.isfinite(prezzo):
                        if tetto_settore is None or conta_sett.get(settore[j], 0) < tetto_settore:
                            apri(j, r, u, prezzo, pred)
        else:
            for j in list(aperte):                          # 1) tutte le chiusure scadute
                u = u_r[j]
                if u < 0:
                    continue
                p = aperte[j]
                if idx_ns[u] >= p["ts_entrata"] + TENUTA_NS:
                    prezzo = O1[j] if np.isfinite(O1[j]) else C[r, j]
                    chiudi(j, p, r, prezzo)
                    conta_sett[settore[j]] -= 1
                    del aperte[j]
            if apre[r] and len(aperte) < n_slot:            # 2) poi le aperture, in coda
                cand = []
                for j in range(n):
                    u = u_r[j]
                    if u < 0 or j in aperte:
                        continue
                    pred = P[u, j]
                    if not (np.isfinite(pred) and abs(pred) >= soglia):
                        continue
                    prezzo = O1[j] if np.isfinite(O1[j]) else C[r, j]
                    if not np.isfinite(prezzo):
                        continue
                    cand.append((j, u, float(prezzo), float(pred)))
                if ordine in ("branco", "branco_solo"):
                    # quanti altri candidati dello STESSO settore vanno nella STESSA direzione
                    conta = {}
                    for j, u, prezzo, pred in cand:
                        ch = (settore[j], pred > 0)
                        conta[ch] = conta.get(ch, 0) + 1
                    if ordine == "branco_solo":          # i solitari non entrano affatto
                        cand = [c for c in cand if conta[(settore[c[0]], c[3] > 0)] >= 2]
                    cand.sort(key=lambda c: -conta[(settore[c[0]], c[3] > 0)])
                elif ordine in ("oracolo", "disgrazia"):
                    # BARA: ordina sul guadagno che l'operazione farà davvero (prezzo di
                    # uscita fra 30 min). Non è una regola proponibile: serve solo a sapere
                    # quanto potrebbe valere, al massimo, scegliere meglio chi entra.
                    verso = -1.0 if ordine == "oracolo" else 1.0
                    def futuro(c):
                        j, u, prezzo, pred = c
                        fine = O[r + 3, j] if r + 3 < len(O) and np.isfinite(O[r + 3, j]) else prezzo
                        return verso * (1 if pred > 0 else -1) * (fine - prezzo) / prezzo
                    cand.sort(key=futuro)
                elif ordine == "convinzione":
                    cand.sort(key=lambda c: -abs(c[3]))
                elif ordine == "nervosi_no":
                    cand.sort(key=lambda c: -abs(c[3]) / max(nervo[c[1], c[0]], 1e-4))
                elif ordine == "casuale":
                    cand = [cand[i] for i in rng.permutation(len(cand))]
                elif ordine == "rotazione":
                    # alfabetico, ma il giro parte ogni volta da un titolo diverso: così
                    # nessun titolo è sempre davanti (una riga nel motore: un offset)
                    off = (r % n)
                    cand.sort(key=lambda c: (c[0] - off) % n)
                elif ordine == "alfabetico_inverso":
                    cand.reverse()
                for j, u, prezzo, pred in cand:
                    if len(aperte) >= n_slot:
                        break
                    if tetto_settore is not None and conta_sett.get(settore[j], 0) >= tetto_settore:
                        continue
                    apri(j, r, u, prezzo, pred)
        picco = max(picco, sum(p["entrata"] * p["qty"] for p in aperte.values()))
    t = pd.DataFrame(trade)
    t.attrs["capitale_picco"] = picco
    return t


# ---------------------------------------------------------------------------
# 3. resoconti
# ---------------------------------------------------------------------------

def fetta(t, periodo):
    if t.empty:
        return t
    g = pd.to_datetime(t["giorno_entrata"]).dt.date
    return t[(g >= periodo[0]) & (g <= periodo[1])]


def riga(t, periodo, giorni):
    s = fetta(t, periodo)
    if s.empty:
        return {"op": 0, "op_giorno": 0.0, "vinte_%": 0.0, "$": 0.0, "medio_$": 0.0, "mesi_pos": "0/0"}
    mesi = s.assign(m=pd.to_datetime(s["giorno_entrata"]).dt.strftime("%Y-%m")).groupby("m")["pnl"].sum()
    return {"op": len(s), "op_giorno": round(len(s) / giorni, 1),
            "vinte_%": round((s["pnl"] > 0).mean() * 100, 1), "$": round(s["pnl"].sum(), 2),
            "medio_$": round(s["pnl"].mean(), 4), "mesi_pos": f"{int((mesi > 0).sum())}/{len(mesi)}"}


def resoconto(nome, t, d, extra=None, periodi=None):
    periodi = periodi or (("sco", SCOPERTA), ("con", CONFERMA))
    r = {"variante": nome}
    for et, per in periodi:
        for k, v in riga(t, per, n_giorni(d, per)).items():
            r[f"{et}_{k}"] = v
    r["capitale_picco"] = round(t.attrs.get("capitale_picco", 0.0))
    if extra:
        r.update(extra)
    return r


def stampa(righe, titolo):
    df = pd.DataFrame(righe)
    log.info("")
    log.info(f"  === {titolo} ===")
    col = ["variante", "sco_op", "sco_op_giorno", "sco_vinte_%", "sco_$", "sco_medio_$", "sco_mesi_pos",
           "con_op", "con_op_giorno", "con_vinte_%", "con_$", "con_medio_$", "con_mesi_pos", "capitale_picco"]
    col = [c for c in col if c in df.columns] + [c for c in df.columns if c not in col]
    log.info("\n" + df[col].to_string(index=False))
    return df


# ---------------------------------------------------------------------------
# 4. il banco di prova completo: 4 periodi indipendenti + la finestra live
# ---------------------------------------------------------------------------

P25 = (("1sem25", (pd.Timestamp("2025-01-01").date(), pd.Timestamp("2025-06-30").date())),
       ("2sem25", (pd.Timestamp("2025-07-01").date(), pd.Timestamp("2025-12-31").date())))
P26 = (("sco26", SCOPERTA), ("con26", CONFERMA), ("live26", LIVE))

VARIANTI_ORDINE = [
    ("oggi (alfabetico intrecciato)", dict(ordine="motore")),
    ("alfabetico in due tempi", dict(ordine="alfabetico")),
    ("alfabetico al contrario", dict(ordine="alfabetico_inverso")),
    ("rotazione del motore (una riga)", dict(ordine="motore_rotazione")),
    ("rotazione in due tempi", dict(ordine="rotazione")),
    ("convinzione alta prima", dict(ordine="convinzione")),
    ("convinzione / nervosismo", dict(ordine="nervosi_no")),
    ("branco prima (settore concorde)", dict(ordine="branco")),
    ("solo accompagnati (filtro)", dict(ordine="branco_solo")),
    ("ORACOLO (bara: sa come andra)", dict(ordine="oracolo")),
    ("DISGRAZIA (bara al rovescio)", dict(ordine="disgrazia")),
] + [(f"casuale seme {s}", dict(ordine="casuale", seme=s)) for s in range(10)]

VARIANTI_POSTI = ([(f"{n} posti x $1.000", dict(n_slot=n)) for n in (6, 8, 10, 12, 15, 20)]
                  + [(f"{n} posti, capitale fermo ($10.000/{n})", dict(n_slot=n, posto=10000.0 / n))
                     for n in (6, 8, 10, 12, 15, 20)])


def taglie(d):
    nervo = d["nervo"]
    with np.errstate(invalid="ignore", divide="ignore"):
        med = np.nanmedian(np.where(np.isfinite(nervo), nervo, np.nan), axis=1, keepdims=True)
        sc = np.clip(med / nervo, 0.5, 2.0)
    sc[~np.isfinite(sc)] = 1.0
    out = [("$1.000 fissi (oggi)", dict()), ("meno soldi ai nervosi", dict(scala=sc.astype(np.float32)))]
    P = np.abs(d["P"])
    for alto, basso, lim in ((1.5, 0.75, 0.45), (2.0, 0.5, 0.45), (1.5, 0.75, 0.60)):
        out.append((f"{alto}x se |pred|>={lim}, {basso}x sotto",
                    dict(scala=np.where(P >= lim, alto, basso).astype(np.float32))))
    return out


def prova(d25, d26, varianti, titolo, nome_file, taglie_per_griglia=None):
    """Ogni variante su tutte e due le griglie: una riga, cinque periodi."""
    righe = []
    for i, (nome, kw) in enumerate(varianti):
        r = {"variante": nome}
        for d, per in ((d25, P25), (d26, P26)):
            k = dict(kw)
            if taglie_per_griglia is not None:          # la scala dipende dalla griglia
                k = dict(taglie(d)[i][1])
            t = simula_posti(d, **k)
            r.update({f"{et}_{a}": v for et, p in per for a, v in riga(t, p, n_giorni(d, p)).items()})
            r[f"picco_{'25' if per is P25 else '26'}"] = round(t.attrs["capitale_picco"])
        righe.append(r)
    df = pd.DataFrame(righe)
    ordine_col = ["variante"] + [f"{et}_{a}" for et, _ in P25 + P26
                                 for a in ("op", "op_giorno", "vinte_%", "$", "medio_$", "mesi_pos")]
    df = df[[c for c in ordine_col if c in df.columns] + [c for c in df.columns if c not in ordine_col]]
    log.info("")
    log.info(f"  === {titolo} ===")
    log.info("\n" + df[["variante"] + [f"{et}_{a}" for et, _ in P25 + P26 for a in ("op", "$")]].to_string(index=False))
    DATI.mkdir(parents=True, exist_ok=True)
    df.to_csv(DATI / nome_file, index=False)
    return df


def appaiato(d25, d26, varianti, nome_file):
    """Differenza giorno per giorno contro oggi: il vantaggio con la sua barra d'errore."""
    righe = []
    for d, per in ((d25, P25), (d26, P26)):
        basi = {n: simula_posti(d, ordine=n) for n in ("motore", "alfabetico")}
        for nome, kw, contro in varianti:
            t = simula_posti(d, **kw)
            for et, p in per:
                giorni = [g for g in d["giorni_borsa"] if p[0] <= g <= p[1]]
                b = fetta(basi[contro], p).groupby("giorno")["pnl"].sum().reindex(giorni).fillna(0.0)
                v = fetta(t, p).groupby("giorno")["pnl"].sum().reindex(giorni).fillna(0.0)
                diff = (v - b).astype(float)
                se = diff.std(ddof=1) / np.sqrt(len(diff))
                righe.append({"periodo": et, "variante": nome, "contro": contro,
                              "base_$": round(b.sum()), "variante_$": round(v.sum()),
                              "diff_$": round(diff.sum()), "t": round(diff.mean() / se, 2) if se else 0.0,
                              "giorni_meglio_%": round((diff > 0).mean() * 100, 1), "giorni": len(diff)})
    df = pd.DataFrame(righe)
    log.info("")
    log.info("  === confronto appaiato giorno per giorno (diff in $) ===")
    log.info("\n" + df.pivot_table(index=["variante", "contro"], columns="periodo", values="diff_$").to_string())
    log.info("  t di Student del vantaggio giornaliero (|t| > 2 = forse vero)")
    log.info("\n" + df.pivot_table(index=["variante", "contro"], columns="periodo", values="t").to_string())
    ind = df[df.periodo != "live26"]
    log.info("  somma sui 4 periodi indipendenti:")
    log.info("\n" + ind.groupby(["variante", "contro"])["diff_$"].agg(
        ["sum", lambda x: f"{int((x > 0).sum())}/4"]).to_string())
    df.to_csv(DATI / nome_file, index=False)
    return df


def scartati(d25, d26, nome_file):
    """I segnali che la coda butta via: erano migliori o peggiori di quelli eseguiti?"""
    righe, per_titolo = [], []
    for d, per in ((d25, P25), (d26, P26)):
        oggi = simula_posti(d, ordine="motore")
        tutti = simula_posti(d, n_slot=999, ordine="alfabetico")
        tutti = tutti.merge(oggi[["ticker", "ts_entrata"]].assign(eseguito=1),
                            on=["ticker", "ts_entrata"], how="left")
        tutti["eseguito"] = tutti["eseguito"].fillna(0).astype(int)
        tutti["g"] = pd.to_datetime(tutti["giorno_entrata"]).dt.date
        for et, p in per:
            s = tutti[(tutti.g >= p[0]) & (tutti.g <= p[1])]
            gg = n_giorni(d, p)
            for eseg, q in s.groupby("eseguito"):
                righe.append({"periodo": et, "stato": "eseguito" if eseg else "scartato",
                              "n": len(q), "al_giorno": round(len(q) / gg, 1),
                              "pnl_$": round(q.pnl.sum(), 1), "medio_$": round(q.pnl.mean(), 4),
                              "vinte_%": round((q.pnl > 0).mean() * 100, 1),
                              "convinzione_media": round(q.pred.abs().mean(), 3)})
        if per is P26:
            q = tutti.groupby("ticker").agg(segnali=("pnl", "size"), eseguiti=("eseguito", "sum"),
                                            pnl_tutti=("pnl", "sum")).reset_index()
            q["quota_eseguita_%"] = (q.eseguiti / q.segnali * 100).round(1)
            q["posizione_alfabeto"] = np.arange(1, len(q) + 1)
            per_titolo = q
    df = pd.DataFrame(righe)
    log.info("")
    log.info("  === segnali eseguiti contro segnali scartati (posti pieni) ===")
    log.info("\n" + df.to_string(index=False))
    log.info(f"  pregiudizio alfabetico 2026: quota eseguita primi 26 titoli "
             f"{per_titolo.head(26)['quota_eseguita_%'].mean():.1f}% · ultimi 51 "
             f"{per_titolo.tail(51)['quota_eseguita_%'].mean():.1f}% · correlazione con la posizione "
             f"{np.corrcoef(per_titolo.posizione_alfabeto, per_titolo['quota_eseguita_%'])[0, 1]:.3f}")
    df.to_csv(DATI / nome_file, index=False)
    per_titolo.to_csv(DATI / "posti_titoli_quota.csv", index=False)
    return df


def branco_mese(d25, d26, nome_file):
    """L'unico appiglio trovato: i segnali accompagnati (stesso settore, stessa direzione)
    rendono piu dei solitari? Mese per mese, su tutti i segnali."""
    pezzi = []
    for d in (d25, d26):
        t = simula_posti(d, n_slot=999, ordine="alfabetico")
        t["nel_settore"] = t.groupby(["riga", "settore"])["pnl"].transform("size")
        conc = t.groupby(["riga", "settore"])["dir"].transform("sum").abs()
        t["gruppo"] = np.where(t.nel_settore == 1, "solitario",
                               np.where(conc == t.nel_settore, "accompagnato", "misto"))
        t["mese"] = pd.to_datetime(t["giorno_entrata"]).dt.strftime("%Y-%m")
        pezzi.append(t)
    t = pd.concat(pezzi, ignore_index=True)
    m = t.pivot_table(index="mese", columns="gruppo", values="pnl", aggfunc="mean").round(3)
    m["n_accompagnati"] = t[t.gruppo == "accompagnato"].groupby("mese").size()
    log.info("")
    log.info("  === guadagno medio per operazione: accompagnati contro solitari, mese per mese ===")
    log.info("\n" + m.to_string())
    log.info(f"  mesi in cui l'accompagnato batte il solitario: "
             f"{int((m['accompagnato'] > m['solitario']).sum())} su {len(m)}")
    m.to_csv(DATI / nome_file)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--costruisci", action="store_true", help="ricalcola le due griglie (2025 e 2026)")
    args = ap.parse_args()
    t0 = time.time()
    log.info("=" * 78)
    log.info("AUTOPSIA formule_atr — POSTI E CODA: quanto costa l'ordine alfabetico e i 10 posti")
    if args.costruisci:
        costruisci(2026, CACHE)
        costruisci(2025, CACHE.with_name(f"{CACHE.stem}_2025.pkl"))
    d26, d25 = carica(2026), carica(2025)
    log.info(f"  soglia {d26['soglia']:.4f} · {len(d26['tickers'])} titoli · "
             f"giorni di borsa: 2025 {len(d25['giorni_borsa'])}, 2026 {len(d26['giorni_borsa'])}")

    scartati(d25, d26, "posti_segnali_scartati.csv")
    prova(d25, d26, VARIANTI_ORDINE, "chi vince il posto (10 posti, $1.000)", "posti_ordine_coda.csv")
    prova(d25, d26, VARIANTI_POSTI, "quanti posti", "posti_numero_posti.csv")
    prova(d25, d26, [("nessun tetto", dict())] + [(f"tetto settore {n}", dict(tetto_settore=n))
                                                  for n in (1, 2, 3, 4)],
          "tetto di posizioni per settore", "posti_tetto_settore.csv")
    prova(d25, d26, taglie(d26), "la taglia della posizione", "posti_taglie.csv", taglie_per_griglia=True)
    appaiato(d25, d26, [("rotazione del motore", dict(ordine="motore_rotazione"), "motore"),
                        ("rotazione in due tempi", dict(ordine="rotazione"), "motore"),
                        ("convinzione", dict(ordine="convinzione"), "motore"),
                        ("branco", dict(ordine="branco"), "motore"),
                        ("branco (isolato)", dict(ordine="branco"), "alfabetico"),
                        ("solo accompagnati", dict(ordine="branco_solo"), "motore"),
                        ("tetto settore 1", dict(tetto_settore=1), "motore"),
                        ("15 posti capitale fermo", dict(n_slot=15, posto=10000 / 15), "motore")],
             "posti_appaiato.csv")
    branco_mese(d25, d26, "posti_branco_mensile.csv")
    log.info(f"  CSV in {DATI} · fatto in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
