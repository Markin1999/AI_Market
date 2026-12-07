"""
La `P` di un cervello della tornata `dic26b` sulla griglia del banco — la copia di
`posti.previsioni` che sa anche le colonne NUOVE.

**Perché esiste questo file e non una modifica a `posti.py`.** `posti.previsioni` costruisce
la riga di formule come `alpha_features(df) + extra_features(df)` ristretta a `ck["cols"]`,
dove `df` sono le candele di **quel** titolo: una colonna che viene da TLT, o dalla sezione
trasversale dei 77, non è in quelle due funzioni e fa `KeyError`. E `posti.py` non si
tocca — è il simulatore validato al 99,8%, lo leggono gli altri pezzi della tornata, e
`costruisci` non si ricompila per un esperimento.

**La condizione non negoziabile, e il motivo.** Si ricalcola **solo `P`**: prezzi, `ultima`,
`apre`, `idx_ns`, `righe_giro`, `data_ny`, `giorni_borsa` restano **gli stessi oggetti**
della `d` passata. La griglia del 2026 **cresce** a ogni aggiornamento del DB (5.148 →
6.058 giri nel pomeriggio del 5/12/2026): due griglie costruite in momenti diversi non
coprono gli stessi giorni, e un confronto appaiato fra loro diventa muto senza che nessuno
se ne accorga. Tenendo gli oggetti di `d`, l'appaiamento è garantito per costruzione e non
per disciplina di chi lancia.

Tre cose copiate riga per riga dal percorso canonico, perché cambiarne una renderebbe il
confronto disonesto:

1. **lo stesso DB per anno**: `DB_IEX_TEST` per il 2026 (tutto, nessun taglio),
   `DB_IEX` con 20 giorni di riscaldamento per il 2025;
2. **lo stesso pivot**: `ffill=False` (la previsione non si riporta in avanti qui — ci
   pensa `ultima` dentro il motore) e colonne nell'ordine di `d["tickers"]`;
3. **la stessa maschera di finitezza: le 29 colonne base.** Il modello guarda anche le
   colonne nuove, ma ha una previsione **nelle stesse celle** in cui `gbm_fisso` ce l'ha.
   Senza questo, la differenza misurata sarebbe «ha operato dove l'altro non poteva». È
   la ragione n°1 che `posti.py` scrive per la vista senza modello, e vale identica qui.

La convenzione della previsione è quella del banco: **segno = direzione, |valore| =
convinzione**. Per il classificatore di segno è `p(sale) − 0,5`.
"""
import os
import sys
import time
import pickle
import logging
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")       # PRIMA di torch: altrimenti SIGSEGV
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

QUI = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[4]
for p in (str(ROOT), str(QUI), str(ROOT / "training" / "decisione" / "autopsia")):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np
import pandas as pd
import duckdb

import esterni
import trasversali
import fisso

log = logging.getLogger("cervello.griglia")


def carica_cervello(percorso):
    """Il pickle di un cervello `dic26b`: `(stima, ck)`.

    `stima(X, finite)` prende la matrice delle colonne nell'ordine di `ck["names"]` e la
    maschera delle righe con le 29 base finite, e ridà il vettore delle previsioni.
    **Nessuna normalizzazione**: un albero taglia su soglie dei valori grezzi, quindi è
    invariante a qualunque trasformazione monotòna della scala — la stessa cosa che fa
    `posti._stimatore_pkl` e il motore vero.

    Si stima **solo sulle righe finite**, come il motore vero: LightGBM un NaN lo digerisce
    e risponde un numero, e quel numero sarebbe un segnale che dal vivo non esiste. Le
    colonne NUOVE possono invece essere NaN dentro le righe finite — è di proposito, ed è
    la ragione per cui `finite` guarda solo le 29 base.
    """
    with open(percorso, "rb") as fh:
        ck = pickle.load(fh)
    modello = ck["model"]
    segno = ck.get("bersaglio") == "segno"
    boost = bool(ck.get("boost_su_gbm_fisso"))

    def stima(X, finite, p0=None):
        pred = np.full(len(X), np.nan, dtype=np.float32)
        if finite.any():
            if segno:
                pred[finite] = (modello.predict_proba(X[finite])[:, 1] - 0.5).astype(np.float32)
            else:
                pred[finite] = np.asarray(modello.predict(X[finite]), dtype=np.float32)
                # con `init_score` la `predict` di LightGBM non rimette dentro il punto di
                # partenza: la previsione del cervello è `p_fisso + correzione`
                if boost:
                    if p0 is None:
                        raise SystemExit("questo cervello è boostato su gbm_fisso: serve p_fisso")
                    pred[finite] = pred[finite] + p0[finite]
        return pred
    return stima, ck


