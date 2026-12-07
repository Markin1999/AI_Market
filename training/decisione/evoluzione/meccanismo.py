"""Lo SCREEN DI MECCANISMO di un ordinamento: 40 secondi invece dei 386 del banco.

    python training/decisione/evoluzione/meccanismo.py --ordine posto_al_cervello \
        --sopra models/predittore_gbm_15m_h2.pkl

Aggiunto il 07/12/2026 dal pezzo FILTRO2 dopo averne pagato il prezzo. **Non sostituisce il
banco**: il banco resta il giudice e scrive il verdetto nel quaderno. Questo è il vaglio che
va PRIMA, e il motivo per cui esiste è un numero.

## Perché il percentile sulla finestra di scoperta può mentire, misurato

La priorità **per convinzione** (`|P|` più alta = il posto prima) ha fatto **94,7°**
percentile contro 150 permutazioni della coda su `2sem25`, il migliore di sette criteri
provati — e il suo MECCANISMO, cioè la correlazione di rango dentro il giro fra `|P|` e il
guadagno vero del candidato, **cambia segno** fra l'anno della taratura e l'anno che decide:

    1sem25  +0,0264  t +2,13        sco26  -0,0150  t -1,12
    2sem25  +0,0124  t +0,85        con26  -0,0133  t -0,95   (09:30: -0,0291  t -1,36)

Quel 94,7° misurava la finestra su cui `gbm_fisso` ha scelto i suoi 277 alberi, non il
criterio. E il `-0,0150` di `sco26` è lo **stesso -0,015** che l'autopsia del 16/10 aveva
misurato su `formule_atr`, una griglia che con questa condivide il 31% delle operazioni: il
numero si riproduce, il percentile no.

## Il protocollo, che è la parte che conta

- La misura: per ogni giro, i candidati **sopra soglia** (quelli che si contendono i posti,
  non tutte le celle), la correlazione di **rango** fra la priorità del candidato e il suo
  guadagno vero a prezzi tradeable — `segno(pred)·(O[r+3]−O[r+1])/O[r+1]`, cioè entrata
  all'apertura dopo il segnale e uscita 30 minuti dopo, che è la condizione approvata e la
  stessa formula con cui l'oracolo di `posti.py` bara. Media **sui giri**, t **sui giri**,
  giri con almeno 4 candidati: così un giorno con 40 candidati non pesa come 10 giorni.
- Le finestre: `1sem25` (addestramento), `2sem25` (validazione) e `sco26`. **`con26` non si
  stampa** senza `--decide`: è la finestra che decide, e scegliere il candidato guardandola
  la brucia. Il `09:30` si guarda accanto, perché è dove la coda decide nell'80,7% dei giri.
- La promozione al banco, scritta prima: **stesso segno** in tutte e tre le finestre e
  **|t| ≥ 2** in almeno una. Il pavimento `|P|` non lo passa, ed è il motivo per cui è
  chiuso. Non è un criterio di promozione del banco (quelli sono cinque e non si toccano):
  è un filtro di spesa, serve a non pagare 386 s per sapere una cosa che costa 40.

## `--gemelli N`: il nullo giusto per una priorità a bassa cardinalità

Le permutazioni casuali della coda sono il metro del banco e restano tali. Ma per una
priorità **grossolana** — poche classi di valore, pareggi risolti dall'alfabeto, come
«quanti compagni di settore e verso hai nel giro» — sono un nullo **troppo debole**, e c'è il
numero che lo prova: `posto_al_solitario` ha fatto **96,0°** su `2sem25`, e lo **stesso
criterio con le etichette di settore mescolate fra i titoli** (un criterio che non può voler
dire niente) ha fatto **86,7°**, e **98,0° contro 98,7°** nel giro delle 09:30, riordinando
il 17,5% contro il 17,9%. Cioè: quel percentile misurava «ho rimescolato il 18% della coda in
un modo strutturato», non «i solitari rendono di più».

Il gemello finto generico, che è quello che `--gemelli` costruisce: la **stessa matrice di
priorità con le colonne permutate** (`w[:, perm]`, una permutazione fissa per gemello). Tiene
intatta la struttura temporale e la grana del criterio, e distrugge **solo** il legame fra la
priorità e l'identità del titolo — che è esattamente l'informazione che il candidato dichiara
di usare. Un candidato che non batte la banda dei suoi gemelli finti non ha un criterio: ha
un rimescolamento.

## Cosa NON dice

Un meccanismo positivo e consistente **non** è una promozione: dice che la priorità ordina
il guadagno dentro il giro, non che il conto ci guadagni — fra i due c'è l'assegnazione dei
posti, la tenuta a tempo, il tetto di settore. Quello lo misura il banco, col suo metro
(permutazioni casuali della coda) e i suoi cinque criteri.
"""
import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np
import pandas as pd
from scipy.stats import rankdata

QUI = Path(__file__).resolve().parent
ROOT = QUI.parents[2]
for p in (ROOT, ROOT / "training" / "decisione" / "autopsia", QUI):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import posti                                                      # noqa: E402
import banco                                                      # noqa: E402

