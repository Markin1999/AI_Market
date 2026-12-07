"""
Il dataset dei cervelli della tornata `dic26b`: candele **IEX**, le 29 formule di
`gbm_fisso`, le colonne esterne, e il bersaglio a 30 minuti. Costruito una volta e messo
in cache, perché lo leggono tre addestramenti e un pre-vaglio.

Tre scelte che decidono se la misura è onesta, scritte qui perché è qui che si fanno:

1. **Candele IEX, non SIP.** Il banco giudica qualunque griglia su candele IEX
   (`posti.previsioni` legge `DB_IEX`/`DB_IEX_TEST`) e il motore virtuale decide su IEX.
   `gbm_fisso` è allenato su SIP: questa è una differenza vera fra lui e qualunque
   modello allenato qui, e per questo esiste il metro `gbm_iex` (la sua ricetta
   identica, su IEX) che la isola.
2. **I due DB uniti per titolo prima delle formule.** `alpha_features` ha finestre mobili
   di 20-26 candele e usa indicatori già nel DB: leggere `market_iex.duckdb` e
   `market_iex_2026.duckdb` separatamente farebbe ripartire `rel_vol`, `rv20` e `atr_chg`
   da zero il 2 gennaio 2026. Copiato da `iex/training/riallena.py:serie_unita`.
3. **Le stesse àncore di `alpha_predittore.build`**: `STRIDE = 4`, maschera `finite`
   calcolata sulle **29 colonne** (non sulle esterne — vedi sotto), bersaglio scartato se
   non finito. Così il dataset è confrontabile con quello su cui `gbm_fisso` è nato.

**Perché la maschera `finite` NON include le colonne esterne.** La tabella `esterni` parte
dal 2023-12-01: metterle nella maschera butterebbe tutto il 2020-2023 e ridurrebbe il
train a un terzo, cambiando due variabili insieme. LightGBM un NaN lo manda da un lato
dell'albero e basta — nativamente, senza imputazione. Quindi le colonne esterne entrano
con i loro NaN, e quanto questo handicap costi è una cosa che si misura, non si nasconde.
Lo stesso vale, e conta di più, sulla **griglia**: la previsione deve esistere nelle
stesse celle di `gbm_fisso`, o la differenza misurata sarebbe «ha operato dove l'altro
non poteva».

    python training/decisione/evoluzione/cervello/dataset.py            # costruisce la cache
    python training/decisione/evoluzione/cervello/dataset.py --tickers 5
"""
import os
import sys
import time
import pickle
import logging
import argparse
import tempfile
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")       # torch + LightGBM nello stesso processo
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

QUI = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[4]
for p in (str(ROOT), str(QUI)):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np
import pandas as pd
import duckdb

import esterni
import trasversali
import fisso

STRIDE = 4           # come alpha_predittore.STRIDE: le stesse àncore di gbm_fisso
H = 2                 # 2 candele = 30 minuti, lo sweet spot già misurato
TAGLIO = "2025-06-30"      # training/config.TRAIN_END: fine addestramento
FINE_VAL = "2025-12-31"    # training/config.VAL_END: 2sem25 = la validazione

CACHE = Path(os.environ.get("CACHE_CERVELLO",
                            Path(tempfile.gettempdir()) / "cervello_dic26b_dataset.pkl"))

log = logging.getLogger("cervello.dataset")


def _serie_unita(conn_tr, conn_te, ticker):
    from training.data.windows import load_clean_series
    parti = [load_clean_series(conn_tr, ticker)]
    if conn_te is not None:
        parti.append(load_clean_series(conn_te, ticker))
    df = pd.concat(parti, ignore_index=True)
    return df.drop_duplicates(subset="ts").sort_values("ts").reset_index(drop=True)


def colonne_base():
    """Le 29 del pickle in produzione, nel suo ordine. Si leggono dal file, non si
    riscrivono a mano: l'ordine delle colonne è parte del modello."""
    with open(ROOT / "models" / "predittore_gbm_15m_h2.pkl", "rb") as fh:
        return list(pickle.load(fh)["names"])


