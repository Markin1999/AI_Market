"""
Passo 3 del mondo IEX — il filtro di confidenza: quanto deve essere convinto il modello
prima di agire, e quanto rende davvero quella scelta.

Due tempi, per non barare:
  SCELTA  sulla validazione (lug–dic 2025, DB di addestramento): per ogni livello di
          selettività (10%, 5%, 2%, 1% — soglie già dentro il .pt, calcolate solo sulle
          candele in cui il motore può aprire) si rigioca il conto virtuale e si guarda
          quale rende di più.
  ESAME   sul 2026 (DB separato, mai visto): si riportano tutti i livelli, ma la scelta
          era già fatta.

Il conto è simulato con le regole vere di operativo/virtuale/motore_virtuale.py, riusando
il simulatore già validato contro il conto vero di Hetzner (99,8% delle operazioni
ritrovate): $1.000 fissi, max 10 posizioni, una per titolo, titoli in ordine alfabetico,
verdetto dall'ultima candela disponibile, entrata e uscita all'ultimo prezzo scambiato al
giro, uscita a 30 min. Guadagno LORDO (i conti virtuali non modellano commissioni);
accanto, la versione con lo stop informativo a −$6.

    python iex/training/filtro_confidenza_iex.py
    python iex/training/filtro_confidenza_iex.py --modello novol
"""
import sys
import json
import time
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "training" / "decisione" / "settori_schema"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "training" / "decisione" / "confronto_feed"))

import numpy as np
import pandas as pd
import duckdb
import torch

from confronto import griglie, simula, N_SLOT, POSTO   # il simulatore del motore, già validato
from iex.config_iex import (DB_IEX, DB_IEX_TEST, MODELS_IEX, DECISIONE_IEX, DATI_IEX, FUSO,
                            PRIMA_CANDELA_SEGNALE, ULTIMA_CANDELA_SEGNALE, APERTURA_REGOLARE, logger)

log = logger("iex_filtro", "iex_filtro.log")

from training.data.windows import load_clean_series
from training.predittore.testa import Testa
from training.predittore.formule.alpha_predittore import alpha_features, get_device

MODELLI = {
    "atr": "predittore_formule_atr_iex_15m_h2.pt",
    "novol": "predittore_formule_atr_iex_novol_15m_h2.pt",
    # il modello SIP oggi in produzione, provato sulle stesse candele IEX: è il metro di
    # paragone (con la SUA soglia, quella calcolata su tutte le ore)
    "sip_attuale": "../predittore_formule_atr_15m_h2.pt",
}
ULTIMA_CANDELA_GIRO = 15 * 60 + 30     # ultimo giro a mercato aperto: chiude soltanto
PERIODI = {"validazione (scelta)": (DB_IEX, "2025-07-01", "2025-12-31"),
           "2026 (esame)": (DB_IEX_TEST, "2026-01-01", None)}


def carica(nome, dev):
    ck = torch.load((MODELS_IEX / MODELLI[nome]).resolve(), map_location=dev, weights_only=False)
    if "soglie" not in ck:                       # il modello SIP porta solo soglia_5 e soglia_2
        ck["soglie"] = {"5.0": float(ck["soglia_5"]), "2.0": float(ck["soglia_2"])}
    heads = []
    for sd_ in ck["state_dicts"]:
        h = Testa(len(ck["cols"]), ck["hidden"]).to(dev)
        h.load_state_dict(sd_); h.eval()
        heads.append(h)
    return heads, ck


