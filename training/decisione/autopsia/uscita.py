"""
AGENTE USCITA — l'autopsia di `formule_atr` dal lato dell'uscita.

Oggi il conto esce solo a tempo: 30 minuti netti, nessuno stop, nessun obiettivo.
Qui si misura se conviene cambiare: durata della tenuta, stop in dollari, stop
proporzionale al nervosismo (ATR), obiettivo di guadagno.

Tutto con il simulatore validato al 99,8% (copia adattata di
training/decisione/confronto_feed/confronto.py::simula, che NON viene toccato), così
l'effetto dei 10 posti è dentro il conto e non una somma di operazioni singole.

Metodo: scoperta su gennaio–giugno 2026 (simulato), conferma su luglio–ottobre
(simulato e, separatamente, le operazioni vere del conto).

Risposta, in breve: NON conviene cambiare. Ogni stop che migliora i conti lo fa solo
grazie all'ipotesi di essere riempiti esattamente al livello; con un prezzo che si
ottiene davvero peggiora. Vedi agente_uscita.md accanto a questo file.

    python training/decisione/autopsia/uscita.py            # tutte le tabelle, ~3 min
"""
import os
import sys
import time
import logging
import argparse
from pathlib import Path

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

LOG = ROOT / "logs" / "autopsia_uscita.log"
LOG.parent.mkdir(exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S",
                    handlers=[logging.StreamHandler(), logging.FileHandler(LOG)], force=True)
log = logging.getLogger("uscita")

import numpy as np
import pandas as pd

DATI = ROOT / "data" / "processed" / "autopsia"

POSTO, N_SLOT = 1000.0, 10
APERTURA_REGOLARE = 9 * 60 + 30          # come iex/config_iex.py
PRIMA_CANDELA_SEGNALE = 9 * 60 + 15
ULTIMA_CANDELA_SEGNALE = 15 * 60
ULTIMA_CANDELA_GIRO = 15 * 60 + 30
FUSO = "America/New_York"
CONFINE = "2026-07-01"          # scoperta prima, conferma dopo
PASSO_NS = pd.Timedelta(minutes=15).value


# ---------------------------------------------------------------------------
# Il motore con uscita configurabile
# ---------------------------------------------------------------------------

def _livelli(regola, entrata, qty, atr_pct):
    """Soglie di uscita in dollari di P/L (positive). None = non attiva."""
    stop = regola.get("stop_$")
    if regola.get("stop_atr") is not None and np.isfinite(atr_pct):
        stop = regola["stop_atr"] * atr_pct * entrata * qty
    take = regola.get("take_$")
    if regola.get("take_atr") is not None and np.isfinite(atr_pct):
        take = regola["take_atr"] * atr_pct * entrata * qty
    return stop, take