def _rendimenti_trasversali(conn_tr, conn_te, tickers):
    """Prima passata: `ret_1` e `ret_4` di ogni titolo, indicizzati per `ts`.

    Serve una passata a parte perché la sezione trasversale di una candela ha bisogno di
    TUTTI i titoli, e le àncore a `STRIDE = 4` di due titoli non cadono sugli stessi `ts`
    (ogni titolo ha la sua lunghezza): la sezione va costruita sulle serie piene, prima
    del campionamento. Costa una rilettura del DB (~7 s): gli indicatori sono già scritti
    nel DB, quindi leggere è quasi gratis.
    """
    fuori = {}
    for tk in tickers:
        df = _serie_unita(conn_tr, conn_te, tk)
        if len(df) < 60 + H:
            continue
        ts = pd.to_datetime(df["ts"])
        c = df["close"]
        fuori[tk] = pd.DataFrame({"ret_1": c.pct_change(1).to_numpy(np.float32),
                                  "ret_4": c.pct_change(4).to_numpy(np.float32)},
                                 index=ts)
        fuori[tk] = fuori[tk][~fuori[tk].index.duplicated()]
    return fuori


def costruisci(limite=None, cache=CACHE, con_esterni=True, con_trasversali=True,
               con_fisso=True):
    """Tutte le candele IEX dei 77 titoli → 29 formule + colonne nuove + bersaglio.

    Ritorna un dizionario con `X` (float32, 29+K colonne), `y_pct` (rendimento % a 30
    min), `atr_pct`, `ts`, `ticker`, `split` e i nomi delle colonne.
    """
    from iex.config_iex import DB_IEX, DB_IEX_TEST
    from training.predittore.formule.alpha_predittore import alpha_features
    from shared.config.settings import TICKER_TO_SECTOR

    base = colonne_base()
    tab = esterni.tabella([DB_IEX, DB_IEX_TEST]) if con_esterni else None
    cols_est = esterni.nomi_colonne() if con_esterni else []
    cols_tra = trasversali.nomi_colonne() if con_trasversali else []
    cols_fis = fisso.nomi_colonne() if con_fisso else []
    if tab is not None:
        log.info(f"  tabella esterni: {len(tab):,} righe · {tab['ts'].min()} → {tab['ts'].max()} "
                 f"· {len(cols_est)} colonne")

    conn_tr = duckdb.connect(str(DB_IEX), read_only=True)
    conn_te = duckdb.connect(str(DB_IEX_TEST), read_only=True)
    tickers = [r[0] for r in conn_tr.execute(
        "SELECT DISTINCT ticker FROM candles ORDER BY ticker").fetchall()]
    if limite:
        tickers = tickers[:limite]

    t0 = time.time()
    ret_tk, mercato, settori = None, None, None
    if con_trasversali:
        ret_tk = _rendimenti_trasversali(conn_tr, conn_te, tickers)
        mercato, settori = trasversali.tabelle(ret_tk, TICKER_TO_SECTOR)
        log.info(f"  sezione trasversale: {len(mercato):,} candele · {len(settori)} settori · "
                 f"{mercato['mkt_ret_1'].notna().mean() * 100:.1f}% con almeno "
                 f"{trasversali.MIN_TITOLI} titoli ({time.time() - t0:.0f}s)")

    Xl, Yl, Al, Tl, Kl = [], [], [], [], []
    for i, tk in enumerate(tickers, 1):
        df = _serie_unita(conn_tr, conn_te, tk)
        n = len(df)
        if n < 60 + H:
            continue
        fe = alpha_features(df)[base]
        F = fe.to_numpy(np.float32)
        finite = np.isfinite(F).all(axis=1)          # SOLO le 29: vedi il docstring
        if tab is not None:
            E = esterni.aggancia(df, tab)[cols_est].to_numpy(np.float32)
            F = np.concatenate([F, E], axis=1)
        if con_trasversali:
            T = trasversali.aggancia(df, ret_tk[tk], mercato, settori,
                                     TICKER_TO_SECTOR[tk]).to_numpy(np.float32)
            F = np.concatenate([F, T], axis=1)
        if con_fisso:
            pf = fisso.previsione(fe.to_numpy(np.float32), base, finite)
            F = np.concatenate([F, pf[:, None]], axis=1)
        close = df["close"].to_numpy(np.float64)
        fwd = np.full(n, np.nan)
        fwd[:n - H] = close[H:] / close[:n - H] - 1.0
        ancore = np.arange(0, n, STRIDE)
        tieni = finite[ancore] & np.isfinite(fwd[ancore])
        a = ancore[tieni]
        Xl.append(F[a])
        Yl.append((fwd[a] * 100.0).astype(np.float32))
        Al.append(F[a, base.index("atr_pct")])
        Tl.append(pd.to_datetime(df["ts"]).values.astype("datetime64[ns]")[a])
        Kl.append(np.full(len(a), tk))
        if i % 20 == 0 or i == len(tickers):
            log.info(f"  ...{tk} ({i}/{len(tickers)}) · {time.time() - t0:.0f}s")
    conn_tr.close(); conn_te.close()

    X = np.concatenate(Xl)
    ts = np.concatenate(Tl)
    giorno = pd.DatetimeIndex(ts).strftime("%Y-%m-%d").to_numpy()
    split = np.where(giorno <= TAGLIO, "train", np.where(giorno <= FINE_VAL, "val", "test"))
    # i minuti di New York: servono a sapere quali candele il motore può DAVVERO aprire.
    # Il DB IEX contiene anche il pre e il post mercato (la prima candela è alle 7:00 di
    # New York), e quelle candele non diventeranno mai un'operazione.
    from iex.config_iex import FUSO
    ny = pd.DatetimeIndex(ts).tz_localize("UTC").tz_convert(FUSO)
    minuti = np.asarray(ny.hour * 60 + ny.minute, dtype=np.int32)
    dato = {
        "X": X, "y_pct": np.concatenate(Yl), "atr_pct": np.concatenate(Al).astype(np.float32),
        "ts": ts, "ticker": np.concatenate(Kl), "split": split, "giorno": giorno,
        "minuti_ny": minuti,
        "cols": base + cols_est + cols_tra + cols_fis, "cols_base": base,
        "cols_esterni": cols_est, "cols_trasversali": cols_tra, "cols_fisso": cols_fis,
        "taglio": TAGLIO, "fine_val": FINE_VAL, "stride": STRIDE, "horizon": H,
        "feed": "iex", "db": [DB_IEX.name, DB_IEX_TEST.name],
    }
    if cache is not None:
        cache.parent.mkdir(parents=True, exist_ok=True)
        with open(cache, "wb") as fh:
            pickle.dump(dato, fh, protocol=4)
        log.info(f"  cache scritta in {cache} ({cache.stat().st_size / 1e6:.0f} MB)")
    return dato


