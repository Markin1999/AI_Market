# `posti.md` — la saturazione dei 10 posti e quanto decide l'alfabeto

Pezzo MISURA, 07/12/2026. Il compito: dire **con dei numeri** se il difetto visto stamattina
sui bot della tornata `dic26a` — `atr_cervello_dic26a` che riempie tutti e 10 i posti dentro
le prime 13 posizioni di una lista di 77 titoli — è sistematico o è stato un effetto della
candela d'apertura, e quanto l'ordine alfabetico decide davvero. **Qui non si corregge
niente**: i numeri vanno al pezzo CORREGGE, che decide la strada con questi in mano.

## La risposta in una frase

Il difetto è **sistematico**, e l'apertura è un caso estremo a parte dentro il
sistematico: nei 23 giri "normali" della giornata il cervello riallenato satura i 10 posti
nel **41,4%** dei giri, nel giro d'apertura nel **99,1%** — e lì il **95,7%** delle sue
aperture dell'anno cade nei primi 13 titoli su 77 (parità: 16,9%), con **56 titoli su 77
mai aperti** in quel giro in tutto l'anno. Costo: il confronto fra la leva CERVELLO e la
leva FILTRO è **inutilizzabile per sottrazione** — solo il **37,8%** delle operazioni di
`atr_doppio` esiste anche in `atr_cervello` (contro il 77,9% della coppia
`atr_filtro`/`atr_stop`), e **riordinare la coda non lo sistema** (39,9% con la rotazione).
E il difetto **non è nuovo né confinato alla tornata**: il conto di produzione VIVO
`formule_atr_iex` ha lo stesso profilo, misurato sulle sue operazioni vere.

---

## 0. Come è stato misurato, e cosa in questi numeri non c'è