def previsioni(db, dal, al, heads, ck, dev):
    """Un DataFrame lungo (titolo × candela) con prezzi e verdetto del modello, dagli
    indicatori già salvati nel DB (niente ricalcolo: le candele IEX sono le stesse)."""
    conn = duckdb.connect(str(db), read_only=True)
    tickers = [r[0] for r in conn.execute("SELECT DISTINCT ticker FROM candles ORDER BY ticker").fetchall()]
    parti, grezze = [], []
    inizio_calcolo = str((pd.Timestamp(dal) - pd.Timedelta(days=20)).date())   # scaldare le formule
    for tk in tickers:
        df = load_clean_series(conn, tk)
        df = df[df["ts"] >= pd.Timestamp(inizio_calcolo)]
        if al:
            df = df[df["ts"] <= pd.Timestamp(al) + pd.Timedelta(days=1)]
        df = df.reset_index(drop=True)
        if len(df) < 100:
            continue
        feat = alpha_features(df)[ck["cols"]].to_numpy(np.float32)
        finite = np.isfinite(feat).all(axis=1)
        Xn = np.zeros_like(feat)
        Xn[finite] = (feat[finite] - ck["mu"]) / ck["sd"]
        with torch.no_grad():
            xb = torch.from_numpy(Xn).to(dev)
            pred = np.mean([h(xb).cpu().numpy() for h in heads], axis=0)
        pred[~finite] = np.nan
        tieni = (df["ts"] >= pd.Timestamp(dal)).to_numpy()
        parti.append(pd.DataFrame({"ticker": tk, "ts": df["ts"], "open": df["open"], "high": df["high"],
                                   "low": df["low"], "close": df["close"], "pred": pred})[tieni])
        # load_clean_series non porta la colonna `ticker`: la si rimette qui
        grezze.append(pd.DataFrame({"ticker": tk, "ts": df["ts"][tieni], "volume": df["volume"][tieni]}))
    conn.close()
    return pd.concat(parti, ignore_index=True), pd.concat(grezze, ignore_index=True)


def banco(db, dal, al, heads, ck, dev):
    """Prepara tutto quello che serve al simulatore per un periodo."""
    lungo, candele = previsioni(db, dal, al, heads, ck, dev)
    idx = pd.date_range(lungo["ts"].min().floor("D"), lungo["ts"].max().ceil("D"),
                        freq="15min", inclusive="left")
    f = griglie(candele, lungo, idx)
    ny = idx.tz_localize("UTC").tz_convert(FUSO)
    data_ny = np.array(ny.date)
    minuti = np.asarray(ny.hour * 60 + ny.minute)
    feriale = np.asarray(ny.dayofweek) < 5
    giorni_borsa = set(data_ny[(minuti == APERTURA_REGOLARE) & f["presente"].any(axis=1)])
    giro = (np.isin(data_ny, list(giorni_borsa)) & feriale
            & (minuti >= PRIMA_CANDELA_SEGNALE) & (minuti <= ULTIMA_CANDELA_GIRO))
    apre = giro & (minuti <= ULTIMA_CANDELA_SEGNALE)
    return f, idx.as_unit("ns").asi8, np.flatnonzero(giro), apre, data_ny, len(giorni_borsa)


