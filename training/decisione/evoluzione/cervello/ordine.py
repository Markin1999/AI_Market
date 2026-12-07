"""
La misura che conta per la leva ORDINAMENTO: **dentro il giro, fra i soli candidati sopra
soglia, la convinzione correla col guadagno?**

Perché questa e non il $/op. Il banco ha misurato due cose che spostano la domanda:

1. **I dieci posti sono saturi.** La coda decide nel 17,0% dei giri in generale, ma alle
   **09:30** `gbm_fisso` ha **26 candidati per 3 posti** e la coda decide nell'**80,7%**
   dei giri; alle 09:45/10:00/10:30 i posti liberi mediani sono **zero**. Quindi una
   regola che blocca un segnale non toglie un'operazione: **ne riassegna una**.
2. **Il pozzo è profondo solo per l'ordinamento.** L'oracolo che bara fa +1,4622 $/op in
   `con26` contro un base di −0,0237 **a pari operazioni** (4.587 contro 4.587): 60-70
   volte l'edge del conto. Quel tetto non esiste per la famiglia dei tagli — un taglio
   cambia *quante* operazioni fai — ed esiste solo per **quali** segnali diventano
   operazioni a pari numero.

Quindi un cervello non va giudicato su quanto predice bene in media su tutte le celle, ma
su una cosa molto più stretta: **ordina meglio dell'alfabeto i candidati che nello stesso
giro si contendono i posti?** Un cervello che alza l'accuratezza media senza cambiare
l'ordine fra i contesi non vale niente per questa leva; uno che predice peggio in media ma
distingue meglio **fra i candidati sopra soglia dello stesso giro** vale tutto.

Il riferimento, misurato dal pezzo BANCO: la convinzione di `gbm_fisso` lì correla
**−0,015** — i più convinti non sono i migliori. **Qualunque cosa batta zero su questa
misura è informazione nuova.**

### Come si misura, e le scelte dichiarate

- **Prezzi tradeable, mai il prezzo del segnale**: entrata `O[r+1]`, uscita `O[r+3]` (due
  passi di 15 minuti = la tenuta di 30), dove `r` è la riga del giro. È la convenzione di
  `simula_posti` per l'entrata e la stessa che CERCA ha usato per le misure per segnale.
  Non è il conto del motore (che intreccia chiusure e aperture e ha i 10 posti): è la
  domanda «fra questi candidati, chi avrebbe reso di più», che è la domanda
  dell'ordinamento.
- **Guadagno firmato**: `segno(previsione) × (O[r+3]/O[r+1] − 1)`. In punti base.
- **Correlazione dentro il giro**, fra `|previsione|` (la convinzione, cioè quello che la
  coda ordinerebbe) e il guadagno firmato. Pearson e di rango. Si tiene un giro solo se ha
  almeno `MIN_CAND` candidati: con due candidati la correlazione è ±1 per costruzione.
- **La media è sui giri**, non sulle celle: un giro è l'unità in cui la contesa avviene, e
  pesare per celle darebbe tutto il peso ai giri affollati.

    python training/decisione/evoluzione/cervello/ordine.py --cervello orariosez
    python training/decisione/evoluzione/cervello/ordine.py --cervello tutti
"""
import os
import sys
import json
import logging
import argparse
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

QUI = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[4]
for p in (str(ROOT), str(QUI), str(ROOT / "training" / "decisione" / "autopsia"),
          str(ROOT / "training" / "decisione" / "evoluzione")):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np
import pandas as pd
from scipy import stats

import posti
import banco
import griglia

MODELLI = ROOT / "models" / "dic26b"
GBM_FISSO = "models/predittore_gbm_15m_h2.pkl"
DATI = ROOT / "data" / "processed" / "dic26b"
MIN_CAND = 4          # sotto 4 candidati la correlazione dentro il giro non dice niente

log = logging.getLogger("cervello.ordine")


