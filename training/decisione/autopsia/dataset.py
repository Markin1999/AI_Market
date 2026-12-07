"""
AUTOPSIA di `formule_atr` — la base dati: ogni operazione con tutto il contesto attorno.

Bersaglio: il conto virtuale `formule_atr` che gira su Hetzner (modello SIP allenato,
candele IEX dal vivo, soglia 5% = 0,2845, $1.000 per posizione, max 10 posizioni, tenuta
30 min, nessuno stop). È quello che oggi guadagna di più tra i conti virtuali.

Due popolazioni nello stesso formato, colonna `fonte`:
  live       le operazioni VERE del conto su Hetzner (verità, poche migliaia)
  simulato   le stesse regole rigiocate su tutto il 2026 col simulatore già validato
             (99,8% delle operazioni vere ritrovate) — serve la potenza statistica

Per ogni operazione: cosa vedeva il modello (le 29 formule), che ora era, in che stato
era il titolo (volatilità, posizione, tendenza a 5/20/60 giorni), cosa faceva il mercato e
il suo settore, quanto era pieno il conto, e com'è andata (guadagno, massimo rosso toccato
— MAE, massimo verde lasciato sul tavolo — MFE, esito con stop −$6).

    python training/decisione/autopsia/dataset.py
"""
import os
import sys
import json
import time
import logging
from pathlib import Path

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "training" / "decisione" / "settori_schema"))
sys.path.insert(0, str(ROOT / "training" / "decisione" / "confronto_feed"))

LOG = ROOT / "logs" / "autopsia.log"
LOG.parent.mkdir(exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S",
                    handlers=[logging.StreamHandler(), logging.FileHandler(LOG)], force=True)
log = logging.getLogger("autopsia")

import numpy as np
import pandas as pd
import duckdb
import torch

from confronto import griglie, simula
from iex.config_iex import DB_IEX_TEST, FUSO, PRIMA_CANDELA_SEGNALE, ULTIMA_CANDELA_SEGNALE, APERTURA_REGOLARE
from training import config
from training.data.windows import load_clean_series
from training.predittore.testa import Testa
from training.predittore.formule.alpha_predittore import alpha_features, get_device
from training.predittore.formule.laboratorio.ricette import extra_features
from shared.config.settings import TICKER_TO_SECTOR

DATI = ROOT / "data" / "processed" / "autopsia"
CONTO_VERO = DATI / "formule_atr.json"          # copia in sola lettura da Hetzner
MODELLO = config.MODELS_DIR / "predittore_formule_atr_15m_h2.pt"
ULTIMA_CANDELA_GIRO = 15 * 60 + 30
POSTO, N_SLOT, STOP = 1000.0, 10, 6.0


def carica_modello(dev):
    ck = torch.load(MODELLO, map_location=dev, weights_only=False)
    heads = []
    for sd_ in ck["state_dicts"]:
        h = Testa(len(ck["cols"]), ck["hidden"]).to(dev)
        h.load_state_dict(sd_); h.eval()
        heads.append(h)
    return heads, ck


def panel_titoli(dev, heads, ck):
    """Per ogni titolo: prezzi, verdetto e TUTTE le formule (quelle che il modello guarda
    più le àncore intraday), candela per candela, su tutto il 2026."""
    conn = duckdb.connect(str(DB_IEX_TEST), read_only=True)
    tickers = [r[0] for r in conn.execute("SELECT DISTINCT ticker FROM candles ORDER BY ticker").fetchall()]
    lunghe, contesti, volumi = [], [], []
    for i, tk in enumerate(tickers, 1):
        df = load_clean_series(conn, tk).reset_index(drop=True)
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
        contesti.append(fe.assign(ticker=tk, ts=df["ts"].to_numpy()))
        volumi.append(pd.DataFrame({"ticker": tk, "ts": df["ts"], "volume": df["volume"]}))
        if i % 20 == 0 or i == len(tickers):
            log.info(f"  ...{tk} ({i}/{len(tickers)})")
    conn.close()
    return (pd.concat(lunghe, ignore_index=True), pd.concat(contesti, ignore_index=True),
            pd.concat(volumi, ignore_index=True))


def contesto_mercato(C, idx, minuti, data_ny):
    """Cosa stava facendo il mercato attorno a ogni candela: rendimento medio dei 77 titoli
    nei 30 minuti successivi non si può usare (è il futuro) — qui solo passato: media dei
    rendimenti dell'ultima mezz'ora, da apertura di giornata, e tendenza a 5/20/60 giorni."""
    r30 = (C / C.shift(2) - 1.0) * 100.0
    apertura = C.copy()
    apertura[minuti != APERTURA_REGOLARE] = np.nan
    apertura = apertura.groupby(data_ny).ffill()
    da_apertura = (C / apertura - 1.0) * 100.0
    reg = (minuti >= APERTURA_REGOLARE) & (minuti <= 15 * 60 + 45)
    chius = C[reg & (minuti == 15 * 60 + 45)]
    chius.index = data_ny[reg & (minuti == 15 * 60 + 45)]
    chius = chius[~chius.index.duplicated(keep="last")]
    tend = {}
    for n in (5, 20, 60):
        rif = chius.shift(n).reindex(data_ny)
        rif.index = C.index
        tend[n] = (C / rif - 1.0) * 100.0
    return r30, da_apertura, tend