**Lo strumento.** `training/decisione/autopsia/posti.py` in sola lettura: `carica(2026)`
per la griglia (77 titoli, 233 giorni di borsa 02/01→04/12, 6.058 giri, 5.592 giri in cui
il motore può aprire) e `previsioni(d, modello, 2026)` per ricalcolare la `P` di un altro
predittore **sulla stessa griglia** (prezzi, `ultima`, `apre` e `righe_giro` restano gli
stessi oggetti: l'appaiamento è garantito per costruzione). Il ciclo di apertura è una
copia instrumentata di `simula_posti(ordine="motore")` — intreccio chiusura/apertura dentro
il ciclo per titolo, come il motore vero — con due aggiunte: una matrice di filtro
opzionale (`stoch_alto` caricata dallo **stesso** file di regola che usa
`filtri_tornate.py`) e la registrazione giro per giro. L'unica differenza di comportamento
è che valuta l'eleggibilità di un titolo **anche quando i posti sono pieni**, per poter
contare i rifiutati.

**Controllo della copia.** Con `ordine="motore"` e nessun filtro riproduce `simula_posti`
operazione per operazione: 14.496 operazioni contro 14.496, −176,59$ contro −176,59$,
14.496 chiavi (titolo, candela) in comune su 14.496. Se questo controllo non passasse,
tutto il resto di questo file sarebbe da buttare.

**Che cos'è "il giro d'apertura".** La riga di griglia a `minuti = 555` (9:15 di New York):
decide sull'**ultima candela chiusa** ed esegue all'apertura della candela delle 9:30 —
cioè è il giro che dal vivo parte alle 14:30:30 UTC. Verificato sullo stato vivo di oggi:
le posizioni aperte nel giro delle 14:30 portano `ts_entrata = 2026-12-04 20:45`, cioè la
**candela di chiusura della sessione precedente**, per i titoli che su IEX non hanno
pre-market (ABT, AEP, …); i titoli liquidi hanno la loro candela 9:15 e la griglia la usa,
esattamente come fa `recent_bars`, che chiede ad Alpaca tutte le candele e tiene solo
quelle complete. Griglia e motore vedono la stessa cosa.

**Le tre cose che in questi numeri NON ci sono** (e che vanno dette prima dei numeri, non
dopo):

1. **Il cervello riallenato è misurato sui suoi dati di addestramento.**
   `iex/predittore_formule_atr_iex_15m_h2_tr2026-12-04.pt` ha
   `fine_addestramento = 2026-12-04`, quindi tutto il 2026 è il suo training. La
   **frequenza di saturazione** resta una misura valida — è una proprietà meccanica:
   quante previsioni superano la soglia — ma **un guadagno misurato lì non vuol dire
   niente**, e qui non viene usato per nessuna conclusione. Il controllo anti-abbaglio è
   in §2.
2. **Nella griglia non c'è lo stop vero a −$6.** Dal vivo lo stop libera un posto prima
   dei 30 minuti, quindi il numero di aperture al giorno è più alto di quello della
   griglia e **la coda viene interpellata più spesso, non meno**: la saturazione misurata
   qui è se mai una sottostima per i bot delle tornate.
3. **Lordo = netto.** Nessuna commissione ipotetica, in nessuna riga.

---

## 1. Quanto spesso ogni bot satura i 10 posti

Griglia 2026, 233 giorni, 5.592 giri d'apertura. "Saturo" = almeno un segnale eleggibile
ha trovato i posti pieni. Soglie: quelle vere del registro `tornate.py` — 0,284459 (quantile
al 5% del modello SIP) per `atr_stop`/`atr_filtro`, 0,025371 (quantile al **10%** del
modello riallenato) per `atr_cervello`/`atr_doppio`.

| bot | soglia | celle sopra soglia | candidati/giro | aperti/giro | giri saturi | rifiutati/giro |
|---|---|---|---|---|---|---|
| `atr_stop_dic26a` | 0,284459 | 4,9% | 3,35 | 2,59 | **15,5%** | 0,76 |
| `atr_filtro_dic26a` | 0,284459 | 4,9% | 0,55 | 0,55 | **0,3%** | 0,01 |
| `atr_cervello_dic26a` | 0,025371 | 16,1% | 9,63 | 3,76 | **43,8%** | 5,86 |
| `atr_doppio_dic26a` | 0,025371 | 16,1% | 1,05 | 0,90 | **2,7%** | 0,15 |

E spaccato apertura / resto della giornata — **è la riga che risponde alla domanda**:

| bot | candidati apertura | saturi apertura | candidati resto | saturi resto |
|---|---|---|---|---|
| `atr_stop_dic26a` | 5,52 | **4,3%** | 3,26 | **16,0%** |
| `atr_filtro_dic26a` | 0,91 | 0,0% | 0,54 | 0,3% |
| `atr_cervello_dic26a` | **64,12** | **99,1%** | 7,26 | **41,4%** |
| `atr_doppio_dic26a` | 10,22 | 42,1% | 0,65 | 1,0% |

**64 candidati su 77 titoli nel giro d'apertura**: su 233 giri d'apertura il cervello
riallenato ne satura 231. E non è solo l'apertura: nel resto della giornata satura il
41,4% dei giri. Per giorno: è saturo in almeno un giro in **232 giorni su 233**, e la quota
mensile di giri saturi sta fra **36,3% e 56,6%** in tutti e 12 i mesi dell'anno — non c'è
un mese in cui il difetto non ci sia.

`atr_stop` fa il contrario all'apertura (4,3% di saturazione contro 16,0% nel resto), e il
motivo è aritmetico: all'apertura ha 10 posti liberi e 5,5 candidati, durante la giornata
ne ha ~5 liberi e 3,3 candidati. `atr_filtro` praticamente non vede mai il cancello.

**"Il bot vede i primi N titoli su 77"** — indice massimo di lista raggiunto dalle aperture
di un giro:

| bot | quando | mediana | 90° pct | media | max |
|---|---|---|---|---|---|
| `atr_cervello` | apertura | **12** | **15** | 12,8 | 56 |
| `atr_cervello` | resto | 60 | 73 | 52,8 | 77 |
| `atr_doppio` | apertura | 60 | 75 | 55,8 | 77 |
| `atr_doppio` | resto | 51 | 73 | 46,1 | 77 |
| `atr_stop` | apertura | 66 | 77 | 62,5 | 77 |
| `atr_stop` | resto | 61 | 73 | 53,1 | 77 |
| `atr_filtro` | apertura | 50 | 68 | 47,6 | 77 |
| `atr_filtro` | resto | 50 | 73 | 44,1 | 77 |

La mediana 12 del cervello all'apertura è esattamente quello che si è visto vivo stamattina
(chiuso i posti su CAT, posizione 13). Non è stato un caso: è la mediana dell'anno.

Quanto pesa quel singolo giro: è 1 giro su 24 (**4,2%**) e porta l'**11,0%** delle
operazioni di `atr_cervello`, l'8,6% di `atr_stop` e il **33,8%** di `atr_doppio` — su
`atr_doppio` un terzo della vita del bot nasce nel giro in cui l'alfabeto decide tutto.

---

## 2. Non è un effetto dell'in-sample, e non è nuovo

Controllo con il **gemello onesto**: `predittore_formule_atr_iex_15m_h2_tr2026-06-30.pt`,
stessa ricetta, stesso feed, stessa chiave di soglia (10% → 0,031050), ma taglio al
30/06/2026 — per lui **lug→dic 2026 è mai visto**. Se la saturazione fosse un artefatto
dell'in-sample, nel suo periodo fresco dovrebbe crollare.

| modello | periodo | celle sopra soglia | cand. apertura | saturi apertura | cand. resto | saturi resto |
|---|---|---|---|---|---|---|
| `tr2026-12-04` (il cervello) | gen-giu 2026 *(sporco)* | 16,7% | 64,1 | 98,4% | 7,66 | 43,2% |
| `tr2026-12-04` (il cervello) | lug-dic 2026 *(sporco)* | 15,4% | 64,2 | 100,0% | 6,80 | 39,3% |
| `tr2026-06-30` (controllo) | gen-giu 2026 *(sporco)* | 15,5% | 62,7 | 98,4% | 6,82 | 36,8% |
| `tr2026-06-30` (controllo) | **lug-dic 2026 (FRESCO)** | **14,3%** | **62,8** | **100,0%** | **6,03** | **31,9%** |
| `formule_atr_iex` live @0,040347 | gen-giu 2026 | 17,0% | 65,7 | 98,4% | 7,36 | 38,0% |
| `formule_atr_iex` live @0,040347 | lug-dic 2026 | 15,8% | 65,6 | 100,0% | 6,57 | 33,6% |
| SIP produzione @0,284459 | gen-giu 2026 | 4,9% | 4,7 | 0,8% | 3,28 | 15,5% |
| SIP produzione @0,284459 | lug-dic 2026 | 4,9% | 6,4 | 8,2% | 3,24 | 16,6% |

Due conclusioni:

1. **La saturazione non cambia fra periodo sporco e periodo fresco** (14,3% contro 15,5%,
   62,8 candidati contro 62,7, 100% contro 98,4%). Il 16% del cervello riallenato non è
   l'in-sample: è la selettività al 10% più un comportamento del modello all'apertura.
2. **Non è la soglia "undici volte più bassa".** 0,025371 e 0,284459 sono quantili di
   distribuzioni con scala diversa (unità di ATR del rispettivo modello) e non sono
   confrontabili. La differenza vera è doppia: la **selettività dichiarata** (10% contro
   5%, che raddoppia i candidati) **e** il fatto che all'apertura le previsioni dei modelli
   IEX esplodono — l'85% dei titoli sopra soglia — mentre quelle del modello SIP no (8%).
   Una correzione che agisse solo sulla coda non toccherebbe la seconda.

---

## 3. Quanto decide l'alfabeto

Due misure diverse, e dicono cose diverse: tenerle separate è il punto.

**(a) Dentro il singolo giro** — quota dei posti assegnati che vanno agli stessi titoli
che prenderebbe una coda per |previsione|, a parità di numero di posti assegnati:

| bot | tutti i giri | apertura | resto |
|---|---|---|---|
| `atr_stop_dic26a` | 92,3% | 98,8% | 92,0% |
| `atr_filtro_dic26a` | 99,7% | 100,0% | 99,7% |
| `atr_cervello_dic26a` | 75,0% | **16,2%** | 78,0% |
| `atr_doppio_dic26a` | 97,2% | 84,7% | 98,9% |

All'apertura il cervello assegna 10 posti di cui **1,6** coincidono con i 10 più convinti:
l'alfabeto decide 8,4 posti su 10. Nel resto della giornata ne decide ~2,2 su 10. Sui due
bot col modello in produzione l'alfabeto è **cosmetico** (92–100%).

**(b) Sull'anno** — a chi è andato l'accesso al listino. Parità: 16,9% delle aperture nei
primi 13 titoli, correlazione 0 fra posizione in lista e numero di operazioni.

| griglia | ordine | quando | nei primi 13 | corr(posizione, op) | titoli mai aperti |
|---|---|---|---|---|---|
| cervello `tr2026-12-04` | `motore` (oggi) | apertura | **95,7%** | **−0,639** | **56 su 77** |
| cervello `tr2026-12-04` | `motore` (oggi) | resto | 22,5% | **−0,515** | 0 |
| cervello `tr2026-12-04` | `rotazione` | apertura | 16,2% | +0,038 | 0 |
| cervello `tr2026-12-04` | `rotazione` | resto | 17,2% | −0,082 | 0 |
| cervello `tr2026-12-04` | `casuale` | apertura | 15,6% | −0,017 | 0 |
| gemello `tr2026-06-30` | `motore` | apertura | 94,5% | −0,625 | 57 su 77 |
| gemello `tr2026-06-30` | `rotazione` | apertura | 15,9% | +0,046 | 0 |
| SIP produzione | `motore` | apertura | 21,0% | −0,031 | 0 |
| SIP produzione | `motore` | resto | 17,5% | −0,107 | 1 |

Qui si vede che le due misure non sono in contraddizione: **dentro un giro** l'alfabeto e
la convinzione quasi coincidono nel resto della giornata (78%), perché con 7,26 candidati e
~5 posti liberi la coda raramente conta; **sull'anno** l'accesso è comunque storto
(corr −0,515), perché quando è saturo entrano sempre gli stessi nomi di testa. La rotazione
riporta l'accesso alla parità in tutti e due i casi; una coda sorteggiata fa la stessa cosa
(15,6% contro 16,2%): fra rotazione e sorteggio, sull'accesso, non c'è differenza
misurabile.

---

## 4. Il verso: all'apertura i 10 posti non sono una selezione, sono un paniere

| griglia | quando | op | long | \|previsione\| media | giri con TUTTE le aperture nello stesso verso |
|---|---|---|---|---|---|
| cervello `tr2026-12-04` | apertura | 2.304 | **99,8%** | 0,139 | **97,8%** |
| cervello `tr2026-12-04` | resto | 18.725 | **91,6%** | 0,044 | 85,2% |
| gemello `tr2026-06-30` | apertura | 2.302 | 99,8% | 0,158 | 98,3% |
| gemello `tr2026-06-30` | resto | 16.399 | 93,3% | 0,053 | 87,6% |
| SIP produzione | apertura | 1.241 | 53,7% | 0,761 | 23,2% |
| SIP produzione | resto | 13.255 | 47,1% | 0,448 | 69,5% |

Questo è il numero che, secondo me, conta più della coda. Il cervello riallenato è
**strutturalmente lungo**: 99,8% di acquisti all'apertura e 91,6% nel resto della giornata,
con tutte le aperture di un giro nello stesso verso nell'85–98% dei giri. Il modello in
produzione è bilanciato (47–54%). Quindi all'apertura i 10 posti non scelgono fra 64
candidati: prendono **i primi 10 di un paniere lungo di 64**, e cambiare la coda cambia la
varianza, non il segno. Dal vivo stamattina: 10 aperture su 10 LONG, previsioni tutte fra
+0,05 e +0,31 — un campione di 10 su una distribuzione di 64, non una decisione.

---

## 5. Quanto costa: il confronto fra le due leve è inutilizzabile

Sovrapposizione delle operazioni (stessa candela, stesso titolo), ordine `motore`:

| coppia | comuni | in % del primo | in % del secondo |
|---|---|---|---|
| `filtro` ∩ `stop` | 2.380 | 77,9% di `filtro` | 16,4% di `stop` |
| `cervello` ∩ `doppio` | 1.908 | 9,1% di `cervello` | **37,8% di `doppio`** |
| `cervello` ∩ `stop` | 2.233 | 10,6% di `cervello` | 15,4% di `stop` |
| `doppio` ∩ `stop` | 161 | 3,2% di `doppio` | 1,1% di `stop` |

E spaccato apertura / resto, con tre code diverse:

| griglia | ordine | apertura | resto |
|---|---|---|---|
| cervello `tr2026-12-04` | `motore` | **21,6%** | **46,1%** |
| cervello `tr2026-12-04` | `motore_rotazione` | 20,9% | 45,6% |
| cervello `tr2026-12-04` | `rotazione` | 20,9% | 49,5% |
| cervello `tr2026-12-04` | `convinzione` | 3,3% | 40,6% |
| cervello `tr2026-12-04` | `casuale` | 14,6% | 46,8% |
| SIP produzione (`filtro` ∩ `stop`) | `motore` | 97,2% | 76,5% |
| SIP produzione (`filtro` ∩ `stop`) | `rotazione` | 97,6% | 78,3% |

**La leva FILTRO sul cervello riallenato non è leggibile per sottrazione.** Il 62% delle
operazioni di `atr_doppio` non esiste in `atr_cervello`: "doppio − cervello" non misura il
filtro, misura due conti che vivono giornate diverse. Sulla coppia in produzione lo stesso
confronto condivide il 77,9%–97,2%, ed è quello che la tornata era stata progettata per
avere. **E riordinare la coda non lo sistema**: 46,1% → 49,5% con la rotazione, e
addirittura 40,6% con la coda per convinzione. Il motivo è che il filtro non cambia solo
*quali* segnali passano: cambia *quanti*, e con i posti saturi un bot che tiene il 22,9%
delle celle (`stoch_alto`) si trova i posti di testa liberi e pesca su tutto il listino,
mentre il suo gemello senza filtro si ferma alla posizione 13. **Lo sfondo misurato oggi
valeva l'avviso: bloccare segnali non è bloccare operazioni** — qui un filtro che tiene il
22,9% delle celle produce il 24% delle operazioni del bot senza filtro (5.044 contro
21.029), non il 22,9% di quelle.

La leva CERVELLO è anch'essa poco leggibile, ma per un motivo che la correzione dei posti
non tocca: `cervello` e `stop` condividono il 10,6%/15,4% delle operazioni, e la differenza
fra i due è dominata dal fatto che uno è lungo al 91,6% e l'altro al 47,1%.

---

## 6. Il P/L: dove si può dire qualcosa e dove no

Differenza appaiata giorno per giorno contro `motore`, sulla **stessa** griglia (è l'unica
cosa confrontabile; i totali in dollari della griglia non sono una previsione di niente).
`sco26` = gen–giu 2026, `con26` = lug–15/10, `fresco` = lug→04/12.

| griglia | ordine | diff $ sco26 | t | diff $ con26 | t | diff $ fresco | t |
|---|---|---|---|---|---|---|---|
| SIP produzione | `rotazione` | −4,3 | −0,03 | +1,7 | +0,01 | +48,1 | +0,24 |
| SIP produzione | `motore_rotazione` | −136,8 | −0,81 | −42,9 | −0,43 | +23,4 | +0,14 |
| SIP produzione | `convinzione` | −67,3 | −0,32 | −148,9 | −1,23 | −217,6 | −1,03 |
| SIP produzione | `casuale` (4 semi) | −196…+206 | ≤1,0 | −234…−62 | ≤1,4 | −306…−107 | ≤1,6 |
| gemello `tr2026-06-30` | `rotazione` | +139,5 | +0,33 | +338,2 | +0,91 | +516,2 | +1,13 |
| gemello `tr2026-06-30` | `motore_rotazione` | +343,3 | +0,79 | +497,1 | +1,40 | +893,7 | **+2,05** |
| gemello `tr2026-06-30` | `convinzione` | +686,0 | +1,43 | +395,1 | +1,11 | +967,7 | +1,99 |
| gemello `tr2026-06-30` | `casuale` (4 semi) | −666…+46 | ≤1,3 | −30…+762 | **≤2,41** | +241…+835 | ≤1,8 |

Lettura onesta: **sulla griglia del modello in produzione cambiare la coda è gratis**
(`rotazione` a t = 0,01/−0,03/+0,24, stesso numero di operazioni), che conferma quello che
`autopsia/agente_posti.md` aveva già misurato. Sulla griglia IEX ogni rimescolamento —
rotazione, offset, convinzione — vale qualche centinaio di dollari in più, **ma i semi
casuali stanno nella stessa banda e uno di loro arriva a t = +2,41**: l'ordine alfabetico
sta all'estremo sfortunato di una banda larga, non si distingue dal caso. Non c'è, in
questi numeri, un guadagno da promettere a una correzione. Il motivo per cui una correzione
vale la pena è l'**accesso** (§3b) e la **leggibilità del confronto** (§5), non il P/L. Sul
cervello `tr2026-12-04` il P/L non viene riportato come argomento: è il suo training.

---

## 7. Il cancello dei posti sui 12 conti di produzione

Qui **nessuna simulazione e nessun modello**: le operazioni che i conti hanno davvero fatto,
lette da una copia in sola lettura dei `csv/` di Hetzner (2.215 giri di motore ricostruiti,
25/07→07/12/2026). Soglie vere, motori veri — anche `settori`, `settori_iex` e `gbm_rank`,
che non girano sul ciclo alfabetico semplice. Due limiti dichiarati: i CSV contengono solo
le operazioni **chiuse**, quindi le posizioni ancora aperte non entrano nell'occupazione
(ininfluente su 2.215 giri); e "il conto era a 10/10" è un **tetto superiore** alla
frequenza con cui il cancello morde, perché un conto pieno che non apre può semplicemente
non avere avuto altri segnali.

| conto | op | posiz. medie | p90 | giri a 10/10 | giri d'apertura a 10/10 | nei primi 13 | corr(pos, op) | long all'apertura |
|---|---|---|---|---|---|---|---|---|
| `occhio_predittore` | 5.536 | 4,7 | 10 | 13,3% | 48,9% | 18,2% | −0,266 | 59,5% |
| `formule_curate` | 4.887 | 4,2 | 10 | 12,0% | 36,5% | 18,3% | −0,144 | 49,6% |
| `formule_scoperte` | 3.031 | 2,4 | 9 | 9,9% | 37,5% | 23,6% | −0,717 | 44,8% |
| `formule_atr` | 5.928 | 5,1 | 10 | 12,4% | 33,0% | 19,4% | −0,150 | 54,2% |
| `formule_res` | 6.088 | 5,2 | 10 | 14,0% | 34,8% | 19,0% | −0,148 | 63,5% |
| `consenso_grafici_formule` | 973 | 0,9 | 2 | **0,0%** | 0,0% | 32,3% | −0,062 | 77,8% |
| `gbm_barriera` | 3.005 | 2,4 | 8 | 5,6% | 27,0% | 17,3% | −0,193 | 55,2% |
| `gbm_fisso` | 5.728 | 4,9 | 10 | 17,7% | **68,2%** | 20,1% | −0,219 | 52,6% |
| **`formule_atr_iex`** | 3.865 | 6,0 | 10 | **34,9%** | **85,4%** | **32,5%** | **−0,694** | **99,7%** |
| `gbm_rank` | 90 | 0,1 | 0 | 0,7% | — | 23,3% | −0,217 | — |
| `settori` | 4.364 | 4,3 | 9 | 9,5% | 16,7% | 18,6% | −0,102 | 59,5% |
| **`settori_iex`** | 3.448 | 5,3 | 10 | **31,5%** | **69,0%** | 17,1% | −0,275 | **100,0%** |

Cosa ne viene, per chi deve decidere se toccare l'assegnazione dei posti:

- **Nessuno dei 12 è immune.** Nove conti su dodici stanno a 10/10 fra il 5,6% e il 17,7%
  dei giri, e nel **giro d'apertura** fra il 16,7% e il **68,2%** (`gbm_fisso`): una
  modifica all'assegnazione dei posti li tocca. Solo `consenso_grafici_formule` (0,0%) e
  `gbm_rank` (0,7%, e per costruzione riempie tutti e 10 i posti quando apre) sono fuori.
- **Ma il pregiudizio alfabetico, su quei nove, è piccolo**: 17,3–23,6% nei primi 13 contro
  una parità del 16,9%, corr fra −0,06 e −0,27. L'eccezione è `formule_scoperte` (23,6%,
  corr −0,717), che apre poco e concentrato.