def dentro_il_giro(d, P, soglia):
    """Per ogni giro: convinzione e guadagno firmato dei candidati sopra soglia."""
    O, ultima, apre = d["O"], d["ultima"], d["apre"]
    n_righe = len(d["idx_ns"])
    fuori = []
    for r in d["righe_giro"]:
        if not apre[r] or r + 3 >= n_righe:
            continue
        u = ultima[r]
        j = np.flatnonzero(u >= 0)
        if len(j) == 0:
            continue
        pred = P[u[j], j]
        entra, esce = O[r + 1, j], O[r + 3, j]
        tieni = (np.isfinite(pred) & (np.abs(pred) >= soglia)
                 & np.isfinite(entra) & np.isfinite(esce) & (entra > 0))
        if tieni.sum() < MIN_CAND:
            continue
        pred, entra, esce = pred[tieni], entra[tieni], esce[tieni]
        guadagno = np.sign(pred) * (esce / entra - 1.0) * 1e4      # punti base
        fuori.append({"riga": int(r), "data": d["data_ny"][r], "minuti": int(d["minuti"][r]),
                      "n": int(tieni.sum()), "conv": np.abs(pred), "gain": guadagno})
    return fuori


def correlazioni(giri, etichetta=""):
    """Le correlazioni dentro il giro, mediate sui giri, con la loro t."""
    pear, spear, n = [], [], []
    for g in giri:
        c, y = g["conv"], g["gain"]
        if np.std(c) == 0 or np.std(y) == 0:
            continue
        pear.append(float(np.corrcoef(c, y)[0, 1]))
        spear.append(float(stats.spearmanr(c, y).statistic))
        n.append(g["n"])
    if not pear:
        return None
    pear, spear = np.asarray(pear), np.asarray(spear)
    def riga(v):
        se = v.std(ddof=1) / np.sqrt(len(v))
        return round(float(v.mean()), 4), round(float(v.mean() / se), 2) if se else 0.0
    mp, tp = riga(pear)
    ms, ts = riga(spear)
    return {"dove": etichetta, "giri": len(pear), "candidati_mediani": int(np.median(n)),
            "pearson": mp, "t_pearson": tp, "rango": ms, "t_rango": ts,
            "giri_positivi_%": round(float((pear > 0).mean() * 100), 1)}


def misura(nome, percorso, anno=2026):
    d = banco.griglia_di_base(posti.carica(anno), anno, GBM_FISSO, None)
    if nome == "gbm_fisso":
        P, soglia = d["P"], float(d["soglia"])
    else:
        P, ck = griglia.previsioni(d, percorso, anno)
        soglia = float(ck["soglia_5"])
    giri = dentro_il_giro(d, P, soglia)
    righe = []
    fette = {"tutto il 2026": lambda g: True,
             "sco26": lambda g: g["data"] <= pd.Timestamp("2026-06-30").date(),
             "con26": lambda g: (pd.Timestamp("2026-07-01").date() <= g["data"]
                                 <= pd.Timestamp("2026-10-15").date()),
             "nuovo (dal 16/10)": lambda g: g["data"] >= pd.Timestamp("2026-10-16").date(),
             "solo le 09:30": lambda g: g["minuti"] == 9 * 60 + 30}
    for et, f in fette.items():
        r = correlazioni([g for g in giri if f(g)], et)
        if r:
            righe.append({"cervello": nome, **r})
    return righe


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s",
                        datefmt="%H:%M:%S", force=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--cervello", required=True, help="nome della ricetta, o 'tutti'")
    ap.add_argument("--anno", type=int, default=2026)
    args = ap.parse_args()

    quali = [("gbm_fisso", None)]
    if args.cervello == "tutti":
        quali += [(p.stem.replace("predittore_gbm_", "").replace("_15m_h2", ""), p)
                  for p in sorted(MODELLI.glob("predittore_gbm_*_15m_h2.pkl"))]
    else:
        quali += [(args.cervello, MODELLI / f"predittore_gbm_{args.cervello}_15m_h2.pkl")]

    righe = []
    for nome, percorso in quali:
        log.info(f"--- {nome} ---")
        righe += misura(nome, percorso, args.anno)
    t = pd.DataFrame(righe)
    log.info("")
    log.info("  CORRELAZIONE DENTRO IL GIRO fra convinzione e guadagno firmato "
             "(prezzi tradeable O[r+1]→O[r+3], media sui giri)")
    log.info("\n" + t.to_string(index=False))
    log.info("")
    log.info("  Il riferimento: la convinzione di gbm_fisso dentro il giro correla ~-0,015 "
             "(misura del pezzo BANCO). Qualunque cosa sopra zero è informazione nuova per "
             "la leva ORDINAMENTO.")
    DATI.mkdir(parents=True, exist_ok=True)
    f = DATI / "cervello_ordine_dentro_il_giro.csv"
    t.to_csv(f, index=False)
    log.info(f"  scritto {f}")


if __name__ == "__main__":
    main()
