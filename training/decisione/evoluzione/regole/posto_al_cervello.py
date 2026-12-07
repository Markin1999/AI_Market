r"""ORDINAMENTO — il DOPPIO: i segnali di `gbm_fisso`, il posto alla convinzione del
cervello nuovo `boostsez`.

Si giudica con:

    OMP_NUM_THREADS=1 python training/decisione/evoluzione/banco.py \
        --ordine posto_al_cervello --sopra models/predittore_gbm_15m_h2.pkl

Metro: **permutazioni casuali della coda**, base `alfabetico`. Diario:
[`tornate/dic26b/doppio.md`](../tornate/dic26b/doppio.md).

## Perché questa è la forma giusta della terza leva

Il bot continua a fare **le stesse operazioni di oggi, nello stesso numero**: cambia solo
**chi** si prende il posto quando i candidati sono più dei posti. È immune per costruzione al
confondimento che ha ucciso i sei filtri della tornata (con l'edge a 1,04 bp, fra il 57% e
il 69% del loro delta era «ho fatto meno operazioni»), ed è l'unico modo in cui una
previsione migliore diventa conto **senza toccare quante operazioni si fanno**.

## La materia prima, e perché è lei e non la bravura media del cervello

`boostsez` **non è promuovibile come cervello** (`live26` t = 0,04, `con26` 69,3°, cioè
esattamente dove sta `gbm_fisso`: `non_misurabile`). Ma per un ordinamento la domanda non è
«prevede meglio in media», è «**distingue meglio fra i candidati sopra soglia dello stesso
giro**». E i suoi numeri sono quelli giusti per quella domanda: condivide il **36,7%** delle
operazioni di `gbm_fisso` con l'**87,2% concordi di verso** — è d'accordo su dove va il
prezzo e **in disaccordo su quali titoli**.

## L'ARITMETICA, dichiarata prima di misurare

`boostsez` boosta sopra `gbm_fisso` **congelato** (`init_score = p_fisso`), quindi:

    P_boostsez = P_fisso + correzione          (correzione = il contributo delle 7 trasversali)

e su una cella in segnale `segno(P_fisso) · P_fisso = |P_fisso|`. Quindi questa priorità è

    segno(P_fisso) · P_boostsez  =  |P_fisso|  +  segno(P_fisso) · correzione

cioè **il pavimento della famiglia più l'informazione nuova**. Il pavimento è la priorità
**per convinzione**, che il quaderno porta come `chiusa` (`posto_al_convinto`, autopsia del
16/10, −0,015 di correlazione col guadagno) — ma **chiusa su `formule_atr`**: quella voce non
ha `misurato_su`, e l'annotazione della tornata assegna a `formule_atr` tutte le 184 voci
precedenti. Sulla griglia del GBM non è mai stata giudicata, e i due cervelli condividono
solo il 31% delle operazioni (è l'avvertenza che `banco.nome_griglia` scrive da sé).

**Per questo il candidato non si legge da solo.** Va letto accanto a due numeri misurati nel
pre-vaglio su `2sem25` e scritti qui prima del banco:

| criterio, su `2sem25`, 150 permutazioni | percentile |
|---|---|
| il **pavimento** `\|P_fisso\|` (la convinzione, chiusa su un'altra griglia) | **83,3°** (30 perm.) |
| **questo candidato** `segno(P_fisso)·P_boostsez` | **43,3°** (30 perm.) |
| la **correzione sola** `segno(P_fisso)·(P_boostsez − P_fisso)` | **3,3°** (30 perm.) |

Cioè: la correzione delle 7 trasversali **non ordina, e peggiora l'ordine del pavimento** —
29 permutazioni casuali su 30 fanno meglio di lei. Lo scrivo qui, prima del verdetto, perché
è la lettura che avevo pre-registrato nella tabella a quattro righe di `doppio.md` §0 («A1
sopra, A2 piatta → A1 è il criterio morto travestito»), con il verso ribaltato rispetto a
come speravo.

## Come si demolisce — i controlli, scritti prima

1. **a pari operazioni**: dentro la banda delle permutazioni, o sta tagliando;
2. **riordina qualcosa**, o è `non_misurabile` e non `bocciata`;
3. **batte il pavimento**? Se no, non ha trovato niente che `|P_fisso|` non avesse già;
4. **≥ 95° in `sco26` E `con26`** contro le permutazioni;
5. **alle 09:30**, dove la coda decide nell'80,7% dei giri: vincere sulla media e non lì
   significa aver vinto dove non si gioca;
6. **la condanna** (nella forma corretta nel primo giro: sul percentile, non sul delta): se
   in `con26` il percentile è **≤ 50°** — la mediana del sorteggio — allora **`boostsez` non
   ordina per `gbm_fisso`**, e la sorgente «cervello boostato sulle trasversali» è morta per
   questa leva. Non chiedo un'altra soglia, non chiedo un terzo cervello.

**SCELTA SU**: `2sem25`, 07/12/2026 — che è la validazione di `gbm_fisso` **e** di
`boostsez` (entrambi hanno scelto là i loro alberi): non è vergine per nessuno dei due.
`con26` decide. **Il pre-vaglio l'ha già bocciato (43,3°, sotto il pavimento e sotto la
mediana del caso): lo porto al banco perché la terza leva meritava un verdetto su `con26`,
non perché lo meriti. Mi aspetto `bocciata`.**
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

NOME    = "posto_al_cervello"
AUTORE  = "FILTRO2"
IPOTESI = ("i segnali di gbm_fisso restano quelli di oggi, nello stesso numero, ma il posto "
           "va al candidato su cui il cervello nuovo boostsez e' piu' convinto nello stesso "
           "verso: d'accordo sul verso (87,2%) e in disaccordo su quali titoli (36,7% di "
           "operazioni in comune) e' la materia prima di un ordinamento")
PERCHE  = ("il tetto della leva e' +1,4622 $/op in con26 contro un base di -0,0237 a pari "
           "operazioni; boostsez non e' promuovibile come cervello (live26 t 0,04) ma per un "
           "ordinamento conta solo se distingue fra i candidati dello stesso giro. "
           "Pre-vaglio su 2sem25: 43,3 percentile, sotto il pavimento della convinzione (83,3)")

MODELLO = "models/dic26b/predittore_gbm_boostsez_15m_h2.pkl"
ROOT = Path(__file__).resolve().parents[4]


def _anno(d):
    """L'anno della griglia, dai giorni di BORSA e non da `idx_ns`.

    `posti.costruisci` fa partire l'indice 20 giorni prima del 1° gennaio per riscaldare le
    formule, quindi `data_ny[0]` del 2025 cade nel **2024**: preso da lì, il produttore di
    griglia aprirebbe il DB sbagliato e allineerebbe previsioni di un altro anno senza che
    nessun totale lo dica.
    """
    anni = pd.Series([pd.Timestamp(g).year for g in d["giorni_borsa"]])
    return int(anni.mode().iloc[0])


def priorita(d, m):
    """Più alto = il posto prima. Qui: `segno(P_fisso) · P_boostsez`.

    La `P` di `boostsez` la calcola il produttore del pezzo CERVELLO
    (`evoluzione/cervello/griglia.py`), che è l'unico che sa le 7 colonne trasversali —
    `posti.previsioni` costruisce la riga da `alpha_features + extra_features` del **solo**
    titolo e su quelle colonne fa `KeyError`.

    **Verificato da FILTRO2 prima di appoggiarci un verdetto** (`doppio.md` §0): applicato a
    `gbm_fisso` stesso quel produttore dà la stessa `P` **bit a bit** di `posti.previsioni`
    (0 celle diverse su 470.797 e 517.050, max |delta| 0,000e+00, maschere identiche) e
    **non ricostruisce `d`** — 13 oggetti su 13 con la stessa identità in memoria prima e
    dopo. Se `d` fosse ricostruita l'appaiamento sarebbe muto e nessun totale lo direbbe.

    `d["P"]` qui è già la griglia di `gbm_fisso` (`--sopra`), ed è indicizzata per **candela**
    come la priorità: `segno` e `P_boostsez` si leggono sulla stessa cella, senza riallineare
    niente.
    """
    cervello = ROOT / "training" / "decisione" / "evoluzione" / "cervello"
    if str(cervello) not in sys.path:
        sys.path.insert(0, str(cervello))
    import griglia                                    # il produttore del pezzo CERVELLO

    P2, _ = griglia.previsioni(d, str(ROOT / MODELLO), _anno(d))
    segno = np.sign(np.asarray(d["P"], dtype=np.float64))
    return segno * np.asarray(P2, dtype=np.float64)