def main():
    t0 = time.time()
    dev = get_device()
    DATI.mkdir(parents=True, exist_ok=True)
    log.info("=" * 70)
    log.info("AUTOPSIA formule_atr — costruzione della base dati")
    heads, ck = carica_modello(dev)
    soglia = float(ck["soglia_5"])
    lungo, contesto, volumi = panel_titoli(dev, heads, ck)

    idx = pd.date_range(lungo["ts"].min().floor("D"), lungo["ts"].max().ceil("D"), freq="15min", inclusive="left")
    f = griglie(volumi, lungo, idx)
    tickers = f["tickers"]
    col_di = {t: j for j, t in enumerate(tickers)}
    ny = idx.tz_localize("UTC").tz_convert(FUSO)
    data_ny = np.array(ny.date)
    minuti = np.asarray(ny.hour * 60 + ny.minute)
    feriale = np.asarray(ny.dayofweek) < 5
    C = pd.DataFrame(f["C"], index=idx, columns=tickers)
    giorni_borsa = set(data_ny[(minuti == APERTURA_REGOLARE) & f["presente"].any(axis=1)])
    giro = (np.isin(data_ny, list(giorni_borsa)) & feriale
            & (minuti >= PRIMA_CANDELA_SEGNALE) & (minuti <= ULTIMA_CANDELA_GIRO))
    apre = giro & (minuti <= ULTIMA_CANDELA_SEGNALE)
    righe_giro = np.flatnonzero(giro)
    idx_ns = idx.as_unit("ns").asi8

    log.info(f"  {len(tickers)} titoli · {len(righe_giro):,} giri · soglia {soglia:.4f}")
    sim = simula(f, soglia, idx_ns, righe_giro, apre, data_ny)
    sim["fonte"] = "simulato"
    log.info(f"  simulazione 2026: {len(sim):,} operazioni · {sim['pnl'].sum():+.2f}$")

    vero = pd.DataFrame(json.load(open(CONTO_VERO))["trade"])
    vero = vero[vero["aperta_il"].str[:10] != "2026-07-25"].copy()
    vero = vero.rename(columns={"side": "dir", "entrata": "entrata", "uscita": "uscita"})
    vero["ts_entrata"] = pd.to_datetime(vero["ts_entrata"])
    vero["giorno"] = pd.to_datetime(vero["chiusa_il"].str[:10]).dt.date
    vero["giorno_entrata"] = vero["ts_entrata"].dt.tz_localize("UTC").dt.tz_convert(FUSO).dt.date
    vero["pnl_stop"] = vero.get("guadagno_stop_loss", np.nan)
    vero["fonte"] = "live"
    log.info(f"  conto vero: {len(vero):,} operazioni · {vero['pnl'].sum():+.2f}$")

    ops = pd.concat([sim, vero[["ticker", "dir", "qty", "entrata", "uscita", "ts_entrata",
                                "giorno_entrata", "giorno", "pnl", "pnl_stop", "fonte"]]],
                    ignore_index=True)
    ops["ret_%"] = ops["dir"] * (ops["uscita"] / ops["entrata"] - 1.0) * 100.0
    ops["vinta"] = ops["pnl"] > 0
    ops["settore"] = ops["ticker"].map(TICKER_TO_SECTOR)

    # --- riga della griglia dell'entrata e dell'uscita, per MAE/MFE e contesto ---
    riga_di = {pd.Timestamp(t): i for i, t in enumerate(idx)}
    ops["riga"] = ops["ts_entrata"].map(riga_di)
    ops = ops[ops["riga"].notna()].copy()
    ops["riga"] = ops["riga"].astype(int)
    ops["col"] = ops["ticker"].map(col_di)
    H, L, O = f["H"], f["L"], f["O"]
    mae, mfe, pred_col = [], [], []
    P = f["P"]
    for r, j, d, entrata, qty in zip(ops["riga"], ops["col"], ops["dir"], ops["entrata"], ops["qty"]):
        fetta = slice(r + 1, r + 3)                       # le due candele della tenuta
        lo, hi = np.nanmin(L[fetta, j]), np.nanmax(H[fetta, j])
        lo = entrata if not np.isfinite(lo) else lo
        hi = entrata if not np.isfinite(hi) else hi
        peggio = (lo - entrata) if d > 0 else (entrata - hi)
        meglio = (hi - entrata) if d > 0 else (entrata - lo)
        mae.append(min(peggio, 0.0) * qty)
        mfe.append(max(meglio, 0.0) * qty)
        pred_col.append(P[r, j])
    ops["mae_$"], ops["mfe_$"], ops["pred"] = mae, mfe, pred_col
    ops["mae_%"] = ops["mae_$"] / (ops["qty"] * ops["entrata"]) * 100
    ops["mfe_%"] = ops["mfe_$"] / (ops["qty"] * ops["entrata"]) * 100
    ops["fermata_da_stop6"] = ops["mae_$"] <= -STOP

    # --- quando: ora, minuti dall'apertura, giorno della settimana ---
    ny_op = ops["ts_entrata"].dt.tz_localize("UTC").dt.tz_convert(FUSO)
    ops["ora_ny"] = ny_op.dt.hour
    ops["minuto_ny"] = ny_op.dt.hour * 60 + ny_op.dt.minute
    ops["minuti_da_apertura"] = ops["minuto_ny"] - APERTURA_REGOLARE
    ops["giorno_settimana"] = ny_op.dt.dayofweek
    ops["candela_vecchia"] = ops["minuto_ny"] < APERTURA_REGOLARE

    # --- cosa vedeva il modello: le formule della candela di segnale ---
    contesto = contesto.rename(columns={c: f"f_{c}" for c in contesto.columns if c not in ("ticker", "ts")})
    ops = ops.merge(contesto, left_on=["ticker", "ts_entrata"], right_on=["ticker", "ts"], how="left").drop(columns="ts")

    # --- contesto di mercato e di settore (solo passato) ---
    r30, da_apertura, tend = contesto_mercato(C, idx, minuti, data_ny)
    sett = pd.Series({t: TICKER_TO_SECTOR[t] for t in tickers})
    mkt30 = r30.mean(axis=1)
    mkt_giorno = da_apertura.mean(axis=1)
    sett30 = r30.T.groupby(sett).mean().T
    sett_giorno = da_apertura.T.groupby(sett).mean().T
    sett_60g = tend[60].T.groupby(sett).mean().T
    rango_sett = sett_60g.rank(axis=1, ascending=False, method="first")

    def pesca(M, righe, colonne):
        return M.to_numpy()[righe, [M.columns.get_loc(c) for c in colonne]]

    ops["mercato_30min_%"] = mkt30.to_numpy()[ops["riga"]]
    ops["mercato_da_apertura_%"] = mkt_giorno.to_numpy()[ops["riga"]]
    ops["settore_30min_%"] = pesca(sett30, ops["riga"], ops["settore"])
    ops["settore_da_apertura_%"] = pesca(sett_giorno, ops["riga"], ops["settore"])
    ops["settore_60g_%"] = pesca(sett_60g, ops["riga"], ops["settore"])
    ops["settore_rango_60g"] = pesca(rango_sett, ops["riga"], ops["settore"])
    for n in (5, 20, 60):
        ops[f"titolo_tendenza_{n}g_%"] = tend[n].to_numpy()[ops["riga"], ops["col"]]
    ops["con_tendenza_20g"] = np.sign(ops["titolo_tendenza_20g_%"]) == ops["dir"]
    ops["con_mercato"] = np.sign(ops["mercato_da_apertura_%"]) == ops["dir"]

    # --- quanto era pieno il conto e quanta concorrenza c'era in quel giro ---
    segnali_per_giro = pd.Series(
        (np.abs(np.nan_to_num(P[righe_giro])) >= soglia).sum(axis=1), index=righe_giro)
    ops["segnali_nel_giro"] = ops["riga"].map(segnali_per_giro)
    for fonte in ("simulato", "live"):
        m = ops["fonte"] == fonte
        apert = ops.loc[m, "riga"].to_numpy()
        usc = apert + 2
        aperte = [(int(((apert < r) & (usc > r)).sum())) for r in apert]
        ops.loc[m, "posizioni_aperte_al_momento"] = aperte
    ops["posti_liberi"] = N_SLOT - ops["posizioni_aperte_al_momento"]

    ops = ops.drop(columns=["riga_uscita"], errors="ignore")
    ops.to_pickle(DATI / "operazioni.pkl")
    ops.to_csv(DATI / "operazioni.csv", index=False)
    log.info(f"  salvate {len(ops):,} operazioni × {ops.shape[1]} colonne in {DATI.relative_to(ROOT)}")
    for fonte, g in ops.groupby("fonte"):
        log.info(f"  {fonte:10}: {len(g):6,} op · {g['pnl'].sum():+9.2f}$ · {g['vinta'].mean()*100:.1f}% vinte · "
                 f"MAE medio {g['mae_$'].mean():+.2f}$ · MFE medio {g['mfe_$'].mean():+.2f}$")
    log.info(f"  fatto in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
