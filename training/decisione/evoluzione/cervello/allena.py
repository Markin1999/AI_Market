"""
I CERVELLI della tornata `dic26b`: LightGBM, candele IEX, taglio al **2025-06-30**.

Quattro ricette, **una variabile cambiata alla volta**, perché per sottrazione siano
leggibili. `gbm_fisso` resta vivo e intatto: è il metro esterno.

| nome      | colonne | bersaglio        | cosa isola                                   |
|-----------|---------|------------------|----------------------------------------------|
| `iex`     | 29      | rendimento %     | **il feed** (gbm_fisso è allenato su SIP)    |
| `iexatr`  | 29      | % / ATR proprio  | **la forma del bersaglio**                   |
| `sez`     | 29 + 7  | il vincitore     | **le colonne trasversali** (sezione dei 77)  |
| `sezest`  | 29+7+N  | il vincitore     | **le colonne esterne** (TLT/GLD/USO/VIXY)    |

**`iex` non è un candidato, è il metro.** Riallenare le stesse colonne sullo stesso
bersaglio con candele più fresche è escluso dal mandato e già misurato (t = 0,49 su 233
giorni appaiati nella famiglia ATR). Qui serve a una cosa sola: `gbm_fisso` è allenato su
candele SIP e giudicato su candele IEX, quindi senza `iex` qualunque differenza dei tre
candidati mescolerebbe il feed con la cosa che si vuole misurare.

**Perché il bersaglio in unità di ATR è un modo diverso di vedere gli stessi dati** (H1 in
`tornate/dic26b/cervello.md`): su 77 titoli con volatilità diverse di un fattore 4-5, una
% assoluta è una scala diversa per ogni titolo, e la soglia al 5% seleziona **per
volatilità** invece che per convinzione. Il modello di produzione `formule_atr` il
bersaglio ce l'ha già in ATR (ricetta V5) — ma sul GBM questa variabile **non è mai stata
isolata**: le tre tracce del 26/07 erano `fisso` (% grezza), `barriera` (etichetta a
triple barriera) e `barriera_atr` (la **barriera** scalata sull'ATR, non il bersaglio di
regressione). Cambia chi vince i 10 posti, che è il punto in cui si decide il conto.

Iperparametri **identici** a `gbm_predittore._nuovo_modello` (1000 alberi richiesti,
`learning_rate` 0,03, 31 foglie, `min_child_samples` 200, `subsample`/`colsample` 0,8,
`n_jobs=1`, seme 0) e **stesso early stopping a 50 giri sulla validazione**: la capacità
la sceglie la stessa procedura che ha tenuto 277 alberi su 1000 in `gbm_fisso`, così la
differenza misurata non è «ho dato più alberi».

Il checkpoint porta `fine_addestramento` e `feed`, che nessun pickle del progetto ha. Il
banco rifiuta qualunque verdetto positivo senza quella data, e ha ragione: un modello
allenato includendo il 2026 renderebbe carta straccia ogni misura fatta sul 2026 senza che
nessuno possa accorgersene.

    python training/decisione/evoluzione/cervello/allena.py --ricetta iex --salva
    python training/decisione/evoluzione/cervello/allena.py --ricetta iexatr --salva
    python training/decisione/evoluzione/cervello/allena.py --ricetta sez --salva
    python training/decisione/evoluzione/cervello/allena.py --ricetta tutte --salva
"""
import os
import sys
import json
import time
import pickle
import logging
import argparse
import datetime as dt
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")       # PRIMA di torch: altrimenti SIGSEGV secco

QUI = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[4]
for p in (str(ROOT), str(QUI)):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np
import pandas as pd
import lightgbm as lgb

import dataset
import fisso

MODELLI = ROOT / "models" / "dic26b"
DECISIONE = ROOT / "models" / "decisione"
SELETTIVITA = (20.0, 10.0, 5.0, 2.0, 1.0)

# Le colonne esterne che il pre-vaglio del 07/12 ha lasciato in piedi: |t| >= 2 sulla
# differenza giornaliera fra terzili estremi, ordine monotono, e **terzili presenti in
# quasi tutte le giornate** (non un filtro sulla data travestito). `gld_dist_ema20` e
# `vixy_atr_pct` sono fuori proprio per questo: 141 e 25 giornate in comune fra i terzili
# estremi su ~1.229, cioè i loro terzili sono blocchi di tempo. `tlt_*` è fuori perché è
# piatto (t = +0,19 in unità di ATR), ed era il meccanismo che avevo pre-registrato.
ESTERNE_TENUTE = ("vixy_ret_1", "vixy_ret_4", "uso_ret_1")