def simula(f, soglia, idx_ns, righe_giro, apre, data_ny, regola):
    """Rigioca motore_virtuale.giro per formule_atr con l'uscita descritta da `regola`:
      tenuta      candele da 15 min di tenuta minima (2 = i 30 minuti di oggi)
      tenuta_atr  (confine_atr%, candele_calmi, candele_nervosi): tenuta diversa
                  secondo il nervosismo del titolo alla candela di segnale
      stop_$      stop in dollari di perdita (None = nessuno)
      stop_atr    stop = k x ATR% x valore della posizione (alternativa a stop_$)
      take_$/atr  obiettivo di guadagno, stessa logica
      giro_stop_$ / giro_take_$ / giro_stop_atr / giro_take_atr
                  stop e obiettivo controllati SOLO al giro, al prezzo che il motore
                  usa già per le uscite a tempo: nessuna ipotesi di riempimento,
                  è un prezzo che si ottiene davvero (vedi `fill` più sotto, che qui
                  non serve). Con la tenuta di 30 min c'è un solo giro intermedio:
                  "a metà strada, se sei sotto -X$, chiudi invece di aspettare".
      fill        come si riempie l'ordine di stop/obiettivo:
                  'esatto'   esattamente al livello (ottimista: come un ordine stop
                             eseguito al tick, impossibile con un controllo ogni 60 s)
                  'slip'     al livello meno `slip_cent` centesimi per azione
                  'minuto'   al livello meno un minuto di volatilità del titolo:
                             (max-min della candela)/radice(15) — il prezzo scappa
                             mentre il motore aspetta il controllo successivo
                  'meta'     a metà strada tra livello ed estremo della candela
                  'estremo'  al punto peggiore della candela (pessimista assoluto)
    """
    O, H, L, C, P, ultima, ATR = f["O"], f["H"], f["L"], f["C"], f["P"], f["ultima"], f["ATR"]
    tickers = f["tickers"]
    tenuta_ns = regola.get("tenuta", 2) * PASSO_NS
    fill = regola.get("fill", "esatto")
    slip = regola.get("slip_cent", 0.0) / 100.0
    aperte, trade = {}, []
    for r in righe_giro:
        for j in range(len(tickers)):
            u = ultima[r, j]
            if u < 0:
                continue
            ts_ultima = idx_ns[u]
            prezzo = O[r + 1, j] if np.isfinite(O[r + 1, j]) else C[r, j]
            p = aperte.get(j)
            if p is not None:
                d, qty, entrata = p["dir"], p["qty"], p["entrata"]
                uscita = esito = None
                # --- stop / obiettivo nelle candele chiuse da quando abbiamo guardato
                if p["stop"] is not None or p["take"] is not None:
                    for k in range(p["vista"] + 1, u + 1):
                        lo, hi = L[k, j], H[k, j]
                        if not np.isfinite(lo):
                            continue
                        pe = d * ((lo if d > 0 else hi) - entrata) * qty          # P/L peggiore
                        me = d * ((hi if d > 0 else lo) - entrata) * qty          # P/L migliore
                        minuto = (hi - lo) / np.sqrt(15.0) * qty          # un minuto di corsa
                        if p["stop"] is not None and pe <= -p["stop"]:
                            liv = -p["stop"]
                            if fill == "esatto":
                                pnl = liv
                            elif fill == "slip":
                                pnl = liv - slip * qty
                            elif fill == "minuto":
                                pnl = max(liv - minuto, pe)
                            elif fill == "estremo":
                                pnl = pe
                            else:                                                 # meta
                                pnl = (liv + pe) / 2.0
                            uscita = entrata + d * pnl / qty
                            esito = "stop"
                            break
                        if p["take"] is not None and me >= p["take"]:
                            liv = p["take"]
                            if fill == "esatto":
                                pnl = liv
                            elif fill == "slip":
                                pnl = liv - slip * qty
                            elif fill == "minuto":
                                pnl = min(liv + minuto, me)       # l'obiettivo è un limite
                            elif fill == "estremo":
                                pnl = me
                            else:
                                pnl = (liv + me) / 2.0
                            uscita = entrata + d * pnl / qty
                            esito = "obiettivo"
                            break
                    p["vista"] = u
                # --- stop/obiettivo controllati al giro, al prezzo del motore
                if uscita is None and r > p["riga"] and np.isfinite(prezzo):
                    ora = d * (prezzo - entrata) * qty
                    if p["giro_stop"] is not None and ora <= -p["giro_stop"]:
                        uscita, esito = prezzo, "stop_giro"
                    elif p["giro_take"] is not None and ora >= p["giro_take"]:
                        uscita, esito = prezzo, "obiettivo_giro"
                # --- uscita a tempo
                if uscita is None and ts_ultima >= p["ts_entrata"] + p["tenuta_ns"]:
                    uscita, esito = prezzo, "tempo"
                if uscita is not None:
                    pnl = d * (uscita - entrata) * qty
                    # MAE/MFE sulle sole candele della tenuta, come dataset.py
                    lo = np.nanmin(np.concatenate([L[p["riga"] + 1:u + 1, j], [entrata]]))
                    hi = np.nanmax(np.concatenate([H[p["riga"] + 1:u + 1, j], [entrata]]))
                    trade.append({"ticker": tickers[j], "dir": d, "qty": qty, "entrata": entrata,
                                  "uscita": float(uscita), "ts_entrata": pd.Timestamp(p["ts_entrata"]),
                                  "giorno_entrata": data_ny[p["riga"]], "giorno": data_ny[r],
                                  "esito": esito, "candele": int(u - p["riga"]),
                                  "pnl": round(pnl, 2),
                                  "mae_$": round(min(d * ((lo if d > 0 else hi) - entrata) * qty, 0.0), 2),
                                  "mfe_$": round(max(d * ((hi if d > 0 else lo) - entrata) * qty, 0.0), 2)})
                    del aperte[j]
                    p = None
            if apre[r] and p is None and len(aperte) < N_SLOT:
                pred = P[u, j]
                if np.isfinite(pred) and abs(pred) >= soglia and np.isfinite(prezzo):
                    d = 1 if pred > 0 else -1
                    qty = max(1, int(POSTO / prezzo))
                    a = ATR[u, j]
                    stop, take = _livelli(regola, float(prezzo), qty, a)
                    g_stop, g_take = _livelli({"stop_$": regola.get("giro_stop_$"),
                                               "take_$": regola.get("giro_take_$"),
                                               "stop_atr": regola.get("giro_stop_atr"),
                                               "take_atr": regola.get("giro_take_atr")},
                                              float(prezzo), qty, a)
                    tn = tenuta_ns
                    if regola.get("tenuta_atr") is not None and np.isfinite(a):
                        conf, calmi, nervosi = regola["tenuta_atr"]
                        tn = (calmi if a <= conf else nervosi) * PASSO_NS
                    aperte[j] = {"dir": d, "qty": qty, "entrata": float(prezzo), "ts_entrata": ts_ultima,
                                 "riga": r, "vista": r, "stop": stop, "take": take, "tenuta_ns": tn,
                                 "giro_stop": g_stop, "giro_take": g_take}
    return pd.DataFrame(trade)


