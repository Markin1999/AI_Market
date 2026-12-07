# `cervello.md` — il pezzo CERVELLO della tornata `dic26b`

Quaderno del pezzo CERVELLO, aperto il 07/12/2026. Mandato: **un cervello nuovo** su
`gbm_fisso`, non un filtro e non un riaddestramento. Esce una **griglia di previsioni**
giudicabile da `banco.verdetto_griglia`, più il file del modello e la sua
`fine_addestramento`.

Si scrive l'ipotesi **e come si demolisce** prima di guardare i numeri. Ordine
cronologico, niente riscritture a posteriori: le correzioni si aggiungono sotto, firmate
con l'ora.

---

## 0. Il contratto, verificato nel codice prima di scrivere una riga

**L'impronta dei criteri combacia** (`/private/tmp/claude-501/s/567958992900/scratchpad/asta/impronta_criteri.json`,
controllata alle 16:0x): `banco.py_intero` = `7144847cb41887515f211feaca79f1cd`,
`verdetto_griglia` = `9e9a4f3d2038d79f29b2791f0e08786d`, valori `MIN_OP_2026=500`,
`PERC_MIN=95.0`, `T_MIN=2.0`, `MIN_OP_NUOVO=200`, `RIPETIZIONI=150`. Si ricontrolla alla
fine.

### Quale numero decide davvero, letto in `verdetto_griglia`

I cancelli sono in quest'ordine, e il primo che scatta chiude il discorso:

1. `fine_addestramento` assente o dentro il periodo d'esame → `non_verificabile`.
   Con il taglio **2025-06-30** nessun periodo del 2026 è sporco (`sco26` parte
   2026-01-01 > 2025-06-30): l'esame intero è fuori dall'addestramento. È il taglio che
   uso.
2. meno di 500 operazioni nel 2026 → `non_misurabile`.
3. **potenza su `live26`**: se i giorni che servirebbero per |t| = 2 superano quelli
   disponibili → `non_misurabile`. Con `live26` a ~93 giorni e ~233 giorni di griglia,
   questo cancello scatta sotto **t ≈ 1,27**.
4. ≥95° percentile contro 150 griglie finte, **in `sco26` E in `con26`**.
5. differenza appaiata **a pari numero di operazioni** > 0 in entrambe.
6. **t appaiata su `live26` ≥ 2,0**.

**Il numero che decide è il 6.** E va detto subito quanto è alto: la differenza appaiata
fra due griglie quasi disgiunte porta dentro la varianza di *entrambi* i conti. Il
precedente misurato dal pezzo 0 — modello IEX contro modello SIP — dà sd **$71,25 al
giorno**. Per t = 2 su 93 giorni servono $14,8 al giorno, cioè **+$1.375 su `live26`**,
contro i **+$275,73** che è tutta la parte riproducibile di `gbm_fisso` sulla stessa
finestra. **Non pretendo di passare questo cancello.** Pretendo di consegnare una griglia
misurata e un numero onesto, e di dire quale.

### Il vincolo di codice che decide come lavoro

`posti.previsioni` costruisce la riga di formule come
`alpha_features(df) + extra_features(df)` ristretta a `ck["cols"]`. **Una colonna che non
nasce da quelle due funzioni non è esprimibile per quella strada**: un modello con
colonne sugli strumenti esterni dà `KeyError`. E `posti.py` non si tocca.

Quindi: scrivo **il mio produttore di `P`** e chiamo il banco **come libreria**
(`griglia_di_base`, `conto_griglia`, `calibra_soglia`, `griglie_finte`, `per_periodo`,
`appaiato`, `potenza`, `sovrapposizione`, `verdetto_griglia`, `quaderno_griglia`), senza
modificare un byte di `banco.py` né di `posti.py`. È esattamente il contratto della
lavagna: «chi inventa una vista deve solo produrre una `P` allineata alla griglia».

Due cose che copio dal percorso canonico perché toglierle renderebbe la misura disonesta:

- **la maschera di finitezza resta quella delle 29 colonne del GBM.** Il mio modello
  guarda anche altre colonne, ma ha una previsione **nelle stesse celle** in cui
  `gbm_fisso` ce l'ha. Altrimenti la differenza misurata sarebbe «ha operato dove l'altro
  non poteva» (è la ragione n°1 scritta in `posti.py` per la vista senza modello).
- **il lato vecchio del confronto è `gbm_fisso`**, non `formule_atr`: `--sopra
  models/predittore_gbm_15m_h2.pkl`, soglia 0,0624.

---

## 1. Le ipotesi, in ordine, con il numero che le uccide

Scritte **prima** di qualunque misura. Tutte e tre cambiano *come i dati vengono letti*,
non l'inizializzazione.

### H1 — il bersaglio in unità del titolo (`gbm_atr`)