MIN_CAND = 4          # un giro con meno di 4 candidati non ha una coda da ordinare
GIRO_0930 = 570       # minuti da mezzanotte: il giro dove la coda decide nell'80,7% dei casi
# Le finestre NON si ridichiarano qui: si leggono da `banco.PERIODI`, altrimenti i numeri di
# questo vaglio non sono confrontabili con quelli del banco. Costa un errore vero averlo
# capito: `con26` **finisce il 15/10/2026** (lì comincia `nuovo`), non il 31/12 — scritte a
# mano, le due finestre divergevano e il base di `con26` passava da -108,74$ a +12,56$.
FINESTRE = {anno: {nome: (str(da), str(al)) for nome, da, al in righe
                   if nome in ("1sem25", "2sem25", "sco26", "con26")}
            for anno, righe in banco.PERIODI.items()}       # con26 solo con --decide


def guadagno_vero(d):
    """Il guadagno del candidato a prezzi tradeable, cella per cella.

    `segno(pred) · (O[r+3] − O[r+1]) / O[r+1]`: la stessa formula con cui l'oracolo di
    `posti.py:572-579` bara, cioè entrata all'apertura della candela dopo il segnale e
    uscita 30 minuti dopo. **Mai il close della candela del segnale** — è la lezione che il
    progetto ha pagato più cara (`brain/09_risultati_lezioni_e_stato_attuale.md`).
    """
    P = np.asarray(d["P"], np.float64)
    O = np.asarray(d["O"], np.float64)
    pr = np.vstack([O[1:], np.full((1, O.shape[1]), np.nan)])
    fi = np.vstack([O[3:], np.full((3, O.shape[1]), np.nan)])
    with np.errstate(divide="ignore", invalid="ignore"):
        g = np.sign(P) * (fi - pr) / pr
    return np.where(pr > 0, g, np.nan)


def correlazione(d, w, da, al, solo_0930=False):
    """ρ di rango dentro il giro fra la priorità `w` e il guadagno vero, media sui giri."""
    P = np.asarray(d["P"], np.float64)
    G = guadagno_vero(d)
    sog = d["soglia"]
    minuti = np.asarray(d["minuti"])
    gg = pd.to_datetime(pd.Series(d["data_ny"])).dt.normalize().to_numpy()
    ok = d["apre"] & (gg >= np.datetime64(da)) & (gg <= np.datetime64(al))
    if solo_0930:
        ok = ok & (minuti == GIRO_0930)
    rho, piatti, contesi = [], 0, 0
    for r in np.flatnonzero(ok):
        m = (np.isfinite(P[r]) & (np.abs(P[r]) >= sog) & np.isfinite(G[r])
             & np.isfinite(w[r]))
        if m.sum() < MIN_CAND:
            continue
        contesi += 1
        x, y = w[r][m], G[r][m]
        if len(np.unique(x)) < 2:
            piatti += 1       # la priorità non distingue i candidati di QUESTO giro: no-op
            continue
        if len(np.unique(y)) < 2:
            continue
        c = np.corrcoef(rankdata(x), rankdata(y))[0, 1]
        if np.isfinite(c):
            rho.append(c)
    rho = np.array(rho)
    if len(rho) < 3:
        return np.nan, np.nan, len(rho), piatti, contesi
    return (rho.mean(), rho.mean() / (rho.std(ddof=1) / np.sqrt(len(rho))),
            len(rho), piatti, contesi)


def gemelli(d, w, quanti):
    """Il candidato contro i suoi GEMELLI FINTI: `w[:, perm]`, colonne permutate.

    Perché questo nullo e non le permutazioni della coda: una priorità a bassa cardinalità
    (poche classi, pareggi all'alfabeto) produce un riordino **strutturato**, e un riordino
    strutturato qualunque sta alto in una finestra per conto suo. Permutare le colonne tiene
    la struttura e toglie **solo** il legame priorità↔titolo, cioè la cosa che il candidato
    dichiara di sapere. Misurato: `posto_al_solitario` 96,0° contro permutazioni, 86,7° il
    suo gemello a settori mescolati; alle 09:30 98,7° contro 98,0°.

    Simula **una volta per anno** e restituisce le tabelle dei trade: le finestre si leggono
    poi dalla stessa tabella. Simulare i gemelli una volta per finestra costerebbe sei volte
    tanto per gli stessi numeri.
    """
    import banco as b
    base = posti.simula_posti(d, ordine=b.ORDINE_BASE)
    vero = posti.simula_posti(b.con_priorita(d, w), ordine="nervosi_no")
    rng = np.random.default_rng(3)
    finti = [posti.simula_posti(b.con_priorita(d, w[:, rng.permutation(w.shape[1])]),
                                ordine="nervosi_no") for _ in range(quanti)]
    return base, vero, finti


