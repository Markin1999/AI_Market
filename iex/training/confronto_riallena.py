"""
Il giudizio sul cervello riallenato — col metro del progetto (il conto simulato), e con
la domanda giusta: la differenza si distingue dal rumore di riaddestramento?

**Nessun vantaggio atteso.** Il riallenamento su IEX si fa perché il bot decide su candele
IEX e il percorso dati deve essere coerente. Il +$436 del modello IEX di settembre era
rumore: riesteso al 04/12 fa +$361 contro −$177 del modello SIP in produzione, differenza
appaiata +$2,31/giorno con sd $71,25 (t = 0,49), e sui 49 giorni freschi il segno si
rovescia (IEX −$75, SIP +$107). Qui si misura, non si promette.

Rigioca il conto `formule_atr` con le regole vere di `operativo/virtuale/motore_virtuale.py`
(simulatore già validato contro il conto vero di Hetzner: 99,8% delle operazioni ritrovate)
su tre periodi del 2026 e quattro modelli:

  nuovo_tr2026-06-30   il riallenato che si ferma al 30/06/2026 → **esame** sul secondo
                       semestre 2026, che non ha mai visto. Sono 110 giorni: non bastano
                       a distinguere due griglie, quindi ogni differenza si riporta con la
                       sua potenza (quanti giorni servirebbero per arrivare a |t| = 2)
  nuovo_tr2026-12-04   il riallenato che va in produzione: ha visto tutto fino al 04/12,
                       quindi **non esiste un esame**. Si riporta solo la validazione
                       interna, che NON è una prova (ha guidato early-stop e soglia)
  iex_settembre        il modello IEX del 27/09 (allenato fino a dic 2025)
  produzione_sip       `predittore_formule_atr_15m_h2.pt`, vivo su due conti live, con la
                       SUA soglia di produzione `soglia_5` = 0,2845 (quantile su tutte le ore)

Il numero centrale non è il guadagno: è il **rumore fra i cinque semi**, misurato nella
stessa unità del confronto appaiato ($/giorno con la sua deviazione standard). Cinque reti
con la stessa ricetta e gli stessi dati, cambiato solo il seme, danno conti diversi: se la
differenza fra il modello nuovo e quello di settembre sta dentro quella forchetta, il
riallenamento non ha prodotto informazione — è solo un'altra estrazione.

Guadagno LORDO: i conti virtuali non modellano commissioni, quindi nemmeno qui.

    python iex/training/confronto_riallena.py
    python iex/training/confronto_riallena.py --solo-sovrapposizione
"""
import sys
import json
import time
import argparse
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "training" / "decisione" / "settori_schema"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "training" / "decisione" / "confronto_feed"))

import numpy as np
import pandas as pd
import duckdb
import torch

from confronto import griglie, simula, N_SLOT, POSTO     # il simulatore del motore, già validato
from pannello import griglia
from iex.config_iex import (DB_IEX, DB_IEX_TEST, MODELS_IEX, FUSO, PRIMA_CANDELA_SEGNALE,
                            ULTIMA_CANDELA_SEGNALE, APERTURA_REGOLARE, logger)

log = logger("iex_confronto_riallena", "iex_confronto_riallena.log")

from training.data.windows import load_clean_series
from training.predittore.testa import Testa
from training.predittore.formule.alpha_predittore import alpha_features, get_device

ROOT = Path(__file__).resolve().parents[2]
ULTIMA_CANDELA_GIRO = 15 * 60 + 30      # ultimo giro a mercato aperto: chiude soltanto

# modello → (percorso, chiave della soglia se è già fissata in produzione)
MODELLI = {
    "nuovo_tr2026-06-30": (MODELS_IEX / "predittore_formule_atr_iex_15m_h2_tr2026-06-30.pt", None),
    "nuovo_tr2026-12-04": (MODELS_IEX / "predittore_formule_atr_iex_15m_h2_tr2026-12-04.pt", None),
    "iex_settembre": (MODELS_IEX / "predittore_formule_atr_iex_15m_h2.pt", "10.0"),
    "produzione_sip": (ROOT / "models" / "predittore_formule_atr_15m_h2.pt", "5.0"),
}