# ---------------------------------------------------------------------------
# Riconteggio per singola operazione (per le operazioni VERE, senza effetto posti)
# ---------------------------------------------------------------------------

def riconta(ops, regola):
    """Riconta le operazioni date (vere o simulate) come se ci fosse lo stop/obiettivo,
    usando mae_$/mfe_$ già calcolati sulle candele. Ignora l'effetto dei posti: serve
    solo per il controllo sulle operazioni vere, dove non si può rigiocare il motore."""
    stop, take = regola.get("stop_$"), regola.get("take_$")
    if regola.get("stop_atr") is not None:
        stop = regola["stop_atr"] * ops["f_atr_pct"] * ops["entrata"] * ops["qty"]
    if regola.get("take_atr") is not None:
        take = regola["take_atr"] * ops["f_atr_pct"] * ops["entrata"] * ops["qty"]
    pnl = ops["pnl"].astype(float).copy()
    slip = regola.get("slip_cent", 0.0) / 100.0 * ops["qty"]
    if stop is not None:
        colpito = ops["mae_$"] <= -stop
        pnl = np.where(colpito, -stop - slip, pnl)
    if take is not None:
        preso = (ops["mfe_$"] >= take) & ~(ops["mae_$"] <= -(stop if stop is not None else 1e18))
        pnl = np.where(preso, take - slip, pnl)
    return pd.Series(pnl, index=ops.index)


# ---------------------------------------------------------------------------
# Supporto
# ---------------------------------------------------------------------------

def finestre(t):
    g = pd.to_datetime(t["giorno_entrata"])
    return {"scoperta (gen-giu)": g < "2026-07-01", "conferma (lug-ott)": g >= "2026-07-01"}


def riassunto(t, nome=""):
    out = {"regola": nome, "n": len(t), "pnl": round(float(t["pnl"].sum()), 2),
           "vinte_%": round(float((t["pnl"] > 0).mean() * 100), 1) if len(t) else 0.0,
           "medio": round(float(t["pnl"].mean()), 3) if len(t) else 0.0}
    if "esito" in t:
        for e in ("tempo", "stop", "obiettivo", "stop_giro", "obiettivo_giro"):
            out[f"n_{e}"] = int((t["esito"] == e).sum())
    return out