def pl_finestra(d, t, da, al, solo_0930=False):
    """P/L di una tabella di trade dentro una finestra (e, se chiesto, nel solo giro 09:30)."""
    if not len(t):
        return 0.0
    minuti = np.asarray(d["minuti"])
    g = pd.to_datetime(t["giorno"])
    s = t[(g >= da) & (g <= al)]
    if solo_0930:
        s = s[minuti[s["riga"].to_numpy()] == GIRO_0930]
    return round(float(s["pnl"].sum()), 2)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ordine", required=True, help="nome di una regola in regole/")
    ap.add_argument("--sopra", default=None, help="griglia di un altro modello (.pkl)")
    ap.add_argument("--gemelli", type=int, default=0, metavar="N",
                    help="confronta il candidato con N GEMELLI FINTI (sue colonne permutate): "
                         "il nullo giusto per una priorità a bassa cardinalità")
    ap.add_argument("--decide", action="store_true",
                    help="stampa ANCHE con26: usalo solo DOPO aver scelto il candidato, "
                         "mai per scegliere (brucia la finestra che decide)")
    a = ap.parse_args()
    regola = banco.carica_ordine(a.ordine)
    print(f"\nMECCANISMO · ordinamento '{regola.NOME}'"
          f"{' · griglia ' + banco.nome_griglia(a.sopra) if a.sopra else ''}")
    print(f"  ipotesi: {regola.IPOTESI}\n")
    righe = []
    for anno, fin in FINESTRE.items():
        d = banco.griglia_di_base(posti.carica(anno), anno, a.sopra, None)
        w = np.asarray(regola.priorita(d, None), dtype=np.float64)
        for nome, (da, al) in fin.items():
            if nome == "con26" and not a.decide:
                continue
            for et, s in ((nome, False), (nome + "@0930", True)):
                righe.append((et,) + correlazione(d, w, da, al, s))
    print(f"  {'finestra':<14} {'giri misurati':>14} {'rho dentro il giro':>20} "
          f"{'t sui giri':>12} {'giri PIATTI':>12}")
    for et, m, t, n, piatti, contesi in righe:
        q = f"{piatti:,}/{contesi:,}" if contesi else "-"
        mm = f"{m:>+20.4f}" if np.isfinite(m) else f"{'—':>20}"
        tt = f"{t:>+12.2f}" if np.isfinite(t) else f"{'—':>12}"
        print(f"  {et:<14} {n:>14,} {mm} {tt} {q:>12}")
    tre = [r for r in righe if r[0] in ("1sem25", "2sem25", "sco26")]
    segni = {np.sign(r[1]) for r in tre if np.isfinite(r[1])}
    tmax = max((abs(r[2]) for r in righe if np.isfinite(r[2])), default=0.0)
    passa = len(segni) == 1 and len(tre) == 3 and tmax >= 2.0
    tutti_piatti = all(r[4] >= r[5] for r in righe if r[5])
    if tutti_piatti and righe:
        print("\n  → NO-OP: la priorità non distingue i candidati DENTRO il giro in nessun "
              "giro conteso (colonna 'giri PIATTI'). Non è un'ipotesi smentita: non è "
              "un'ipotesi misurabile da questa forma.")
        if a.gemelli:
            print("  (gemelli non calcolati: per un no-op non c'è niente da mettere alla "
                  "prova — i gemelli sarebbero identici al candidato)")
        return
    print(f"\n  stesso segno su 1sem25/2sem25/sco26: {'sì' if len(segni) == 1 else 'NO'}"
          f" · |t| massimo {tmax:.2f}")
    print(f"  → {'VALE il banco' if passa else 'NON vale il banco'} "
          f"(serve stesso segno e |t| >= 2; non è un criterio di promozione, è di spesa)")
    if a.gemelli:
        print(f"\n  CONTRO {a.gemelli} GEMELLI FINTI (colonne della priorità permutate):")
        print(f"  {'finestra':<14} {'base $':>10} {'candidato $':>12} {'gemelli med. $':>15} "
              f"{'perc. sui gemelli':>18}")
        for anno, fin in FINESTRE.items():
            d = banco.griglia_di_base(posti.carica(anno), anno, a.sopra, None)
            w = np.asarray(regola.priorita(d, None), dtype=np.float64)
            base, vero, finti = gemelli(d, w, a.gemelli)
            for nome, (da, al) in fin.items():
                if nome == "con26" and not a.decide:
                    continue
                for et, s0 in ((nome, False), (nome + "@0930", True)):
                    b0 = pl_finestra(d, base, da, al, s0)
                    v0 = pl_finestra(d, vero, da, al, s0)
                    ff = np.array([pl_finestra(d, t, da, al, s0) for t in finti])
                    if np.allclose(ff, v0, atol=1e-9):
                        esito = "= IDENTICI"
                    else:
                        esito = f"{(ff < v0).mean() * 100:.1f}°"
                    print(f"  {et:<14} {b0:>10.2f} {v0:>12.2f} {np.median(ff):>15.2f} "
                          f"{esito:>18}")
        print("  un candidato che non batte la banda dei suoi gemelli non ha un criterio: "
              "ha un rimescolamento")
        print("  «= IDENTICI» vuol dire che permutare le colonne non cambia niente, cioè che "
              "la priorità non guarda l'identità del titolo: il gemello non è un nullo per "
              "quel candidato, e il controllo che serve è un altro")
    if not a.decide:
        print("  (con26 non guardata: è la finestra che decide)")


if __name__ == "__main__":
    main()