# periodi: (dal, al). Tutti nel DB d'esame; il riscaldamento delle formule viene dall'altro.
PERIODI = {
    "val_h1_2026": ("2026-01-01", "2026-06-30"),      # validazione del modello tr2026-06-30
    "esame_h2_2026": ("2026-07-01", "2026-12-04"),    # l'esame vero per quel modello
    "val_tr_dic": ("2026-06-05", "2026-12-04"),       # validazione interna del tr2026-12-04
}
USO = {
    "nuovo_tr2026-06-30": ["val_h1_2026", "esame_h2_2026"],
    "nuovo_tr2026-12-04": ["val_tr_dic"],
    "iex_settembre": ["val_h1_2026", "esame_h2_2026"],
    "produzione_sip": ["val_h1_2026", "esame_h2_2026"],
}
# su quale periodo si misura il rumore fra i semi (per il tr2026-12-04 non esiste un
# esame: lì la forchetta dei semi si legge sulla sua stessa validazione, e non è una prova)
SEMI_SU = {"nuovo_tr2026-06-30": "esame_h2_2026", "nuovo_tr2026-12-04": "val_tr_dic"}


def carica(percorso, dev):
    ck = torch.load(Path(percorso).resolve(), map_location=dev, weights_only=False)
    if "soglie" not in ck:                       # il modello SIP porta solo soglia_5 e soglia_2
        ck["soglie"] = {"5.0": float(ck["soglia_5"]), "2.0": float(ck["soglia_2"])}
    heads = []
    for sd_ in ck["state_dicts"]:
        h = Testa(len(ck["cols"]), ck["hidden"]).to(dev)
        h.load_state_dict(sd_); h.eval()
        heads.append(h)
    return heads, ck


def serie(conn_tr, conn_te, ticker, dal_calcolo, al):
    """Le candele di un titolo dai due DB IEX, in una serie continua: il riscaldamento
    delle formule (finestre mobili di 20 candele) per un periodo del 2026 sta nel DB di
    addestramento, quindi i due vanno uniti anche qui."""
    df = pd.concat([load_clean_series(conn_tr, ticker), load_clean_series(conn_te, ticker)],
                   ignore_index=True)
    df = df[(df["ts"] >= pd.Timestamp(dal_calcolo)) & (df["ts"] <= pd.Timestamp(al) + pd.Timedelta(days=1))]
    return df.drop_duplicates(subset="ts").sort_values("ts").reset_index(drop=True)


def previsioni(dal, al, heads, ck, dev):
    """DataFrame lungo (titolo × candela) con prezzi e il verdetto dell'ensemble E di ogni
    singolo seme: i semi servono a misurare il rumore di riaddestramento."""
    conn_tr = duckdb.connect(str(DB_IEX), read_only=True)
    conn_te = duckdb.connect(str(DB_IEX_TEST), read_only=True)
    tickers = [r[0] for r in conn_te.execute(
        "SELECT DISTINCT ticker FROM candles ORDER BY ticker").fetchall()]
    dal_calcolo = str((pd.Timestamp(dal) - pd.Timedelta(days=20)).date())
    parti, grezze = [], []
    for tk in tickers:
        df = serie(conn_tr, conn_te, tk, dal_calcolo, al)
        if len(df) < 100:
            continue
        feat = alpha_features(df)[ck["cols"]].to_numpy(np.float32)
        finite = np.isfinite(feat).all(axis=1)
        Xn = np.zeros_like(feat)
        Xn[finite] = (feat[finite] - ck["mu"]) / ck["sd"]
        with torch.no_grad():
            xb = torch.from_numpy(Xn).to(dev)
            per_seme = [h(xb).cpu().numpy() for h in heads]
        tieni = (df["ts"] >= pd.Timestamp(dal)).to_numpy()
        d = {"ticker": tk, "ts": df["ts"], "open": df["open"], "high": df["high"],
             "low": df["low"], "close": df["close"]}
        d["pred"] = np.where(finite, np.mean(per_seme, axis=0), np.nan)
        for k, p in enumerate(per_seme):
            d[f"pred_s{k}"] = np.where(finite, p, np.nan)
        parti.append(pd.DataFrame(d)[tieni])
        # load_clean_series non porta la colonna `ticker`: la si rimette qui
        grezze.append(pd.DataFrame({"ticker": tk, "ts": df["ts"][tieni], "volume": df["volume"][tieni]}))
    conn_tr.close(); conn_te.close()
    return pd.concat(parti, ignore_index=True), pd.concat(grezze, ignore_index=True)