**L'ipotesi.** `gbm_fisso` prevede il rendimento in **% assoluta** a 30 minuti. Su 77
titoli con volatilità diverse di un fattore 4-5, una % assoluta è una scala diversa per
ogni titolo: il modello spende la sua capacità sui titoli nervosi e, soprattutto, la
**soglia al 5% seleziona per volatilità** invece che per convinzione. Il modello di
produzione `formule_atr` il bersaglio ce l'ha già in unità di ATR (`y/(atr_pct·100)`,
ricetta V5) — ma **sul GBM questa variabile non è mai stata isolata**: le tre tracce GBM
del 26/07 erano `fisso` (% grezza), `barriera` (etichetta a triple barriera) e
`barriera_atr` (barriera scalata sull'ATR, non il bersaglio di regressione).

**Il meccanismo, detto in una riga.** Con il bersaglio in ATR, il 5% di celle più
convinte non è più «i titoli che si muovono tanto» ma «i titoli che si muovono tanto
*per sé*»: cambia **chi vince i 10 posti**, che è il punto in cui si decide il conto.

**Come si demolisce.** Se la graduatoria delle celle non cambia, l'ipotesi non ha
contenuto. Numero che la uccide prima del banco: **sovrapposizione delle operazioni con
`gbm_fisso` > 90%** (allora è lo stesso cervello) oppure **correlazione di rango fra le
due `P` dentro la candela > 0,97**. Numero che la uccide al banco: **differenza appaiata
a pari numero di operazioni ≤ 0 in `con26`** — la finestra pulita che ha già ucciso tutti
e tre i candidati di `cerca2`.

### H2 — gli strumenti esterni come COLONNE (`gbm_esterni`)

**L'ipotesi.** `gbm_fisso` è un modello di **rientro**: 91,5% delle previsioni va contro
lo spostamento appena avvenuto (`cerca2.md` §1). Scommettere sul rientro è scommettere
che lo spostamento non ha una causa che persiste. Dal lato azionario un ri-prezzamento
macro e un flusso di vendite forzate sono **identici** — ed è il motivo strutturale per
cui la sezione trasversale dei 77 titoli è vuota (`cerca.md`) e per cui le 12 famiglie di
«mercato» sono piatte. Il mercato dei titoli di Stato li distingue, perché non è
azionario: TLT condivide con il movimento del listino lo **0,1% della varianza**
(corr +0,029 / +0,030).

**Perché non è la domanda già bocciata.** Stasera TLT, GLD, USO e VIXY sono stati provati
come **cancello** sopra il cervello esistente, e tutti e tre i candidati sono caduti su
`con26`. Un cancello può solo togliere operazioni, a parità di previsione; una colonna
lascia al modello imparare una relazione **condizionale** («il rientro di questo titolo
vale, se i tassi non si stanno muovendo»). Sono due domande diverse e la seconda non è
stata posta.

**Come si demolisce.** Tre numeri, in ordine di costo:
1. **pre-vaglio sul solo train (≤ 2025-06-30, dati che il modello studia: non brucia
   nessuna finestra d'esame).** Se l'edge del rientro (`-ret_1` firmato sul rendimento a
   30 min) **non cambia** fra i terzili di un indicatore esterno — scarto fra terzili
   dentro un errore standard — la relazione condizionale non esiste nei dati e non la
   impara nessun albero. Questo numero da solo chiude H2.
2. **importanza delle colonne esterne nel modello allenato ≈ 0** (sotto l'1% dei tagli):
   il modello le ha ignorate, e allora `gbm_esterni` è `gbm_atr` con più RAM.
3. al banco, lo stesso di H1: **appaiato a pari operazioni ≤ 0 in `con26`**.

**Il limite dichiarato in anticipo:** la tabella `esterni` parte dal **2023-12-01**.
Sulle candele IEX dal 2020-08 quelle colonne sono NaN per ~65% del train. LightGBM un
NaN lo manda da un lato e basta, quindi il modello si può allenare comunque — ma è un
handicap vero, non un dettaglio, e va scritto accanto al risultato.

### H3 — il controllo che rende leggibili H1 e H2 (`gbm_iex`)

Non è un candidato: è il **metro**. `gbm_fisso` è allenato su candele **SIP** e il banco
lo giudica su candele **IEX**. Se alleno su IEX cambio due cose insieme (feed + bersaglio)
e nessuna delle due è leggibile. Quindi alleno anche **la ricetta di `gbm_fisso`
identica — 29 colonne, bersaglio in % grezza, stessi iperparametri — su candele IEX con
lo stesso taglio**. Per sottrazione: `gbm_iex` − `gbm_fisso` = il feed, `gbm_atr` −
`gbm_iex` = il bersaglio, `gbm_esterni` − `gbm_atr` = le colonne nuove.

È la stessa disciplina dei quattro bot della lavagna, applicata qui.

---

## 2. Cosa NON provo, e perché (per non far perdere tempo a chi legge dopo)

- **Riallenare le stesse 29 colonne sullo stesso bersaglio con candele più fresche.** È
  escluso dal mandato e già misurato: nella famiglia ATR t = 0,49 su 233 giorni appaiati.
  `gbm_iex` sembra questo ma non lo è: non è un candidato, è il metro che isola il feed.
- **Purged CV al posto dell'early stopping** (direzione 4 del brief). Cambia **come il
  modello viene scelto** e va dichiarata: la tengo come variante solo se H1 o H2 danno un
  segno, perché da sola non è un modo nuovo di vedere i dati.
- **Macro e VIX**: `cerca2` §0 li ha chiusi con un numero strutturale (`con26` e `nuovo`
  hanno **zero righe** nella tabella `macro`, che si ferma al 2026-06-08). Non ci torno.
- **L'occhio in ogni forma**: vicolo cieco già misurato due volte.
- **Il rango trasversale delle 29 formule**: misurato e scartato dal pezzo VISTE
  (|IC| da 0,0058 a 0,0025).

---

## 3. Quello che ho costruito, e il controllo che lo rende credibile

Codice in `training/decisione/evoluzione/cervello/` (README dentro). Cinque file:
`esterni.py` (le colonne di TLT/GLD/USO/VIXY, indicatori calcolati sulle **loro** candele
con l'unica copia `shared/indicators/calculate.add_indicators`), `trasversali.py` (le
colonne dalla sezione dei 77), `dataset.py` (il dataset: candele IEX, i due DB uniti per
titolo prima delle formule, `STRIDE = 4`, taglio 2025-06-30), `allena.py` (gli
addestramenti), `griglia.py` (la mia `P` sulla griglia del banco), `giudica.py` (il banco
usato come **libreria**: i criteri li applica `banco.verdetto_griglia`, non io).

**Il controllo che vale più di qualunque mio numero.** `griglia.previsioni` è una copia di
`posti.previsioni` estesa alle colonne nuove. Se non riproducesse il percorso canonico,
ogni misura sotto sarebbe carta straccia. Messa alla prova su `gbm_fisso` stesso, 2026:

| | |
|---|---|
| celle con previsione | 470.797 contro 470.797 |
| maschere di finitezza | **identiche** |
| massima differenza | **0,0** |
| uguali bit a bit (`array_equal`) | **sì** |
| `soglia_5` | 0,0624 contro 0,0624 |

E `d` non viene ricostruita: prezzi, `ultima`, `apre`, `idx_ns`, `righe_giro`,
`giorni_borsa` sono **gli stessi oggetti**, come prescrive `previsioni`. L'appaiamento è
garantito per costruzione.

---

## 4. H2 — il PRE-VAGLIO, e la morte del meccanismo che avevo pre-registrato

`prevaglio.py`, solo sul **train** (2020-08-06 → 2025-06-30, 1.229 giornate), errore
standard **per giornata** (con ~4,3 titoli scorrelati su 77 una t per campione è gonfiata
di ~4 volte). Edge del rientro nudo `-sign(ret_1)`: **+0,00819 in unità di ATR, t +2,53**.

**Il numero che chiude il meccanismo: `tlt_ret_1` fa t = +0,19** (in unità di ATR) e
**t = +0,01** (in % grezza). I titoli di Stato **non** condizionano il rientro, in nessuna
delle due unità. L'ipotesi che avevo scritto prima di guardare — «il mercato dei titoli di
Stato distingue il ri-prezzamento macro dal flusso forzato» — **è refutata dal dato**, e
con lei la ragione per cui TLT era primo in lista. Gli altri indicatori di TLT:
`tlt_ret_4` −0,90, `tlt_dist_ema20` −1,39, `tlt_atr_pct` −0,85: nessuno passa.

Cosa resta in piedi fra i 16 candidati esterni, e perché quasi niente:

| colonna | t | giorni in comune fra terzili estremi | lettura |
|---|---|---|---|
| `gld_dist_ema20` | −2,95 | **141** su ~1.229 | i terzili sono **blocchi di tempo**: è un filtro sulla data |
| `vixy_ret_1` | +2,46 | 391 | passa, **ma VIXY è il listino girato di segno** (corr −0,54/−0,60) |
| `uso_ret_1` | −2,28 | 392 | passa, e il petrolio è il meno correlato al listino |
| `vixy_ret_4` | +2,13 | 360 | passa, stessa riserva di `vixy_ret_1` |
| `vixy_atr_pct` | +1,73 | **25** | 25 giornate: non è una relazione, è un periodo |

La colonna «giorni in comune» non era nel mio piano e l'ho aggiunta guardando i numeri: è
il controllo che distingue una relazione condizionale da **un filtro sulla data
travestito**, lo stesso difetto con cui CERCA ha seppellito la macro (`fed_rate` prende 3
valori in sei mesi). `dist_ema20` e `atr_pct` sono variabili lente: i loro terzili sono
regimi, non stati.

**E con la molteplicità giusta non resta nemmeno quello:** 16 colonne esterne provate su
due unità di bersaglio. Un |t| = 2,46 con Bonferroni su 16 fa p ≈ 0,22. **Il pre-vaglio di
H2 non dà un candidato forte: dà tre colonne deboli e una copertura del 26% del train.**

### La porta che il pre-vaglio ha aperto al posto di quella chiusa

Gli stessi tre numeri, calcolati sulla **sezione trasversale dei 77 titoli** invece che
sugli strumenti esterni (`trasversali.py`), stanno allo stesso livello **ma con il 99,4%
di copertura del train e 1.229 giornate**: `set_ret_1` t = −1,94 (−2,03 in % grezza,
monotona), `rel_ret_1` t = −1,89 (−2,07), `mkt_ret_1` t = −1,69.

E c'è un argomento che non è il t: `rel_ret_1 = ret_1(titolo) − media trasversale della
candela` è **un numero diverso per ogni titolo nella stessa candela**, quindi **nessun
cancello trasversale lo può esprimere in nessuna forma** — un cancello è un bit per
candela, uguale per tutti e 77. È la distinzione filtro/colonna nella sua forma più netta,
ed è la direzione 3 del mio mandato, mai provata come colonna.

Nel quaderno: `nota:prevaglio_esterni_tlt_piatto_sezione_equivalente`, misurato su
`train (≤2025-06-30), candele IEX`.

---

## 5. H1 — e il numero che ha riscritto il piano: **l'early stopping tiene UN albero**

Prima di guardare il banco, il primo addestramento su candele IEX con la ricetta di
`gbm_fisso` identica (29 colonne, bersaglio in % grezza, L2, 1000 alberi richiesti, early
stopping a 50 giri sulla validazione `2sem25`):

**alberi tenuti: 1 su 1000.** Col bersaglio in unità di ATR: **1 su 1000**.

Non è un difetto del codice. La L2 sulla validazione passa da **0,33730** (1 albero) a
**0,33701** (25 alberi): la quarta cifra decimale. E il numero di alberi dipende solo da
quanti dati vecchi entrano nel train:

| train da | campioni | alberi tenuti | L2 migliore su val |
|---|---|---|---|
| 2020-08 | 610.726 | **1** | 0,337304 |
| 2021-06 | 505.725 | 3 | 0,337271 |
| 2022-01 | 434.212 | 16 | 0,337240 |
| 2023-01 | 309.270 | 25 | 0,337011 |

(La deviazione standard del bersaglio è 1,10 nel train e 0,58 in validazione: il 2020-2022
è un regime diverso, e aggiungerlo peggiora la L2 su `2sem25` prima del secondo albero.)

**Quindi i 277 alberi di `gbm_fisso` non sono una proprietà misurata dei dati.** Sono dove
la L2 su una finestra ha smesso di scendere, su un segnale che il pezzo BANCO ha misurato
essere **1,04 punti base per operazione contro 28,5 di rumore**. Con lo stesso codice e
candele IEX la stessa procedura tiene 1 albero. Era la direzione 4 del mio mandato
(«il 72% della capacità richiesta è stato tagliato da una sola finestra») e il numero è
peggiore di come la domanda era posta: non è il 72%, è il **99,9%**.

Nel quaderno come `nota:early_stopping_L2_tiene_un_albero_su_iex`.

### La risposta: il bersaglio di SEGNO, e il suo meccanismo

Il conto non incassa il rendimento previsto: incassa `segno(previsione) × rendimento`, con
una posizione da $1.000 **sempre uguale**. La L2 spende la capacità a indovinare
l'ampiezza — che a 30 minuti è quasi tutta rumore — mentre la log-perdita sul segno la
spende sulla direzione, la sola cosa che il conto usa. Il peso `|rendimento %|` rimette
dentro che una candela da +2% conta più di una da +0,01%, **senza chiedere al modello di
prevedere quel +2%**.

In % e non in ATR perché la posizione è fissa in **dollari**: il profitto è proporzionale
al rendimento in %, non in ATR. Verificato sulla validazione (edge @5%): peso `|%|`
**+0,0298%/op**, nessun peso +0,0291, peso `|ATR|` +0,0115. La metrica di scelta e il peso
sono la stessa cosa, di proposito.

Con quel bersaglio l'early stopping torna a trovare capacità: **35 alberi** (29 colonne),
**50** con le colonne trasversali, **37** con anche le esterne.

### E una seconda cosa che il modello mi ha detto guardando l'importanza

Nel cervello `segno` la colonna più tagliata è **`tod`** (108 tagli su 29 colonne). Il DB
IEX contiene il pre e il post mercato — la prima candela è alle **7:00 di New York** —
mentre il motore apre solo fra le **9:15 e le 15:00**: il modello stava spendendo la sua
capacità su un'ora del giorno che per la maggior parte non diventerà mai un'operazione.
È lo stesso difetto già documentato nel progetto per la **soglia** del modello in
produzione («presa su tutte le ore, ed è il motivo per cui a mercato aperto quel modello
resta quasi muto», `iex/README.md`), qui applicato all'**addestramento**.

Prova del nove: con il bersaglio in % grezza e la L2, ristretto alle sole candele che il
motore può aprire, l'early stopping passa da **1 albero a 15**. Le candele fuori orario
stavano annegando il segnale.

---

## 6. Il banco — dieci cervelli, e il numero che vale più di tutti e dieci

Tutti giudicati con `banco.verdetto_griglia` **non toccato** (impronta ricontrollata),
lato vecchio = `gbm_fisso` (soglia 0,0624), `fine_addestramento` 2025-06-30 nel
checkpoint, confronto a pari selettività **e** a pari numero di operazioni.

### Differenza appaiata a PARI NUMERO DI OPERAZIONI — il numero su cui il banco boccia

| cervello | colonne | alberi | `sco26` | `con26` | `nuovo` | `live26` | esito |
|---|---|---|---|---|---|---|---|
| `iexatr` | 29 | 1 | +822$ | −373$ | +129$ | +144$ | non_misurabile |
| `segno` | 29 | 35 | +1.520$ | −297$ | −393$ | −684$ | non_misurabile |
| `sezione` | 36 | 50 | +831$ | −969$ | −774$ | −1.389$ | **bocciata** |
| `sezest` | 39 | 37 | +963$ | −935$ | −393$ | −1.291$ | **bocciata** |
| `orario` | 29 | 34 | +2.058$ | −305$ | −815$ | −921$ | non_misurabile |
| `orariopct` | 29 | 15 | +1.882$ | −744$ | −926$ | −1.251$ | **bocciata** |
| `orariosez` | 36 | 16 | +1.895$ | **−133$** | −582$ | **−546$** | non_misurabile |

### **7 su 7.** Il segno è lo stesso per tutti, e non dipende dal cervello

**Tutti e sette** battono `gbm_fisso` in `sco26` e **tutti e sette** perdono in `con26`, a
pari numero di operazioni. Sette ricette che differiscono per **bersaglio** (% grezza,
unità di ATR, segno pesato), per **colonne** (29, 30, 36, 39), per **ore di
addestramento** (tutte contro 9:15–15:00) e per **capacità** (da 1 a 50 alberi). Zero su
sette con `con26 > 0`.

Un segno che non cambia al variare di tutto quello che ho cambiato **non è una proprietà
del cervello**. È una proprietà delle due finestre, e il numero che la spiega è il
percentile di `gbm_fisso` contro le **sue stesse** griglie finte:

| | `sco26` | `con26` | `nuovo` | `live26` |
|---|---|---|---|---|
| `gbm_fisso`, percentile contro le sue rotazioni | **7°** | **80°** | 87° | 80° |
| `gbm_fisso`, guadagno | −724$ | +104$ | +285$ | +276$ |

In `sco26` `gbm_fisso` sta **sotto** il 93% delle proprie rotazioni casuali: in quella
finestra è peggio di sé stesso mescolato. In `con26`/`nuovo`/`live26` sta sopra l'80%.
Quindi **qualunque** griglia diversa, che per costruzione torna verso la mediana delle
rotazioni, lo batte nella prima e perde nella seconda — senza che questo dica niente su
chi prevede meglio. La correlazione fra le colonne `sco26` e `con26` dei sette è **+0,549**:
non si compensano, vanno nello stesso verso, e quel verso è la finestra.

Tabella completa in `data/processed/dic26b/cervello_confronto.csv`
(`cervello/confronto.py`). Nel quaderno come
`nota:il_segno_della_differenza_e_la_finestra_non_il_cervello`.

### Il migliore, e perché è «non misurabile» e non «bocciato»

**`orariosez`** — 36 colonne (29 + 7 trasversali), bersaglio di **segno** pesato su
`|rendimento %|`, allenato **solo** sulle candele 9:15–15:00 di New York, 16 alberi,
taglio **2025-06-30**, feed IEX. È l'unico con il guadagno **positivo in tutte e quattro
le finestre**: `sco26` +757$, `con26` +78$, `nuovo` +49$, `live26` +147$ (`gbm_fisso`:
−724$, +104$, +285$, +276$). Su tutto il 2026 pulito (`sco26`+`con26`, 198 giorni):
**+835$ contro −620$**.

E contro le griglie finte: **93° percentile in `sco26`** (`gbm_fisso` 0°) e **80° in
`con26`** (`gbm_fisso` 80°, cioè **pari**).

Perché il banco scrive `non_misurabile` e non `bocciata`: su `live26` la differenza
appaiata è **−1,38$ al giorno con sd 83,13$ su 93 giorni → t = −0,16**, e per |t| = 2
servirebbero **14.532 giorni di borsa (~58 anni)** contro i 233 disponibili. Non è «è
peggio»: è «le due griglie non sono distinguibili, in nessun verso», che è il verdetto
giusto quando condividono il **4,4%** delle operazioni.

### La confessione che va insieme al numero

Le dieci ricette sono state progettate su train e validazione (pre-vaglio sul train,
comportamento dell'early stopping e importanza delle colonne sulla val) con l'esame
intatto. Ma **`orariosez` l'ho scelto come campione dopo aver visto `con26`**: le altre
nove le ho scartate guardando il banco. Quindi il suo 93° in `sco26` e il suo pari in
`con26` sono una **scoperta**, non una conferma, e non esiste più una finestra vergine su
cui confermarlo prima di fine gennaio (`nuovo` è a 35 giorni e l'ho guardato anch'esso).
Non cambia nessun verdetto — sono tutti negativi o non misurabili, non c'è niente da
proteggere — ma è esattamente l'errore che CERCA ha pagato stasera, e non lo nascondo.

---

## 7. La domanda cambiata: non filtrare, ORDINARE (07/12, 20:20)

Il coordinatore ha portato due numeri dall'altro pezzo che spostano il metro, e sono più
importanti di tutto quello che ho misurato finora:

- **l'oracolo che bara fa +1,4622 $/op in `con26` contro un base di −0,0237, a pari
  operazioni** (4.587 contro 4.587): 60-70 volte l'edge del conto. Quel tetto **non può
  esistere** per la famiglia dei tagli (un taglio cambia *quante* operazioni fai, e a edge
  zero quello migliora il conto da solo); esiste solo per l'**ordinamento** — cambiare
  **quali** segnali diventano operazioni a pari numero;
- **alle 09:30 `gbm_fisso` ha 26 candidati per 3 posti e la coda decide nell'80,7% dei
  giri**; alle 09:45/10:00/10:30 i posti liberi mediani sono **zero**.

Quindi un cervello non si giudica su quanto predice bene in media su tutte le celle: si
giudica su **se ordina, fra i candidati sopra soglia dello stesso giro, meglio
dell'alfabeto**. Un cervello più accurato in media che non cambia l'ordine fra i contesi
non vale niente per questa leva.

### La misura, e la prima lettura

`ordine.py`: per ogni giro, i candidati sopra soglia; guadagno firmato a **prezzi
tradeable** (`O[r+1] → O[r+3]`, la tenuta di 30 minuti); correlazione dentro il giro fra
**convinzione** (`|previsione|`, cioè quello che la coda ordinerebbe) e guadagno; media
**sui giri**, non sulle celle, perché il giro è l'unità in cui la contesa avviene. Giri con
meno di 4 candidati scartati (con due la correlazione è ±1 per costruzione).

| | giri | cand. mediani | Pearson | t | rango | t |
|---|---|---|---|---|---|---|
| `gbm_fisso`, `con26` | 690 | 7 | +0,0194 | 1,10 | +0,0067 | 0,41 |
| **`orariosez`, `con26`** | 283 | 9 | **+0,0676** | **2,70** | **+0,0677** | **2,71** |
| `gbm_fisso`, `sco26` | 1.211 | 7 | −0,0017 | −0,13 | −0,0037 | −0,29 |
| `orariosez`, `sco26` | 558 | 12 | +0,0006 | 0,03 | +0,0025 | 0,16 |
| `gbm_fisso`, `nuovo` | 367 | 8 | −0,0023 | −0,09 | +0,0066 | 0,30 |
| `orariosez`, `nuovo` | 214 | 13 | −0,0301 | −1,09 | −0,0186 | −0,69 |
| `gbm_fisso`, solo 09:30 | 232 | 26 | +0,0001 | 0,00 | −0,0017 | −0,11 |
| `orariosez`, solo 09:30 | 166 | 19 | +0,0089 | 0,30 | +0,0039 | 0,15 |

**Due letture, e la seconda conta più della prima.**

La prima: in `con26` — la finestra pulita che decide — `orariosez` ordina dentro il giro
con **+0,068 e t = 2,70**, tre volte e mezzo `gbm_fisso`, e sui ranghi (che è letteralmente
quello che la coda usa) **+0,0677 con t = 2,71**, contro +0,0067 e t = 0,41. Il 54,8% dei
giri ha correlazione positiva contro il 49,4% di `gbm_fisso`.

La seconda, che va detta accanto: **in `sco26` è zero e in `nuovo` è negativo**. Una
finestra su tre non è consistenza, ed è esattamente l'errore che CERCA ha pagato stasera.
Più: alle **09:30**, dove il coordinatore dice che la partita si gioca davvero, è **+0,009
con t = 0,30**, cioè niente — il vantaggio di `con26` viene dai giri meno affollati, non da
quello che conta.

**E una differenza di definizione da non appiattire:** il pezzo BANCO misura la convinzione
di `gbm_fisso` dentro il giro a **−0,015**; io misuro **+0,0046** su tutto il 2026 e
+0,0194 in `con26`. Non pretendo di aver riprodotto il loro numero: le due misure non hanno
la stessa definizione (probabilmente loro restringono ai **giri contesi**, io prendo tutti
i giri con ≥4 candidati, e la convenzione di prezzo può differire). Il confronto che vale è
**`orariosez` contro `gbm_fisso` dentro la mia stessa definizione**, dove nessuna delle due
scelte favorisce uno dei due.

### La misura dell'ordinamento su tutti e dodici — e chi la passa

`con26`, correlazione di **rango** dentro il giro (è letteralmente quello che la coda usa):

| cervello | giri | cand. mediani | Pearson | t | rango | t | giri positivi |
|---|---|---|---|---|---|---|---|
| **`orariosez`** | 283 | 9 | +0,0676 | 2,70 | **+0,0677** | **2,71** | 54,8% |
| `residuosez` | 329 | 6 | +0,0497 | 2,12 | +0,0374 | 1,59 | 56,5% |
| `segno` | 382 | 8 | +0,0160 | 0,72 | +0,0254 | 1,19 | 51,3% |
| `boost` | 677 | 8 | +0,0107 | 0,62 | +0,0108 | 0,66 | 49,0% |
| `gbm_fisso` | 690 | 7 | +0,0194 | 1,10 | +0,0067 | 0,41 | 49,4% |
| `boostsez` | 605 | 8 | +0,0084 | 0,48 | +0,0065 | 0,39 | 50,6% |
| `sezione` | 238 | 10 | −0,0201 | −0,78 | −0,0164 | −0,68 | 48,7% |

**E le altre due finestre non confermano nessuno.** In `sco26` il primo è `segno` (rango
t **2,25**) e `orariosez` è a zero (t 0,16); in `nuovo` **nessuno** supera t 0,8 e
`orariosez` è a −0,0186 (t −0,69). Chi vince una finestra non vince le altre: **l'ordine
della classifica cambia con la finestra**, che è lo stesso difetto del §6 visto da un'altra
misura.

**E alle 09:30 — dove la coda decide nell'80,7% dei giri, cioè dove la partita si gioca
davvero — nessuno arriva a t = 2.** Il primo è `residuo` (Pearson t 1,79, rango 1,28, 56,0%
dei giri positivo), `gbm_fisso` è a −0,0017 (t −0,11), `orariosez` a +0,0039 (t 0,15),
`boostsez` a −0,0050 (t −0,36). Il vantaggio di `orariosez` in `con26` viene dai giri
**meno affollati**, non da quelli contesi.

(Nota tecnica: `iex`, `iexatr` e `orariopct` danno `NaN` in alcune finestre perché con 1-15
alberi la previsione prende pochi valori distinti e dentro un giro diventa costante — la
correlazione non è definita. È un'altra faccia del §5: quei modelli non ordinano, mettono
i candidati in due o tre scatole.)

---

## 8. `boost` e `boostsez` — la leva sulla POTENZA, e il primo che rompe il 7 su 7

L'idea, scritta in `fisso.py` prima di misurarla: il banco dice da sé che l'unica leva che
rende avvicinabile un confronto fra griglie è la **sovrapposizione**, e un cervello che
**parte** da `gbm_fisso` (`init_score = p_fisso`, cioè impara il suo **residuo**) resta
d'accordo con lui dove non ha ragioni per dissentire. È anche l'architettura dichiarata del
progetto: «ogni stadio a valle usa modelli congelati dello stadio a monte».

Non è un filtro: la previsione finale è `p_fisso + correzione`, quindi il cervello **può
girare il segno** dove la correzione supera la previsione di partenza — cosa che nessun
cancello può fare — e la soglia al 5% si ricalcola sulla distribuzione nuova.

(Prima ho provato la forma debole: `p_fisso` come **colonna** fra trenta → si prende il
**5,8%** dei tagli, il modello lo ignora quasi, e la sovrapposizione sale solo al 21,1%.
Come `init_score` non può ignorarlo.)

### Il numero: la sovrapposizione sale, la dispersione scende

| cervello | operazioni in comune con `gbm_fisso` | concordi | sd $/giorno su `live26` | giorni per \|t\|=2 |
|---|---|---|---|---|
| `orariosez` | 4,4% | 68,8% | 83,13$ | 14.532 |
| `sezest` | 5,1% | 73,7% | 72,78$ | 231 |
| `segno` | 11,2% | 83,0% | 88,84$ | 268 |
| `residuo` (colonna) | 21,1% | — | 80,12$ | 9.300 |
| **`boostsez`** | **36,7%** | 87,2% | **67,56$** | 232.500 |
| **`boost`** | **42,9%** | **92,9%** | **61,50$** | 8.436 |

### `boostsez`: positivo in TUTTE E QUATTRO le finestre, anche a pari operazioni

| | `sco26` | `con26` | `nuovo` | `live26` |
|---|---|---|---|---|
| `boostsez` | **+1.330$** | +144$ | +330$ | +302$ |
| `gbm_fisso` | −724$ | +104$ | +285$ | +276$ |
| percentile contro le finte | **100°** | 73° | 93° | 77° |
| appaiato (pari selettività) | +2.054$ (t 2,82) | +41$ (t 0,08) | +45$ (t 0,08) | +26$ (t 0,04) |
| appaiato **a pari operazioni** | **+2.028$ (t 2,83)** | **+114$ (t 0,22)** | **+63$ (t 0,11)** | **+51$ (t 0,07)** |

**È il primo cervello della tornata con la differenza appaiata a pari operazioni positiva
in tutte e quattro le finestre**, cioè il primo che rompe il 7 su 7 del §6 — e lo rompe
proprio perché condivide il 36,7% delle operazioni con `gbm_fisso` invece del 4-11%:
non torna verso la mediana delle rotazioni, resta attaccato all'incumbent e si muove solo
dove ha prove.

**E il verdetto resta `non_misurabile`**, giustamente: su `live26` la differenza è **+0,28$
al giorno con sd 67,56$ su 93 giorni → t = +0,04**, e per |t| = 2 servirebbero 232.500
giorni di borsa. Il vantaggio è **positivo in ogni finestra e invisibile**: +$26 su 93
giorni quando mezzo punto base muove il confronto appaiato di 20,71$. Questo è il verdetto
onesto, non «funziona».

---

## 9. Dove mi fermo, e il criterio che non sposto da solo

**Nessun cervello promosso.** Dieci ricette, dieci verdetti nel quaderno, zero `promossa`.
Gli esiti: 3 `bocciata` (`sezione`, `sezest`, `orariopct`), 7 `non_misurabile`.

**E `non_misurabile` qui non è un modo gentile di dire «peggio».** Su `boostsez` il
vantaggio è **positivo in tutte e quattro le finestre e positivo anche a pari numero di
operazioni** — e vale **+$26 su 93 giorni** quando mezzo punto base sposta il confronto
appaiato di $20,71. Il banco dice la cosa giusta: non è distinguibile dal rumore, in
nessun verso.

### Il criterio che, se dovesse muoversi, lo decide Marco — non io

Il cancello che boccia i tre bocciati è **«≥95° percentile contro le griglie finte in
`sco26` E in `con26`»**. Lo scrivo e mi fermo, come da brief:

**`gbm_fisso` stesso non lo passerebbe.** Contro le sue stesse rotazioni sta al **7-10°
percentile in `sco26`** e al **73-80° in `con26`**: nella prima finestra è peggio del 90%
di sé stesso mescolato. Un cancello che chiede a un candidato di stare sopra il 95% delle
proprie rotazioni **in entrambe** le finestre, mentre l'incumbent sta ai due estremi
opposti, misura in buona parte **quale metà del 2026 si guarda**. Il 7-su-7 del §6 è la
prova sperimentale: dieci cervelli diversi, lo stesso segno.

Non propongo di spostarlo. Propongo che chi lo legge sappia che **`boostsez` fa 100° in
`sco26` e 73° in `con26`** e che quel 73° è esattamente dove sta `gbm_fisso`.

### Cosa proverei dopo, in ordine, e perché

1. **`boostsez` con più capacità e la purged CV al posto dell'early stopping.** È
   l'unico con la sovrapposizione alta (36,7%) **e** il segno giusto in tutte e quattro le
   finestre; e la sua capacità (196 alberi) l'ha scelta la stessa procedura che su `iex`
   ha tenuto 1 albero. La purged CV per `gbm_barriera` esiste già nel progetto
   (`models/decisione/purged_cv_gbm_barriera.json`): è un cambiamento di **come il modello
   viene scelto**, e va dichiarato come tale.
2. **Il bersaglio trasversale dentro il giro** (`gbm_rank` è già quella forma). La misura
   del §7 dice che l'ordinamento dentro il giro è dove c'è il pozzo, e **nessuno dei miei
   dieci ha un bersaglio di quella forma**: tutti prevedono qualcosa di assoluto, e poi
   l'ordinamento è un effetto collaterale. Un bersaglio che è *già* «chi fa meglio degli
   altri in questa candela» è la cosa più vicina alla domanda.
3. **Le 09:30 come compito a parte.** 26 candidati per 3 posti, la coda decide nell'80,7%
   dei giri, e lì **nessun modello (il mio e `gbm_fisso`) arriva a t = 2**. Un cervello
   allenato *solo* su quelle candele ha 232 giri all'anno di dati: pochissimi, ma la
   domanda è molto più stretta.

### Cosa NON proverei più, e il numero che lo chiude

- **Gli strumenti esterni**, in qualunque forma: `tlt_ret_1` t = +0,19 sul train, e il
  cervello che li usa pesa il 56,9% dei tagli su di loro ed è **bocciato**.
- **La L2 con early stopping su una sola finestra** come selettore di capacità: tiene 1
  albero su 1000, e il numero dipende solo da quanti dati vecchi entrano nel train.
- **Allenarsi sulle candele fuori orario**: 1 albero contro 15, a parità di tutto il resto.

---

## 10. Il verdetto ufficiale di `boostsez` — 150 ripetizioni

Le 30 ripetizioni servono a scartare; **il verdetto vale solo a 150**, perché
`banco.RIPETIZIONI = 150` è uno dei cinque criteri impronta. Rilanciato
(`giudica.py --cervello boostsez`, 245 s) → `data/processed/dic26b/cervello_boostsez_banco.json`
e quaderno `griglia:cervello_boostsez`, `ripetizioni: 150`.

| | sco26 | con26 | nuovo | live26 |
|---|---|---|---|---|
| op vecchio → nuovo (pari op) | 7.863 → 7.693 (7.841) | 4.478 → 4.193 (4.293) | 2.350 → 2.457 (2.506) | 5.735 → 5.608 (5.729) |
| $/op vecchio → nuovo | −0,0920 → **+0,1729** | +0,0232 → +0,0345 | +0,1213 → +0,1342 | +0,0481 → +0,0538 |
| $ vecchio → nuovo | −723,53 → **+1.330,34** | +103,74 → +144,45 | +285,01 → +329,82 | +275,73 → +301,79 |
| percentile nuovo (vecchio) | **100,0** (5,3) | 69,3 (64,7) | 88,0 (84,0) | 74,7 (72,0) |
| appaiato pari selettività | **+2.053,87** (t 2,82) | +40,71 (t 0,08) | +44,81 (t 0,08) | +26,06 (t 0,04) |
| appaiato **pari operazioni** | **+2.028,06** (t 2,83) | **+114,16** (t 0,22) | **+62,81** (t 0,11) | **+50,83** (t 0,07) |

Soglie 0,0624 (vecchio) contro 0,0383 (nuovo), 0,0374 a pari operazioni → 14.640 operazioni
contro l'obiettivo 14.691 (scarto −51). Sovrapposizione **36,7%** delle operazioni di
`gbm_fisso` (37,6% delle mie), **concordi di verso l'87,2%**: una su otto cambia segno.

**ESITO: `non_misurabile`.** Il cancello che si chiude è il terzo, la potenza:
+$0,28 al giorno con sd $67,56 su 93 giorni → **t = 0,04**, servono **232.500 giorni di
borsa** per |t| = 2 contro i 233 disponibili. Il quarto cancello si chiuderebbe subito dopo:
**69,3° percentile in `con26`**, serve ≥95°.

Le 150 ripetizioni **non hanno ribaltato nulla** rispetto alle 30 — hanno spostato i
percentili di qualche punto (con26 73,3 → 69,3; nuovo 93,3 → 88,0) e lasciato identici i
numeri appaiati, che non dipendono dalle finte. Il segno resta **positivo in tutte e quattro
le finestre, a pari selettività e a pari operazioni**, e resta **indistinguibile dal rumore**.

**Impronta dei criteri, controllo finale:** il blocco `banco.py:74-79` fa md5
`4be64476d6b9db242d331f6a898b4e49`, **bit-identico** a quello preso prima di qualunque
candidato, e i cinque valori sono 500 / 95,0 / 2,0 / 200 / 150. Non ho toccato `banco.py`,
`posti.py`, `matrici.py`, `motore_tornate.py`, `tornate.py` né i motori di produzione.
