"""
Passo 2 del mondo IEX — la scala delle ricette del laboratorio, rifatta sulle candele IEX.

Stesso metodo di training/predittore/formule/laboratorio/ricette.py (da cui importa
`train`, `predict`, `giudica`, `extra_features`: qui si riscrive solo la lettura dei dati),
ma i dati vengono da market_iex.duckdb e si ferma al 31/12/2025 — il 2026 è l'esame e vive
in un altro DB.

  V0 ricetta originale (controllo)      V3 +bersaglio residuo di mercato
  V1 +igiene (early-stop, wd, seme)     V4 +àncore intraday
  V2 +bersaglio in unità ATR            V5 +media di 5 semi (sul migliore)
  V6 la ricetta ATR SENZA le formule sul volume — sui prezzi IEX e SIP coincidono
     (1,9 punti base), è il volume a essere diverso: questo gradino dice se il modello
     regge senza guardarlo

Salva in models/iex/ (con dentro le soglie di selettività, calcolate sulla validazione
contando SOLO le candele in cui il motore può aprire, 9:15–15:00 di New York):
  predittore_formule_atr_iex_15m_h2.pt
  predittore_formule_atr_iex_novol_15m_h2.pt

    python iex/training/ricette_iex.py --tickers 10    # prova rapida
    python iex/training/ricette_iex.py --salva         # giro completo, salva i modelli
"""
import sys
import time
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import duckdb
import torch

# prima ricette.py (configura il logging al suo import), poi il nostro logger
from training.predittore.formule.laboratorio.ricette import (
    extra_features, train, predict, giudica, H, STRIDE, SEMI, HIDDEN, EXTRA_COLS)
from iex.config_iex import (DB_IEX, MODELS_IEX, TRAIN_END, VAL_END, FUSO,
                            PRIMA_CANDELA_SEGNALE, ULTIMA_CANDELA_SEGNALE, logger)

log = logger("iex_ricette", "iex_ricette.log")

from training.data.windows import load_clean_series
from training.predittore.formule.alpha_predittore import alpha_features, get_device

# formule che guardano il volume: su IEX vedono il 5% degli scambi veri
COLONNE_VOLUME = ("rel_vol", "dollar_vol_log", "cmf", "mfi", "dist_vwap")
SELETTIVITA = (10.0, 5.0, 2.0, 1.0)


def _split_of(ts):
    d = str(ts)[:10]
    return "train" if d <= TRAIN_END else ("val" if d <= VAL_END else "test")


def costruisci(limite=None):
    """Tutte le candele IEX → formule, bersagli, split e orario (per le soglie).
    Stessa struttura di ricette.build(), ma sul DB IEX e con i timestamp in uscita."""
    conn = duckdb.connect(str(DB_IEX), read_only=True)
    tickers = [r[0] for r in conn.execute("SELECT DISTINCT ticker FROM candles ORDER BY ticker").fetchall()]
    if limite:
        tickers = tickers[:limite]
    Xl, Yl, Al, Tl, Sl = [], [], [], [], []
    somma_mkt, conta_mkt = {}, {}
    for i, t in enumerate(tickers, 1):
        df = load_clean_series(conn, t)
        n = len(df)
        if n < 60 + H:
            continue
        fe = pd.concat([alpha_features(df), extra_features(df)], axis=1)
        F = fe.to_numpy(np.float32)
        finite = np.isfinite(F).all(axis=1)
        close = df["close"].to_numpy(np.float64)
        ts = pd.to_datetime(df["ts"]).values.astype("datetime64[ns]")
        fwd = np.full(n, np.nan)
        fwd[:n - H] = close[H:] / close[:n - H] - 1.0
        ok = np.isfinite(fwd)
        for tt, r in zip(ts[ok], fwd[ok]):            # media di mercato per candela
            somma_mkt[tt] = somma_mkt.get(tt, 0.0) + r
            conta_mkt[tt] = conta_mkt.get(tt, 0) + 1
        ancore = np.arange(0, n, STRIDE)
        tieni = finite[ancore] & np.isfinite(fwd[ancore])
        a = ancore[tieni]
        Xl.append(F[a]); Yl.append(fwd[a] * 100.0)
        Al.append(F[a, fe.columns.get_loc("atr_pct")])
        Tl.append(ts[a]); Sl.append(np.array([_split_of(pd.Timestamp(x)) for x in ts[a]]))
        if i % 10 == 0 or i == len(tickers):
            log.info(f"  ...{t} ({i}/{len(tickers)})")
    conn.close()
    X = np.concatenate(Xl); y = np.concatenate(Yl).astype(np.float32)
    atrp = np.concatenate(Al).astype(np.float32)
    T = np.concatenate(Tl); S = np.concatenate(Sl)
    mkt = (np.array([somma_mkt[t] / conta_mkt[t] for t in T]) * 100.0).astype(np.float32)
    return X, y, atrp, S, mkt, T, fe.columns.tolist()