def banco(dal, al, heads, ck, dev):
    """Tutto quello che serve al simulatore per un periodo, più le matrici P dei semi."""
    lungo, candele = previsioni(dal, al, heads, ck, dev)
    idx = pd.date_range(lungo["ts"].min().floor("D"), lungo["ts"].max().ceil("D"),
                        freq="15min", inclusive="left")
    f = griglie(candele, lungo, idx)
    P_semi = [griglia(lungo.drop(columns=["pred"]).rename(columns={f"pred_s{k}": "pred"}),
                      "pred", ffill=False)
              .reindex(idx).reindex(columns=f["tickers"]).to_numpy()
              for k in range(len(heads))]
    ny = idx.tz_localize("UTC").tz_convert(FUSO)
    data_ny = np.array(ny.date)
    minuti = np.asarray(ny.hour * 60 + ny.minute)
    feriale = np.asarray(ny.dayofweek) < 5
    giorni_borsa = sorted(set(data_ny[(minuti == APERTURA_REGOLARE) & f["presente"].any(axis=1)]))
    giro = (np.isin(data_ny, giorni_borsa) & feriale
            & (minuti >= PRIMA_CANDELA_SEGNALE) & (minuti <= ULTIMA_CANDELA_GIRO))
    apre = giro & (minuti <= ULTIMA_CANDELA_SEGNALE)
    in_orario = (minuti >= PRIMA_CANDELA_SEGNALE) & (minuti <= ULTIMA_CANDELA_SEGNALE)
    return (f, P_semi, idx.as_unit("ns").asi8, np.flatnonzero(giro), apre, data_ny,
            giorni_borsa, in_orario)


def riassunto(t, giorni):
    """Il metro del progetto: operazioni, $/operazione, % vinte, guadagno del conto."""
    if t.empty:
        return {"trade": 0, "trade_giorno": 0.0, "vinte_%": 0.0, "medio_$": 0.0,
                "guadagno_$": 0.0, "guadagno_%": 0.0, "con_stop_$": 0.0,
                "mesi_positivi": 0, "mesi": 0, "discesa_max_$": 0.0}
    mesi = t.assign(mese=pd.to_datetime(t["giorno"]).dt.strftime("%Y-%m")).groupby("mese")["pnl"].sum()
    g = t.groupby("giorno")["pnl"].sum().cumsum()
    return {"trade": len(t), "trade_giorno": round(len(t) / giorni, 1),
            "vinte_%": round(float((t["pnl"] > 0).mean()) * 100, 1),
            "medio_$": round(float(t["pnl"].mean()), 3),
            "guadagno_$": round(float(t["pnl"].sum()), 2),
            "guadagno_%": round(float(t["pnl"].sum()) / (POSTO * N_SLOT) * 100, 2),
            "con_stop_$": round(float(t["pnl_stop"].sum()), 2),
            "mesi_positivi": int((mesi > 0).sum()), "mesi": len(mesi),
            "discesa_max_$": round(float((g - g.cummax()).min()), 2)}


def giornaliero(t, giorni):
    """Guadagno per giorno di borsa, zero nei giorni senza operazioni: solo così la
    differenza appaiata fra due griglie è leggibile (giorni mancanti ≠ giorni a zero)."""
    s = pd.Series(0.0, index=pd.Index(giorni, name="giorno"))
    if not t.empty:
        s = s.add(t.groupby("giorno")["pnl"].sum(), fill_value=0.0)
    return s.reindex(giorni).astype(float)


def appaiato(a, b):
    """Confronto appaiato giorno per giorno fra due griglie, con la sua potenza.

    `giorni_per_t2` è la domanda che conta: con questa dispersione, quanti giorni di borsa
    servirebbero perché una differenza di questa taglia arrivi a |t| = 2? Se la risposta è
    migliaia, il numero misurato non è un verdetto — è una fluttuazione.
    """
    d = (a - b).dropna().astype(float)
    n = len(d)
    media, sd = float(d.mean()), float(d.std(ddof=1))
    t = media / (sd / np.sqrt(n)) if sd > 0 else float("nan")
    return {"giorni": n, "differenza_totale_$": round(float(d.sum()), 2),
            "media_$_giorno": round(media, 2), "sd_$_giorno": round(sd, 2),
            "t": round(float(t), 2),
            "giorni_per_t2": int((2 * sd / abs(media)) ** 2) if media else None}


