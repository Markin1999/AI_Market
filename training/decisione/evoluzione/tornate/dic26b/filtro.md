# `filtro.md` — le ipotesi di filtro per `gbm_fisso` (tornata `dic26b`)

Il bersaglio: `gbm_fisso` fa **~61 operazioni al giorno** e guadagna **+533,14$ su 5.724
operazioni in 93 giorni** di borsa (27/07→04/12) = **+$0,093 per operazione**. L'unica
proposta formulabile nel contratto di una regola è "fanne meno, queste".

Chi legge qui dopo: i verdetti veri, con la griglia su cui sono stati misurati, stanno in
`training/decisione/evoluzione/quaderno.jsonl`. Questo file è il quaderno di bordo —
compresa la roba che non ha funzionato, che è la maggior parte.

## Due avvertenze che valgono per OGNI numero di questo file

**1. Il banco non dice quanto farebbe un conto: dice solo differenze appaiate.** Il pezzo
BANCO ha misurato che la griglia riproduce la **struttura** del conto vero di `gbm_fisso`
(5.735 operazioni contro 5.724, 93 giorni contro 93) ma non il **livello** (+275,73$
contro +533,14$), e il perché è aritmetico: l'edge è **1,04 punti base per operazione**
mentre la distanza fra i prezzi della simulazione e i riempimenti veri è **2,8 punti
base**. *L'edge è più piccolo dell'errore dello strumento.* Quindi un totale in dollari
letto da qui non è una previsione di niente. Le sole cose che valgono sono la
**differenza appaiata regola − base sulla stessa griglia** e il **percentile contro i
tagli casuali della stessa dimensione**. Dove scrivo dollari, sono dollari *della
griglia*, e servono a leggere la differenza, non a promettere un rendimento.

**2. `verifica_non_divergenza` è cieca, e non la uso come prova.** Il pezzo CODICE ha
dimostrato (07/12) che `operativo/virtuale/filtri_tornate.py` sonda con **un solo
titolo**: su una regola trasversale finta il banco teneva il 50,1% delle celle, il
percorso live lo 0,0%, e la verifica diceva «identici», senza eccezione né avviso. Il
suo ✅ non prova nulla per una regola che guarda più di una cella. La regola che propongo
qui è al sicuro per un'altra ragione, non per quel ✅: **è elementwise** — una sola
colonna del titolo, letta sulla candela di quell'istante, nessun confronto con gli altri
76 e nessuna aggregazione lungo i giri. Banco e live calcolano la stessa cosa per
costruzione. Finché il controllo non è sistemato (lo fa il pezzo CODICE, `filtri_tornate.py`
non è mio) **non propongo regole trasversali**: quelle che mi sembravano forti stanno
sospese in §6.

---

## 0. Cosa dice il quaderno, e perché non l'ho preso per sentenza

184 righe: **153 bocciata**, 22 `da_riprovare`, 6 `chiusa`, 1 `candidata` (`stoch_alto`),
1 `nota`, 1 `non_misurabile`. Tutte misurate sulla griglia di **`formule_atr`**, un
modello diverso che apre in candele diverse — quindi indizi forti, non sentenze, per
`gbm_fisso`.

Quello che ne ho tenuto come vincolo:

- **Le 170 regole dell'autopsia del 16/10**: 83 positive in scoperta, solo 22 anche in
  conferma, e le 10 migliori in scoperta erano **0 su 10** in conferma. Mi vieta di
  scegliere la soglia migliore fra tante provate.
