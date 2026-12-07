"""
Porta un cervello `dic26b` davanti al banco, senza toccare il banco.

`banco.py --modello` non può caricare un cervello con colonne nuove, perché passa da
`posti.previsioni` (vedi `griglia.py`). Quindi qui si usa `banco.py` **come libreria**:
`griglia_di_base`, `conto_griglia`, `calibra_soglia`, `griglie_finte`, `per_periodo`,
`appaiato`, `potenza`, `sovrapposizione`, `verdetto_griglia`, `quaderno_griglia`. Il corpo
di `giudica_griglia` è ripetuto qui riga per riga con una sola differenza — da dove viene
`P2` — e i **criteri non sono toccati**: il verdetto lo scrive `banco.verdetto_griglia`,
non questo file.

Il lato VECCHIO del confronto è **`gbm_fisso`**, non `formule_atr`: un cervello pensato per
`gbm_fisso` va confrontato con `gbm_fisso`, sulla stessa griglia e sugli stessi giorni
(`--sopra models/predittore_gbm_15m_h2.pkl`, soglia 0,0624 = 5% di selettività).

Il confronto si fa **due volte**, come il banco: a pari selettività (ciascuno la sua
`soglia_5`, calcolata sulla propria validazione con la stessa funzione) e a pari **numero
di operazioni** (la soglia del nuovo ricalibrata sul conteggio del vecchio). La seconda
separa «sceglie meglio» da «sceglie meno», e con l'edge vicino a zero fare meno operazioni
migliora il conto da solo.

    python training/decisione/evoluzione/cervello/giudica.py --cervello sezione
    python training/decisione/evoluzione/cervello/giudica.py --cervello tutti --veloce
"""
import os
import sys
import time
import json
import pickle
import logging
import argparse
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")       # PRIMA di torch: altrimenti SIGSEGV
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

QUI = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[4]
for p in (str(ROOT), str(QUI), str(ROOT / "training" / "decisione" / "autopsia"),
          str(ROOT / "training" / "decisione" / "evoluzione")):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np
import pandas as pd

import posti
import banco
import griglia

MODELLI = ROOT / "models" / "dic26b"
GBM_FISSO = "models/predittore_gbm_15m_h2.pkl"
DATI = ROOT / "data" / "processed" / "dic26b"

log = logging.getLogger("cervello.giudica")


def giudica_griglia_mia(percorso, anni, ripetizioni, nome):
    """Il corpo di `banco.giudica_griglia`, con `P2` dal nostro produttore di griglia.

    Tutto il resto — griglie finte, calibrazione a pari operazioni, differenze appaiate,
    potenza, avvertenze — viene da `banco`, non da qui.
    """
    esiti = {}
    info = {"modello": str(percorso), "fine_addestramento": None,
            "base": banco.nome_griglia(GBM_FISSO),
            "avvertenze": list(banco.AVVERTENZE_GRIGLIA), "anni": {}}
    for anno in anni:
        log.info(f"  --- {anno} ---")
        d = banco.griglia_di_base(posti.carica(anno), anno, GBM_FISSO, None)
        P2, ck = griglia.previsioni(d, percorso, anno)
        if info["fine_addestramento"] is None and ck.get("fine_addestramento"):
            info["fine_addestramento"] = str(ck["fine_addestramento"])

        s1 = float(d["soglia"])                 # gbm_fisso: 0,0624 = 5% di selettività
        s2 = float(ck["soglia_5"])              # il nuovo: il suo 5%, sulla SUA validazione
        seg1, _ = banco.segnali_griglia(d, d["P"], s1, anno)
        seg2, _ = banco.segnali_griglia(d, P2, s2, anno)
        log.info(f"  soglie: gbm_fisso {s1:.4f} · {nome} {s2:.4f} — unità diverse, non "
                 f"confrontabili · segnali: {int(seg1.sum()):,} contro {int(seg2.sum()):,}")

        vecchio = posti.simula_posti(d)
        nuovo = banco.conto_griglia(d, P2, s2)
        s2_pari, pari = banco.calibra_soglia(d, P2, len(vecchio), anno)
        finte = banco.griglie_finte(d, P2, s2, ripetizioni, anno)

        p_v = banco.per_periodo(vecchio, d, anno)
        p_n = banco.per_periodo(nuovo, d, anno)
        p_p = banco.per_periodo(pari, d, anno)
        info["anni"][anno] = {
            "soglia_vecchio": round(s1, 6), "soglia_nuovo": round(s2, 6),
            "soglia_pari_op": round(s2_pari, 6),
            "segnali_vecchio": int(seg1.sum()), "segnali_nuovo": int(seg2.sum()),
            "op_vecchio": int(len(vecchio)), "op_nuovo": int(len(nuovo)),
            "op_pari": int(len(pari)), "griglie_finte": int(len(finte)),
            "giorni_griglia": len(d["giorni_borsa"]),
            "sovrapposizione": banco.sovrapposizione(vecchio, nuovo),
            "sovrapposizione_pari": banco.sovrapposizione(vecchio, pari),
            "checkpoint": {k: str(ck[k]) for k in
                           ("timeframe", "horizon", "bersaglio", "alberi", "feed",
                            "fine_addestramento") if k in ck},
        }
        info["anni"][anno]["checkpoint"]["cols"] = len(ck["names"])

        for periodo, da, al in banco.PERIODI[anno]:
            c, cop = finte[periodo], finte[f"op_{periodo}"]
            val = p_n[periodo]["pnl"]
            esiti[periodo] = {
                "vecchio_pnl": p_v[periodo]["pnl"], "nuovo_pnl": val,
                "pari_pnl": p_p[periodo]["pnl"],
                "vecchio_op": p_v[periodo]["op"], "nuovo_op": p_n[periodo]["op"],
                "pari_op": p_p[periodo]["op"],
                "vecchio_medio": p_v[periodo]["medio"], "nuovo_medio": p_n[periodo]["medio"],
                "pari_medio": p_p[periodo]["medio"],
                "vecchio_vinte_pct": p_v[periodo]["vinte_pct"],
                "nuovo_vinte_pct": p_n[periodo]["vinte_pct"],
                "pari_vinte_pct": p_p[periodo]["vinte_pct"],
                "finte_mediana": round(float(c.median()), 2),
                "finte_5pct": round(float(c.quantile(.05)), 2),
                "finte_95pct": round(float(c.quantile(.95)), 2),
                "finte_op_mediana": int(cop.median()) if len(cop) else 0,
                "percentile_nuovo": round(float((c < val).mean() * 100), 1),
                "percentile_vecchio": round(float((c < p_v[periodo]["pnl"]).mean() * 100), 1),
                "p": round(float((c >= val).mean()), 3),
                "appaiato": banco.appaiato(vecchio, nuovo, d, da, al),
                "appaiato_pari": banco.appaiato(vecchio, pari, d, da, al),
            }
            esiti[periodo]["potenza"] = banco.potenza(esiti[periodo]["appaiato"])
            esiti[periodo]["potenza_pari"] = banco.potenza(esiti[periodo]["appaiato_pari"])
    return esiti, info