def soglia_a_pari_selettivita(P, in_orario, sel):
    """Soglia di UNA griglia di previsioni al livello di selettività dato, contata solo
    dove il motore può aprire. A pari selettività, non a pari soglia: le soglie sono in
    unità di ATR e non si confrontano fra modelli (né fra semi)."""
    p = np.abs(P[in_orario])
    return float(np.quantile(p[np.isfinite(p)], 1 - sel / 100))


def sovrapposizione(periodo, coppie, sel, dev):
    """Quanti segnali hanno in comune due modelli diversi, a pari selettività.

    È la stessa domanda del confronto fra i feed ("solo l'1% dei segnali coincide") e dello
    stesso metro del rumore fra semi: se il modello riallenato condivide con quello di
    settembre tanti segnali quanti due semi dello stesso modello condividono fra loro, non
    è un modello nuovo per via dei dati — è la stessa rete rilanciata.
    """
    dal, al = PERIODI[periodo]
    P, mask = {}, None
    for nome in {n for c in coppie for n in c}:
        heads, ck = carica(MODELLI[nome][0], dev)
        f, _, _, _, _, _, _, in_orario = banco(dal, al, heads, ck, dev)
        P[nome] = f["P"]
        mask = in_orario if mask is None else mask
    out = {}
    for a, b in coppie:
        pa, pb = P[a][mask], P[b][mask]
        ok = np.isfinite(pa) & np.isfinite(pb)
        pa, pb = pa[ok], pb[ok]
        sa = np.abs(pa) >= float(np.quantile(np.abs(pa), 1 - sel / 100))
        sb = np.abs(pb) >= float(np.quantile(np.abs(pb), 1 - sel / 100))
        stesso = np.sign(pa) == np.sign(pb)
        r = {"candele_confrontate": int(ok.sum()),
             "correlazione": round(float(np.corrcoef(pa, pb)[0, 1]), 3),
             "stessa_direzione_%": round(float(stesso.mean() * 100), 1),
             "segnali_in_comune_%": round(float((sa & sb & stesso).sum() / max(sa.sum(), 1) * 100), 1)}
        out[f"{a} vs {b}"] = r
        log.info(f"  {a} vs {b} @{sel}%: correlazione {r['correlazione']} · stessa direzione "
                 f"{r['stessa_direzione_%']}% · segnali in comune {r['segnali_in_comune_%']}%")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelli", nargs="*", default=list(MODELLI), choices=list(MODELLI))
    ap.add_argument("--senza-semi", action="store_true", help="salta la misura del rumore fra semi")
    ap.add_argument("--solo-sovrapposizione", action="store_true",
                    help="salta i conti simulati e misura solo i segnali in comune fra i modelli")
    args = ap.parse_args()
    dev = get_device()
    t0 = time.time()

    if args.solo_sovrapposizione:
        log.info("=" * 78)
        log.info("SOVRAPPOSIZIONE DEI SEGNALI fra modelli — esame_h2_2026, selettività 10%")
        coppie = [("nuovo_tr2026-06-30", "iex_settembre"), ("nuovo_tr2026-12-04", "iex_settembre"),
                  ("nuovo_tr2026-06-30", "nuovo_tr2026-12-04"),
                  ("nuovo_tr2026-06-30", "produzione_sip")]
        coppie = [c for c in coppie if all(Path(MODELLI[n][0]).exists() for n in c)]
        out = sovrapposizione("esame_h2_2026", coppie, 10.0, dev)
        fuori = MODELS_IEX / "riallena_dic26a_sovrapposizione.json"
        json.dump({"periodo": PERIODI["esame_h2_2026"], "selettivita_%": 10.0, "coppie": out},
                  open(fuori, "w"), indent=1, default=str)
        log.info(f"  salvato {fuori.relative_to(ROOT)} · {time.time() - t0:.0f}s")
        return

    esiti, scelte, info, giorn, rumore = {}, {}, {}, {}, {}
    for nome in args.modelli:
        percorso, chiave_fissa = MODELLI[nome]
        if not Path(percorso).exists():
            log.info(f"  (manca {percorso}: salto {nome})")
            continue
        heads, ck = carica(percorso, dev)
        soglie = {float(k): v for k, v in ck["soglie"].items()}
        info[nome] = {"file": Path(percorso).name,
                      "fine_addestramento": ck.get("fine_addestramento", "NON REGISTRATA"),
                      "feed": ck.get("feed", "sip (non registrato nel checkpoint)"),
                      "formule": len(ck["cols"]), "semi": len(heads)}
        if chiave_fissa is not None:
            scelte[nome] = float(chiave_fissa)      # soglia già fissata in produzione
        log.info("=" * 78)
        log.info(f"MODELLO {nome} — {info[nome]['file']} · fine addestramento "
                 f"{info[nome]['fine_addestramento']} · feed {info[nome]['feed']}")
        esiti[nome], giorn[nome] = {}, {}
        for per in USO[nome]:
            dal, al = PERIODI[per]
            f, P_semi, idx_ns, righe, apre, data_ny, giorni, in_orario = banco(dal, al, heads, ck, dev)
            log.info(f"  — {per} ({dal} → {al}) — {len(giorni)} giorni di borsa, {len(righe):,} giri —")
            esiti[nome][per], giorn[nome][per] = {}, {}
            for sel, soglia in sorted(soglie.items(), reverse=True):
                t = simula(f, soglia, idx_ns, righe, apre, data_ny)
                r = riassunto(t, len(giorni))
                esiti[nome][per][sel] = {"soglia": soglia, **r}
                giorn[nome][per][sel] = giornaliero(t, giorni)
                log.info(f"    @{sel:>4.1f}% (soglia {soglia:.4f}) · {r['trade']:>6,} op "
                         f"({r['trade_giorno']:>5.1f}/g) · {r['vinte_%']:.1f}% vinte · "
                         f"{r['medio_$']:+.3f}$/op · {r['guadagno_$']:>+9.2f}$ "
                         f"({r['guadagno_%']:+.2f}%) · con stop {r['con_stop_$']:>+9.2f}$ "
                         f"· mesi + {r['mesi_positivi']}/{r['mesi']}")

            # la scelta della selettività si fa sulla validazione del modello, mai sull'esame
            if chiave_fissa is None and per.startswith("val"):
                scelte[nome] = max(esiti[nome][per], key=lambda s: esiti[nome][per][s]["guadagno_$"])
                log.info(f"    SCELTA sulla validazione: selettività {scelte[nome]}%")

            # IL numero centrale: gli stessi semi, uno per uno, a pari selettività
            if not args.senza_semi and SEMI_SU.get(nome) == per:
                sel = scelte.get(nome, 10.0)
                s_ens = soglia_a_pari_selettivita(f["P"], in_orario, sel)
                t_ens = simula(f, s_ens, idx_ns, righe, apre, data_ny)
                g_ens = giornaliero(t_ens, giorni)
                per_seme, g_semi = [], []
                for k, Pk in enumerate(P_semi):
                    fk = dict(f); fk["P"] = Pk
                    sk = soglia_a_pari_selettivita(Pk, in_orario, sel)
                    tk_ = simula(fk, sk, idx_ns, righe, apre, data_ny)
                    rk = riassunto(tk_, len(giorni))
                    g_semi.append(giornaliero(tk_, giorni))
                    per_seme.append({"seme": k, "soglia": round(sk, 4), **rk})
                    log.info(f"      seme {k} @{sel}% (soglia {sk:.4f}) · {rk['trade']:>6,} op · "
                             f"{rk['guadagno_$']:>+9.2f}$")
                coppie_semi = {f"{i} vs {j}": appaiato(g_semi[i], g_semi[j])
                               for i, j in combinations(range(len(g_semi)), 2)}
                vs_ens = {f"seme {k} vs ensemble": appaiato(g_semi[k], g_ens)
                          for k in range(len(g_semi))}
                tot = [s["guadagno_$"] for s in per_seme]
                sd_cop = [v["sd_$_giorno"] for v in coppie_semi.values()]
                med_cop = [abs(v["media_$_giorno"]) for v in coppie_semi.values()]
                rumore[nome] = {
                    "periodo": per, "selettivita_%": sel, "giorni": len(giorni),
                    "ensemble_a_pari_selettivita": {"soglia": round(s_ens, 4), **riassunto(t_ens, len(giorni))},
                    "semi": per_seme,
                    "totale_min_$": min(tot), "totale_max_$": max(tot),
                    "forchetta_$": round(max(tot) - min(tot), 2),
                    "sd_fra_semi_$": round(float(np.std(tot)), 2),
                    "appaiato_fra_semi": coppie_semi, "appaiato_semi_vs_ensemble": vs_ens,
                    "dispersione_giornaliera_fra_semi_$": {"min": min(sd_cop), "max": max(sd_cop)},
                    "differenza_giornaliera_fra_semi_$": {"min": round(min(med_cop), 2),
                                                          "max": round(max(med_cop), 2)},
                }
                log.info(f"      → forchetta fra i semi: {min(tot):+.2f}$ … {max(tot):+.2f}$ "
                         f"(ampiezza {max(tot) - min(tot):.2f}$) · ensemble a pari selettività "
                         f"{riassunto(t_ens, len(giorni))['guadagno_$']:+.2f}$")
                log.info(f"      → RUMORE in $/giorno: due semi differiscono di "
                         f"{min(med_cop):.2f}–{max(med_cop):.2f}$/giorno in media, con "
                         f"dispersione giornaliera {min(sd_cop):.2f}–{max(sd_cop):.2f}$")

    # --- la lettura: ogni differenza contro il rumore, e con la sua potenza -------------
    confronti = {}
    log.info("=" * 78)
    log.info("CONFRONTI APPAIATI giorno per giorno (esame h2 2026: 110 giorni)")
    coppie = [("nuovo_tr2026-06-30", "iex_settembre"), ("nuovo_tr2026-06-30", "produzione_sip"),
              ("iex_settembre", "produzione_sip")]
    for a, b in coppie:
        if not (a in giorn and b in giorn and "esame_h2_2026" in giorn[a] and "esame_h2_2026" in giorn[b]):
            continue
        for etichetta, sa, sb in (
                ("alla soglia d'uso di ognuno", scelte.get(a), scelte.get(b)),
                ("entrambi @10%", 10.0, 10.0)):
            ga = giorn[a]["esame_h2_2026"].get(sa)
            gb = giorn[b]["esame_h2_2026"].get(sb)
            if ga is None or gb is None:
                continue
            r = appaiato(ga, gb)
            confronti[f"{a} − {b} ({etichetta}: {sa}% vs {sb}%)"] = r
            log.info(f"  {a} − {b} ({etichetta}) · {r['differenza_totale_$']:+.2f}$ in totale · "
                     f"{r['media_$_giorno']:+.2f}$/giorno · sd {r['sd_$_giorno']:.2f}$ · "
                     f"t = {r['t']:+.2f} · servirebbero {r['giorni_per_t2']} giorni per |t| = 2")
    for nome, ru in rumore.items():
        log.info(f"  rumore fra semi di {nome}: differenza {ru['differenza_giornaliera_fra_semi_$']['min']}"
                 f"–{ru['differenza_giornaliera_fra_semi_$']['max']}$/giorno fra due semi "
                 f"(forchetta sul totale {ru['forchetta_$']}$)")

    fuori = MODELS_IEX / "riallena_dic26a.json"
    json.dump({"generato_il": pd.Timestamp.today().isoformat(timespec="seconds"),
               "metro": "conto simulato con le regole di motore_virtuale.py ($1.000 × 10 posti, "
                        "30 min, candele IEX); guadagno LORDO, nessuna commissione",
               "avvertenza": "nessun vantaggio atteso dal riallenamento: si fa per coerenza del "
                             "percorso dati (il bot decide su candele IEX). Ogni differenza va "
                             "letta contro il rumore fra semi e con la sua potenza statistica",
               "periodi": PERIODI, "modelli": info, "selettivita_scelte": scelte,
               "esiti": esiti, "rumore_fra_semi": rumore, "confronti_appaiati": confronti},
              open(fuori, "w"), indent=1, default=str)
    log.info("=" * 78)
    log.info(f"  salvato {fuori.relative_to(ROOT)} · {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
