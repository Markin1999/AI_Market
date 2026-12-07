"""
PRE-VAGLIO di H2: il rientro è **condizionale** allo stato degli strumenti esterni?

L'ipotesi, per esteso in `tornate/dic26b/cervello.md` §1: `gbm_fisso` è un modello di
rientro (91,5% delle previsioni va contro lo spostamento appena avvenuto) e scommettere
sul rientro è scommettere che lo spostamento non ha una causa che persiste. Se i titoli di
Stato distinguono un ri-prezzamento macro da un flusso di vendite forzate — cosa che il
lato azionario non fa, ed è il motivo strutturale per cui la sezione trasversale dei 77 è
vuota — allora **l'edge del rientro deve cambiare** fra gli stati di TLT. Se non cambia,
nessun albero impara una relazione che nei dati non c'è, e H2 è chiusa **senza spendere
un addestramento**.

**Dove si misura, e perché non brucia niente.** Solo sul **train** (≤ 2025-06-30), cioè
le candele che il modello studia comunque. Non è una finestra vergine e non pretende di
esserlo: è il posto dove si ha il diritto di guardare. `2sem25` è la validazione (dove
`gbm_fisso` ha scelto `k` **e** il numero di alberi, verificato da CERCA nel codice),
`sco26`/`con26`/`nuovo`/`live26` sono l'esame e qui non si toccano.

**L'errore standard è per giornata, non per campione.** Con correlazione media +0,22 fra i
77 titoli nella stessa candela (~4,3 titoli scorrelati su 77), una t calcolata sui
campioni è gonfiata di ~4 volte. Qui ogni giornata di borsa è un'osservazione: media
dell'edge nel giorno, poi t sulla serie dei giorni. È la stessa convenzione delle
differenze appaiate del banco.

**Il numero che chiude H2, scritto prima di guardarlo:** nessuna colonna esterna con uno
scarto fra terzili estremi di almeno **2 errori standard giornalieri** e un ordine
**monotono** sui tre terzili. Un solo terzile strano non è una relazione.

    python training/decisione/evoluzione/cervello/prevaglio.py
"""
import os
import sys
import json
import logging
import argparse
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

QUI = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[4]
for p in (str(ROOT), str(QUI)):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np
import pandas as pd

import dataset

log = logging.getLogger("cervello.prevaglio")


def edge_per_giorno(segno, y, giorno):
    """La serie giornaliera dell'edge: media di `segno · y` dentro ogni giornata."""
    s = pd.Series(segno * y, index=pd.Index(giorno, name="g"))
    return s.groupby(level=0).mean()


def t_appaiata(a, b):
    """t della differenza fra due serie giornaliere, sui giorni in comune."""
    comuni = a.index.intersection(b.index)
    if len(comuni) < 10:
        return 0.0, 0.0, len(comuni)
    d = (a.loc[comuni] - b.loc[comuni]).astype(float)
    se = d.std(ddof=1) / np.sqrt(len(d))
    return (float(d.mean()), float(d.mean() / se) if se else 0.0, len(d))


