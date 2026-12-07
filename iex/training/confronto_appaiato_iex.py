"""
Il confronto APPAIATO fra il modello nato su IEX e il modello SIP oggi in produzione,
giocati sulle STESSE candele IEX — quelle che il bot vede davvero.

Perché appaiato e non "chi ha guadagnato più": distinguere due strategie con conti
separati chiederebbe migliaia di giorni; sugli stessi giorni, con la differenza giorno per
giorno, ne bastano decine (vedi `training/decisione/evoluzione/tornate/README.md`).

Le tre finestre, e perché:
  2026 intero        01/01 → 04/12 — il quadro completo
  già misurato       01/01 → 25/09 — quello che si sapeva il 27/09, quando la scelta fu fatta
  FRESCO             28/09 → 04/12 — i giorni su cui nessuno ha scelto niente: l'unico pezzo
                     davvero fuori campione, ed è quello che conta

Le soglie non sono confrontabili fra modelli (unità di ATR diverse): si usa per ciascuno
**la soglia che quel modello porterebbe in produzione**, non la stessa cifra.
  modello IEX   `soglie["10.0"]` — la selettività scelta sulla validazione lug-dic 2025,
                ed è la chiave che `operativo/virtuale/esperti.py` legge per `formule_atr_iex`
  modello SIP   `soglia_5` — quella che `formule_atr` usa DAVVERO sui conti virtuali
Come controprova si gioca anche il SIP a `soglia_2`, cioè la selettività che il filtro di
confidenza sceglierebbe per lui sulla validazione: serve a vedere se il verdetto dipende
dalla soglia scelta per l'avversario.

Il simulatore è quello già validato contro il conto vero di Hetzner (99,8% delle operazioni
ritrovate), riusato senza modifiche da `training/decisione/confronto_feed/confronto.py`.
Guadagno LORDO: sui conti virtuali lordo = netto, nessuna commissione ipotetica.

    python iex/training/confronto_appaiato_iex.py
"""
import sys
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "training" / "decisione" / "settori_schema"))
sys.path.insert(0, str(ROOT / "training" / "decisione" / "confronto_feed"))

import numpy as np
import pandas as pd
from scipy import stats

from confronto import simula, N_SLOT, POSTO
from iex.config_iex import DB_IEX_TEST, DATI_IEX, logger
from iex.training.filtro_confidenza_iex import carica, banco
from training.predittore.formule.alpha_predittore import get_device

log = logger("iex_appaiato", "iex_appaiato.log")

# il taglio fra "già misurato" e "fresco": il 25/09/2026 era l'ultima candela del DB
# d'esame quando la misura fu fatta, il 27/09
FINE_MISURATO = pd.Timestamp("2026-09-25").date()
INIZIO_FRESCO = pd.Timestamp("2026-09-28").date()      # il 26/09 è un sabato

FINESTRE = [("2026 intero", None, None),
            ("già misurato (→25/09)", None, FINE_MISURATO),
            ("FRESCO (28/09→)", INIZIO_FRESCO, None)]

# (etichetta, modello, da dove prendere la soglia nel checkpoint)
CORSE = [("IEX @10%", "atr", ("soglie", "10.0")),
         ("SIP prod @5%", "sip_attuale", ("soglia_5", None)),
         ("SIP @2% (controprova)", "sip_attuale", ("soglia_2", None))]

COPPIE = [("IEX @10%", "SIP prod @5%"), ("IEX @10%", "SIP @2% (controprova)")]


def soglia_di(ck, dove):
    chiave, sotto = dove
    return float(ck[chiave][sotto]) if sotto else float(ck[chiave])


def entro(serie_giorni, dal, al):
    """Maschera sui giorni (oggetti `date`), estremi inclusi."""
    g = pd.Series(list(serie_giorni))
    m = pd.Series(True, index=g.index)
    if dal is not None:
        m &= g >= dal
    if al is not None:
        m &= g <= al
    return m.to_numpy()


