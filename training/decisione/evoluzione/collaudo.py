"""
Il collaudo del banco: controlla che riproduca numeri già noti.

Esiste per un errore vero. La prima versione di `matrici.py` calcolava la previsione del
modello su TUTTI i giri della griglia invece che solo su quelli in cui il motore può
aprire (`d["apre"]`): il conteggio dei segnali veniva 3,7 volte troppo alto, e i tagli
casuali bloccavano un numero di segnali diverso da quello della regola — cioè il confronto
non era più della stessa dimensione, che è l'unica cosa che lo rende valido. Il P/L della
regola combaciava comunque al centesimo, quindi l'errore non si vedeva guardando il
risultato: si vedeva solo contando i segnali.

Da qui la regola: ogni numero che il banco produce va confrontato con una fonte
indipendente prima di crederci. Questo file è quel confronto.

La prova 4 è la stessa idea applicata al banco a due griglie: `posti.previsioni` deve
ridare, col modello attuale, esattamente la `P` del pickle validato. Un errore nel
ricalcolo delle previsioni non si vedrebbe nei totali — si vedrebbe solo confrontando
cella per cella con la griglia che il conto vero ha usato.

    python training/decisione/evoluzione/collaudo.py
"""
import os
import sys
import tempfile
from pathlib import Path

# torch (le formule) e LightGBM (il pickle del GBM) finiscono nello stesso processo nella
# prova 6: senza questo, SIGSEGV secco e senza eccezione Python. Va prima di ogni import.
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

QUI = Path(__file__).resolve().parent
ROOT = QUI.parents[2]
for p in (ROOT, ROOT / "training" / "decisione" / "autopsia",
          ROOT / "training" / "decisione" / "settori_schema",
          ROOT / "training" / "decisione" / "confronto_feed", QUI):
    sys.path.insert(0, str(p))

import numpy as np
import pandas as pd

import posti
import banco
from matrici import Matrici

# L'autopsia ha contato i segnali su una griglia che finiva il 15/10/2026. La griglia
# cresce ogni volta che si aggiorna il DB, quindi il conteggio va rifatto DENTRO quella
# finestra, non su tutta la griglia: altrimenti il collaudo scade da solo a ogni scarico.
FINE_AUTOPSIA = pd.Timestamp("2026-10-15").date()

# Attesi: data/processed/autopsia/prova_stoch.json e prova_stoch_2025.json (autopsia 16/10)
ATTESI = {
    2026: {"segnali": 17_706, "bloccati": 14_711,
           "base": {"sco26": -583.43, "con26": 430.91},
           "regola": {"sco26": 344.71, "con26": 352.94}},
    2025: {"segnali": 40_704, "bloccati": 32_832},
}

# il modello scritto a mano dentro `posti.costruisci`: la griglia validata nasce da lui,
# quindi `previsioni(d, MODELLO_ATTUALE)` deve ridare esattamente la `P` del pickle
MODELLO_ATTUALE = "predittore_formule_atr_15m_h2.pt"
SOGLIA_ATTUALE = 0.2844589650630951
TOLLERANZA_P = 1e-4      # il forward pass su device diversi non è bit a bit: si tollera

# --- il ramo .pkl (tornata dic26b) -----------------------------------------------------
# Numeri misurati il 07/12/2026 appaiando la griglia con le 5.724 operazioni vere di
# `gbm_fisso` scaricate dallo stato di Hetzner. Il conto vero fa +533,14$: la griglia NON
# riproduce quel livello (il 48% e' dove sono caduti i riempimenti, a t = 1,05 da zero), ma
# riproduce quali operazioni il conto fa — ed e' quello che il banco usa. Vedi
# `tornate/dic26b/banco.md` e la voce `cancello:griglia_gbm_fisso` nel quaderno.
MODELLO_GBM = "models/predittore_gbm_15m_h2.pkl"
SOGLIA_GBM = 0.0624                    # filtro_gbm_15m_h2.json, sweep al 5%
GBM_LIVE = {"op": 5735, "pnl": 275.73, "giorni": 93}
GBM_VERI = ROOT / "data" / "processed" / "dic26b" / "gbm_fisso_trade_veri.csv"
GBM_APPAIAMENTO = {"appaiate": 5687, "concordi_pct": 100.0}
LIVE_DA = pd.Timestamp("2026-07-27").date()
LIVE_AL = pd.Timestamp("2026-12-04").date()


