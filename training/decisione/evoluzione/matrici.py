"""
L'accesso ai dati per chi scrive una regola: `m("stoch_k")` restituisce una matrice
(giri × titoli) con il valore di quella colonna, **riportato in avanti**.

Perché serve: una regola deve decidere al giro `r` se aprire sul titolo `j`, e al giro `r`
il motore vero non vede la candela in corso — vede l'ULTIMA candela chiusa disponibile.
Riportare in avanti (ffill) riproduce esattamente quella cecità. È la stessa semantica di
`matrice_stoch` in `training/decisione/autopsia/prova_stoch.py`, generalizzata a tutte le
56 colonne del DB candele (45 indicatori + 9 pattern + prezzi).

Niente qui guarda il futuro: nessuna colonna viene spostata indietro nel tempo.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import duckdb

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from iex.config_iex import DB_IEX, DB_IEX_TEST


class Matrici:
    """Fabbrica di matrici (giri × titoli) per una griglia `d` di `posti.carica(anno)`."""

    def __init__(self, d, anno):
        self.d = d
        self.anno = anno
        self.db = DB_IEX_TEST if anno == 2026 else DB_IEX
        self.idx = pd.to_datetime(d["idx_ns"])
        self._cache = {}
        self._colonne = None
        self._pred = None

    # --- il menu ----------------------------------------------------------
    def colonne(self):
        """Le colonne che una regola può chiedere."""
        if self._colonne is None:
            conn = duckdb.connect(str(self.db), read_only=True)
            self._colonne = [r[0] for r in conn.execute("DESCRIBE candles").fetchall()
                             if r[0] not in ("ticker", "sector", "ts")]
            conn.close()
        return self._colonne

    # --- una colonna ------------------------------------------------------
    def __call__(self, nome):
        if nome in self._cache:
            return self._cache[nome]
        if nome not in self.colonne():
            raise KeyError(f"colonna '{nome}' inesistente. Disponibili: {', '.join(self.colonne())}")
        conn = duckdb.connect(str(self.db), read_only=True)
        df = conn.execute(f'SELECT ticker, ts, "{nome}" AS v FROM candles').df()
        conn.close()
        M = (df.pivot(index="ts", columns="ticker", values="v")
             .reindex(self.idx).reindex(columns=self.d["tickers"]).ffill())
        out = M.to_numpy(np.float64)
        self._cache[nome] = out
        return out

    # --- uno strumento FUORI dai 77 titoli --------------------------------
    def esterni(self):
        """I simboli esterni disponibili (tabella `esterni`, non `candles`)."""
        conn = duckdb.connect(str(self.db), read_only=True)
        try:
            out = [r[0] for r in conn.execute(
                "SELECT DISTINCT ticker FROM esterni ORDER BY ticker").fetchall()]
        except duckdb.CatalogException:
            out = []            # DB senza la tabella: nessuno strumento, non un errore
        finally:
            conn.close()
        return out

    def esterno(self, simbolo, colonna="close"):
        """Una serie di uno strumento FUORI dai 77 titoli, come colonna **(giri × 1)**.

        Serve per le ipotesi che hanno bisogno di informazione che il modello non vede:
        le 29 colonne di `alpha_features` sono tutte intra-titolo più `tod`, e la sezione
        trasversale dei 77 titoli — il "mercato" e il settore — è stata misurata piatta
        per `gbm_fisso` (tornate/dic26b/cerca.md e cerca2.md). Un titolo di Stato o il
        petrolio non sono azioni: distinguono un ri-prezzamento macro da un flusso
        forzato, che dal lato azionario sono identici.

        Esce come (giri × 1), non (giri × titoli), così si confronta per trasmissione
        con qualunque matrice di titoli senza fingere che il valore sia per titolo:
        `m("ret_1") * m.esterno("TLT")` ha senso, e la forma dice da sola che lo
        strumento è uno per tutti.

        **La cecità è la stessa di `__call__`**: pivot per `ts`, reindex sull'indice dei
        giri, poi `ffill`. Al giro `r` si vede l'ultima candela CHIUSA dello strumento e
        mai quella in corso; niente viene spostato indietro nel tempo. Un giro prima
        della prima candela dello strumento resta NaN, e un NaN non passa nessun
        confronto, quindi non apre niente: è il comportamento giusto, non un buco.

        PERCHÉ UNA TABELLA SEPARATA E NON `candles`. `posti.costruisci` fa
        `SELECT DISTINCT ticker FROM candles` (posti.py:97) e poi
        `TICKER_TO_SECTOR[t]` (posti.py:144): mettendo TLT fra le candele, la prima
        ricostruzione della griglia lo tratterebbe come un titolo **negoziabile** — 81
        colonne invece di 77 — e alzerebbe `KeyError` sul primo simbolo senza settore.
        Il danno non si vedrebbe subito: si vedrebbe alla prima ricostruzione della
        cache, cioè quando nessuno guarda più. Per questo gli strumenti stanno in
        `esterni` e i 77 non si toccano.

        LA MACRO NON STA QUI, ED È UNA SCELTA MISURATA. La tabella `macro` di
        `market.duckdb` si ferma al 2026-06-08: `con26` ha **0 righe** e `con26` è una
        delle due finestre che decidono. Una regola macro là o blocca 0 segnali o
        blocca tutto, quindi non è promovibile per costruzione — non è "debole", non è
        "da riprovare". In più `fed_rate`, `cpi` e `unemployment` prendono 1-6 valori
        per semestre: a 15 minuti sono un filtro sulla data travestito.
        """
        chiave = ("esterno", simbolo, colonna)
        if chiave in self._cache:
            return self._cache[chiave]
        disponibili = self.esterni()
        if simbolo not in disponibili:
            raise KeyError(f"strumento esterno '{simbolo}' assente in {self.db.name}. "
                           f"Disponibili: {', '.join(disponibili) or 'nessuno'}")
        if colonna not in ("open", "high", "low", "close", "volume", "vwap"):
            raise KeyError(f"colonna '{colonna}' inesistente per uno strumento esterno: "
                           f"open, high, low, close, volume, vwap")
        conn = duckdb.connect(str(self.db), read_only=True)
        df = conn.execute(f'SELECT ts, "{colonna}" AS v FROM esterni '
                          f"WHERE ticker = ? ORDER BY ts", [simbolo]).df()
        conn.close()
        # duckdb restituisce i timestamp in microsecondi, la griglia li ha in
        # nanosecondi (`idx_ns`). Senza questa riga il `reindex` non trova le
        # corrispondenze e `ffill` riempie da chissà dove: un allineamento sbagliato
        # non alza, restituisce numeri plausibili e sbagliati.
        ts = pd.to_datetime(df["ts"]).astype("datetime64[ns]")
        s = pd.Series(df["v"].to_numpy(np.float64), index=ts).sort_index()
        # `reindex(idx, method="ffill")` e NON `reindex(idx).ffill()`: il secondo tiene
        # solo i timestamp che stanno anche nella griglia e BUTTA gli altri, quindi una
        # candela dello strumento a un orario che la griglia non ha non viene riportata
        # in avanti da nessuno. Sul TLT erano 52 giri su 32.352 che restavano NaN pur
        # avendo una candela precedente: un titolo dei 77 non lo mostra, perché la
        # griglia è costruita sui loro orari, e uno strumento esterno sì.
        s = s[~s.index.duplicated(keep="last")]
        out = s.reindex(self.idx, method="ffill").to_numpy(np.float64).reshape(-1, 1)
        self._cache[chiave] = out
        return out

    # --- la previsione del modello, riportata al giro ---------------------
    @property
    def previsione(self):
        """La previsione che il motore usa al giro `r` sul titolo `j` (NaN dove non c'è).

        Due cose non ovvie, ed entrambe cambiano i numeri:

        1. `d["P"]` è indicizzata per CANDELA, non per giro: va passata attraverso
           `d["ultima"][r]`, che dice quale candela il motore ha davvero in mano a quel giro.
        2. Solo i giri in cui il motore **può aprire** (`d["apre"]`: giorno di borsa, fra le
           9:15 e le 15:15 di New York) contengono un segnale. Calcolarla su tutti i giri
           della griglia gonfia il conteggio dei segnali di 3,7 volte, e allora i tagli
           casuali non bloccano più lo stesso numero di segnali della regola — che è
           l'unica cosa che rende valido il confronto.

        Identica a `matrice_stoch` + `pred_eff` in autopsia/prova_stoch.py: con questa
        il conteggio dei segnali combacia (2026: 17.706 · 2025: 40.704).
        """
        if self._pred is None:
            P, ultima, apre = self.d["P"], self.d["ultima"], self.d["apre"]
            out = np.full((len(self.idx), len(self.d["tickers"])), np.nan)
            for r in np.flatnonzero(apre):
                u = ultima[r]
                ok = u >= 0
                if ok.any():
                    out[r, ok] = P[u[ok], np.flatnonzero(ok)]
            self._pred = out
        return self._pred

    # --- comodità già pronte ---------------------------------------------
    @property
    def minuti(self):
        """Minuti dalla mezzanotte di New York, per giro (una colonna, non una matrice)."""
        return self.d["minuti"]

    @property
    def settore(self):
        """Settore di ogni titolo (un vettore lungo quanto i titoli)."""
        return self.d["settore"]

    def forma(self):
        return (len(self.idx), len(self.d["tickers"]))


def main():
    """Il menu: le colonne che una regola può chiedere a `m(...)`."""
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--anno", type=int, default=2026, choices=(2025, 2026))
    args = ap.parse_args()
    sys.path.insert(0, str(ROOT / "training" / "decisione" / "autopsia"))
    sys.path.insert(0, str(ROOT / "training" / "decisione" / "settori_schema"))
    sys.path.insert(0, str(ROOT / "training" / "decisione" / "confronto_feed"))
    import posti
    d = posti.carica(args.anno)
    m = Matrici(d, args.anno)
    col = m.colonne()
    print(f"griglia {args.anno}: {m.forma()[0]:,} giri × {m.forma()[1]} titoli · "
          f"soglia {d['soglia']:.4f}")
    print(f"colonne richiamabili con m(\"nome\") — {len(col)}:")
    for i in range(0, len(col), 6):
        print("   " + "  ".join(f"{c:<18}" for c in col[i:i + 6]))
    print('più: m.previsione (la previsione del modello al giro), m.minuti, m.settore')
    est = m.esterni()
    print(f'strumenti FUORI dai 77, con m.esterno("TLT", "close") → (giri × 1) — '
          f'{len(est)}: {", ".join(est) or "nessuno"}')
    print('   (colonne: open, high, low, close, volume, vwap · la macro non è '
          'esposta: con26 ha 0 righe, vedi il docstring di esterno())')


if __name__ == "__main__":
    main()
