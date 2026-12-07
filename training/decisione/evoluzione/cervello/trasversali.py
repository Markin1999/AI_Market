"""
Le colonne che vengono dalla SEZIONE TRASVERSALE dei 77 titoli — non da fuori, da dentro.

Perché, e perché non è la domanda già bocciata. Il pezzo CERCA ha misurato la sezione
trasversale **come filtro**: 12 famiglie di «il mercato si muove», due finestre pulite,
controllo per segno — tutte piatte (`tornate/dic26b/cerca.md`). Un filtro trasversale è
**un bit per candela, uguale per tutti i 77 titoli**: può solo togliere operazioni, e le
toglie tutte insieme. Una colonna è un numero **per titolo**:

    rel_ret_1 = ret_1(titolo) − media trasversale di ret_1 nella stessa candela

Questo numero è diverso per ogni titolo nella stessa candela, quindi **nessun cancello
trasversale lo può esprimere, in nessuna forma**. E dice la cosa che serve al modello di
rientro: se il titolo si è mosso **da solo** o **col listino**. Un rientro idiosincratico è
l'inversione di uno scossone di flusso; un rientro di tutto il listino insieme è il
contrario di un ri-prezzamento che può persistere.

È la stessa domanda che il pezzo CERCA ha provato a porre con TLT e che il pre-vaglio del
07/12 ha chiuso (`tlt_ret_1`: t = +0,19 in unità di ATR, +0,01 in % grezza) — ma posta con
dati che ci sono **per tutta la storia** (2020-08 → oggi, nessun NaN) invece che dal
2023-12, e senza dipendere da uno strumento che non è nei DB dei 77.

**Si calcola sulla candela APPENA CHIUSA, non sulla precedente.** Dal vivo è esattamente
quello che la lavagna chiama «il giro a due passate», e che ha misurato **gratis**: tenere
l'ultima riga di formule dei 77 titoli costa 2,9 MiB e il GBM in blocco su 77 righe fa
2 ms contro 27. La correlazione di rango 0,995 fra sezione corrente e precedente vale solo
per chi **ordina** i titoli; per un numero che entra nel modello come feature scende a
0,565 e crolla nelle candele a dispersione alta — quindi la passata serve, e va dichiarata
come costo di deployment (non è un costo del banco: sulla griglia la sezione è esatta per
costruzione).

Nessun look-ahead: la candela etichettata `ts` copre `ts → ts+15min` e il giro che la legge
è quello di `ts+15min+30s`, per tutti i 77 titoli insieme. La sezione trasversale di `ts`
è nota in quel giro, come lo è `ret_1` del singolo titolo.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Tenute SETTE di proposito. Il vincolo dominante è la ridondanza trasversale (~4,3 titoli
# scorrelati su 77): ogni colonna in più è capacità spesa contro rumore.
#   mkt_ret_1 / mkt_ret_4   quanto si è mosso il listino (uguale per tutti nella candela)
#   mkt_disp_1              quanto sono D'ACCORDO i titoli: dispersione trasversale
#   rel_ret_1 / rel_ret_4   lo spostamento del titolo NETTO del listino → per titolo
#   set_ret_1               quanto si è mosso il suo settore
#   rel_set_ret_1           lo spostamento netto del suo settore → per titolo
COLONNE = ("mkt_ret_1", "mkt_ret_4", "mkt_disp_1", "rel_ret_1", "rel_ret_4",
           "set_ret_1", "rel_set_ret_1")

MIN_TITOLI = 20       # sotto, la media trasversale di una candela non è il listino: NaN


def nomi_colonne():
    return list(COLONNE)


def tabelle(ret_per_ticker, settore_di):
    """Le tabelle trasversali, da `{ticker: Series(ret, index=ts)}`.

    Ritorna `(mercato, settori)`: `mercato` è un DataFrame indicizzato per `ts` con
    `mkt_ret_1`, `mkt_ret_4`, `mkt_disp_1`; `settori` è un dizionario
    `{settore: DataFrame(ts → set_ret_1, set_ret_4)}`.

    Dove nella candela ci sono meno di `MIN_TITOLI` titoli con un rendimento finito, la
    media è NaN: una «media di mercato» su tre titoli non è il mercato, ed è esattamente
    il modo in cui una colonna trasversale diventa rumore nelle candele di apertura e di
    festa.
    """
    r1 = pd.DataFrame({t: s["ret_1"] for t, s in ret_per_ticker.items()})
    r4 = pd.DataFrame({t: s["ret_4"] for t, s in ret_per_ticker.items()})
    n = r1.notna().sum(axis=1)
    abbastanza = n >= MIN_TITOLI
    mercato = pd.DataFrame({
        "mkt_ret_1": r1.mean(axis=1).where(abbastanza),
        "mkt_ret_4": r4.mean(axis=1).where(abbastanza),
        "mkt_disp_1": r1.std(axis=1).where(abbastanza),
    })
    settori = {}
    for sett in sorted(set(settore_di.values())):
        colonne = [t for t in r1.columns if settore_di.get(t) == sett]
        if not colonne:
            continue
        sub = r1[colonne]
        settori[sett] = pd.DataFrame({
            "set_ret_1": sub.mean(axis=1).where(sub.notna().sum(axis=1) >= 2),
        })
    return mercato, settori


def aggancia(df_titolo, ret_titolo, mercato, settori, settore):
    """Le 7 colonne trasversali per UN titolo, allineate alle sue candele."""
    ts = pd.to_datetime(df_titolo["ts"])
    m = mercato.reindex(ts)
    s = settori.get(settore)
    set_r1 = (s["set_ret_1"].reindex(ts).to_numpy(np.float32) if s is not None
              else np.full(len(ts), np.nan, dtype=np.float32))
    r1 = ret_titolo["ret_1"].reindex(ts).to_numpy(np.float32)
    r4 = ret_titolo["ret_4"].reindex(ts).to_numpy(np.float32)
    mkt1 = m["mkt_ret_1"].to_numpy(np.float32)
    mkt4 = m["mkt_ret_4"].to_numpy(np.float32)
    out = pd.DataFrame({
        "mkt_ret_1": mkt1,
        "mkt_ret_4": mkt4,
        "mkt_disp_1": m["mkt_disp_1"].to_numpy(np.float32),
        "rel_ret_1": r1 - mkt1,
        "rel_ret_4": r4 - mkt4,
        "set_ret_1": set_r1,
        "rel_set_ret_1": r1 - set_r1,
    }, index=range(len(ts)))
    return out[list(COLONNE)].astype(np.float32)