- **Due conti vivi hanno lo stesso difetto dei bot della tornata, oggi**:
  `formule_atr_iex` (32,5% nei primi 13, corr −0,694, 85,4% dei giri d'apertura a 10/10,
  indice massimo medio all'apertura 24,9 su 77, **99,7% di acquisti all'apertura**) e
  `settori_iex` (69,0% dei giri d'apertura a 10/10, **100% di acquisti all'apertura**; il
  suo accesso alfabetico è a parità perché il motore settoriale ordina per forza di
  settore, non per lista). Entrambi girano alla selettività del 10% sul percorso IEX: è la
  stessa combinazione dei due bot col cervello riallenato. **Questa non è una decisione del
  pezzo MISURA né del pezzo CORREGGE**: cambiare un conto di produzione lo decide Marco.
  Qui è registrata come cosa misurata, non come cosa da fare.

---

## 8. Cosa resta non misurato

- **Se il cancello morde davvero** sui 12 conti di produzione: dai CSV si vede il 10/10, non
  l'esistenza dell'11° candidato. Per saperlo servirebbe la griglia di previsioni di tutti e
  12 i modelli (l'occhio predittore vuole le finestre da 64 candele, `formule_curate` ha un
  checkpoint a `state_dict` singolo, `formule_scoperte` passa dal trasformatore gplearn, il
  consenso dal voto dei 115 pattern): non è stato fatto, e il 10/10 è dichiarato come tetto.