RICETTE = {
    # il metro del feed: la ricetta di `gbm_fisso` identica, su candele IEX
    "iex":     {"gruppi": ("base",), "bersaglio": "pct"},
    "iexatr":  {"gruppi": ("base",), "bersaglio": "atr"},
    # i candidati: il bersaglio di SEGNO (vedi il blocco sotto)
    "segno":   {"gruppi": ("base",), "bersaglio": "segno"},
    "sezione": {"gruppi": ("base", "trasversali"), "bersaglio": "segno"},
    "sezest":  {"gruppi": ("base", "trasversali", "esterne"), "bersaglio": "segno"},
    # gli stessi, ma allenati SOLO sulle candele che il motore può aprire (vedi sotto)
    "orario":    {"gruppi": ("base",), "bersaglio": "segno", "orario": True},
    "orariosez": {"gruppi": ("base", "trasversali"), "bersaglio": "segno", "orario": True},
    "orariopct": {"gruppi": ("base",), "bersaglio": "pct", "orario": True},
    # gli stessi, ma col PARERE di gbm_fisso come colonna (vedi `fisso.py`): la sola leva
    # che alza la sovrapposizione fra le due griglie, e quindi la potenza del banco
    "residuo":    {"gruppi": ("base", "fisso"), "bersaglio": "segno", "orario": True},
    "residuosez": {"gruppi": ("base", "trasversali", "fisso"), "bersaglio": "segno",
                   "orario": True},
    # e la forma forte della stessa idea: non `p_fisso` come colonna fra trenta, ma come
    # PUNTO DI PARTENZA del boosting (`init_score`) — vedi il blocco sotto
    "boost":    {"gruppi": ("base",), "bersaglio": "pct", "orario": True, "boost": True},
    "boostsez": {"gruppi": ("base", "trasversali"), "bersaglio": "pct", "orario": True,
                 "boost": True},
}

# ---------------------------------------------------------------------------
# BOOSTING SOPRA IL CERVELLO CONGELATO (`init_score`)
# ---------------------------------------------------------------------------
# `p_fisso` come colonna fra trenta si è preso il 5,8% dei tagli: il modello l'ha quasi
# ignorato. Come `init_score` non può ignorarlo — è il punto da cui parte, e ogni albero
# impara il RESIDUO di `gbm_fisso`, non il bersaglio.
#
# Due ragioni, e nessuna è «così vinco».
#
# 1. **È l'architettura del progetto.** «Ogni stadio a valle usa modelli congelati dello
#    stadio a monte»: l'occhio non si allena col predittore. Qui il cervello nuovo si mette
#    sopra `gbm_fisso` congelato, invece di rifarlo da zero.
# 2. **È la sola leva sulla POTENZA del banco.** Il banco misura differenze appaiate, e con
#    due griglie quasi disgiunte (5-19% di operazioni in comune) servono 231-302 giorni di
#    borsa per |t| = 2 contro i 233 disponibili. Una griglia che parte da `gbm_fisso` e si
#    muove solo dove ha prove **condivide molto di più**, quindi la varianza da dividere
#    crolla e la differenza diventa misurabile con i giorni che ci sono. È l'avvertenza che
#    il banco scrive da sé: «è l'unica leva che rende il confronto fra griglie avvicinabile».
#
# E non è un filtro: la previsione finale è `p_fisso + correzione`, quindi il cervello può
# **girare il segno** dove la correzione è più grande della previsione di partenza — cosa
# che nessun cancello può fare — e la soglia al 5% si ricalcola sulla distribuzione nuova.
#
# L'avvertenza che va letta accanto al risultato: `gbm_fisso` è allenato fino al 2025-06-30
# su candele SIP, cioè esattamente il nostro train. Le sue previsioni sulle righe di train
# sono DENTRO il campione, quindi il residuo che il modello impara là è un po' più piccolo
# del vero. Validazione (`2sem25`) ed esame (2026) sono fuori dal suo addestramento, quindi
# il verdetto resta onesto.