def prova(nome, ottenuto, atteso, tolleranza=0.0):
    ok = abs(ottenuto - atteso) <= tolleranza
    print(f"  {'✓' if ok else '✗'} {nome:38} ottenuto {ottenuto:>12,.2f} · atteso {atteso:>12,.2f}")
    return ok


def prova_uguale(nome, ottenuto, atteso):
    ok = ottenuto == atteso
    print(f"  {'✓' if ok else '✗'} {nome:38} ottenuto {str(ottenuto):>16} · atteso {atteso:>16}")
    return ok


def esiti_finti(t=5.0, giorni=100, diff=1000.0, percentile=99.0, op=5000, diff_pari=None):
    """Esiti con numeri INVENTATI: qui si prova la logica dei criteri, non una misura.

    Serve perché i cancelli del banco a due griglie (data di fine addestramento, potenza
    statistica) sono l'unica cosa che impedisce un verdetto falso, e una regressione lì non
    si vedrebbe da nessun altro numero.
    """
    a = {"diff": diff, "t": t, "giorni": giorni, "giorni_meglio_pct": 60.0}
    ap = dict(a, diff=diff if diff_pari is None else diff_pari)
    return {nome: {"nuovo_op": op, "nuovo_pnl": diff, "vecchio_pnl": 0.0, "pari_pnl": diff,
                   "percentile_nuovo": percentile, "percentile_vecchio": 50.0,
                   "finte_mediana": 0.0, "p": 0.01,
                   "appaiato": a, "appaiato_pari": ap,
                   "potenza": banco.potenza(a), "potenza_pari": banco.potenza(ap)}
            for nome in ("sco26", "con26", "nuovo", "live26")}


def prova_scarto(nome, ottenuto, tolleranza):
    """Come `prova`, ma per numeri piccoli: uno scarto di 3e-7 non va stampato '0.00'."""
    ok = ottenuto <= tolleranza
    print(f"  {'✓' if ok else '✗'} {nome:38} scarto   {ottenuto:>12.3e} · tollerato "
          f"{tolleranza:>9.1e}")
    return ok