def riassunto(t, giorni):
    if t.empty:
        return {"trade": 0, "trade_giorno": 0.0, "vinte_%": 0.0, "guadagno_$": 0.0,
                "guadagno_%": 0.0, "con_stop_$": 0.0, "medio_$": 0.0, "mesi_positivi": 0}
    mesi = t.assign(mese=pd.to_datetime(t["giorno"]).dt.strftime("%Y-%m")).groupby("mese")["pnl"].sum()
    return {"trade": len(t), "trade_giorno": round(len(t) / giorni, 1),
            "vinte_%": round((t["pnl"] > 0).mean() * 100, 1),
            "guadagno_$": round(t["pnl"].sum(), 2),
            "guadagno_%": round(t["pnl"].sum() / (POSTO * N_SLOT) * 100, 2),
            "con_stop_$": round(t["pnl_stop"].sum(), 2),
            "medio_$": round(t["pnl"].mean(), 3),
            "mesi_positivi": int((mesi > 0).sum()), "mesi": len(mesi)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modello", default="atr", choices=list(MODELLI), help="quale modello IEX provare")
    args = ap.parse_args()
    dev = get_device()
    t0 = time.time()
    heads, ck = carica(args.modello, dev)
    soglie = {float(k): v for k, v in ck["soglie"].items()}
    log.info("=" * 78)
    log.info(f"FILTRO DI CONFIDENZA IEX — modello {args.modello} ({len(ck['cols'])} formule)")
    log.info(f"  soglie dalla validazione (solo orario di borsa): "
             f"{ {k: round(v, 4) for k, v in soglie.items()} }")

    esiti, trade_per_periodo = {}, {}
    for etichetta, (db, dal, al) in PERIODI.items():
        f, idx_ns, righe, apre, data_ny, giorni = banco(db, dal, al, heads, ck, dev)
        log.info(f"  — {etichetta} — {giorni} giorni di borsa, {len(righe):,} giri —")
        esiti[etichetta] = {}
        for sel, soglia in sorted(soglie.items(), reverse=True):
            t = simula(f, soglia, idx_ns, righe, apre, data_ny)
            r = riassunto(t, giorni)
            esiti[etichetta][sel] = {"soglia": soglia, **r}
            trade_per_periodo[(etichetta, sel)] = t
            log.info(f"    selettività {sel:>4.1f}% (soglia {soglia:.4f}) · {r['trade']:>6,} trade "
                     f"({r['trade_giorno']:>5.1f}/giorno) · {r['vinte_%']:.1f}% vinte · "
                     f"{r['guadagno_$']:>+9.2f}$ ({r['guadagno_%']:+.2f}%) · con stop {r['con_stop_$']:>+9.2f}$ "
                     f"· mesi positivi {r['mesi_positivi']}/{r['mesi']}")

    # la SCELTA si fa sulla validazione, mai sull'esame
    val = esiti["validazione (scelta)"]
    scelta = max(val, key=lambda s: val[s]["guadagno_$"])
    log.info("=" * 78)
    log.info(f"  SCELTA (sulla validazione): selettività {scelta}% · soglia {val[scelta]['soglia']:.4f} "
             f"· {val[scelta]['guadagno_$']:+.2f}$")
    esame = esiti["2026 (esame)"][scelta]
    log.info(f"  ESAME 2026 con quella soglia: {esame['trade']:,} trade ({esame['trade_giorno']}/giorno) · "
             f"{esame['vinte_%']}% vinte · {esame['guadagno_$']:+.2f}$ ({esame['guadagno_%']:+.2f}%) "
             f"· con stop {esame['con_stop_$']:+.2f}$ · mesi positivi {esame['mesi_positivi']}/{esame['mesi']}")

    DECISIONE_IEX.mkdir(parents=True, exist_ok=True)
    DATI_IEX.mkdir(parents=True, exist_ok=True)
    etichette = {"atr": "iex", "novol": "iex_novol", "sip_attuale": "sip_attuale"}
    nome_file = f"filtro_formule_atr_{etichette[args.modello]}.json"
    json.dump({"modello": MODELLI[args.modello], "feed": "iex",
               "criterio": "guadagno lordo del conto simulato sulla validazione lug-dic 2025; "
                           "soglie dal quantile di |previsione| sulle sole candele 9:15-15:00 di New York",
               "selettivita_scelta_%": scelta, "soglia_scelta": val[scelta]["soglia"],
               "validazione": {str(k): v for k, v in val.items()},
               "esame_2026": {str(k): v for k, v in esiti["2026 (esame)"].items()}},
              open(DECISIONE_IEX / nome_file, "w"), indent=1)
    for (etichetta, sel), t in trade_per_periodo.items():
        if sel == scelta and not t.empty:
            nome = etichetta.split()[0]
            t.to_csv(DATI_IEX / f"trade_{args.modello}_{nome}.csv", index=False)
            g = t.groupby("giorno").agg(n=("pnl", "size"), pnl=("pnl", "sum"), pnl_stop=("pnl_stop", "sum"))
            g["saldo"] = POSTO * N_SLOT + g["pnl"].cumsum()
            g.to_csv(DATI_IEX / f"giornaliero_{args.modello}_{nome}.csv")
    log.info(f"  salvati {DECISIONE_IEX / nome_file} e i CSV in {DATI_IEX} · {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
