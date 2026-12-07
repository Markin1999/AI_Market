# Autopsia di `formule_atr` — sintesi (16/10/2026)

Bersaglio: il conto virtuale `formule_atr` su Hetzner, quello che guadagna più degli altri
(+$546 su $10.000 in 3.873 operazioni dal 27/07/2026). Regole: modello congelato, candele
IEX, soglia 0,2845, $1.000 per posizione, 10 posti, una posizione per titolo, tenuta 30
minuti, nessuno stop.

**Base dati**: `data/processed/autopsia/operazioni.pkl` — 16.304 operazioni × 76 colonne.
3.863 vere del conto (27/07 → 15/10) e 12.441 simulate su tutto il 2026 col simulatore
validato al 99,8%. Per ogni operazione: cosa vedeva il modello (35 formule), ora, stato del
titolo, contesto di mercato e settore, stato del conto, e com'è andata (guadagno, massimo
rosso e massimo verde toccati).

## Il risultato in una riga

Tre agenti su quattro hanno concluso "non toccare niente", e il quarto ha trovato **l'unica
cosa che in questa sessione ha superato tutte le prove sul 2026**: il conto guadagna solo
quando apre su un titolo **in cima alla sua escursione recente** (`stoch_k ≥ 80`).

## Dove stanno i soldi: le cinque fasce

Tutte le 16.304 operazioni, divise per posizione del titolo nella sua escursione:

| Fascia | Operazioni | Totale | Per operazione | Vinte |
|---|---|---|---|---|
| 0,0–0,2 | 3.066 | −$264 | −$0,09 | 50,6% |
| 0,2–0,4 | 3.547 | −$5 | 0,00 | 49,5% |
| 0,4–0,6 | 3.698 | −$311 | −$0,08 | 49,4% |
| 0,6–0,8 | 3.134 | −$160 | −$0,05 | 49,7% |
| **0,8–1,0** | **2.843** | **+$1.074** | **+$0,38** | **54,4%** |

In quella fascia il modello emette il **92,6% di vendite allo scoperto**: l'unica cosa che
ha imparato è il rientro dopo una corsa.

## La prova che conta: contro il caso

L'agente perdite ha misurato il metro giusto: **tagliare segnali a caso migliora già il
conto**, perché con l'edge a zero meno operazioni vogliono dire meno perdita. Quindi una
regola che tiene il 17% dei segnali va confrontata con **tagli casuali della stessa
dimensione** (150 ripetizioni, conto rigiocato ogni volta — `prova_stoch.py`):

| Periodo | Conto oggi | Con la regola | Tagli casuali (mediana, 5°–95°) | Percentile | p |
|---|---|---|---|---|---|
| gen–giu 2026 (scoperta) | −$583 | **+$345** | −$75 (−358 … +173) | 100° | 0,000 |
| lug–ott 2026 (conferma) | +$431 | **+$353** | +$53 (−156 … +218) | 99° | 0,007 |
| finestra del conto vero | +$386 | **+$413** | +$39 (−156 … +206) | 100° | 0,000 |

Sulle operazioni **vere** del conto: +$471 → **+$463** tenendo 721 operazioni su 3.863,
cioè **+$0,64 per operazione invece di +$0,12** e il 57,7% di vinte invece del 52%.

## Il controllo che la boccia, e perché va letto con attenzione

Rigiocata sul **2025** (dal DB di addestramento IEX), la stessa regola **perde contro il
caso**: 19° percentile nel primo semestre, 26° nel secondo.

Ma il 2025 non è un giudice pulito, ed è misurabile:

| Periodo | Cos'è per il modello | Conto base | Per operazione |
|---|---|---|---|
| 2025 1° sem | **addestramento** (ha visto le risposte) | +$716 | +0,073% |
| 2025 2° sem | **validazione** (soglia tarata qui) | +$201 | +0,019% |
| 2026 1° sem | mai visto | −$583 | −0,084% |
| 2026 2° sem | mai visto | +$431 | +0,099% |

Nel 2025 il conto base guadagna perché il modello sta ripetendo la lezione che ha studiato:
una regola che butta l'83% di quelle operazioni butta anche quel guadagno finto, e perde
contro il caso. Nel 2026, l'unico anno onesto, il base è a zero e la regola è l'unica fetta
positiva. **Non è il mercato**: il 2026 in cui funziona era in salita (+9,8% nel primo
semestre) come il 2025 in cui non funziona (+5,2%).

Resta un fatto scomodo e va detto: non abbiamo un terzo periodo onesto per confermarla.

## Gli altri tre agenti

**Perdite — nessuna regola, "non regge" verificato.** Tutta la perdita sta nelle operazioni
che vanno sotto −$6 durante la mezz'ora (7,6% delle operazioni, −$3.567 in scoperta), ma
**niente di visibile all'entrata dice quali saranno**. Banco sistematico di 170 regole: le
10 migliori in scoperta sono **0 su 10** positive in conferma (media −$105). Il suo
contributo più importante è il metro del caso usato sopra.

**Uscita — i 30 minuti vanno bene, e lo stop a −$6 è un'illusione.** Il massimo rosso e il
massimo verde sono identici e opposti a ogni durata: dentro la tenuta è una moneta. Lo stop
a −$6 come lo conta il motore (ogni 60 secondi) vale +$161 sul conto vero, ma **contato sui
minimi delle candele — quello che un ordine stop vede davvero — vale −$58**. Il motivo,
verificato: dei 199 affondi veri, i 23 che il campionamento a 60 secondi si perde rientrano
in positivo nel **43%** dei casi, contro il **4%** di quelli visti da entrambi. Il vantaggio
esiste perché siamo ciechi, non perché la regola è buona. Il mio "+$1.452 con t = 2,00" del
27/09 era sbagliato: rifatto onestamente è +$121 con t 0,67, −$174 con lo stop controllato
quando il motore controlla davvero, −$1.951 con un riempimento realistico.

**Posti e coda — non toccare niente.** Il tetto dei 10 posti ci costa $0 ± $90 a semestre:
scarta 17 segnali al giorno che valevano +$257 in scoperta ma **−$165 in conferma** e −$230
nella finestra live. Dare il posto al più convinto **peggiora** (−$67 / −$149 / −$90): oltre
la soglia, |previsione| è correlata col guadagno **−0,015**, cioè la convinzione non è
informazione. Il pregiudizio alfabetico esiste (i primi 26 titoli eseguono l'85% dei segnali
contro il 73%) ma non costa. Una coda che barasse farebbe +$4.122: scegliere chi entra
conterebbe eccome, non abbiamo con cosa scegliere.

## Cosa resta da fare prima di toccare la produzione

1. **Backtest obbligatorio** (regola del progetto) della regola `stoch_k ≥ 80` nella forma
   esatta in cui andrebbe in produzione, e verifica sui **tick reali** di `operativo/cattura/`.
2. **Un conto virtuale nuovo** (`formule_atr_alto`) come prova in avanti onesta, accanto a
   `formule_atr` che resta com'è: è il solo modo di avere un periodo non scelto a posteriori.
3. **Non toccare** uscita, posti e dimensioni: tre agenti indipendenti dicono che lì non c'è
   niente da guadagnare.
4. Smettere di leggere il contatore «come se stop −$6» come guadagno mancato: invita a una
   regola che perde.

## File

- `agente_vittorie.md`, `agente_perdite.md`, `agente_uscita.md`, `agente_posti.md`
- `dataset.py` (base dati), `prova_stoch.py` (prova del caso), `uscita.py`, `posti.py`
- CSV in `data/processed/autopsia/`, registri in `logs/autopsia*.log`