def carica(cache=CACHE, limite=None):
    cache = Path(cache)
    if cache.exists():
        with open(cache, "rb") as fh:
            return pickle.load(fh)
    return costruisci(limite, cache)


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s",
                        datefmt="%H:%M:%S", force=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", type=int, default=None)
    ap.add_argument("--cache", default=str(CACHE))
    args = ap.parse_args()
    t0 = time.time()
    d = costruisci(args.tickers, Path(args.cache))
    log.info(f"{len(d['X']):,} campioni · {d['X'].shape[1]} colonne "
             f"({len(d['cols_base'])} base + {len(d['cols_esterni'])} esterne + "
             f"{len(d['cols_trasversali'])} trasversali + {len(d.get('cols_fisso', []))} p_fisso)")
    for s in ("train", "val", "test"):
        m = d["split"] == s
        if m.any():
            log.info(f"  {s}: {m.sum():,} campioni · {d['giorno'][m].min()} → {d['giorno'][m].max()}")
    tr = d["split"] == "train"
    for etichetta, gruppo in (("esterne", d["cols_esterni"]),
                              ("trasversali", d["cols_trasversali"]),
                              ("p_fisso", d.get("cols_fisso", []))):
        if not gruppo:
            continue
        i = [d["cols"].index(c) for c in gruppo]
        ok = np.isfinite(d["X"][:, i]).all(axis=1)
        log.info(f"  campioni con TUTTE le colonne {etichetta} finite: {ok.sum():,} "
                 f"({ok.mean() * 100:.1f}%) · nel train {ok[tr].mean() * 100:.1f}%")
    log.info(f"fatto in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