- **Il P/L di una coda diversa sul cervello riallenato**: non misurabile, è il suo training.
  Il gemello `tr2026-06-30` sul periodo fresco è il surrogato, e dice "dentro la banda dei
  casuali".
- **Perché le previsioni dei modelli IEX esplodono nel giro d'apertura** (85% dei titoli
  sopra soglia contro l'8% del modello SIP): misurato, non spiegato. Sospetto il salto
  notturno letto in unità di ATR, ma è un'ipotesi non provata e non va usata come fatto.
- **La deriva dell'offset dentro il mese di vita di un bot**: con un offset che avanza di un
  giro alla volta il giro d'apertura visita 21 punti di partenza in un mese e 77 in 77
  giorni, quindi dentro il mese l'accesso è pari solo in parte. Sull'**accesso misurato
  sull'anno** rotazione e sorteggio sono indistinguibili (16,2% contro 15,6% nei primi 13);
  sul mese non è stato misurato.

## 9. Com'è finita, e un controllo fatto dopo

Il pezzo CORREGGE ha scritto la correzione con questi numeri (07/12): coda dichiarata per
bot in `tornate.py`, default `"motore"` identico bit per bit a oggi, `"rotazione"` solo sui
due bot col cervello riallenato e **la stessa su entrambi** — se fosse diversa, la
sottrazione `doppio − cervello` porterebbe dentro anche la coda. Tre numeri di questo file
hanno cambiato il piano iniziale: la controprova sul metro di §5 (7,3–10,1%, non lo 0,1%
di `autopsia/agente_posti.md`, che contava *quante* operazioni e non *quali*) ha escluso la
forma `motore_rotazione`, che avrebbe cambiato l'ordine a tutti e quattro i bot e fatto
pagare il confronto stretto del metro; la sovrapposizione di §5 che la rotazione non muove
ha fatto scrivere la leva FILTRO come non rispondibile; §4 e §2 hanno fatto scrivere che
"corretto" vale **per l'accesso e per quello solo**.