- Le 6 `chiusa` (uscita, numero di posti, taglia, ordine della coda, stop −$6, "trovare
  all'entrata chi affonderà") sono porte già misurate e richiuse: non le riapro.
- Il cluster `da_riprovare` sul **tempo** (`tod_alto`, `tod_cos_alto`,
  `min_apertura_alto_345`, +131/+192) è già stato riprovato sul substrato onesto come
  `fine_giornata` → **bocciata** al banco (89° e 30° percentile). Non lo rifaccio.
- `abs_pred` alto e basso: entrambi bocciati sull'ATR, e "oltre la soglia |previsione| è
  correlata col guadagno −0,015" (voce `posto_al_convinto`, `chiusa`). Confermato anche
  sul GBM (sotto): la convinzione non è informazione.

### Quanto si somigliano le due griglie (misurato, 07/12)

Il ramo `.pkl` del pezzo BANCO funziona, e su `posti.carica(2026)` (32.352 giri × 77
titoli, 233 giorni) i due modelli segnalano così:

| | segnali 2026 | celle in comune |
|---|---|---|
| `formule_atr`, soglia 0,2845 | 20.738 | **9.567 = 46,1%** dei suoi |
| `gbm_fisso`, soglia 0,0624 | 27.203 | **9.567 = 35,2%** dei suoi |

E il **conto** che la griglia del GBM produce (regola `nulla`, collaudo 1 del banco: conto
identico al base, differenza 0,00 in tutti i periodi):

| periodo | $ | op/giorno | $/op | vinte% |
|---|---|---|---|---|
| sco26 (gen–giu) | **−723,53** | 63,9 | −0,0920 | 49,3 |
| con26 (lug–15 ott) | +103,74 | 59,7 | +0,0232 | 51,6 |
| nuovo (dal 16/10) | +285,01 | 67,1 | +0,1213 | 52,1 |
| live26 (dal 27/07) | +275,73 | 61,7 | +0,0481 | 51,7 |

Questi quattro numeri li ho misurati io sulla griglia, in modo indipendente, prima di
sapere cosa avesse trovato il pezzo BANCO — e combaciano con la sua conclusione:
**struttura sì** (61,7 operazioni al giorno contro 61,5 del conto vero, 5.724/93),
**livello no** (+275,73$ contro +533,14$ sulla finestra live). Il perché è il suo, non
mio, ed è l'avvertenza 1 in testa a questo file: edge 1,04 punti base per operazione
contro 2,8 punti base di distanza fra prezzi simulati e riempimenti veri. Che le due
misure indipendenti diano lo stesso +275,73$ è anche la prova che la mia griglia e la sua
sono la stessa griglia.

Nota di lettura che ribalta l'intuizione: sul conto, in sco26 **il GBM perde** (−$724),
mentre al livello dei segnali guadagnava (+$161). Sono i 10 posti e la coda alfabetica:
dei ~112 segnali al giorno ne arrivano a terra ~61, e non sono un campione casuale.
Vale come avvertimento generale per chiunque legga un'esplorazione fatta sui segnali —
compresa la mia, qui sotto.

Cioè: fra un terzo e metà delle celle di segnale sono le stesse. Il pezzo BANCO ha poi
misurato la sovrapposizione sulle **operazioni**: **31%** (`banco.nome_griglia`, 07/12).
Molto più del 9% che separa le griglie IEX e SIP, molto meno di una coincidenza.

È il numero che decide come leggere il quaderno: **oltre due operazioni su tre di
`gbm_fisso` non esistono nel conto su cui sono state scritte le 153 bocciature**. Quindi
indizi forti, non sentenze — e quando riprendo una famiglia già bocciata sull'ATR devo
dire perché valeva la pena.

## 1. Il substrato su cui ho ragionato (esplorazione, non giudizio)

Non esistendo ancora la griglia del GBM al banco, mi sono costruito un tavolo
**esplorativo**: i segnali di `gbm_fisso` sul DB d'esame IEX 2026, con l'esito a 30 minuti
sui prezzi tradeable e le 56 colonne del DB al momento della decisione.

- predizione: `models/predittore_gbm_15m_h2.pkl` sulle 29 `alpha_features` dell'ultima
  candela chiusa, soglia **0,0624** (il 5% di selettività, da `filtro_gbm_15m_h2.json`,
  massimo di `netti["0.05%"]` come fa `soglia_migliore` nel motore);
- entrata all'**open della candela dopo** il segnale, uscita all'**open 30 minuti dopo**
  (gli stessi prezzi che usa `posti.simula_posti`: `O[u+1]` → `O[u+3]`);
- finestra dei segnali 9:15→15:00 come `ULTIMA_CANDELA_SEGNALE`.

**26.007 segnali · +949$ · +$0,0365 per segnale · 50,5% vinti · 232 giorni.**
Per periodo: sco26 +$161 (13.892) · con26 +$239 (7.720) · nuovo +$548 (4.395) ·
live26 +$593 (10.185).

**Cosa questo tavolo NON è**: non ci sono i 10 posti, non c'è la coda alfabetica, non c'è
lo stop. `gbm_fisso` emette ~112 segnali al giorno e ne esegue ~61: i posti sono saturi, e
un filtro che blocca un segnale **libera un posto** che oggi va al titolo che viene prima
nell'alfabeto. Quella riassegnazione la sa solo `simula_posti`. Serve a generare ipotesi,
non a prevedere il verdetto — il giudice è `banco.py`.

## 2. Le famiglie provate, e come sono finite

Scansione di **1.125 tagli** su 30 colonne comparabili fra titoli (escluse le colonne che
sono **livelli di prezzo in dollari** — `ema_*`, `bb_*`, `kc_*`, `dc_*`, `psar_*`,
`ichi_*`, `atr`, `obv`, `force_index`: filtrarci sopra seleziona i titoli per quanto
costano, non per il loro stato, e nel mio scan erano i primi dieci della classifica
proprio per questo).

| famiglia | esito dell'esplorazione | perché scartata |
|---|---|---|
| **direzione** (`m.previsione > 0` / `< 0`) | long +0,107 / −0,088 / +0,089 · short −0,090 / +0,169 / +0,162 nei tre periodi | il segno si **capovolge** fra sco26 e con26: non c'è un lato buono |
| **convinzione** (\|previsione\| a quintili) | −0,099 / −0,010 / +0,129 / −0,112 / +0,155 in sco26, nessun ordine | conferma la voce `posto_al_convinto`: la convinzione non è informazione |
| **ora del giro** | il solo taglio che perde in tutti i periodi è «blocca dal giro delle 15:00» (−265/−81/−35), ma blocca il **3,0%** dei segnali | troppo piccolo per muovere il conto, e `fine_giornata` è già bocciata al banco |
| **forza del trend** (`adx`) | «blocca adx < 18,2» perde in tutti e tre (−322/−67/−161), t live +0,65 | famiglia già bocciata sull'ATR (`perdite_adx_basso_0.1352`), e t live lontana da 2 |
| **soldi/volume** (`mfi`, `cmf`) | «blocca mfi ≥ 76» è la **t live più alta fra i tagli consistenti** (+1,94) ma blocca il 10% e in sco26 i bloccati valgono −$28 | con un taglio del 10% su un sco26 da +$161 non può distinguersi da un taglio casuale |
| **aroon** | le 3 sole t live ≥ 2 di tutta la scansione (`aroon_down < 12/4/20`, t +2,32/+2,20/+2,08) ma in sco26 i bloccati **guadagnano** (+15/+115/+52) | regalerebbero sco26: il criterio del 95° percentile in sco26 **e** con26 le boccia per costruzione |
| **escursione recente** (`stoch_k`, `rsi`) | le due **code** rendono, il centro no, in tutti e tre i periodi | → è l'ipotesi che porto al banco |

Numero che conta più di tutti gli altri: **su 1.125 tagli, solo 9** hanno l'insieme
bloccato in perdita in tutti e tre i periodi del 2026, e **nessuno** arriva insieme a
(a) bloccati chiaramente negativi in sco26 **e** con26 e (b) t appaiata live ≥ 2. I due
criteri del banco, su questa griglia e a livello di segnali, tirano in versi opposti.

## 3. L'ipotesi portata al banco: `stoch_estremi`

`regole/stoch_estremi.py` — **tieni `stoch_k < 20` oppure `stoch_k >= 80`**.

Perché questa e non una delle altre:

1. È l'unica `candidata` del quaderno (`stoch_alto`) **riletta sulla griglia nuova**: sul
   modello ATR solo la coda alta rendeva (+$0,38/op, fascia 0,8–1,0, con il 92,6% di
   vendite allo scoperto) e la coda bassa perdeva (−$0,09/op). Sul GBM **rendono
   entrambe**: è un fatto che nessuna riga del quaderno contiene.
2. **Le soglie non sono cercate**: 80 è letteralmente quella di `stoch_alto`, 20 è il suo
   specchio, e sono i bordi delle cinque fasce dell'autopsia. Non ho scelto fra 15/85,
   20/80 e 25/75 in base a chi vinceva (avrei rifatto l'errore delle 170 regole).
3. Una colonna sola, `m("stoch_k")`, **elementwise**: una cella alla volta, nessun
   confronto con gli altri 76 titoli, nessuna aggregazione lungo i giri. Banco e percorso
   live calcolano la stessa cosa **per costruzione** — è questo che la rende eseguibile
   dal vivo, non il ✅ di `verifica_non_divergenza` (che è cieco, §avvertenza 2: per una
   regola di una cella sola quel controllo basta comunque, ma non è lui la garanzia).

Le dieci fasce di `stoch_k`, $/segnale (sco26 · con26 · nuovo):

```
   0–10   2.566 seg  +0,323   ·  +0,502  +0,155  +0,021
  10–20   3.176      +0,043   ·  −0,093  +0,174  +0,231
  20–30   2.866      −0,255   ·  −0,337  −0,021  −0,385
  30–40   2.962      −0,064   ·  −0,093  −0,031  −0,030
  40–50   2.803      −0,072   ·  −0,110  −0,136  +0,181
  50–60   2.551      +0,118   ·  +0,012  +0,052  +0,588
  60–70   2.467      −0,005   ·  −0,137  +0,148  +0,159
  70–80   2.382      −0,065   ·  −0,063  −0,328  +0,399
  80–90   2.281      +0,107   ·  +0,113  +0,027  +0,233
 90–100   1.946      +0,368   ·  +0,538  +0,332  −0,056
```

Tenendo le due code resta il **38,4%** dei segnali: sco26 +$1.240 contro +$161 di base,
con26 +$482 contro +$239, nuovo +$214 contro +$548 (per segnale +0,122 contro +0,125:
pari). Code contro centro: **+$0,21 contro −$0,06** per segnale. Mese per mese le code
battono il centro in **9 mesi su 12**.

Tre prove che l'effetto non è un coltello sulla soglia né un titolo fortunato:

- **soglie**: sco26 e con26 restano positivi per tutte le varianti provate —
  10/90 (+1.260 / +301), 15/85 (+1.145 / +486), 20/80 (+1.240 / +482),
  25/75 (+1.147 / +361), 30/70 (+645 / +231). Non è un punto, è una zona;
- **titoli**: le code battono il centro in **51 titoli su 77** (delta mediano +$0,36);
- **settori**: in **10 settori su 11** (il solo contrario è Technology, −$0,02).

Sulla griglia vera del banco la regola tiene il **38,3%** dei segnali in sco26 (5.541 su
14.456), il **37,9%** in con26 (3.064 su 8.094) e il **40,1%** in nuovo (1.867 su 4.653):
largamente sopra il minimo di 500 operazioni nel 2026, quindi **misurabile**.

**Conferma indipendente, stessa tesi, altra colonna**: fra i 1.125 tagli il solo che
blocca ≥10% e perde in sco26 **e** con26 con t live ≥ 1 è «blocca `rsi` fra il 30° e il
70° percentile» (bloccati −$185 e −$880, t +1,05). Non la porto come seconda ipotesi (due
ipotesi nella stessa tornata raddoppiano la probabilità che una passi per caso, e le sue
soglie sono quantili pescati su questi dati); la conto come corroborazione.

### Le due demolizioni che ho fatto io, prima del verdetto

1. **Sul 2025 la struttura non esiste.** Stessi conti sul DB IEX di addestramento (30.270
   segnali 2025): il modello ricorda e fa **+$0,678 per segnale** (18× il 2026), ma le
   code rendono **meno** del centro (+$0,555 contro +$0,754) e tutte e dieci le fasce sono
   positive fra +$0,21 e +$0,98. Dove il modello ha un vantaggio vero, la fascia di
   `stoch_k` non dice niente; la struttura compare solo dove il vantaggio è ~0. Lo stesso
   difetto che l'autopsia trovò su `stoch_alto` (2025: 4° e 19° percentile contro il
   caso). Il 2025 non decide — ma in un periodo in cui tutto vince nessun filtro può
   mostrarsi, quindi il controllo è debole in entrambi i versi, non una difesa.
2. **Nella finestra live l'insieme bloccato guadagna.** A livello di segnali la t appaiata
   giornaliera mi esce **≈ −0,2** (serve ≥ 2): novembre è il mese migliore del centro
   della fascia (+$367 bloccati contro +$82 tenuti). Se il conto si comportasse come i
   segnali, il verdetto sarebbe `bocciata` sul criterio della finestra live.

La porto comunque al banco perché i 10 posti saturi rendono il livello dei segnali un
cattivo preannuncio del conto, e perché una bocciatura scritta con i numeri su questa
griglia vale più di un'ipotesi non provata.

### La combinazione che i numeri suggerivano, e perché non l'ho proposta

`stoch_estremi` è forte in sco26 e con26 e muta dopo metà ottobre; la famiglia
`aroon_down < 12` è l'opposto (t live +2,32, zero in sco26). Unire i due insiemi bloccati
coprirebbe tutte e tre le finestre e, sulla carta, passerebbe i criteri. **Non la
propongo**: sono due tagli pescati separatamente da 1.125, scelti perché i loro buchi
combaciano. È letteralmente il procedimento che nell'autopsia del 16/10 ha prodotto 83
regole positive in scoperta e 22 in conferma, e qui produrrebbe un bot che costa a Marco
un mese e gli insegna il contrario di quello che è vero. Se `stoch_estremi` da sola
cadesse solo sulla finestra live, la cosa onesta da fare non è aggiungerle un secondo
taglio: è aspettare che la finestra live si allunghi.

## 4. Su quale griglia è misurato il verdetto, e come lo so

Questo va messo per iscritto perché è l'unica cosa che rende leggibile il verdetto, e
perché a metà lavoro la risposta è cambiata.

**Alle 13:40** `banco.py` giudicava un filtro solo sulla griglia di `formule_atr`
(`giudica` → `posti.carica`). Ho prodotto la prima misura chiamando `banco.giudica`,
`banco.verdetto` e `banco.stampa` **invariati** con la sola `posti.carica` sostituita da
una che restituisce la stessa griglia validata con `P` da `posti.previsioni(d,
"models/predittore_gbm_15m_h2.pkl")` e `soglia` = `ck["soglia_5"]` = 0,0624.

**Alle 13:41:37** il pezzo BANCO ha messo la base scelta dentro `giudica()` stesso:
`banco.griglia_di_base(d, anno, sopra, soglia)` (banco.py:207) e `--sopra` /
`--sopra-soglia` sulla riga di comando. Le due strade fanno **la stessa operazione**:
`{**d, "P": P, "soglia": float(ck["soglia_5"])}`, prezzi e `ultima` e `apre` e
`righe_giro` e `giorni_borsa` gli stessi oggetti. Quindi il comando canonico esiste e la
misura si rifà da lì:

```bash
python training/decisione/evoluzione/banco.py --regola stoch_estremi \
       --sopra models/predittore_gbm_15m_h2.pkl
```

(Il limite che resta in `banco.py:549,557` è dentro `giudica_griglia`, il percorso a **due
griglie** che giudica un PREDITTORE: quello confronta ancora sempre contro la `P` di
`formule_atr`. Non è il percorso di un filtro e non è il mio.)

**Le tre prove che i numeri qui sotto sono del GBM e non dell'ATR**, non una parola di
fiducia:

| | `formule_atr` | `gbm_fisso` |
|---|---|---|
| soglia usata | 0,2845 | **0,0624** |
| segnali 2026 | 20.738 | **27.203** |
| operazioni/giorno in live26 | — | **61,7** (il conto vero: 61,5) |
| base live26 | — | **+275,73$** |

Quel +275,73$ è esattamente il numero che il pezzo BANCO riporta come riproduzione di
`gbm_fisso`: se la griglia fosse stata quella dell'ATR, soglia e conteggi sarebbero gli
altri. E la regola `nulla` sulla griglia del GBM dà il conto base **identico** (differenza
appaiata 0,00 in tutti e quattro i periodi): collaudo 1 del banco, superato sulla griglia
nuova.

## 5. Verdetti

### `stoch_estremi` → **BOCCIATA** (griglia `gbm_fisso`, 150 tagli casuali, 2026 e 2025)

Blocca 16.731 segnali su 27.203 (61,5%) nel 2026, e porta il conto da **63,9 a 35,4
operazioni al giorno** in sco26 (32,7 in con26, 34,1 nella finestra live).

Il guadagno per operazione, base → regola:

| periodo | op/g base → regola | $/op base → regola | vinte% base → regola |
|---|---|---|---|
| sco26 | 63,9 → **35,4** | −0,0920 → **+0,1431** | 49,3 → 51,1 |
| con26 | 59,7 → **32,7** | +0,0232 → **+0,1275** | 51,6 → 53,4 |
| nuovo | 67,1 → 38,8 | +0,1213 → **+0,1057** | 52,1 → 51,4 |
| live26 | 61,7 → 34,1 | +0,0481 → +0,0591 | 51,7 → 52,5 |
| 1sem25 | 69,3 → 40,4 | +0,4603 → **+0,3417** | 52,0 → 51,3 |

E il solo confronto che conta — contro i **tagli casuali della stessa dimensione**, e la
differenza appaiata giorno per giorno contro il base:

| periodo | caso mediana | regola | percentile | p | appaiata $ | t |
|---|---|---|---|---|---|---|
| sco26 | −64,03 | +623,57 | **95,3°** ✓ | 0,047 | **+1.347,10** | **+3,16** |
| con26 | −15,80 | +312,87 | **92,0°** ✗ | 0,080 | +209,13 | +0,65 |
| nuovo | +83,44 | +143,49 | 64,7° | 0,353 | −141,52 | −0,55 |
| live26 | −48,70 | +187,57 | 76,7° | 0,233 | **−88,16** | **−0,25** |
| 1sem25 | +2.204,01 | +1.669,66 | **6,7°** | 0,933 | −2.189,28 | −2,24 |
| 2sem25 | +109,17 | +62,92 | 42,7° | 0,573 | −86,34 | −0,25 |

**Quali criteri l'hanno fatta cadere**: due su tre.

- `sco26` **passa** — 95,3° percentile, p = 0,047, e la differenza appaiata è +$1.347 con
  t = +3,16 su **123 giorni** (migliore nel 58,5% dei giorni). Nel primo semestre il
  filtro c'è davvero.
- `con26` **cade**: 92,0° percentile, serve ≥95°. Il verso è giusto (+$313 contro una
  mediana del caso di −$16, +$209 appaiati) ma il margine non batte il caso con la
  sicurezza richiesta.
- `live26` **cade duro**: differenza appaiata **−$88, t = −0,25** su 93 giorni (gli stessi
  93 del conto vero). Dalla fine di luglio in avanti il filtro non aggiunge niente, toglie.
- `nuovo` (dal 16/10, 35 giorni che nessuno ha usato per scegliere niente) **va nel verso
  sbagliato**: 64,7° percentile, +$143 contro +$285 del base, −$141 appaiati. Il periodo
  più onesto che esiste dice che la regola peggiora il conto.
- Il **2025 la boccia da solo**: 1sem25 al **6,7° percentile**, cioè *perde contro i tagli
  casuali della stessa dimensione* (−$2.189 appaiati, t = −2,24). Il 2025 è addestramento
  e non decide, ma è la stessa firma che l'autopsia trovò su `stoch_alto` (4° e 19°
  percentile): la struttura esiste solo dove il modello non sa niente.