def main():
    (ROOT / "logs").mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s",
                        datefmt="%H:%M:%S",
                        handlers=[logging.StreamHandler(),
                                  logging.FileHandler(ROOT / "logs" / "cervello_dic26b.log")],
                        force=True)
    ap = argparse.ArgumentParser()
    ap.add_argument("--cervello", required=True,
                    help="nome della ricetta (es. sezione) o percorso del pickle, o 'tutti'")
    ap.add_argument("--ripetizioni", type=int, default=banco.RIPETIZIONI)
    ap.add_argument("--anni", default="2026", help="anni da misurare, separati da virgola")
    ap.add_argument("--veloce", action="store_true", help="30 griglie finte (sviluppo)")
    ap.add_argument("--no-quaderno", action="store_true")
    args = ap.parse_args()

    if args.cervello == "tutti":
        quali = sorted(p.stem.replace("predittore_gbm_", "").replace("_15m_h2", "")
                       for p in MODELLI.glob("predittore_gbm_*_15m_h2.pkl"))
    else:
        quali = [args.cervello]
    ripetizioni = 30 if args.veloce else args.ripetizioni
    anni = [int(a) for a in args.anni.split(",")]

    for nome in quali:
        # `is_file()` e non `exists()`: `iex` è anche una CARTELLA del progetto, e con
        # `exists()` il nome della ricetta `iex` diventava un percorso di directory
        percorso = (Path(nome) if Path(nome).is_file()
                    else MODELLI / f"predittore_gbm_{nome}_15m_h2.pkl")
        if not percorso.exists():
            raise SystemExit(f"cervello inesistente: {percorso}")
        t0 = time.time()
        log.info("=" * 110)
        log.info(f"BANCO (libreria) · cervello '{nome}' contro 'gbm_fisso' · "
                 f"{ripetizioni} griglie finte · anni {anni}")
        esiti, info = giudica_griglia_mia(percorso, anni, ripetizioni, nome)
        esito, motivi = banco.verdetto_griglia(esiti, info)
        banco.stampa_griglia(esiti, info, esito, motivi)

        DATI.mkdir(parents=True, exist_ok=True)
        fuori = DATI / f"cervello_{nome}_banco.json"
        json.dump({"cervello": nome, "esito": esito, "motivi": motivi,
                   "fine_addestramento": info["fine_addestramento"],
                   "info": info, "periodi": esiti, "ripetizioni": ripetizioni},
                  open(fuori, "w"), indent=1, default=str)
        log.info(f"  scritto {fuori}")

        if not args.no_quaderno:
            banco.quaderno_griglia({
                "nome": f"griglia:cervello_{nome}",
                "autore": "pezzo CERVELLO (tornata dic26b)",
                "ipotesi": f"il cervello '{nome}' prevede meglio di gbm_fisso, sulla stessa "
                           f"griglia e sugli stessi giorni, a pari selettività",
                "perche": "bersaglio di SEGNO pesato su |rendimento %| (la L2 con early "
                          "stopping su candele IEX tiene 1 albero su 1000) più, per le "
                          "ricette 'sezione'/'sezest', le colonne trasversali e esterne — "
                          "colonne, non cancelli",
                "esito": esito,
                "motivo": " | ".join(motivi),
                "misurato_su": banco.nome_griglia(GBM_FISSO),
                "fine_addestramento": info["fine_addestramento"],
                "potenza": {"giorni_disponibili": banco.giorni_disponibili(info),
                            **{p: esiti[p]["potenza"] for p in esiti if "potenza" in esiti[p]}},
                "modello": info["modello"],
                "griglia": info["anni"],
                "avvertenze": list(banco.AVVERTENZE_GRIGLIA),
                "periodi": esiti,
                "ripetizioni": ripetizioni,
                "fonte": "training/decisione/evoluzione/cervello/giudica.py",
            })
            log.info(f"  verdetto scritto nel quaderno")
        log.info(f"  fatto in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
