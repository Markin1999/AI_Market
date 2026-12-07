"""
La prova del caso sulla regola dell'agente vittorie: `stoch_k ≥ 80` (apri solo se il titolo
è in cima alla sua escursione recente).

L'agente perdite ha misurato che **tagliare segnali a caso migliora già il conto**: con
l'edge a zero, meno operazioni = meno perdita. Quindi una regola che tiene solo il 16-20%
dei segnali va confrontata non con lo zero, ma con **tagli casuali della stessa dimensione**.
Qui si fa esattamente questo, rigiocando ogni volta il conto intero col simulatore validato
(copia verificata in posti.py: 12.441 operazioni, stesso P/L al centesimo di confronto.py).

    python training/decisione/autopsia/prova_stoch.py --ripetizioni 100
"""
import sys
import json
import time
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "settori_schema"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "confronto_feed"))

import numpy as np
import pandas as pd
import duckdb

import posti
from iex.config_iex import DB_IEX_TEST

DATI = Path(__file__).resolve().parents[3] / "data" / "processed" / "autopsia"
LIVE_DA = pd.Timestamp("2026-07-27").date()
ANNO = 2026          # --anno 2025 usa il DB di addestramento: un anno indipendente in più


def matrice_stoch(d, db):
    """stoch_k (0-100) per ogni candela, riportato in avanti: al giro `r` il motore usa
    l'ULTIMA candela disponibile del titolo, esattamente come fa per la previsione."""
    idx = pd.to_datetime(d["idx_ns"])
    conn = duckdb.connect(str(db), read_only=True)
    df = conn.execute("SELECT ticker, ts, stoch_k FROM candles").df()
    conn.close()
    S = (df.pivot(index="ts", columns="ticker", values="stoch_k")
         .reindex(idx).reindex(columns=d["tickers"]).ffill())
    return S.to_numpy()


def conti(t, taglio):
    """Guadagno nel primo semestre, nel secondo e nella finestra del conto vero."""
    if t.empty:
        return 0.0, 0.0, 0.0
    g = pd.to_datetime(t["giorno"]).dt.date
    return (float(t.loc[g < taglio, "pnl"].sum()), float(t.loc[g >= taglio, "pnl"].sum()),
            float(t.loc[g >= LIVE_DA, "pnl"].sum()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ripetizioni", type=int, default=100)
    ap.add_argument("--anno", type=int, default=ANNO, choices=(2025, 2026))
    args = ap.parse_args()
    t0 = time.time()

    from iex.config_iex import DB_IEX
    d = posti.carica(args.anno)
    taglio = pd.Timestamp(f"{args.anno}-07-01").date()
    S = matrice_stoch(d, DB_IEX_TEST if args.anno == 2026 else DB_IEX)
    P, ultima, apre = d["P"], d["ultima"], d["apre"]
    soglia = d["soglia"]
    n_righe, n_tit = S.shape

    # le celle che SONO un segnale: |previsione| sopra soglia, in un giro in cui si apre
    pred_eff = np.full((n_righe, n_tit), np.nan)
    for r in np.flatnonzero(apre):
        u = ultima[r]
        ok = u >= 0
        pred_eff[r, ok] = P[u[ok], np.flatnonzero(ok)]
    segnale = np.isfinite(pred_eff) & (np.abs(pred_eff) >= soglia)
    alto = S >= 80.0
    bloccate_regola = segnale & ~alto
    k = int(bloccate_regola.sum())
    print(f"segnali totali {int(segnale.sum()):,} · la regola ne blocca {k:,} "
          f"({k / segnale.sum() * 100:.1f}%) · ne tiene {int((segnale & alto).sum()):,}")

    base = posti.simula_posti(d)
    b = conti(base, taglio)
    print(f"conto come oggi:           gen-giu {b[0]:+8.2f}$ · lug-ott {b[1]:+8.2f}$ · finestra live {b[2]:+8.2f}$")

    scala = np.where(alto, 1.0, 0.0)
    regola = posti.simula_posti(d, scala=scala, taglia_min=1.0)
    rg = conti(regola, taglio)
    print(f"con la regola stoch>=80:   gen-giu {rg[0]:+8.2f}$ · lug-ott {rg[1]:+8.2f}$ · finestra live {rg[2]:+8.2f}$ "
          f"({len(regola):,} operazioni)")

    # il metro del caso: blocca ALTRETTANTI segnali, scelti a sorte
    righe_s, col_s = np.nonzero(segnale)
    rng = np.random.default_rng(12)
    risultati = []
    for i in range(args.ripetizioni):
        scelte = rng.choice(len(righe_s), size=k, replace=False)
        sc = np.ones((n_righe, n_tit))
        sc[righe_s[scelte], col_s[scelte]] = 0.0
        t = posti.simula_posti(d, scala=sc, taglia_min=1.0)
        risultati.append(conti(t, taglio) + (len(t),))
        if (i + 1) % 20 == 0:
            print(f"  ...{i + 1}/{args.ripetizioni} tagli casuali ({time.time() - t0:.0f}s)")
    R = pd.DataFrame(risultati, columns=["gen_giu", "lug_ott", "live", "operazioni"])
    R.to_csv(DATI / f"prova_stoch_tagli_casuali_{args.anno}.csv", index=False)

    print("\n" + "=" * 78)
    esito = {}
    etichette = ((f"gen-giu {args.anno}", rg[0]), (f"lug-dic {args.anno}", rg[1]), ("finestra live", rg[2]))
    for i, (nome, val) in enumerate(etichette if args.anno == 2026 else etichette[:2]):
        c = R.iloc[:, i]
        perc = float((c < val).mean() * 100)
        esito[nome] = {"regola_$": round(val, 2), "caso_mediana_$": round(float(c.median()), 2),
                       "caso_5pct_$": round(float(c.quantile(.05)), 2),
                       "caso_95pct_$": round(float(c.quantile(.95)), 2),
                       "percentile_della_regola": round(perc, 1),
                       "p_uni_laterale": round(float((c >= val).mean()), 3)}
        print(f"  {nome:20} regola {val:+8.2f}$ · caso: mediana {c.median():+8.2f}$ "
              f"[5° {c.quantile(.05):+8.2f}, 95° {c.quantile(.95):+8.2f}] · "
              f"la regola sta al {perc:.0f}° percentile · p={float((c >= val).mean()):.3f}")
    print(f"  operazioni: regola {len(regola):,} · caso {R.operazioni.median():.0f} (mediana)")
    json.dump({"segnali": int(segnale.sum()), "bloccati_dalla_regola": k,
               "conto_oggi": {"gen_giu": b[0], "lug_ott": b[1], "live": b[2]},
               "regola": {"gen_giu": rg[0], "lug_ott": rg[1], "live": rg[2], "operazioni": len(regola)},
               "contro_il_caso": esito, "ripetizioni": args.ripetizioni},
              open(DATI / f"prova_stoch_{args.anno}.json", "w"), indent=1)
    print(f"  fatto in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