def prova_colonna(X, i, segno, y, giorno, nome):
    """Lo stesso segnale di rientro, dentro i tre terzili di una colonna esterna."""
    v = X[:, i]
    ok = np.isfinite(v)
    if ok.sum() < 5000:
        return None
    q1, q2 = np.quantile(v[ok], [1 / 3, 2 / 3])
    gruppi = {
        "T1 (basso)": ok & (v <= q1),
        "T2 (medio)": ok & (v > q1) & (v <= q2),
        "T3 (alto)": ok & (v > q2),
    }
    serie = {k: edge_per_giorno(segno[m], y[m], giorno[m]) for k, m in gruppi.items()}
    medie = {k: float(s.mean()) for k, s in serie.items()}
    diff, t, n = t_appaiata(serie["T3 (alto)"], serie["T1 (basso)"])
    ordinata = (medie["T1 (basso)"] <= medie["T2 (medio)"] <= medie["T3 (alto)"]) or \
               (medie["T1 (basso)"] >= medie["T2 (medio)"] >= medie["T3 (alto)"])
    return {"colonna": nome, "campioni": int(ok.sum()), "giorni": n,
            "soglie_terzili": [round(float(q1), 6), round(float(q2), 6)],
            "edge_T1": round(medie["T1 (basso)"], 5), "edge_T2": round(medie["T2 (medio)"], 5),
            "edge_T3": round(medie["T3 (alto)"], 5),
            "scarto_T3_T1": round(diff, 5), "t": round(t, 2), "monotono": bool(ordinata)}


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s",
                        datefmt="%H:%M:%S", force=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--unita", choices=["pct", "atr"], default="atr",
                    help="bersaglio in % grezza o in unità dell'ATR del titolo (default atr)")
    ap.add_argument("--out", default=str(ROOT / "data" / "processed" / "dic26b" /
                                        "cervello_prevaglio_esterni.json"))
    args = ap.parse_args()

    d = dataset.carica()
    tr = d["split"] == "train"
    X, giorno = d["X"][tr], d["giorno"][tr]
    y_pct, atrp = d["y_pct"][tr], d["atr_pct"][tr]
    y = y_pct if args.unita == "pct" else (y_pct / (atrp * 100.0 + 1e-6))
    i_ret1 = d["cols_base"].index("ret_1")
    segno = -np.sign(X[:, i_ret1])              # il RIENTRO: contro lo spostamento appena avvenuto
    segno[segno == 0] = 0.0

    base = edge_per_giorno(segno, y, giorno)
    log.info("=" * 96)
    log.info(f"PRE-VAGLIO H2 · train {giorno.min()} → {giorno.max()} · bersaglio in "
             f"{'% grezza' if args.unita == 'pct' else 'unità di ATR'}")
    se = base.std(ddof=1) / np.sqrt(len(base))
    log.info(f"  edge del rientro nudo (-sign(ret_1)): {base.mean():+.5f} per operazione · "
             f"{len(base)} giorni · t {base.mean() / se:+.2f}")
    log.info(f"  campioni: {len(X):,} · con tutte le esterne finite: "
             f"{np.isfinite(X[:, len(d['cols_base']):]).all(axis=1).mean() * 100:.1f}%")

    candidate = list(d["cols_esterni"]) + list(d.get("cols_trasversali", []))
    righe = []
    for nome in candidate:
        r = prova_colonna(X, d["cols"].index(nome), segno, y, giorno, nome)
        if r:
            righe.append(r)
    tab = pd.DataFrame(righe).sort_values("t", key=abs, ascending=False)
    log.info("\n" + tab.to_string(index=False))

    passano = tab[(tab["t"].abs() >= 2.0) & tab["monotono"]]
    log.info("")
    if len(passano):
        log.info(f"  {len(passano)} colonne passano il pre-vaglio (|t| ≥ 2 e monotone): "
                 f"{', '.join(passano['colonna'])}")
    else:
        log.info("  NESSUNA colonna passa il pre-vaglio (|t| ≥ 2 e monotona): il rientro NON è "
                 "condizionale allo stato degli strumenti esterni, nel train, in questa forma.")
    log.info("=" * 96)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    json.dump({"misurato_su": "train (≤ 2025-06-30), candele IEX, griglia non coinvolta",
               "unita_bersaglio": args.unita,
               "edge_rientro_nudo": round(float(base.mean()), 5),
               "giorni": int(len(base)),
               "criterio": "|t| >= 2 sulla differenza giornaliera T3-T1 E ordine monotono",
               "passano": passano["colonna"].tolist(),
               "colonne": righe}, open(out, "w"), indent=1)
    log.info(f"  scritto {out}")


if __name__ == "__main__":
    main()