def soglie_orario_borsa(pv, T_val, dentro_orario):
    """Soglia per ogni livello di selettività, contata solo sulle candele in cui il
    motore può aprire (9:15–15:00 di New York): è lì che la soglia verrà usata davvero."""
    p = np.abs(pv[dentro_orario])
    return {str(s): float(np.quantile(p, 1 - s / 100)) for s in SELETTIVITA}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", type=int, default=None, help="limita a N titoli (prova rapida)")
    ap.add_argument("--salva", action="store_true", help="salva i modelli ufficiali in models/iex/")
    args = ap.parse_args()
    dev = get_device()
    t0 = time.time()

    log.info("=" * 74)
    log.info(f"=== LABORATORIO IEX — scala delle ricette (h{H} = 30 min) — device {dev} ===")
    X, y, atrp, S, mkt, T, cols = costruisci(args.tickers)
    base_cols = [c for c in cols if c not in EXTRA_COLS]
    novol_cols = [c for c in base_cols if c not in COLONNE_VOLUME]
    i_base = [cols.index(c) for c in base_cols]
    i_novol = [cols.index(c) for c in novol_cols]
    tr, va, te = S == "train", S == "val", S == "test"
    log.info(f"  {len(X):,} campioni · {len(cols)} formule · train {tr.sum():,} · "
             f"val {va.sum():,} · test {te.sum():,} (il test qui è vuoto: il 2026 è in un altro DB) "
             f"({time.time() - t0:.0f}s)")

    ny = pd.DatetimeIndex(T).tz_localize("UTC").tz_convert(FUSO)
    minuti = np.asarray(ny.hour * 60 + ny.minute)
    in_orario = (minuti >= PRIMA_CANDELA_SEGNALE) & (minuti <= ULTIMA_CANDELA_SEGNALE)
    log.info(f"  candele nell'orario in cui il motore apre: {in_orario.mean() * 100:.1f}%")

    y_atr = (y / (atrp * 100.0 + 1e-6)).astype(np.float32)
    y_res = ((y - mkt) / (atrp * 100.0 + 1e-6)).astype(np.float32)

    def norm(idx):
        mu = X[tr][:, idx].mean(0); sd = X[tr][:, idx].std(0) + 1e-8
        return ((X[:, idx] - mu) / sd).astype(np.float32), mu, sd

    Xb, mu_b, sd_b = norm(i_base)
    Xf, mu_f, sd_f = norm(list(range(len(cols))))
    Xn, mu_n, sd_n = norm(i_novol)

    # Giudizio della scala: niente 2026 qui dentro (è l'esame, sta in un altro DB), quindi
    # ogni gradino si legge sulla VALIDAZIONE, con la soglia presa sulla prima metà di essa
    # per non barare: taglio a metà validazione, soglia sulla prima, giudizio sulla seconda.
    idx_val = np.flatnonzero(va)
    meta = np.median(T[va].astype("int64"))
    v1 = idx_val[T[va].astype("int64") <= meta]
    v2 = idx_val[T[va].astype("int64") > meta]
    m1 = np.zeros(len(X), bool); m1[v1] = True
    m2 = np.zeros(len(X), bool); m2[v2] = True

    scala = [
        ("V0 ricetta originale", Xb, y,     False, 0.0),
        ("V1 +igiene",           Xb, y,     True,  1e-4),
        ("V2 +bersaglio ATR",    Xb, y_atr, True,  1e-4),
        ("V3 +residuo mercato",  Xb, y_res, True,  1e-4),
        ("V4 +ancore intraday",  Xf, y_res, True,  1e-4),
        ("V6 ATR senza volume",  Xn, y_atr, True,  1e-4),
    ]
    log.info(f"  {'variante':<22} {'acc@tutto':>9} | @5%: preciso, edge %/trade | @2%: preciso, edge")
    for nome, Xs, yt, early, wd in scala:
        head = train(Xs, yt, tr, m1, y[m1], dev, seed=0, early=early, wd=wd)
        p1, p2 = predict(head, Xs, m1, dev), predict(head, Xs, m2, dev)
        acc_all = (np.sign(p2) == np.sign(y[m2])).mean() * 100
        a5, e5, n5, _ = giudica(p1, p2, y[m2], 5.0)
        a2, e2, _, _ = giudica(p1, p2, y[m2], 2.0)
        log.info(f"  {nome:<22} {acc_all:8.2f}% | {a5:5.1f}%  {e5:+.4f}%  ({n5:,}) | {a2:5.1f}%  {e2:+.4f}%")

    def ensemble(Xs, yt, mu, sd, use_cols, etichetta, out_name):
        heads, PV = [], []
        for s in range(SEMI):
            h = train(Xs, yt, tr, va, y[va], dev, seed=s)
            heads.append(h); PV.append(predict(h, Xs, va, dev))
        pv = np.mean(PV, 0)
        soglie = soglie_orario_borsa(pv, T[va], in_orario[va])
        acc = (np.sign(pv) == np.sign(y[va])).mean() * 100
        log.info(f"  {etichetta:<22} (5 semi) acc su validazione {acc:.2f}% · soglie {({k: round(v,4) for k,v in soglie.items()})}")
        if args.salva:
            MODELS_IEX.mkdir(parents=True, exist_ok=True)
            out = MODELS_IEX / out_name
            torch.save({"state_dicts": [h.state_dict() for h in heads], "hidden": HIDDEN,
                        "mu": mu, "sd": sd, "cols": use_cols, "horizon": H, "timeframe": "15m",
                        "feed": "iex", "soglie": soglie, "soglia_5": soglie["5.0"]}, out)
            log.info(f"  ✓ salvato {out.relative_to(Path(__file__).resolve().parents[2])}")

    log.info(f"  — medie di {SEMI} semi —")
    ensemble(Xb, y_atr, mu_b, sd_b, base_cols, "V5 ATR", "predittore_formule_atr_iex_15m_h2.pt")
    ensemble(Xn, y_atr, mu_n, sd_n, novol_cols, "V6 ATR senza volume",
             "predittore_formule_atr_iex_novol_15m_h2.pt")
    log.info(f"=== Fine ({time.time() - t0:.0f}s) ===")


if __name__ == "__main__":
    main()