**Controllo fatto dopo, perché la sua implementazione non usa il mio stesso passo.**
`offset_coda` nel motore avanza di uno per **candela eseguita** (24 al giorno), mentre la
mia misura di §3b avanzava di uno per **riga di griglia** (96 al giorno, notte compresa):
96 ≡ 19 e 24 ≡ 24 modulo 77. Siccome `gcd(19, 77) = gcd(24, 77) = 1`, i due passi ciclano
entrambi su tutti e 77 i punti di partenza — sui 233 giorni il mio ne visita 74 (le
irregolarità sono i fine settimana e le feste), il suo 77 — e **in un mese di borsa ne
visitano 21 entrambi**. Quindi i numeri di accesso di §3b (16,2% nei primi 13, corr +0,038,
0 titoli mai aperti) valgono per l'implementazione che è stata scritta, e il limite del
mese resta quello già dichiarato in §8: dentro il mese di vita del bot l'accesso è pari
solo in parte.

## 10. Dove stanno i numeri

Tutti i conteggi di questo file sono riproducibili dalla griglia del 2026 di
`posti.carica(2026)` più le `P` ricalcolate con `posti.previsioni`. I CSV intermedi sono
stati scritti nella cartella temporanea di sessione (non nel progetto): `sommario_bot.csv`,
`controllo_fresco.csv`, `accesso.csv`, `sovrapposizione.csv`, `code_pnl.csv`,
`appaiato.csv`, `conti_veri.csv`. `posti.py`, `banco.py` e `matrici.py` sono stati usati
**in sola lettura** e non sono stati modificati.
