"""
Le colonne che vengono da FUORI dai 77 titoli: TLT, GLD, USO, VIXY.

Perché esistono. `gbm_fisso` è un modello di **rientro** (91,5% delle previsioni va contro
lo spostamento appena avvenuto, `tornate/dic26b/cerca2.md` §1). Scommettere sul rientro è
scommettere che lo spostamento non ha una causa che persiste — e dal lato azionario un
ri-prezzamento macro e un flusso di vendite forzate sono **identici**. Il mercato dei
titoli di Stato li distingue, perché non è azionario: il movimento di TLT condivide con
quello del listino lo 0,1% della varianza (corr +0,029 / +0,030, misurata dal pezzo CERCA).

Stasera quegli stessi strumenti sono stati provati come **cancello** sopra il cervello
esistente e sono caduti. Qui sono **colonne dentro un cervello riallenato**: un cancello
può solo togliere operazioni a parità di previsione, una colonna lascia al modello
imparare una relazione condizionale. Sono due domande diverse.

**La trappola, misurata e non ipotetica.** Gli indicatori di uno strumento esterno si
calcolano **sulle sue candele, prima dell'allineamento**, con l'unica copia del progetto
(`shared/indicators/calculate.add_indicators`). Il ripiego «sposto la serie di N passi»
è sbagliato perché il numero di giri di griglia per candela dello strumento non è 1.
(Qui la tabella `esterni` è densa — 25,0-25,8 candele al giorno su 26 possibili nelle
ore regolari, passo 15 min esatto — quindi l'allineamento è 1:1 con un `ffill` per i
buchi; ma il calcolo resta sulle candele proprie, non sulla griglia.)

Convenzione temporale, la stessa dei 77 titoli: la candela etichettata `ts` copre
`ts → ts+15min`. Allineare la candela esterna `ts` alla candela azionaria `ts` non guarda
nel futuro: sono lo stesso intervallo, e il «quando la previsione è disponibile» lo decide
`ultima` dentro il motore, come per tutti.

UUP è fuori: 60,8% di candele degeneri. VIXY resta, sapendo che è quasi il listino girato
di segno (corr −0,54 / −0,60) e che ha il 12,8% di candele degeneri.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import duckdb

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SIMBOLI = ("TLT", "GLD", "USO", "VIXY")
EPS = 1e-9

# Le colonne per strumento. Tenute POCHE di proposito: il vincolo dati dominante è la
# ridondanza trasversale (~4,3 titoli scorrelati su 77 → ~215.000 esperimenti indipendenti
# su 3,84M candele), quindi ogni colonna in più è capacità spesa contro rumore. Tre
# colonne per strumento, tutte in unità comparabili e tutte calcolate sulle candele
# proprie dello strumento:
#   ret_1       lo spostamento appena avvenuto     → «i tassi si stanno muovendo adesso?»
#   ret_4       l'ultima ora                       → «da quanto, e nello stesso verso?»
#   dist_ema20  posizione contro la propria media  → «è un regime o uno scossone?»
#   atr_pct     la sua ampiezza tipica             → scala: un ret_1 di 0,1% su TLT e su
#                                                    USO non sono la stessa notizia
FORMULE = ("ret_1", "ret_4", "dist_ema20", "atr_pct")


def nomi_colonne(simboli=SIMBOLI, formule=FORMULE):
    return [f"{s.lower()}_{f}" for s in simboli for f in formule]


def _candele(simbolo, dbs):
    """Le candele di uno strumento dai DB passati, unite e deduplicate.

    Si uniscono PRIMA di calcolare qualunque cosa: `add_indicators` ha finestre mobili
    (ema_200 ne vuole 200) e leggere i due DB separatamente le farebbe ripartire da zero
    il 2 gennaio 2026. Le due tabelle `esterni` sono identiche (stesso scarico), quindi la
    deduplica non perde niente.
    """
    parti = []
    for db in dbs:
        conn = duckdb.connect(str(db), read_only=True)
        try:
            parti.append(conn.execute(
                "SELECT ts, open, high, low, close, volume, vwap FROM esterni "
                "WHERE ticker = ? ORDER BY ts", [simbolo]).df())
        finally:
            conn.close()
    df = pd.concat(parti, ignore_index=True)
    df = df.drop_duplicates(subset="ts").sort_values("ts").reset_index(drop=True)
    df["ts"] = pd.to_datetime(df["ts"])
    return df


def formule_strumento(df, simbolo, formule=FORMULE):
    """Le formule di UNO strumento, sulle SUE candele.

    Gli indicatori passano da `shared/indicators/calculate.add_indicators` — l'unica copia
    del progetto, la stessa che ha scritto gli indicatori dei 77 titoli nel DB. Non si
    riscrive una ema qui: se la si riscrivesse, la colonna esterna e le colonne azionarie
    sarebbero calcolate da due codici diversi, ed è esattamente il difetto che
    `shared/indicators/` esiste per impedire.
    """
    from shared.indicators.calculate import add_indicators

    pre = len(df)
    df = add_indicators(df.copy())
    if len(df) != pre:
        raise RuntimeError("add_indicators ha cambiato il numero di righe: allineamento rotto")
    c = df["close"]
    out = pd.DataFrame({"ts": df["ts"]})
    s = simbolo.lower()
    disponibili = {
        "ret_1": c.pct_change(1),
        "ret_4": c.pct_change(4),
        "dist_ema20": c / (df["ema_20"] + EPS) - 1.0,
        "atr_pct": df["atr"] / (c + EPS),
    }
    for f in formule:
        out[f"{s}_{f}"] = disponibili[f].astype(np.float32)
    return out


def tabella(dbs=None, simboli=SIMBOLI, formule=FORMULE):
    """Una tabella `ts × colonne esterne`, pronta da agganciare a qualunque serie.

    Non fa nessun `ffill` qui: lo fa chi aggancia, perché il riempimento va fatto
    sull'asse dei tempi del titolo a cui si aggancia, non su quello dello strumento.
    """
    if dbs is None:
        from iex.config_iex import DB_IEX, DB_IEX_TEST
        dbs = [DB_IEX, DB_IEX_TEST]
    tab = None
    for s in simboli:
        f = formule_strumento(_candele(s, dbs), s, formule)
        tab = f if tab is None else tab.merge(f, on="ts", how="outer")
    return tab.sort_values("ts").reset_index(drop=True)


def aggancia(df_titolo, tab):
    """Le colonne esterne allineate alle candele di un titolo, con `ffill` sui buchi.

    `merge_asof` con `direction="backward"`: la candela esterna più recente **non
    successiva** a quella del titolo. Con la tabella densa (passo 15 min, 25-26 candele al
    giorno su 26) il più delle volte è la candela con lo stesso `ts`; dove manca, è quella
    di prima — che è l'informazione che dal vivo si avrebbe davvero, non una media.

    `tolleranza`: oltre 1 giorno la colonna torna NaN. Serve per il periodo prima del
    2023-12-01, dove la tabella `esterni` non esiste: senza tolleranza il `ffill`
    riporterebbe in avanti un valore del 2023 su tutto il 2020-2023, inventando dati.
    """
    sx = df_titolo[["ts"]].copy()
    sx["ts"] = pd.to_datetime(sx["ts"])
    fuori = pd.merge_asof(sx.sort_values("ts"), tab.sort_values("ts"), on="ts",
                          direction="backward", tolerance=pd.Timedelta(days=1))
    return fuori.drop(columns=["ts"]).reset_index(drop=True)