def t_student(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 2 and x.std() > 0 else np.nan




# ---------------------------------------------------------------------------
# La griglia: prezzi, verdetti e nervosismo candela per candela su tutto il 2026
# ---------------------------------------------------------------------------

def costruisci_griglia():
    """Stessa strada di dataset.py: modello congelato sulle candele IEX 2026, in sola
    lettura. Dura pochi secondi, quindi non si mette in cache."""
    import duckdb
    import torch
    from iex.config_iex import DB_IEX_TEST
    from training import config
    from training.data.windows import load_clean_series
    from training.predittore.testa import Testa
    from training.predittore.formule.alpha_predittore import alpha_features, get_device
    from training.predittore.formule.laboratorio.ricette import extra_features

    dev = get_device()
    ck = torch.load(config.MODELS_DIR / "predittore_formule_atr_15m_h2.pt",
                    map_location=dev, weights_only=False)
    heads = []
    for sd_ in ck["state_dicts"]:
        h = Testa(len(ck["cols"]), ck["hidden"]).to(dev)
        h.load_state_dict(sd_)
        h.eval()
        heads.append(h)
    soglia = float(ck["soglia_5"])

    conn = duckdb.connect(str(DB_IEX_TEST), read_only=True)
    tickers = [r[0] for r in conn.execute("SELECT DISTINCT ticker FROM candles ORDER BY ticker").fetchall()]
    pezzi = []
    for tk in tickers:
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
        pezzi.append(pd.DataFrame({"ticker": tk, "ts": df["ts"], "open": df["open"], "high": df["high"],
                                   "low": df["low"], "close": df["close"], "pred": pred,
                                   "atr_pct": fe["atr_pct"].to_numpy()}))
    conn.close()
    lungo = pd.concat(pezzi, ignore_index=True)

    idx = pd.date_range(lungo["ts"].min().floor("D"), lungo["ts"].max().ceil("D"),
                        freq="15min", inclusive="left")
    g = {c: lungo.pivot(index="ts", columns="ticker", values=c).reindex(idx)
         for c in ("open", "high", "low", "close", "pred", "atr_pct")}
    presente = g["close"].notna().to_numpy()
    righe = np.where(presente, np.arange(len(idx))[:, None], -1)
    f = {"tickers": list(g["close"].columns), "soglia": soglia,
         "O": g["open"].to_numpy(), "H": g["high"].to_numpy(), "L": g["low"].to_numpy(),
         "C": g["close"].ffill().to_numpy(), "P": g["pred"].to_numpy(),
         "ATR": g["atr_pct"].to_numpy(), "presente": presente,
         "ultima": np.maximum.accumulate(righe, axis=0)}

    ny = idx.tz_localize("UTC").tz_convert(FUSO)
    data_ny = np.array(ny.date)
    minuti = np.asarray(ny.hour * 60 + ny.minute)
    giorni = set(data_ny[(minuti == APERTURA_REGOLARE) & presente.any(axis=1)])
    giro = (np.isin(data_ny, list(giorni)) & (np.asarray(ny.dayofweek) < 5)
            & (minuti >= PRIMA_CANDELA_SEGNALE) & (minuti <= ULTIMA_CANDELA_GIRO))
    return dict(f=f, soglia=soglia, idx_ns=idx.as_unit("ns").asi8,
                righe_giro=np.flatnonzero(giro), apre=giro & (minuti <= ULTIMA_CANDELA_SEGNALE),
                data_ny=data_ny)


# ---------------------------------------------------------------------------
# Resoconto
# ---------------------------------------------------------------------------

def prova(ctx, nome, regola):
    """Una regola d'uscita rigiocata su tutto il 2026, spaccata nei due periodi."""
    t = simula(regola=regola, **ctx)
    g = pd.to_datetime(t["giorno_entrata"])
    a, b = t.loc[g < CONFINE, "pnl"], t.loc[g >= CONFINE, "pnl"]
    r = {"regola": nome, "n_gen-giu": len(a), "$_gen-giu": round(a.sum(), 2),
         "t_gen-giu": round(t_student(a), 2), "n_lug-ott": len(b),
         "$_lug-ott": round(b.sum(), 2), "t_lug-ott": round(t_student(b), 2),
         "$_tot": round(t["pnl"].sum(), 2)}
    if "esito" in t and len(t):
        r["%_uscite_anticipate"] = round((t["esito"] != "tempo").mean() * 100, 1)
    return r, t


def tabella(ctx, titolo, casi, nome_file):
    log.info("=" * 118)
    log.info(titolo)
    righe = [prova(ctx, n, r)[0] for n, r in casi]
    df = pd.DataFrame(righe)
    log.info("\n" + df.to_string(index=False))
    df.to_csv(DATI / nome_file, index=False)
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salta-griglie", action="store_true", help="solo la fotografia MAE/MFE")
    args = ap.parse_args()
    t0 = time.time()
    pd.set_option("display.width", 250)
    DATI.mkdir(parents=True, exist_ok=True)
    ops = pd.read_pickle(DATI / "operazioni.pkl")
    live = ops[ops["fonte"] == "live"].copy()

    # ---------------- 1. la fotografia: dove stanno i soldi ----------------
    log.info("=" * 118)
    log.info("1. MAE / MFE — il massimo rosso toccato e il massimo verde lasciato sul tavolo")
    for fonte in ("simulato", "live"):
        s = ops[ops["fonte"] == fonte]
        log.info(f"  {fonte:9} n={len(s):6,}  MAE medio {s['mae_$'].mean():+.2f}$  "
                 f"MFE medio {s['mfe_$'].mean():+.2f}$  (simmetrici: il prezzo non ha una forma)")
    log.info("  pnl totale per fascia di massimo rosso toccato (le due fonti insieme):")
    s = ops.copy()
    s["fascia"] = pd.cut(s["mae_$"], [-1e9, -10, -6, -3, -1.5, 0.001],
                         labels=["sotto -10$", "-10/-6$", "-6/-3$", "-3/-1,5$", "-1,5/0$"])
    log.info("\n" + s.groupby("fascia", observed=True).agg(
        n=("pnl", "size"), pnl=("pnl", "sum"), medio=("pnl", "mean"),
        chiudono_in_verde_pct=("vinta", lambda x: x.mean() * 100)).round(2).to_string())

    # ---------------- 2. la misura chiave: il controllo ogni 60 secondi ----------------
    log.info("=" * 118)
    log.info("2. LO SCARTO DI ESECUZIONE, misurato sul conto VERO")
    ha = live["pnl_stop"].notna()
    L = live[ha]
    fermate = L[np.isclose(L["pnl_stop"], -6.0) & ~np.isclose(L["pnl"], L["pnl_stop"])]
    guad = L["pnl_stop"].sum() - L["pnl"].sum()
    log.info(f"  {len(L):,} operazioni vere col contatore attivo: senza stop {L['pnl'].sum():+.2f}$, "
             f"col «come se stop -6$» {L['pnl_stop'].sum():+.2f}$  ->  {guad:+.2f}$")
    log.info(f"  operazioni fermate {len(fermate)} ({len(fermate)/len(L)*100:.1f}%): "
             f"margine {guad/len(fermate):.2f}$ per operazione fermata")
    rc = riconta(live, {"stop_$": 6.0})
    log.info(f"  lo stesso stop contato sui MINIMI DELLE CANDELE (che un ordine stop vero vede): "
             f"{rc.sum():+.2f}$ contro {live['pnl'].sum():+.2f}$ senza stop  ->  "
             f"{rc.sum()-live['pnl'].sum():+.2f}$")
    log.info("  il vantaggio esiste solo perché il controllo a 60 s SALTA gli affondi brevi.")

    if args.salta_griglie:
        return

    ctx = costruisci_griglia()
    log.info(f"  griglia pronta: {len(ctx['f']['tickers'])} titoli, soglia {ctx['soglia']:.4f} "
             f"({time.time()-t0:.0f}s)")
    base = ("oggi: solo tempo, 30 min", {"tenuta": 2})
    b = simula(regola=base[1], **ctx)
    gb = pd.to_datetime(b["giorno_entrata"])
    log.info(f"  BASE riprodotta: {len(b):,} operazioni  gen-giu {b.loc[gb<CONFINE,'pnl'].sum():+.2f}$  "
             f"lug-ott {b.loc[gb>=CONFINE,'pnl'].sum():+.2f}$")
    for per, m in (("gen-giu", gb < CONFINE), ("lug-ott", gb >= CONFINE)):
        x = b.loc[m, "pnl"]
        log.info(f"  rumore {per}: 1 sigma sul totale = +-{x.std(ddof=1)*np.sqrt(len(x)):,.0f}$ "
                 f"-> sotto i ~400$ non si distingue nulla")

    tabella(ctx, "3. DURATA DELLA TENUTA", [(f"tenuta {n*15} min", {"tenuta": n})
                                            for n in (1, 2, 3, 4, 6, 8, 12)],
            "uscita_durata.csv")
    tabella(ctx, "4. TENUTA LEGATA AL NERVOSISMO (confine = ATR% mediano)",
            [base] + [(f"calmi {a*15} / nervosi {b_*15} min",
                       {"tenuta": 2, "tenuta_atr": (0.00339, a, b_)})
                      for a, b_ in ((3, 2), (4, 2), (2, 1), (3, 1), (1, 3), (2, 3))],
            "uscita_tenuta_atr.csv")
    tabella(ctx, "5. STOP coi MINIMI DI CANDELA e riempimento esatto — l'ILLUSIONE",
            [base] + [(f"stop -{s}$ (fill esatto)", {"tenuta": 2, "stop_$": float(s)})
                      for s in (2, 3, 4, 6, 8, 10, 15, 20)]
            + [(f"stop {k}xATR (fill esatto)", {"tenuta": 2, "stop_atr": k})
               for k in (0.5, 1.0, 1.5, 2.0)],
            "uscita_stop_fill_esatto.csv")
    tabella(ctx, "6. GLI STESSI STOP col riempimento che si ottiene davvero",
            [base] + [(f"stop -{s}$ [{fi}{sc or ''}]",
                       {"tenuta": 2, "stop_$": float(s), "fill": fi, "slip_cent": sc or 0})
                      for s in (3, 6, 10) for fi, sc in
                      (("slip", 1), ("slip", 2), ("slip", 5), ("minuto", None), ("estremo", None))],
            "uscita_stop_fill_realistico.csv")
    tabella(ctx, "7. STOP CONTROLLATO AL GIRO — prezzo vero, zero ipotesi di riempimento",
            [base] + [(f"stop al giro -{s}$", {"tenuta": 2, "giro_stop_$": float(s)})
                      for s in (1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20)]
            + [(f"stop al giro {k}xATR", {"tenuta": 2, "giro_stop_atr": k})
               for k in (0.5, 1.0, 1.5, 2.0)],
            "uscita_stop_al_giro.csv")
    tabella(ctx, "8. OBIETTIVO DI GUADAGNO, al giro (prezzo vero)",
            [base] + [(f"obiettivo al giro +{v}$", {"tenuta": 2, "giro_take_$": float(v)})
                      for v in (1, 2, 3, 4, 5, 6, 8, 10, 15)],
            "uscita_obiettivo_al_giro.csv")

    # ---------------- 9. il candidato piu tentatore: 45 minuti ----------------
    log.info("=" * 118)
    log.info("9. IL 45 MINUTI — l'unico candidato con segno positivo nei due periodi: regge?")
    t45 = simula(regola={"tenuta": 3}, **ctx)
    gg = pd.concat([b.groupby("giorno")["pnl"].sum().rename("30min"),
                    t45.groupby("giorno")["pnl"].sum().rename("45min")], axis=1).fillna(0.0)
    gg["diff"] = gg["45min"] - gg["30min"]
    gg.index = pd.to_datetime(gg.index)
    for per, m in (("scoperta gen-giu", gg.index < CONFINE), ("conferma lug-ott", gg.index >= CONFINE)):
        x = gg.loc[m, "diff"]
        log.info(f"  {per}: {len(x)} giorni  {x.sum():+8.2f}$  t = {t_student(x):+.2f}  "
                 f"giorni in cui 45 batte 30: {(x > 0).mean()*100:.0f}%")
    mese = gg.groupby(gg.index.strftime("%Y-%m")).sum().round(2)
    log.info("\n" + mese.to_string())
    dt = (t45.groupby("ticker")["pnl"].sum() - b.groupby("ticker")["pnl"].sum()).dropna().sort_values()
    log.info(f"  concentrazione: differenza totale {dt.sum():+.2f}$, i 3 titoli migliori ne fanno "
             f"{dt.tail(3).sum():+.2f}$ (togliendoli resta {dt.iloc[:-3].sum():+.2f}$)")
    gg.round(2).to_csv(DATI / "uscita_giornaliero_30_vs_45.csv")
    mese.to_csv(DATI / "uscita_mensile_30_vs_45.csv")

    log.info("=" * 118)
    log.info("CONCLUSIONE: nessuna uscita diversa supera la conferma. I 30 minuti fissi restano.")
    log.info(f"  fatto in {time.time()-t0:.0f}s · tabelle in {DATI.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