**Cos'ho imparato, che restringe il campo per la prossima volta.**

1. La mia demolizione pre-verdetto era giusta nel punto giusto. L'avevo scritta prima:
   «nella finestra live l'insieme bloccato guadagna, t ≈ −0,2». Il banco ha detto
   **−0,25** su 93 giorni. Fare la demolizione prima di lanciare, e scriverla, ha
   funzionato: nessuna sorpresa, nessuna tentazione di raccontarla meglio.
2. **L'esplorazione sui segnali aveva il segno sbagliato su sco26.** Al livello dei
   segnali il base di sco26 guadagnava +$161; sul conto perde **−$723,53**. Fra i 112
   segnali al giorno e le 61 operazioni ci sono i 10 posti e la coda alfabetica, e il
   campione che arriva a terra non è casuale. Chiunque esplori sui segnali deve
   aspettarsi che il conto cambi di segno, non solo di scala.
3. **La struttura di `stoch_k` esiste e non serve.** Non è rumore puro — 95,3° percentile
   in sco26, t appaiata +3,16, 51 titoli su 77, 10 settori su 11, robusta da 10/90 a
   30/70. È *temporalmente instabile*: c'è nel primo semestre 2026, si attenua nel
   secondo, scompare dopo il 16 ottobre, e nel 2025 è rovesciata. Una regola così non è
   una scoperta falsa: è una scoperta vera su un pezzo di tempo che non torna.