def previsioni(d, percorso, anno):
    """La `P` del cervello `percorso` sulla griglia `d`, cella per cella allineata.

    Ritorna `(P, ck)`. La **soglia non si decide qui**: `ck["soglia_5"]` è il 5% di quel
    modello sulla SUA validazione, e fra modelli le soglie non sono confrontabili. Sceglie
    chi chiama.
    """
    from iex.config_iex import DB_IEX, DB_IEX_TEST
    # ricette.py riconfigura il logging al momento dell'import (basicConfig force=True) e
    # porterebbe via i gestori di chi ci ha chiamato: si salvano e si rimettono
    import logging as _lg
    _gestori, _livello = list(_lg.root.handlers), _lg.root.level
    try:
        from training.data.windows import load_clean_series
        from training.predittore.formule.alpha_predittore import alpha_features
    finally:
        _lg.root.handlers, _lg.root.level = _gestori, _livello
    from shared.config.settings import TICKER_TO_SECTOR

    stima, ck = carica_cervello(percorso)
    cols = list(ck["names"])
    with open(ROOT / "models" / "predittore_gbm_15m_h2.pkl", "rb") as fh:
        base = list(pickle.load(fh)["names"])        # le 29: la maschera di gbm_fisso
    cols_est = [c for c in cols if c in esterni.nomi_colonne()]
    cols_tra = [c for c in cols if c in trasversali.nomi_colonne()]
    cols_fis = [c for c in cols if c in fisso.nomi_colonne()]
    mancano = [c for c in cols if c not in base + cols_est + cols_tra + cols_fis]
    if mancano:
        raise SystemExit(f"colonne che questo file non sa calcolare: {mancano}")

    db = DB_IEX_TEST if anno == 2026 else DB_IEX
    dal, al = ((None, None) if anno == 2026
               else (pd.Timestamp(f"{anno}-01-01"), pd.Timestamp(f"{anno}-12-31 23:59")))

    t0 = time.time()
    conn = duckdb.connect(str(db), read_only=True)
    tickers = [r[0] for r in conn.execute(
        "SELECT DISTINCT ticker FROM candles ORDER BY ticker").fetchall()]

    def serie(tk):
        df = load_clean_series(conn, tk)
        if dal is not None:                   # 20 giorni di riscaldamento per le formule
            df = df[(df["ts"] >= dal - pd.Timedelta(days=20)) & (df["ts"] <= al)]
        return df.reset_index(drop=True)

    tab_est = esterni.tabella([db]) if cols_est else None
    mercato = settori = None
    if cols_tra:
        ret_tk = {}
        for tk in tickers:
            df = serie(tk)
            if len(df) < 200:
                continue
            ts = pd.to_datetime(df["ts"])
            c = df["close"]
            r = pd.DataFrame({"ret_1": c.pct_change(1).to_numpy(np.float32),
                              "ret_4": c.pct_change(4).to_numpy(np.float32)}, index=ts)
            ret_tk[tk] = r[~r.index.duplicated()]
        mercato, settori = trasversali.tabelle(ret_tk, TICKER_TO_SECTOR)
        log.info(f"  sezione trasversale {anno}: {len(mercato):,} candele · "
                 f"{mercato['mkt_ret_1'].notna().mean() * 100:.1f}% con almeno "
                 f"{trasversali.MIN_TITOLI} titoli")

    pezzi = []
    for i, tk in enumerate(tickers, 1):
        df = serie(tk)
        if len(df) < 200:
            continue
        fe = alpha_features(df)
        pezzo = {c: fe[c].to_numpy(np.float32) for c in base}
        if cols_est:
            E = esterni.aggancia(df, tab_est)
            for c in cols_est:
                pezzo[c] = E[c].to_numpy(np.float32)
        if cols_tra:
            T = trasversali.aggancia(df, ret_tk[tk], mercato, settori, TICKER_TO_SECTOR[tk])
            for c in cols_tra:
                pezzo[c] = T[c].to_numpy(np.float32)
        Xb = np.column_stack([pezzo[c] for c in base]).astype(np.float32)
        finite = np.isfinite(Xb).all(axis=1)
        p0 = (fisso.previsione(Xb, base, finite)
              if (cols_fis or ck.get("boost_su_gbm_fisso")) else None)
        if cols_fis:
            pezzo[fisso.COLONNA] = p0
        X = np.column_stack([pezzo[c] for c in cols]).astype(np.float32)
        pred = np.asarray(stima(X, finite, p0), dtype=np.float32).reshape(-1)
        pred[~finite] = np.nan
        pezzi.append(pd.DataFrame({"ticker": tk, "ts": df["ts"], "pred": pred}))
        if i % 20 == 0 or i == len(tickers):
            log.info(f"  ...{tk} ({i}/{len(tickers)})")
    conn.close()
    lungo = pd.concat(pezzi, ignore_index=True)

    idx = pd.to_datetime(d["idx_ns"])
    largo = (lungo.pivot(index="ts", columns="ticker", values="pred")
             .reindex(idx).reindex(columns=d["tickers"]))
    assenti = [t for t in d["tickers"] if t not in set(lungo["ticker"].unique())]
    if assenti:
        log.info(f"  ⚠️ {len(assenti)} titoli della griglia senza previsione: {', '.join(assenti)}")
    P = largo.to_numpy(np.float32)
    fin = np.isfinite(P)
    # un pickle senza `soglia_5` (i tre GBM di produzione non ce l'hanno) la prende dallo
    # sweep del filtro, con la stessa funzione del percorso canonico: così il controllo
    # contro `esperti.soglia_migliore` lo fa lo stesso codice del banco e non una copia.
    if "soglia_5" not in ck:
        import posti
        ck["soglia_5"] = posti.soglia_al_5(Path(percorso))
    log.info(f"  previsioni di {Path(percorso).name} su {anno}: {len(pezzi)} titoli · "
             f"{int(fin.sum()):,} celle con previsione · soglia_5 (sua validazione) "
             f"{float(ck['soglia_5']):.5f} · {time.time() - t0:.0f}s")
    return P, ck