def main():
    tutto = True
    # la cache della griglia non deve essere riscritta da nessuno dei percorsi provati qui:
    # se cambia, la griglia validata è stata ricostruita e tutti i numeri attesi sono scaduti
    cache = posti.CACHE
    mtime0 = cache.stat().st_mtime if cache.exists() else None

    print("1. la regola nulla deve dare il conto base identico")
    d = posti.carica(2026)
    m = Matrici(d, 2026)
    base = posti.simula_posti(d)
    p_base = banco.per_periodo(base, d, 2026)
    nulla = banco.carica_regola("nulla")
    seg, tiene = banco.maschere(d, m, nulla)
    tutto &= prova("celle bloccate dalla regola nulla", int((seg & ~tiene).sum()), 0)

    print("\n2. il conteggio dei segnali deve combaciare con l'autopsia")
    print(f"   (sul 2026 ristretto alla finestra che l'autopsia aveva: fino al {FINE_AUTOPSIA})")
    stoch = banco.carica_regola("stoch_alto")
    for anno in (2026, 2025):
        dd = posti.carica(anno)
        mm = Matrici(dd, anno)
        s, t = banco.maschere(dd, mm, stoch)
        if anno == 2026:                      # taglia alla finestra dell'autopsia
            dentro = (dd["data_ny"] <= FINE_AUTOPSIA)[:, None]
            s, t = s & dentro, t | ~dentro
        tutto &= prova(f"{anno}: segnali", int(s.sum()), ATTESI[anno]["segnali"])
        tutto &= prova(f"{anno}: bloccati da stoch_alto", int((s & ~t).sum()), ATTESI[anno]["bloccati"])

    print("\n3. il conto 2026 con e senza la regola deve combaciare con prova_stoch.json")
    s, t = banco.maschere(d, m, stoch)
    con = posti.simula_posti(d, scala=np.where(t, 1.0, 0.0).astype(np.float32), taglia_min=1.0)
    p_reg = banco.per_periodo(con, d, 2026)
    for per, val in ATTESI[2026]["base"].items():
        tutto &= prova(f"base {per}", p_base[per]["pnl"], val, 0.01)
    for per, val in ATTESI[2026]["regola"].items():
        tutto &= prova(f"stoch_alto {per}", p_reg[per]["pnl"], val, 0.01)

    print("\n4. `previsioni` col modello attuale deve ridare la P del pickle validato")
    print("   (finché questa non passa, nessun confronto fra due griglie è credibile:")
    print("    una P ricalcolata male non si vede nei totali, si vede solo qui)")
    P2, ck = posti.previsioni(d, MODELLO_ATTUALE, 2026)
    fin1, fin2 = np.isfinite(d["P"]), np.isfinite(P2)
    tutto &= prova("celle con previsione", int(fin2.sum()), int(fin1.sum()))
    tutto &= prova("celle con NaN nel posto giusto", int((fin1 != fin2).sum()), 0)
    ok = fin1 & fin2
    scarto = float(np.abs(d["P"][ok] - P2[ok]).max()) if ok.any() else float("inf")
    tutto &= prova_scarto("max |P ricalcolata − P del pickle|", scarto, TOLLERANZA_P)
    tutto &= prova_scarto("soglia_5 del checkpoint", abs(float(ck["soglia_5"]) - SOGLIA_ATTUALE), 1e-12)
    print(f"     soglia ottenuta {float(ck['soglia_5']):.16f} · attesa {SOGLIA_ATTUALE:.16f}")

    print("\n5. i cancelli del banco a due griglie devono rifiutare da soli")
    info = {"anni": {2026: {"giorni_griglia": 233}}}
    tutto &= prova_uguale("tutto in regola → promossa",
                          banco.verdetto_griglia(esiti_finti(), dict(info, fine_addestramento="2025-12-31"))[0],
                          "promossa")
    tutto &= prova_uguale("senza fine addestramento",
                          banco.verdetto_griglia(esiti_finti(), dict(info, fine_addestramento=None))[0],
                          "non_verificabile")
    # il taglio al 04/12 e' quello che va in produzione: nel 2026 non resta niente di pulito
    # (anche live26 parte dal 27/07, dentro l'addestramento) e il banco deve rifiutarsi.
    tutto &= prova_uguale("allenato fino al 04/12 -> niente di pulito nel 2026",
                          banco.verdetto_griglia(esiti_finti(), dict(info, fine_addestramento="2026-12-04"))[0],
                          "non_verificabile")
    # il taglio al 30/06 lascia invece con26, nuovo e live26 puliti: qui il banco DEVE
    # giudicare, e il giudizio non deve cadere su sco26, che quel modello ha studiato.
    tutto &= prova_uguale("allenato fino al 30/06 -> giudica su con26",
                          banco.verdetto_griglia(esiti_finti(), dict(info, fine_addestramento="2026-06-30"))[0],
                          "promossa")
    tutto &= prova_uguale("t=0,49 su 233 giorni (servono ~3.900)",
                          banco.verdetto_griglia(esiti_finti(t=0.49, giorni=233),
                                                 dict(info, fine_addestramento="2025-12-31"))[0],
                          "non_misurabile")
    tutto &= prova_uguale("meglio solo perché fa meno operazioni",
                          banco.verdetto_griglia(esiti_finti(diff_pari=-50.0),
                                                 dict(info, fine_addestramento="2025-12-31"))[0],
                          "bocciata")
    # il quaderno è append-only: se un cancello cedesse, la prova scriverebbe davvero. Si
    # dirotta su un file finto, così il collaudo non può sporcare il quaderno vero.
    import quaderno
    vero, quaderno.QUADERNO = quaderno.QUADERNO, Path(tempfile.gettempdir()) / "collaudo_quaderno_finto.jsonl"
    try:
        for manca in ("fine_addestramento", "potenza"):
            voce = {"nome": "x", "esito": "promossa", "fine_addestramento": "2025-12-31", "potenza": {}}
            voce.pop(manca)
            try:
                banco.quaderno_griglia(voce); esito = "scritta (male!)"
            except ValueError:
                esito = "rifiutata"
            tutto &= prova_uguale(f"voce di quaderno senza '{manca}'", esito, "rifiutata")
        try:
            banco.quaderno_griglia({"nome": "x", "esito": "promossa", "potenza": {},
                                    "fine_addestramento": None}); esito = "scritta (male!)"
        except ValueError:
            esito = "rifiutata"
        tutto &= prova_uguale("verdetto positivo senza quella data", esito, "rifiutata")
    finally:
        quaderno.QUADERNO = vero

    print("\n6. il ramo .pkl: la griglia del GBM, e che riproduca il conto vero di gbm_fisso")
    print("   (le 29 colonne del pickle devono essere quelle del modello ATR, nello stesso")
    print("    ordine: se cambiasse l'ordine il GBM leggerebbe rsi al posto di adx e")
    print("    nessun totale lo direbbe — si vede solo confrontando i nomi)")
    import pickle
    with open(ROOT / MODELLO_GBM, "rb") as fh:
        names = list(pickle.load(fh)["names"])
    tutto &= prova_uguale("colonne pickle = colonne ATR, in ordine", names == list(ck["cols"]), True)
    tutto &= prova("quante colonne", len(names), 29)
    tutto &= prova_scarto("soglia dallo sweep al 5%",
                          abs(posti.soglia_al_5(ROOT / MODELLO_GBM) - SOGLIA_GBM), 1e-12)

    Pg, ckg = posti.previsioni(d, MODELLO_GBM, 2026)
    fing = np.isfinite(Pg)
    # gli alberi non normalizzano, ma mangiano le stesse colonne: la previsione deve
    # esistere esattamente dove esiste quella della rete, altrimenti una delle due sta
    # leggendo righe che l'altra scarta
    tutto &= prova("celle con previsione (come il .pt)", int(fing.sum()), int(np.isfinite(d["P"]).sum()))
    tutto &= prova("celle con NaN nel posto giusto", int((fing != np.isfinite(d["P"])).sum()), 0)
    tutto &= prova_scarto("soglia_5 del ck ricostruito", abs(float(ckg["soglia_5"]) - SOGLIA_GBM), 1e-12)

    tg = banco.conto_griglia(d, Pg, SOGLIA_GBM)
    g = pd.to_datetime(tg["giorno"]).dt.date
    live = tg[(g >= LIVE_DA) & (g <= LIVE_AL)]
    tutto &= prova("gbm_fisso live26: operazioni", len(live), GBM_LIVE["op"])
    tutto &= prova("gbm_fisso live26: P/L", round(float(live["pnl"].sum()), 2), GBM_LIVE["pnl"], 0.01)
    tutto &= prova("gbm_fisso live26: giorni di borsa",
                   len([x for x in d["giorni_borsa"] if LIVE_DA <= x <= LIVE_AL]), GBM_LIVE["giorni"])

    print("\n7. l'appaiamento con le operazioni VERE di gbm_fisso (il cancello della dic26b)")
    if not GBM_VERI.exists():
        print(f"   ⚠️ saltata: manca {GBM_VERI.relative_to(ROOT)}")
    else:
        v = pd.read_csv(GBM_VERI)
        v["ts_entrata"] = pd.to_datetime(v["ts_entrata"])
        m2 = live[["ticker", "ts_entrata", "dir"]].merge(
            v[["ticker", "ts_entrata", "side"]], on=["ticker", "ts_entrata"])
        tutto &= prova("operazioni vere nel file", len(v), 5724)
        tutto &= prova("somma pnl del file vero", round(float(v["pnl"].sum()), 2), 533.14, 0.01)
        tutto &= prova("operazioni appaiate", len(m2), GBM_APPAIAMENTO["appaiate"])
        tutto &= prova("direzione concorde %",
                       round(float((m2["dir"] == m2["side"]).mean() * 100), 2),
                       GBM_APPAIAMENTO["concordi_pct"], 0.01)

    print("\n8. `giudica` senza griglia scelta non deve cambiare NIENTE")
    # `griglia_di_base(d, anno)` deve ridare LO STESSO OGGETTO, non una copia: è l'unica
    # garanzia che `--regola X` dia lo stesso risultato di prima della tornata dic26b
    tutto &= prova_uguale("griglia_di_base(d, anno) è lo stesso oggetto",
                          banco.griglia_di_base(d, 2026) is d, True)
    tutto &= prova_uguale("nome della griglia in produzione", banco.nome_griglia(), "formule_atr")
    tutto &= prova_uguale("nome della griglia del pickle GBM",
                          banco.nome_griglia(MODELLO_GBM), "gbm_fisso")

    print("\n9. la vista senza modello (`formula:`) e il cancello che la tiene onesta")
    # `-dist_vwap` ha ZERO parametri stimati, quindi è tentante scrivere
    # `fine_addestramento: nessuna` — e sarebbe il buco peggiore di tutta la tornata. Quello
    # che sporca un periodo non è l'addestramento, è la SELEZIONE: la candidata è stata
    # pre-vagliata su sco26, dove rende $+0,29/op contro $-0,11/op su con26. Se questa data
    # tornasse vuota o a prima del 2026, sco26 rientrerebbe nel giudizio e il verdetto
    # diventerebbe spettacolare (t appaiata +4,25) invece che negativo. Inchiodata qui.
    spec = posti.FORMULE_VISTA["dist_vwap_inverso"]
    tutto &= prova_uguale("la finestra di selezione sporca sco26",
                          spec["fine_addestramento"], "2026-06-30")
    tutto &= prova_uguale("parametri stimati", spec["parametri_stimati"], 0)
    tutto &= prova_uguale("sco26 resta fuori dal giudizio",
                          "sco26" in [n for n, da, _ in banco.PERIODI[2026]
                                      if da <= pd.Timestamp(spec["fine_addestramento"]).date()],
                          True)
    tutto &= prova_uguale("con26 resta DENTRO il giudizio",
                          "con26" in [n for n, da, _ in banco.PERIODI[2026]
                                      if da > pd.Timestamp(spec["fine_addestramento"]).date()],
                          True)
    stima_f, ck_f, et_f = posti.stimatore("formula:dist_vwap_inverso")
    # le colonne sono le 29 del GBM e non la sola che la formula legge: così la vista è
    # valutata ESATTAMENTE nelle celle in cui gbm_fisso ha una previsione, e la differenza
    # misurata non è "ha operato dove l'altro non poteva"
    tutto &= prova_uguale("legge le 29 colonne del GBM", ck_f["cols"] == names, True)
    Pf, _ = posti.previsioni(d, "formula:dist_vwap_inverso", 2026)
    tutto &= prova("celle con previsione (come il GBM)", int(np.isfinite(Pf).sum()), int(fing.sum()))
    tutto &= prova("celle con NaN nel posto giusto",
                   int((np.isfinite(Pf) != fing).sum()), 0)
    tutto &= prova_uguale("nome della griglia della vista",
                          banco.nome_griglia("formula:dist_vwap_inverso"), "vista_dist_vwap")

    if mtime0 is not None:
        tutto &= prova("la cache della griglia non è stata riscritta",
                       cache.stat().st_mtime - mtime0, 0.0)

    print()
    print("COLLAUDO PASSATO" if tutto else "COLLAUDO FALLITO — nessun verdetto del banco è credibile")
    return 0 if tutto else 1


if __name__ == "__main__":
    raise SystemExit(main())