4. Il campo si restringe così: **le due code dell'escursione sono misurate e chiuse per
   `gbm_fisso`** sui dati del 2026. Chi riprova questa famiglia deve portare una ragione
   nuova, non una soglia nuova.

### Verdetto nel quaderno: righe 189 e 192, una misura sola

Scritta due volte perché la riga di comando canonica è arrivata a metà lavoro (§4):
riga **189** dal percorso pre-CLI (13:47), riga **192** da `banco.py --regola
stoch_estremi --sopra models/predittore_gbm_15m_h2.pkl` (13:54, campo `misurato_su:
gbm_fisso` scritto dal banco). **Numeri identici all'ultima cifra** in tutti e sei i
periodi — che è di per sé il primo collaudo di `--sopra`, usato qui per la prima volta.

La riga da citare è la **192**. La 189 non si cancella (append-only) e il pezzo BANCO
l'ha già etichettata per nome con `misurato_su: gbm_fisso`
(`quaderno.annota(..., nomi=["stoch_estremi"])`), quindi `quaderno.senza("misurato_su")`
è vuoto. Ho aggiunto la riga **193**, una `nota`, che dice a chi conta le bocciature di
contarne **una**.

### Esito della tornata per il pezzo FILTRO: **nessuna regola**

Non propongo nessun filtro, e `gbmfisso_filtro_dic26b` **non nasce**. La tornata parte con
tre bot. Ho provato **una** ipotesi al banco, non quattro: su 1.125 tagli esplorati nessuno
soddisfa insieme i due criteri (percentile in sco26 **e** con26, t appaiata ≥ 2 nella
finestra live), e cercarne uno provandoli tutti al banco è la macchina per fabbricare
scoperte false che questa cartella esiste per impedire.