def metriche(t, giorni_borsa):
    """Il riassunto di una corsa su una finestra. `giorni_borsa` = quanti giorni di borsa
    ha la finestra, non quanti giorni hanno operazioni: le operazioni al giorno si
    contano sul calendario, altrimenti un modello che sta fermo sembra più attivo."""
    if t.empty or giorni_borsa == 0:
        return {"trade": 0, "op_giorno": 0.0, "vinte_%": 0.0, "guadagno_$": 0.0,
                "guadagno_%": 0.0, "per_op_$": 0.0, "giorni_borsa": giorni_borsa}
    return {"trade": len(t), "op_giorno": round(len(t) / giorni_borsa, 1),
            "vinte_%": round((t["pnl"] > 0).mean() * 100, 1),
            "guadagno_$": round(t["pnl"].sum(), 2),
            "guadagno_%": round(t["pnl"].sum() / (POSTO * N_SLOT) * 100, 2),
            "per_op_$": round(t["pnl"].mean(), 4), "giorni_borsa": giorni_borsa}


def appaiato(ta, tb, giorni):
    """Differenza giorno per giorno fra due corse sugli stessi giorni.

    I giorni senza operazioni valgono 0 e sono nel conto: un giorno in cui un modello sta
    fermo e l'altro perde è un giorno in cui la differenza esiste. Si tengono i giorni di
    borsa in cui almeno uno dei due ha operato (dove nessuno opera la differenza è 0 per
    costruzione e non porta informazione)."""
    pa = ta.groupby("giorno")["pnl"].sum() if not ta.empty else pd.Series(dtype=float)
    pb = tb.groupby("giorno")["pnl"].sum() if not tb.empty else pd.Series(dtype=float)
    attivi = sorted((set(pa.index) | set(pb.index)) & set(giorni))
    if len(attivi) < 2:
        return {"giorni": len(attivi), "media_$": 0.0, "t": float("nan"), "p": float("nan")}
    d = (pa.reindex(attivi).fillna(0) - pb.reindex(attivi).fillna(0)).to_numpy()
    t_val, p_val = stats.ttest_rel(pa.reindex(attivi).fillna(0).to_numpy(),
                                   pb.reindex(attivi).fillna(0).to_numpy())
    return {"giorni": len(attivi), "media_$": round(float(d.mean()), 3),
            "dev_std_$": round(float(d.std(ddof=1)), 2),
            "t": round(float(t_val), 2), "p": float(f"{p_val:.4g}"),
            "giorni_a_favore_%": round(float((d > 0).mean() * 100), 1)}


def sovrapposizione(ta, tb):
    """Quante operazioni i due modelli hanno in comune: stesso titolo, stesso istante
    d'ingresso (`ts_entrata` = l'ultima candela che ha prodotto il verdetto)."""
    chiave = lambda t: set(zip(t["ticker"], pd.to_datetime(t["ts_entrata"]).astype("int64"))) if not t.empty else set()
    A, B = chiave(ta), chiave(tb)
    comuni = A & B
    # fra le comuni: quante vanno nella stessa direzione
    if comuni:
        da = {(r.ticker, pd.Timestamp(r.ts_entrata).value): r.dir for r in ta.itertuples()}
        db = {(r.ticker, pd.Timestamp(r.ts_entrata).value): r.dir for r in tb.itertuples()}
        concordi = sum(1 for k in comuni if da[k] == db[k])
    else:
        concordi = 0
    unione = len(A | B)
    return {"op_A": len(A), "op_B": len(B), "comuni": len(comuni),
            "solo_A": len(A - B), "solo_B": len(B - A),
            "comuni_su_A_%": round(len(comuni) / len(A) * 100, 1) if A else 0.0,
            "comuni_su_B_%": round(len(comuni) / len(B) * 100, 1) if B else 0.0,
            "jaccard_%": round(len(comuni) / unione * 100, 1) if unione else 0.0,
            "stessa_direzione_su_comuni_%": round(concordi / len(comuni) * 100, 1) if comuni else 0.0}