# ---------------------------------------------------------------------------
# SOLO LE CANDELE CHE IL MOTORE PUÒ APRIRE
# ---------------------------------------------------------------------------
# Il DB IEX contiene il pre e il post mercato: la prima candela è alle 7:00 di New York.
# Il motore apre solo fra le 9:15 e le 15:00 (`iex/config_iex.PRIMA/ULTIMA_CANDELA_SEGNALE`).
# Nel cervello `segno` la colonna più tagliata è `tod` (108 tagli su 29 colonne): il modello
# sta spendendo capacità su un'ora del giorno che per la maggior parte non diventerà mai
# un'operazione. È lo stesso difetto già documentato nel progetto per la SOGLIA del modello
# in produzione («presa su tutte le ore, ed è il motivo per cui a mercato aperto quel
# modello resta quasi muto», `iex/README.md`) — qui applicato all'addestramento, non solo
# alla soglia. Addestrarsi sulle candele che si giocheranno è un modo diverso di leggere gli
# stessi prezzi, e non cambia nessun altro ingrediente.
ORARIO = (9 * 60 + 15, 15 * 60)

# ---------------------------------------------------------------------------
# IL BERSAGLIO DI SEGNO, e il numero che l'ha reso necessario
# ---------------------------------------------------------------------------
# Misurato il 07/12 prima di sceglierlo: con il bersaglio in % grezza e la perdita L2,
# **l'early stopping sulla validazione tiene UN albero su 1000** (e 1 anche col bersaglio
# in unità di ATR). Non è un difetto del codice: la L2 sulla validazione passa da 0,33730
# a 0,33701 fra 1 e 25 alberi, cioè la quarta cifra decimale. Dipende solo da quanti dati
# vecchi entrano nel train: 2020-08 → 1 albero, 2021-06 → 3, 2022-01 → 16, 2023-01 → 25.
#
# **Quindi i 277 alberi di `gbm_fisso` non sono una proprietà misurata dei dati**: sono
# dove la L2 su una finestra ha smesso di scendere, su un segnale 25 volte più piccolo del
# rumore di misura. Con lo stesso codice e candele IEX la stessa procedura tiene 1 albero.
#
# Il bersaglio di segno è la risposta, e il meccanismo è preciso: il conto non incassa il
# rendimento previsto, incassa `segno(previsione) × rendimento`, con una posizione da
# $1.000 sempre uguale. La L2 spende la capacità a indovinare l'ampiezza — che è quasi
# tutta rumore — mentre la log-perdita sul segno la spende sulla direzione, che è la sola
# cosa che il conto usa. Il peso `|rendimento %|` rimette dentro l'informazione che una
# candela da +2% conta più di una da +0,01%, senza chiedere al modello di prevedere quel
# +2%. In unità di % e non di ATR perché la posizione è fissa in dollari: il profitto è
# proporzionale al rendimento in %, non al rendimento in ATR (verificato sulla
# validazione: edge @5% +0,0298%/op col peso in %, +0,0115 col peso in ATR, +0,0291 senza
# peso).
PESO_TETTO = 0.995      # il peso si tronca al 99,5° percentile del train: una candela da
                        # −18% non deve valere 1.800 candele normali

log = logging.getLogger("cervello.allena")


IPER = dict(n_estimators=1000, learning_rate=0.03, num_leaves=31, min_child_samples=200,
            subsample=0.8, colsample_bytree=0.8, random_state=0, n_jobs=1, verbosity=-1)


def nuovo_modello(forma):
    """Gli stessi iperparametri di `gbm_predittore._nuovo_modello`, cambiato solo
    l'obiettivo quando il bersaglio è il segno.

    `n_jobs=1` non è una scelta di prestazioni: con più thread il pool OpenMP di LightGBM
    va in conflitto con quello di PyTorch nello stesso processo e dà un SIGSEGV silenzioso
    (verificato nel progetto). Resta cotto nel pickle, quindi vale anche per ogni
    `predict()` futuro.
    """
    if forma == "segno":
        return lgb.LGBMClassifier(objective="binary", **IPER)
    return lgb.LGBMRegressor(objective="regression", **IPER)


def colonne_di(d, gruppi):
    cols = []
    for g in gruppi:
        if g == "base":
            cols += list(d["cols_base"])
        elif g == "trasversali":
            cols += list(d["cols_trasversali"])
        elif g == "esterne":
            cols += [c for c in ESTERNE_TENUTE if c in d["cols_esterni"]]
        elif g == "fisso":
            cols += list(d.get("cols_fisso", []))
    return cols