Il consiglio operativo che mi sento di dare: con l'edge a **1,04 punti base per
operazione** e l'errore dello strumento a **2,8**, un filtro per `gbm_fisso` non lo
troverà un'esplorazione più fine sugli stessi dati. Lo troverà informazione nuova (settori,
notizie) o una finestra live più lunga — che è esattamente la gerarchia della misurabilità
già scritta nel `brain/`.

## 6. Sospese: le ipotesi TRASVERSALI, che oggi non si possono né provare né scrivere

Non sono bocciate e non sono scartate: sono **sospese** in attesa che il pezzo CODICE
sistemi `verifica_non_divergenza`. Oggi passerebbero il controllo e dal vivo farebbero
un'altra cosa, in silenzio — che è il modo peggiore in cui una regola può sbagliare.
Vanno riprese quando il controllo sonda più di un titolo.

1. **Il branco (ridondanza trasversale).** È il vincolo che la memoria del progetto chiama
   dominante: correlazione media +0,22 fra i 77 titoli nella stessa candela → **~4,3
   titoli scorrelati su 77**. Dieci posizioni aperte nello stesso verso nella stessa
   candela non sono dieci scommesse, sono ~1,5. L'ipotesi: *non aprire il settimo, ottavo,
   nono segnale concordante dello stesso giro* — oppure, al contrario, *aprire solo i
   segnali accompagnati da almeno un altro titolo del loro settore nello stesso verso*
   (è l'ordine `branco`/`branco_solo` che `posti.simula_posti` sa già rigiocare).
   Perché è sospesa: ha bisogno di contare le altre 76 celle dello stesso giro —
   trasversale per definizione. Nel quaderno il parente più vicino è
   `perdite_n_segnali_basso_2` (`da_riprovare`, +201,6 / +9,2 sull'ATR: positiva in
   entrambi i periodi, **mai** messa contro i tagli casuali). È il primo posto dove
   guardare quando il controllo c'è.
2. **Lo stato del mercato nel giro.** `mkt30` e `mkt_giorno` (dove sta l'indice adesso)
   sono nel quaderno con esiti misti sull'ATR — `perdite_x_mkt_giorno_basso_-0.5489` e
   `perdite_x_mkt_giorno_alto_0.3618` sono entrambe `da_riprovare` (+92,8/+102,3 e
   +63,5/+7,2). Dal vivo il motore quelle colonne non le ha per il titolo: andrebbero
   ricostruite aggregando gli altri titoli del giro. Trasversale → sospesa.
3. **Qualunque aggregazione lungo i giri** (media degli ultimi N giri di una colonna,
   conteggio di quante volte un titolo ha già segnalato oggi). Il percorso live vede una
   riga per volta: una regola così è un'illusione che dal vivo non esiste, e oggi la
   verifica non lo direbbe.

Da notare per chi riprenderà il punto 1: il banco, come è fatto ora, **non può** giudicare
una regola del genere senza che qualcuno controlli anche l'altro verso del buco — una
regola trasversale al banco valuta su (giri × 77) e dal vivo su (1 × 1), e la parità fra i
due percorsi va dimostrata, non assunta.