def main():
    dev = get_device()
    t0 = time.time()
    log.info("=" * 92)
    log.info("CONFRONTO APPAIATO IEX — modello nato su IEX contro modello SIP in produzione, "
             "stesse candele IEX")

    # --- si gioca ogni corsa sull'intero 2026, una volta sola -----------------
    trade, soglie_usate, giorni_tutti = {}, {}, None
    per_modello = {}
    for etichetta, modello, dove in CORSE:
        if modello not in per_modello:
            heads, ck = carica(modello, dev)
            f, idx_ns, righe, apre, data_ny, n_giorni = banco(DB_IEX_TEST, "2026-01-01", None,
                                                              heads, ck, dev)
            per_modello[modello] = (f, idx_ns, righe, apre, data_ny, ck)
            giorni_borsa = sorted(set(data_ny[righe]))
            giorni_tutti = giorni_borsa if giorni_tutti is None else giorni_tutti
            log.info(f"  {modello}: {len(ck['cols'])} formule · {len(giorni_borsa)} giorni di borsa "
                     f"({giorni_borsa[0]} → {giorni_borsa[-1]}) · {len(righe):,} giri")
        f, idx_ns, righe, apre, data_ny, ck = per_modello[modello]
        soglia = soglia_di(ck, dove)
        soglie_usate[etichetta] = soglia
        trade[etichetta] = simula(f, soglia, idx_ns, righe, apre, data_ny)
        log.info(f"  giocato {etichetta:22} soglia {soglia:.4f} · {len(trade[etichetta]):,} operazioni")
        trade[etichetta].to_csv(DATI_IEX / f"appaiato_trade_{etichetta.split()[0].lower()}"
                                           f"_{str(soglia).replace('.', '')}.csv", index=False)

    # --- le tre finestre ------------------------------------------------------
    fuori = {}
    for nome_fin, dal, al in FINESTRE:
        giorni_fin = [g for g in giorni_tutti
                      if (dal is None or g >= dal) and (al is None or g <= al)]
        log.info("")
        log.info(f"── {nome_fin} — {len(giorni_fin)} giorni di borsa "
                 f"({giorni_fin[0]} → {giorni_fin[-1]}) ──")
        log.info(f"  {'corsa':24} {'oper.':>7} {'/gg':>6} {'$/oper':>8} {'vinte%':>7} "
                 f"{'guadagno':>11} {'%':>8}")
        tagliati, righe_tab = {}, {}
        for etichetta, *_ in CORSE:
            t = trade[etichetta]
            t = t[entro(t["giorno"], dal, al)] if not t.empty else t
            tagliati[etichetta] = t
            m = metriche(t, len(giorni_fin))
            righe_tab[etichetta] = m
            log.info(f"  {etichetta:24} {m['trade']:>7,} {m['op_giorno']:>6.1f} "
                     f"{m['per_op_$']:>8.4f} {m['vinte_%']:>6.1f}% {m['guadagno_$']:>+11.2f} "
                     f"{m['guadagno_%']:>+7.2f}%")
        confronti = {}
        for a, b in COPPIE:
            ap = appaiato(tagliati[a], tagliati[b], set(giorni_fin))
            confronti[f"{a} − {b}"] = ap
            log.info(f"  appaiato {a} − {b}: {ap['media_$']:+.3f}$/giorno su {ap['giorni']} giorni "
                     f"· t = {ap['t']:+.2f} (p = {ap['p']:.3g}) · giorni a favore {ap['giorni_a_favore_%']}%")
        sovr = {f"{a} vs {b}": sovrapposizione(tagliati[a], tagliati[b]) for a, b in COPPIE}
        s = sovr[f"{COPPIE[0][0]} vs {COPPIE[0][1]}"]
        log.info(f"  sovrapposizione operazioni (ticker + istante): {s['comuni']:,} comuni · "
                 f"{s['comuni_su_A_%']}% di IEX · {s['comuni_su_B_%']}% di SIP · "
                 f"jaccard {s['jaccard_%']}% · stessa direzione {s['stessa_direzione_su_comuni_%']}%")
        fuori[nome_fin] = {"giorni_borsa": len(giorni_fin),
                           "dal": str(giorni_fin[0]), "al": str(giorni_fin[-1]),
                           "corse": righe_tab, "appaiato": confronti, "sovrapposizione": sovr}

    DATI_IEX.mkdir(parents=True, exist_ok=True)
    out = {"generato": pd.Timestamp.now().isoformat(timespec="seconds"),
           "db_esame": str(DB_IEX_TEST), "feed": "iex",
           "fine_addestramento_modelli": "2025-12-31",
           "soglie": soglie_usate, "finestre": fuori}
    json.dump(out, open(DATI_IEX / "appaiato_iex_vs_sip.json", "w"), indent=1, default=str)
    log.info("")
    log.info(f"  salvato {DATI_IEX / 'appaiato_iex_vs_sip.json'} · {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