def bersaglio(d, forma):
    """Il bersaglio e, per il segno, il peso dei campioni.

    `pct`   = rendimento % a 30 min, quello di `gbm_fisso`
    `atr`   = lo stesso in unità dell'ATR del titolo (ricetta V5 di `formule_atr`)
    `segno` = sale/scende, con peso `|rendimento %|` (vedi il blocco in testa al file)
    """
    if forma == "pct":
        return d["y_pct"].astype(np.float32), None
    if forma == "atr":
        return (d["y_pct"] / (d["atr_pct"] * 100.0 + 1e-6)).astype(np.float32), None
    return (d["y_pct"] > 0).astype(np.int8), np.abs(d["y_pct"]).astype(np.float64)


def direzione(pred, vero):
    tieni = vero != 0
    p, a = np.sign(pred[tieni]), np.sign(vero[tieni])
    acc = float((p == a).mean() * 100)
    su = float((a == 1).mean())
    return acc, max(su, 1 - su) * 100


def allena(d, nome, gruppi, forma, salva=False, sovrascrivi=False, orario=False,
           boost=False):
    cols = colonne_di(d, gruppi)
    i = [d["cols"].index(c) for c in cols]
    X = d["X"][:, i]
    y, peso = bersaglio(d, forma)
    grezzo = d["y_pct"].astype(np.float64)
    # la maschera: le 29 colonne base finite (è quella di `gbm_fisso`) e il bersaglio
    # finito. Le colonne nuove possono essere NaN: LightGBM le manda da un lato e basta,
    # e togliere le righe senza colonna esterna cambierebbe due variabili insieme.
    i_base = [cols.index(c) for c in d["cols_base"] if c in cols]
    ok = np.isfinite(X[:, i_base]).all(axis=1) & np.isfinite(grezzo)
    if forma == "segno":
        ok &= grezzo != 0          # una candela ferma non ha un segno da imparare
    else:
        ok &= np.isfinite(y)
    if orario:
        m = d["minuti_ny"]
        dentro = (m >= ORARIO[0]) & (m <= ORARIO[1])
        log.info(f"  solo le candele che il motore può aprire ({ORARIO[0] // 60}:"
                 f"{ORARIO[0] % 60:02d}–{ORARIO[1] // 60}:{ORARIO[1] % 60:02d} di New York): "
                 f"{dentro.mean() * 100:.1f}% dei campioni")
        ok &= dentro
    tr = (d["split"] == "train") & ok
    va = (d["split"] == "val") & ok
    te = (d["split"] == "test") & ok
    log.info(f"  {nome}: {len(cols)} colonne · bersaglio {forma} · train {tr.sum():,} "
             f"({d['giorno'][tr].min()} → {d['giorno'][tr].max()}) · val {va.sum():,} "
             f"({d['giorno'][va].min()} → {d['giorno'][va].max()}) · test {te.sum():,}")

    extra = {}
    if boost:
        if forma != "pct":
            raise SystemExit("`init_score` si usa col bersaglio in % grezza (stessa unità "
                             "della previsione di gbm_fisso): altrimenti si sommano mele e pere")
        p0 = d["X"][:, d["cols"].index(fisso.COLONNA)].astype(np.float64)
        ok &= np.isfinite(p0)
        tr = (d["split"] == "train") & ok
        va = (d["split"] == "val") & ok
        te = (d["split"] == "test") & ok
        extra["init_score"] = p0[tr]
        extra["eval_init_score"] = [p0[va]]
        log.info(f"  boosting SOPRA gbm_fisso congelato (`init_score`): la previsione "
                 f"finale è p_fisso + correzione · train {tr.sum():,} · val {va.sum():,}")
    if peso is not None:
        tetto = float(np.quantile(peso[tr], PESO_TETTO))
        peso = np.clip(peso, 0.0, tetto)
        extra = {"sample_weight": peso[tr], "eval_sample_weight": [peso[va]]}
        log.info(f"  peso dei campioni = |rendimento %| troncato al {PESO_TETTO:.1%} del "
                 f"train ({tetto:.3f}%); medio {peso[tr].mean():.4f}")

    t0 = time.time()
    modello = nuovo_modello(forma)
    modello.fit(X[tr], y[tr], eval_set=[(X[va], y[va])],
                callbacks=[lgb.early_stopping(50, verbose=False)], **extra)
    alberi = int(modello.best_iteration_)
    log.info(f"  alberi tenuti dall'early stopping sulla validazione: {alberi} su 1000 "
             f"({time.time() - t0:.0f}s)")

    # la previsione, nella convenzione del banco: segno = direzione, |valore| = convinzione.
    # Per il classificatore è `p(sale) − 0,5`, che è esattamente quella convenzione.
    # con `init_score` la `predict` di LightGBM NON rimette dentro il punto di partenza:
    # la previsione del cervello è `p_fisso + correzione`, e va ricomposta qui e nella
    # griglia, o si misurerebbe il residuo al posto della previsione
    if forma == "segno":
        pv = (modello.predict_proba(X[va])[:, 1] - 0.5).astype(np.float32)
    else:
        pv = np.asarray(modello.predict(X[va]), dtype=np.float32)
        if boost:
            pv = (pv + p0[va]).astype(np.float32)
    yv = grezzo[va]
    acc_va, base_va = direzione(pv, yv)
    log.info(f"  validazione (2sem25): direzione {acc_va:.2f}% contro base {base_va:.2f}% "
             f"(→ {acc_va - base_va:+.2f})")

    # la soglia, con la ricetta ESATTA di `filtro_confidenza.soglia_per_copertura`: il
    # quantile di |previsione| sulla VALIDAZIONE, sulle candele con bersaglio non nullo.
    # È la stessa definizione della 0,0624 di `gbm_fisso`, difetto compreso (tutte le ore,
    # non solo quelle in cui il motore apre): cambiarla qui renderebbe le due selettività
    # non confrontabili, che è il contrario di quello che serve.
    sweep = []
    for sel in SELETTIVITA:
        thr = float(np.quantile(np.abs(pv[yv != 0]), 1.0 - sel / 100.0))
        sub = np.abs(pv) >= thr
        prec, _ = direzione(pv[sub], yv[sub]) if sub.any() else (float("nan"), 0.0)
        # il P/L in % del rendimento GREZZO: sempre in % di prezzo, anche quando il modello
        # è allenato in unità di ATR o sul segno, o le righe dello sweep (e i modelli fra
        # loro) non sarebbero confrontabili
        lordo = float((np.sign(pv[sub]) * yv[sub]).sum()) if sub.any() else 0.0
        sweep.append({"target_%": sel, "soglia": round(thr, 6),
                      "copertura_reale_%": round(float(sub.mean() * 100), 1),
                      "preciso_%": round(prec, 1), "trade": int(sub.sum()),
                      "lordo_%": round(lordo, 1),
                      # `netti` esiste perché `posti.soglia_al_5` lo legge per il controllo
                      # contro `esperti.soglia_migliore`. lordo = netto in questa tornata:
                      # nessuna commissione ipotetica, mai. Entrambe le chiavi = il lordo.
                      "netti": {"0.05%": round(lordo, 1), "0.10%": round(lordo, 1)}})
        log.info(f"    @{sel:>4.1f}%: soglia {thr:.4f} · {int(sub.sum()):>6,} candele · "
                 f"{prec:5.2f}% precise · lordo {lordo:+.0f}%")
    soglia_5 = [s for s in sweep if s["target_%"] == 5.0][0]["soglia"]

    importanza = sorted(zip(cols, modello.feature_importances_), key=lambda x: -x[1])
    log.info("  colonne più importanti: " + ", ".join(f"{n}={v}" for n, v in importanza[:8]))
    nuove = [c for c in cols if c not in d["cols_base"]]
    if nuove:
        tot = int(sum(modello.feature_importances_)) or 1
        quota = sum(v for n, v in importanza if n in nuove) / tot * 100
        log.info(f"  quota dei tagli sulle {len(nuove)} colonne NUOVE: {quota:.1f}% "
                 f"(" + ", ".join(f"{n}={v}" for n, v in importanza if n in nuove) + ")")

    meta = {
        "model": modello, "names": cols, "horizon": dataset.H, "timeframe": "15m",
        "target": f"dic26b:{forma}", "bersaglio": forma, "ricetta": nome,
        "fine_addestramento": d["taglio"], "feed": "iex",
        "inizio_validazione": str(pd.Timestamp(d["taglio"]) + pd.Timedelta(days=1))[:10],
        "fine_validazione": d["fine_val"], "soglie": {str(s["target_%"]): s["soglia"] for s in sweep},
        "soglia_5": soglia_5, "alberi": alberi, "stride": d["stride"],
        "solo_orario_motore": bool(orario), "orario_motore": list(ORARIO) if orario else None,
        "boost_su_gbm_fisso": bool(boost),
        "campioni_train": int(tr.sum()), "campioni_val": int(va.sum()),
        "db": d["db"], "generato_il": dt.date.today().isoformat(),
        "acc_validazione_%": round(acc_va, 2), "base_validazione_%": round(base_va, 2),
        "importanza": {n: int(v) for n, v in importanza},
        "nota": ("tornata dic26b, pezzo CERVELLO. Allenato su candele IEX (il banco e il "
                 "motore virtuale decidono su IEX; gbm_fisso è allenato su SIP). Taglio "
                 "2025-06-30 = training/config.TRAIN_END: con quel taglio sco26, con26, "
                 "nuovo e la finestra live restano tutti fuori dall'addestramento. "
                 "Validazione = 2sem25, la stessa su cui gbm_fisso ha scelto i suoi 277 "
                 "alberi (early stopping) e la sua soglia."),
    }
    esito = {"nome": nome, "colonne": len(cols), "bersaglio": forma, "alberi": alberi,
             "acc_val": acc_va, "base_val": base_va, "soglia_5": soglia_5, "meta": meta,
             "sweep": sweep, "importanza": importanza}

    if salva:
        MODELLI.mkdir(parents=True, exist_ok=True)
        out = MODELLI / f"predittore_gbm_{nome}_15m_h{dataset.H}.pkl"
        if out.exists() and not sovrascrivi:
            raise SystemExit(f"{out} esiste già: i modelli non si sovrascrivono "
                             f"(usa --sovrascrivi)")
        with open(out, "wb") as fh:
            pickle.dump(meta, fh, protocol=4)
        # `posti._stimatore_pkl` chiama SEMPRE `soglia_al_5` (dentro un `setdefault`, che
        # valuta l'argomento anche quando la chiave c'è già): senza questo JSON un pickle
        # nuovo muore al caricamento sul percorso canonico. Il label è lo stem meno
        # `predittore_`.
        DECISIONE.mkdir(parents=True, exist_ok=True)
        label = out.stem[len("predittore_"):]
        json.dump({"modello": out.name, "orizzonte": dataset.H,
                   "acc_tutto": round(acc_va, 1), "feed": "iex",
                   "fine_addestramento": d["taglio"],
                   "misurato_su": "validazione 2sem25 (2025-07-01 → 2025-12-31), candele IEX",
                   "nota": "lordo = netto: le due chiavi di `netti` sono lo stesso lordo, "
                           "nessuna commissione ipotetica (regola della tornata dic26b)",
                   "sweep": sweep},
                  open(DECISIONE / f"filtro_{label}.json", "w"), indent=1)
        log.info(f"  ✓ salvato {out.relative_to(ROOT)} e models/decisione/filtro_{label}.json")
        esito["file"] = str(out.relative_to(ROOT))
    return esito


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s",
                        datefmt="%H:%M:%S",
                        handlers=[logging.StreamHandler(),
                                  logging.FileHandler(ROOT / "logs" / "cervello_dic26b.log")],
                        force=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--ricetta", default="tutte",
                    choices=list(RICETTE) + ["tutte"], help="quale cervello allenare")
    ap.add_argument("--salva", action="store_true")
    ap.add_argument("--sovrascrivi", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    d = dataset.carica()
    log.info("=" * 96)
    log.info(f"CERVELLI dic26b · {len(d['X']):,} campioni · taglio {d['taglio']} · "
             f"validazione {d['taglio']}+1 → {d['fine_val']} · feed {d['feed']}")

    nomi = list(RICETTE) if args.ricetta == "tutte" else [args.ricetta]
    esiti = {}
    for nome in nomi:
        spec = RICETTE[nome]
        log.info(f"--- {nome} ---")
        esiti[nome] = allena(d, nome, spec["gruppi"], spec["bersaglio"],
                             args.salva, args.sovrascrivi, spec.get("orario", False),
                             spec.get("boost", False))

    log.info("")
    log.info("  RIEPILOGO (la validazione ha scelto alberi e soglia: non è una prova)")
    log.info("\n" + pd.DataFrame([{k: e[k] for k in
                                   ("nome", "colonne", "bersaglio", "alberi", "acc_val",
                                    "base_val", "soglia_5")} for e in esiti.values()]
                                 ).to_string(index=False))
    log.info(f"=== fatto in {time.time() - t0:.0f}s ===")


if __name__ == "__main__":
    main()
