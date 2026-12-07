"""
Tutti i cervelli `dic26b` su una tabella, e la domanda che conta: **il segno della
differenza dipende dal cervello o dalla finestra?**

Perché questo file esiste. Ogni cervello, da solo, dà un verdetto. Ma dieci cervelli che
differiscono per bersaglio, colonne e ore di addestramento, e che si comportano **tutti
allo stesso modo** rispetto alla finestra, dicono una cosa che nessuno di loro dice da
solo: che la differenza misurata non è una proprietà del cervello.

Legge i `data/processed/dic26b/cervello_*_banco.json` scritti da `giudica.py` e stampa:

1. una riga per cervello, con il verdetto e le quattro finestre;
2. il **confronto appaiato a pari numero di operazioni** finestra per finestra, che è il
   numero su cui `banco.verdetto_griglia` boccia;
3. quante volte il segno di quella differenza **cambia** fra `sco26` e `con26`.

    python training/decisione/evoluzione/cervello/confronto.py
"""
import sys
import json
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

DATI = ROOT / "data" / "processed" / "dic26b"
FINESTRE = ("sco26", "con26", "nuovo", "live26")


def raccogli():
    righe = []
    for f in sorted(DATI.glob("cervello_*_banco.json")):
        d = json.load(open(f))
        a = next(iter(d["info"]["anni"].values()))
        ck = a.get("checkpoint", {})
        r = {"cervello": d["cervello"], "esito": d["esito"],
             "fine_addestr.": d["fine_addestramento"],
             "colonne": ck.get("cols"), "alberi": ck.get("alberi"),
             "bersaglio": ck.get("bersaglio"),
             "soglia": a["soglia_nuovo"], "op": a["op_nuovo"],
             "op_gbm_fisso": a["op_vecchio"],
             "sovrapp_%": a["sovrapposizione"]["pct_vecchio"],
             "concordi_%": a["sovrapposizione"]["concordi_pct"],
             "ripetizioni": d["ripetizioni"]}
        for w in FINESTRE:
            e = d["periodi"].get(w)
            if not e:
                continue
            r[f"{w}_nuovo$"] = e["nuovo_pnl"]
            r[f"{w}_vecchio$"] = e["vecchio_pnl"]
            r[f"{w}_perc"] = e["percentile_nuovo"]
            r[f"{w}_perc_vecchio"] = e["percentile_vecchio"]
            r[f"{w}_pari$"] = e["appaiato_pari"]["diff"]
            r[f"{w}_pari_t"] = e["appaiato_pari"]["t"]
            r[f"{w}_t"] = e["appaiato"]["t"]
        righe.append(r)
    return pd.DataFrame(righe)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(DATI / "cervello_confronto.csv"))
    args = ap.parse_args()
    t = raccogli()
    if t.empty:
        raise SystemExit(f"nessun verdetto in {DATI}")

    print("\n=== I CERVELLI, E COSA SONO ===")
    print(t[["cervello", "esito", "fine_addestr.", "bersaglio", "colonne", "alberi",
             "op", "op_gbm_fisso", "sovrapp_%", "concordi_%", "ripetizioni"]].to_string(index=False))

    print("\n=== GUADAGNO PER FINESTRA (nuovo contro gbm_fisso, pari selettività 5%) ===")
    col = ["cervello"] + [f"{w}_nuovo$" for w in FINESTRE]
    print(t[col].to_string(index=False))
    rif = t.iloc[0]
    print("  gbm_fisso sulle stesse finestre: " +
          " · ".join(f"{w} {rif[f'{w}_vecchio$']:+.0f}$" for w in FINESTRE))

    print("\n=== DIFFERENZA APPAIATA A PARI NUMERO DI OPERAZIONI (il numero che boccia) ===")
    col = ["cervello"] + [f"{w}_pari$" for w in FINESTRE] + [f"{w}_pari_t" for w in ("sco26", "con26")]
    print(t[col].to_string(index=False))

    print("\n=== PERCENTILE CONTRO LE GRIGLIE FINTE (serve >= 95 in sco26 E con26) ===")
    col = ["cervello"] + [f"{w}_perc" for w in FINESTRE]
    print(t[col].to_string(index=False))
    print("  gbm_fisso contro le finestre del PRIMO file: " +
          " · ".join(f"{w} {rif[f'{w}_perc_vecchio']:.0f}°" for w in FINESTRE))

    print("\n=== IL SEGNO DELLA DIFFERENZA CAMBIA FRA sco26 E con26? ===")
    s, c = t["sco26_pari$"], t["con26_pari$"]
    cambia = (s > 0) & (c < 0)
    print(f"  cervelli con sco26 > 0 e con26 < 0: {int(cambia.sum())} su {len(t)}")
    print(f"  cervelli con sco26 > 0: {int((s > 0).sum())} · con con26 > 0: {int((c > 0).sum())}")
    print(f"  correlazione fra le due colonne: {float(s.corr(c)):+.3f}")
    print("  (`gbm_fisso` sta al "
          f"{rif['sco26_perc_vecchio']:.0f}° percentile contro le proprie griglie finte in "
          f"sco26 e al {rif['con26_perc_vecchio']:.0f}° in con26: la finestra decide anche "
          "per lui)")

    Path(args.csv).parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(args.csv, index=False)
    print(f"\n  scritto {args.csv}")


if __name__ == "__main__":
    main()
