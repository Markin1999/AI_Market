# `banco.md` — il pezzo BANCO della tornata `dic26b`

> **Il cancello: struttura riprodotta, livello no — e il livello non è colpa del banco.**
> La griglia del GBM fa le **stesse operazioni** del conto vero di `gbm_fisso` (5.735
> contro 5.724, 93 giorni contro 93, direzione concorde al **100,00%** sulle 5.687
> appaiate) ma arriva a **+275,73$** dove il conto vero fa **+533,14$**. Lo scarto di
> 257,41$ è decomposto al centesimo: il 70% è il prezzo di riempimento, che sta in media
> **0,397 punti base** a favore del bot con mediana **esattamente 0** — a **t = 1,05** da
> zero, cioè indistinguibile dalla fortuna. **La metà del +5,33% di `gbm_fisso` non è un
> numero riproducibile.**

Chiuso il 07/12/2026. Tutti i numeri qui vengono da un comando lanciato: niente è stimato.

---

## 1. Cosa ho cambiato nel codice

Tre file, nessuna firma rotta.

### `training/decisione/autopsia/posti.py` — il ramo `.pkl`

| cosa | perché |
|---|---|
| `SUFFISSI_MODELLO`, `percorso_modello` accetta `.pkl` | un nome nudo senza estensione resta un `.pt` (come prima); `.pkl` si scrive per esteso |
| `soglia_al_5(ck_path)` | un pickle di alberi **non porta dentro nessuna soglia**. Si legge dalla riga `target_% = 5` dello sweep in `models/decisione/filtro_<label>.json`, e si controlla contro `soglia_migliore` (la funzione che il motore vero usa in `esperti.py`): se le due scegliessero righe diverse il banco misurerebbe a una selettività che nessun conto ha, e lo stampa. Per `gbm_fisso` coincidono: **0,0624** |
| `_stimatore_pt` / `_stimatore_pkl` / `stimatore` | il giro di formule è **uno solo**; cambia solo chi stima. `.pt` normalizza con mu/sd, `.pkl` **non normalizza** (gli alberi tagliano su valori grezzi: invarianti alla scala) ed è la stessa cosa che fa `esperti.py` con `self.gbm_fisso.predict(last[None])` |
| `previsioni` smista sull'estensione | `costruisci` **non è stata toccata**: la griglia validata nasce ancora da lì |

Il `.pkl` stima **solo sulle righe finite**, come il motore vero, che chiama `predict` solo
dentro `if np.isfinite(last).all()`: LightGBM un NaN lo digerisce e risponde un numero, e
quel numero sarebbe un segnale che dal vivo non esiste.

Il `ck` che il ramo `.pkl` restituisce ha la **forma di un checkpoint torch** (`cols` da
`names`, `soglia_5` dallo sweep), così `banco.giudica_griglia` non ha bisogno di sapere da
che file è nato il modello.

### `training/decisione/evoluzione/banco.py` — la griglia di base scelta

`giudica(regola, anni, ripetizioni, sopra=None, soglia_sopra=None)` più
`griglia_di_base(d, anno, sopra, soglia)` e `nome_griglia(sopra)`, con CLI `--sopra` /
`--sopra-soglia`. Serve perché un filtro per `gbm_fisso` va giudicato sui **segnali del
GBM**: altrimenti la regola vedrebbe la convinzione di un modello e taglierebbe le
operazioni di un altro.

Quando `sopra` non è passato, `griglia_di_base` **ritorna lo stesso oggetto `d`**, non una
copia. È questo che garantisce che niente cambi.

### `training/decisione/evoluzione/quaderno.py` — annotare senza riscrivere

`annota(campo, valore, fino_a_riga, motivo)` e `leggi_annotato()`. Vedi §6.

### `collaudo.py` — tre prove in più (6, 7, 8)

`OMP_NUM_THREADS=1` aggiunto in testa: la prova 6 mette torch (le formule) e LightGBM (il
pickle) nello stesso processo, ed è il caso in cui senza quella riga il processo muore di
SIGSEGV senza eccezione.

---

## 2. La prova che nessuna firma esistente ha cambiato comportamento

```
python training/decisione/evoluzione/banco.py --regola stoch_alto --veloce --no-quaderno
```

prima e dopo la modifica, con i timestamp tolti. **Diff completo:**

```
2c2
< BANCO · regola 'stoch_alto' · 30 tagli casuali · anni [2026]
---
> BANCO · regola 'stoch_alto' · 30 tagli casuali · anni [2026] · griglia formule_atr
```

Una sola riga, e solo per **aggiungere l'etichetta della griglia**. Ogni numero, ogni
tabella, ogni percentile e il verdetto (`BOCCIATA`: sco26 100°, con26 93°, live26 t 0,21)
sono identici byte per byte.

Il collaudo completo passa, e la prova 4 — `previsioni` col modello attuale deve ridare la
`P` del pickle validato — resta **bit-esatta**: `max |P ricalcolata − P del pickle| =
0,000e+00`. Il mio rifacimento del giro di formule non ha spostato un bit.

---

## 3. IL CANCELLO

### 3.1 Le 29 colonne, ricontrollate

`ck["cols"]` del modello ATR e `["names"]` del pickle GBM: **29 contro 29, identiche e
nello stesso ordine** (`['ret_1', …, 'tod']`), verificato per confronto di liste, non per
fiducia. Inchiodato nella prova 6 del collaudo — se l'ordine cambiasse, il GBM leggerebbe
`rsi` al posto di `adx` e **nessun totale lo direbbe**.

Conseguenza misurata: la previsione del GBM esiste **esattamente** dove esiste quella della
rete — 470.797 celle su entrambe, zero NaN in posti diversi.

### 3.2 Struttura: PASSA

| | griglia | conto vero | scarto |
|---|---|---|---|
| operazioni | 5.735 | 5.724 | **+0,19%** |
| giorni di borsa | 93 | 93 | **esatto** |
| finestra | 27/07 → 04/12/2026 | idem | esatta |
| operazioni al giorno | 61,7 | 61,5 | +0,3% |

Appaiando cella per cella su `(ticker, ts_entrata)` con le 5.724 operazioni vere:

| | |
|---|---|
| appaiate | **5.687** = 99,2% della griglia, 99,4% delle vere |
| **direzione concorde** | **100,00%** |
| quantità identica | 99,23% |
| solo griglia | 48 (−60,80$) |
| solo vere | 37 (+18,04$) |

### 3.3 Livello: NON PASSA — +275,73$ contro +533,14$

Lo scarto di **−257,41$** si ricostruisce **esattamente** (+257,41$ contro +257,41$
attesi):

| pezzo | $ | quota |
|---|---|---|
| prezzo d'**entrata** | +85,19 | 33% |
| prezzo d'**uscita** | +94,95 | 37% |
| quantità | +0,75 | 0,3% |
| operazioni non appaiate | +78,84 | 31% |

### 3.4 La causa, misurata e non ipotizzata

Il riempimento vero (`latest_price`) avviene **73 secondi mediani dopo la chiusura della
candela** (10° 44 s, 90° 126 s) — non i 30 s che girano nei docstring. Ho verificato su
quale estremo è indicizzato `ts_entrata`: il passo della griglia è 900 s e `ts_entrata` è
l'**apertura** della candela di segnale, quindi i 973 s mediani fra `ts_entrata` e
`aperta_il` sono 73 s dopo la chiusura.

Confronto fra il prezzo di riempimento vero e l'apertura della candela che la griglia usa,
col segno orientato a favore del bot:

| | media | mediana | sd |
|---|---|---|---|
| entrata | +0,179 bp | **+0,000** | 25,25 |
| uscita | +0,218 bp | **+0,000** | 13,42 |
| **totale** | **+0,397 bp** | **+0,000** | **28,48** |

**Il numero che decide tutto:** su 5.687 operazioni, l'errore standard di quella media è
28,48/√5687 = **0,378 bp**. Il vantaggio di prezzo del bot è a **t = 1,05** da zero — e
quelle differenze sono correlate dentro lo stesso giro (+0,22 fra i 77 titoli nella stessa
candela, ~4,3 titoli scorrelati), quindi la t vera è ancora più bassa.

**Il ritardo non c'entra**: correlazione fra secondi di ritardo e punti base a favore
**+0,0068**. Non è che entrare 73 s dopo convenga; è che dove cade il riempimento su un
feed sottile è rumore, e su questa finestra il rumore è caduto a favore.

### 3.5 Il banco non è rotto: il controllo indipendente

Sulla **stessa griglia**, `formule_atr` ridà il controllo già documentato in
`confronto_feed/README.md` (17/09/2026) **al centesimo**:

| 27/07 → 16/09 | operazioni | P/L |
|---|---|---|
| documentato (SIM IEX) | 2.511 | +212,29$ |
| **la mia griglia, oggi** | **2.511** | **+212,32$** |
| conto vero | 2.495 | +238,15$ |

Stesso verso anche lì (il vero più alto del simulato), ma 89% invece del 52%. La
differenza fra 89% e 52% non è qualità di codice: è che l'edge di `gbm_fisso` è **1,04
punti base per operazione** e il rumore di dove cade il riempimento ha **sd 28,5 bp**.

### 3.6 Il verdetto del cancello

**L'edge del conto è 25 volte più piccolo del rumore dello strumento che lo misura.**

- Quello che il banco usa — *quali* operazioni, quante, in che verso, in che giorni — è
  riprodotto quasi perfettamente. **Per questo la tornata può andare avanti.**
- Quello che il banco **non** può dare è il livello. La parte riproducibile di `gbm_fisso`
  sulla finestra live è **+275,73$ (+2,76%)**, non +533,14$ (+5,33%): **257$ dei 533$ sono
  dove sono caduti i riempimenti, e statisticamente sono zero.**

Scritto nel quaderno come `cancello:griglia_gbm_fisso`, esito `non_misurabile` — non
`bocciata`, perché la griglia è giusta, e non `promossa`, perché il livello non si riproduce.

---

## 4. Perché la parte 2 regge comunque: la distorsione si cancella

La domanda che segue dal §3 è: se il livello è inaffidabile, perché credere a un confronto?
Perché un confronto appaiato sulla stessa griglia ha la **stessa** distorsione sui due lati.
Misurato applicando una distorsione sistematica al prezzo di riempimento:

| distorsione | `gbm_fisso` | `formule_atr` | **differenza** |
|---|---|---|---|
| −0,50 bp | +789,82$ | +896,79$ | −106,97$ |
| 0 | +275,80$ | +362,06$ | −86,27$ |
| +0,50 bp | −238,23$ | −172,67$ | **−65,56$** |
| +1,00 bp | −752,25$ | −707,40$ | −44,85$ |
| +2,80 bp | −2.602,72$ | −2.632,42$ | +29,70$ |

**Una distorsione di 0,50 bp — quella che spiega il cancello — sposta il livello di 514$ e
la differenza appaiata di 20,71$: 25 volte meno.** Su tutta la gamma il livello balla
3.392$ e la differenza 137$.

Quindi: **il banco misura differenze, non livelli.** È una decisione della tornata,
concordata col coordinatore e scritta nel quaderno come
`decisione:il_banco_misura_differenze_non_livelli`. Nessun totale del banco va messo a
fianco di un totale di Hetzner.

Una cosa che la gamma qui sopra dice e che va letta: a 0 bp la differenza è −86$, a +2,8 bp
è +30$. Il **segno** della differenza fra due cervelli non è robusto a una distorsione
grande. Per questo il criterio del banco non è il segno del totale ma la **t appaiata
giorno per giorno** più il percentile contro le griglie finte — e su questi due cervelli la
t è −0,20.

---

## 5. Le misure

### 5.1 Quanto vale il quaderno esistente per `gbm_fisso`

Le 153 bocciature sono tutte misurate su `formule_atr`. Sulla stessa griglia 2026:

| periodo | op `formule_atr` | op `gbm_fisso` | in comune | % atr | % gbm | concordi |
|---|---|---|---|---|---|---|
| sco26 | 7.626 | 7.863 | 2.475 | 32,5% | 31,5% | 99,5% |
| con26 | 4.815 | 4.478 | 1.517 | 31,5% | 33,9% | 99,5% |
| nuovo | 2.055 | 2.350 | 568 | 27,6% | 24,2% | 99,6% |
| live26 | 5.934 | 5.735 | 1.755 | 29,6% | 30,6% | 99,6% |
| **tutto 2026** | **14.496** | **14.691** | **4.560** | **31,5%** | **31,0%** | **99,5%** |

Sui **segnali**, prima dei 10 posti: 9.567 in comune = **46,1%** di `formule_atr` e **35,2%**
del GBM, concordi di verso al 98,7%. Correlazione delle due previsioni **+0,629** sulle
428.673 celle dove esistono entrambe; stessa direzione prevista nel **79,6%** delle celle.

**Molto più del 9%** fra il modello ATR su SIP e quello su IEX citato nel README: **un terzo
delle operazioni sono letteralmente le stesse.** Il quaderno esistente è quindi
informazione utile per il GBM — non carta bianca, ma nemmeno carta straccia.

E la prova concreta che un verdetto **non** si trasferisce, `stoch_alto` sulle due griglie:

| | segnali | bloccati | sco26 perc. | con26 perc. | nuovo perc. | live26 t | verdetto |
|---|---|---|---|---|---|---|---|
| `formule_atr` | 20.738 | 17.309 (83,5%) | 100° | 93° | 67° | +0,21 | bocciata |
| `gbm_fisso` | 27.203 | 22.716 (**83,5%**) | 100° | **77°** | **47°** | **−0,52** | bocciata |

La **taglia** di un filtro costruito sulle colonne degli indicatori si trasferisce quasi
esatta (83,5% su entrambe); il suo **effetto** no. Quindi ogni ipotesi del quaderno va
rimisurata con `--sopra`, e si può partire da quelle, non da zero.

### 5.2 La candidata "vista": `-dist_vwap` — NON REGGE

Arrivata dal coordinatore (il pezzo VISTE ha chiuso senza mandarla), una sola:
**`-dist_vwap`**, cioè vendi la candela che ha chiuso sopra il suo prezzo medio scambiato e
compra quella che ha chiuso sotto. **Zero parametri stimati**, nessun modello. Dettagli di
calcolo in [`viste.md`](viste.md) §1.

#### Come l'ho fatta passare dal percorso canonico

Non c'è un `.pt` né un `.pkl`, quindi ho aggiunto a `posti.py` una terza sorgente,
`formula:<nome>`, con un registro `FORMULE_VISTA`. Due scelte decidono se la misura è onesta:

1. **Le colonne sono le 29 del GBM**, non la sola che la formula legge. La maschera di
   finitezza resta quella del modello, quindi la vista è valutata **esattamente** nelle celle
   in cui `gbm_fisso` ha una previsione (470.797, zero NaN in posti diversi) e gli stessi
   candidati si contendono i 10 posti. Senza questo, parte della differenza sarebbe «ha
   operato dove l'altro non poteva».
2. **`fine_addestramento: "2026-06-30"`**, non «nessuna». Con zero parametri stimati è
   tentante scrivere che non c'è addestramento — e sarebbe il buco peggiore della tornata.
   Quello che sporca un periodo non è l'addestramento, è la **selezione**: la candidata è
   stata pre-vagliata su `sco26`. Con quella data `verdetto_griglia` esclude `sco26` da sé e
   giudica su `con26`. **Inchiodato nel collaudo (prova 9)**: se quella data tornasse vuota o
   a prima del 2026, `sco26` rientrerebbe e il verdetto diventerebbe spettacolare (t +4,25)
   invece che negativo.

Ho anche esteso `giudica_griglia` con `--sopra`, perché il lato «vecchio» del confronto
doveva essere **`gbm_fisso`** e non il modello in produzione.

```bash
python training/decisione/evoluzione/banco.py \
    --modello formula:dist_vwap_inverso --sopra models/predittore_gbm_15m_h2.pkl
```

#### Il pre-vaglio è riprodotto — ed è questo che rende il resto credibile

Sulla **sua** finestra la mia misura canonica dà quello che il pezzo VISTE aveva trovato:
`sco26` **+$0,2909/op** a pari operazioni contro −$0,0920 di `gbm_fisso`, direzione 52,19%,
**100° percentile** contro 150 griglie finte, t appaiata **+4,25**. Lo stesso codice che
riproduce +0,29 dove il pre-vaglio ha guardato dà **−0,11 dove non ha guardato**: la caduta
non è un artefatto del mio impianto.

#### Dove cade

| | $/op vista | $/op `gbm_fisso` | percentile vista | t appaiata | giorni |
|---|---|---|---|---|---|
| `sco26` — **finestra di SCELTA** | **+0,2909** | −0,0920 | **100,0** | **+4,25** | 123 |
| `con26` — pulito per entrambi | **−0,1131** | +0,0232 | **12,7** | **−1,18** | 75 |
| `nuovo` — pulito, 35 giorni | +0,0617 | +0,1213 | 69,3 | −0,25 | 35 |
| `1sem25` — **train del GBM** | +0,0507 | +0,4603 | 99,3 | −2,66 | 121 |
| `2sem25` — validazione del GBM | +0,1214 | +0,0209 | 86,7 | +1,28 | 128 |

**Il numero che decide**, a pari numero di operazioni:

| | dentro la scelta | fuori (2026 H2 + tutto il 2025) |
|---|---|---|
| $/op | **+0,2909** | **+0,0430** |
| operazioni | 8.013 | 22.161 |

**6,8 volte più piccolo** — cioè come `gbm_fisso`, non più di `gbm_fisso`.

E nell'**unica finestra pulita per entrambi** (2026 dal 01/07: la vista è scelta su `sco26`,
il GBM ha `TRAIN_END` 2025-06-30 e `VAL_END` 2025-12-31) la vista **perde**: −$0,0529/op
contro +$0,0569, **−$740,16 appaiati su 110 giorni, t −0,98**, meglio solo nel **42,7%** dei
giorni, direzione 51,07% contro 51,76%.

**Il 2025 non la salva, e va letto con cura.** La t appaiata −2,66 del `1sem25` **non** è una
prova contro la vista: `1sem25` è il **training** del GBM, dove il metro ricorda invece di
prevedere (+$0,4603/op, con aprile 2025 a +$1,47). È esattamente perché il baseline studia il
2025 che `DECIDONO = (sco26, con26)` e il 2025 si riporta ma non decide. Quello che il 2025
dice davvero è il **livello** della vista — +0,0507 e +0,1214 — entrambi sotto il suo numero
di selezione.

#### Il verdetto, e la risposta alla domanda che mi è stata fatta

Il verdetto canonico è **`non_misurabile`**: scatta il cancello della potenza (su `live26`
per |t| = 2 servirebbero 2.325 giorni). Ma la domanda era «regge o si sgonfia», e quella
risposta il cancello non la dà. **Si sgonfia: NON REGGE.**

**Confronto col campione di riferimento.** `stoch_estremi` degrada piano (percentile
95,3 → 92,0 → 64,7); `-dist_vwap` crolla e risale (100,0 → **12,7** → 69,3). Non è lo stesso
difetto: `stoch_estremi` era selezione e basta, questa ha qualcosa di vero nel 2025 e in
`sco26` (99,3° e 100,0° percentile contro le finte) che **si spegne proprio nei 110 giorni
puliti**.

**Due correzioni note spingono ancora giù, e nessuna è nei numeri sopra:**

- **il feed vale −34%** — il pezzo VISTE ha misurato $0,260/op su IEX contro $0,172 su SIP in
  `sco26`, con t 1,73, **sotto il `T_MIN = 2,0`** del banco. E la griglia del banco è IEX,
  cioè il feed che la gonfia. Da scrivere nella nota del registro, non da scoprire a gennaio;
- **l'edge è tutto nei primi minuti** — a +15 minuti è −$0,002/op (misura del pezzo VISTE),
  mentre il cancello di questa tornata ha misurato che il motore riempie a **73 secondi
  mediani** dopo la chiusura della candela e decide in ordine alfabetico, quindi gli ultimi
  titoli riempiono molto più tardi.

**Il meccanismo più probabile — ipotesi, non misura.** Su un feed che vede il 5% del volume,
la distanza del close dal baricentro della candela è in buona parte **rumore di stampa**, e
il rumore di stampa non si scambia. Il cancello di questa tornata ha misurato che il
riempimento vero si scosta dall'apertura di candela con **sd 28,5 punti base** — la stessa
grandezza che questa formula legge. Un close IEX «sparato» alto fa sembrare il prezzo lontano
dal proprio baricentro e i prezzi dopo tornano, ma il tuo riempimento è pescato dalla stessa
distribuzione rumorosa. È la lettura che il pezzo VISTE aveva già scritto da sé.

**Conseguenza: la tornata `dic26b` resta col solo conto-metro.** Non è un vicolo cieco da
chiudere — il 2025 dice che un effetto c'è. È una candidata che non vale un mese di conto
finto adesso: per promuoverla servono le candele **SIP** e la prova di decadimento sui tick
di `data/prezzi_live/` (29 giorni, 30 titoli), **non altri giorni di IEX**.

Le §2, §3, §4 e §5 di `viste.md` non le ho misurate: quel file le pre-vaglia già negative o
nulle, e il banco non ha speso giorni su di loro.

#### L'avvertenza che resta per la prossima vista

Due griglie diverse condividono poche operazioni, quindi la differenza appaiata è larga.
`-dist_vwap` e `gbm_fisso` condividono il **30,1%** delle operazioni a pari operazioni
(concordi di verso 93,0%), e servono comunque **459 giorni** per |t| = 2 sui 110 puliti. Fra
`gbm_fisso` e `formule_atr` la differenza sulla finestra live è −86,24$ su 93 giorni →
**t = −0,20**, e per |t| = 2 servirebbero **9.145 giorni (~36 anni)**. `verdetto_griglia`
scrive `non_misurabile` da solo, ed è giusto che lo faccia: **il giudizio va poi scritto a
mano, perché il cancello della potenza non distingue «non lo so» da «si sgonfia».**

### 5.3 Bonus: lo stop a −$6 (invitato dal coordinatore)

Dal **solo stato vero**, nessuna simulazione. Delle 5.146 operazioni con
`min_pnl_osservato` misurato (la colonna è nata a luglio: le altre 578 **non sono zeri**),
870 = 16,9% hanno toccato −$6, e il loro guadagno vero somma −6.306,93$.

| riempimento | totale | guadagno dello stop |
|---|---|---|
| a −6,00 **esatti** (quello che il contatore assume) | −5.220,00$ | **+1.086,93$** |
| al minimo che il bot **ha visto** | −9.324,47$ | **−3.017,54$** |

**La forchetta è larga 4.104$ e contiene lo zero: il segno del guadagno dello stop non è
stabilito.** Il +1.087$ del contatore è il massimo teorico, non la misura. Il vero sta in
mezzo e più vicino al ramo generoso, perché `min_pnl_osservato` è il minimo di *tutta* la
vita della posizione, non il prezzo al primo attraversamento.

**Lo sforamento misurato:** quando il controllo dei 60 s le trova sotto −$6, sono in mediana
a **−8,91$**, cioè **2,91$** oltre la soglia (media 4,72$, peggiore 47,56$). La memoria di
progetto porta **0,60$**: su queste 870 operazioni è quasi **cinque volte** tanto.

Per chi costruisce `gbmfisso_stop_dic26b`: la griglia ferma il **20,1%** (1.150 su 5.735)
contro il **16,9%** del conto vero, perché vede il minimo vero dentro la candela mentre il
bot lo campiona ogni 60 s. **I due numeri non sono confrontabili** — quello che conta è il
16,9%. Il guadagno, dove c'è, viene dalla coda e non dalle operazioni mediocri: le fermate
hanno mediana −6,40$ e peggiore −51,23$.

Un errore mio da non rifare: il primo tentativo ricostruiva il minimo dentro la candela
assumendo la riga d'uscita a `riga + 3`. È `riga + 2` (la tenuta è 30 min = 2 giri da 15), e
quella finestra prendeva 15 minuti in più: dava 1.429 fermate invece di 1.150. Buttato e
rifatto con `pnl_stop` di `simula_posti`, che è il codice validato.

---

## 6. Il quaderno: come ho marcato le 184 righe senza riscrivere la storia

Il quaderno è **append-only**: non si riscrive una riga per aggiungerci un campo. Ho
aggiunto **una** voce di tipo `annotazione` che dice *«le voci fino alla riga 184 sono
misurate su `formule_atr`»*, e `leggi_annotato()` la applica in lettura.

Il file resta la storia vera di quello che è stato scritto quando è stato scritto; il campo
arriva a chi legge senza che nessuno abbia toccato il passato. Un'annotazione **riempie
solo i buchi**: non sovrascrive mai un `misurato_su` che il banco ha misurato per conto suo.

Da 184 a **191 righe**, nessuna riscritta:

| riga | nome | esito | `misurato_su` |
|---|---|---|---|
| 185 | `annotazione:misurato_su` | `annotazione` | *(copre 1–184)* |
| 186 | `cancello:griglia_gbm_fisso` | `non_misurabile` | `gbm_fisso` |
| 187 | `decisione:il_banco_misura_differenze_non_livelli` | `decisione` | `gbm_fisso` |
| 188 | `sovrapposizione:gbm_fisso_contro_formule_atr` | `misura` | entrambe |
| 189 | `stoch_estremi` | `bocciata` | *(del pezzo FILTRO)* |
| 190 | `stop_6_forchetta_dal_riempimento_vero` | `non_misurabile` | `gbm_fisso` |
| 191 | `annotazione:misurato_su` | `annotazione` | *(copre `stoch_estremi`)* |

Da questa tornata ogni verdetto nuovo porta `misurato_su`: `banco.py --regola` lo scrive da
`nome_griglia(args.sopra)`, `banco.py --modello` lo scrive come `formule_atr` (il lato
vecchio del confronto; il lato nuovo è già in `modello`).

**Una cosa imparata mentre lavoravo, che vale per tutti i pezzi.** Alle 13:47 il pezzo
FILTRO ha scritto `stoch_estremi` **a mano** invece di passare da `banco.main()`, e quella
voce è arrivata senza `misurato_su` — proprio il campo che questa tornata introduce. Il
quaderno è append-only, quindi non si può rimediare riscrivendola. Due conseguenze:

1. Ho dato alle annotazioni un secondo modo di puntare il bersaglio, `nomi=[...]`, oltre a
   `fino_a_riga`: un'annotazione per una voce singola non deve passare da un intervallo che
   per caso funziona grazie all'ordine delle righe. La riga 191 è questa.
2. Il valore **non** l'ho deciso io: `stoch_estremi` ha `base_pnl` sco26 −723,53 su 7.863
   operazioni e live26 +275,73 su 5.735, che è la griglia del GBM **al centesimo** (quella
   di `formule_atr` fa −583,43 / 7.626 e +361,97 / 5.934). È anche la prima conferma
   indipendente che il mio ramo `.pkl` funziona in mano a un altro pezzo.
3. Ho aggiunto `quaderno.senza("misurato_su")`, che elenca le voci a cui il campo manca
   ancora, annotazioni comprese. **Chi scrive una voce a mano la controlli con quello**,
   invece di sperare. Adesso ritorna vuoto: 184 `formule_atr`, 4 `gbm_fisso`, 1 entrambe.

---

## 7. Comandi

```bash
# il collaudo del giudice: 8 blocchi di prove, i nuovi sono 6, 7, 8
python training/decisione/evoluzione/collaudo.py

# un filtro sulla griglia in produzione (identico a prima della tornata)
python training/decisione/evoluzione/banco.py --regola stoch_alto

# lo stesso filtro giudicato sui segnali del GBM
python training/decisione/evoluzione/banco.py --regola stoch_alto \
    --sopra models/predittore_gbm_15m_h2.pkl

# una vista senza modello, contro gbm_fisso (il percorso canonico della §5.2)
python training/decisione/evoluzione/banco.py \
    --modello formula:dist_vwap_inverso --sopra models/predittore_gbm_15m_h2.pkl
```

La cache della griglia (~100 MB in `$TMPDIR`) va rifatta se è più vecchia del DB d'esame:
`python training/decisione/autopsia/posti.py --costruisci`. L'ho ricostruita il 07/12 (il
DB era stato riesteso al 04/12 il 05/12): 2026 = 6.058 giri, 233 giorni di borsa; 2025 =
6.812 giri, 262 giorni.

---

## 8. Cosa resta aperto

- **`-dist_vwap` su candele SIP e sui tick.** Il verdetto (§5.2) è «non regge», e le due
  misure che lo ribalterebbero o lo confermerebbero non sono su IEX: il livello su candele
  **SIP** per `con26` e i giorni freschi, e il decadimento nei primi 120 secondi sui tick di
  `data/prezzi_live/` (29 giorni, 30 titoli). Finché non ci sono, «non regge» è un giudizio
  su IEX — il feed che la gonfia del 34%, quindi il verso del giudizio non cambia, ma la sua
  forza sì.
- **Lo scarto di 0,397 bp a favore del bot**: misurato, a t = 1,05 da zero. Se su una
  finestra più lunga restasse positivo e la t crescesse, allora non è fortuna ed è un
  vantaggio strutturale del riempimento vero sull'apertura di candela — e andrebbe nella
  convenzione di prezzo del banco. Oggi non c'è niente che lo sostenga.
- **Le 85 operazioni non appaiate** (48 solo griglia, 37 solo vere, +78,84$ di scarto, il
  31% del totale). Sono ai bordi della finestra e dove i 10 posti contendono. Non le ho
  spiegate una per una.
- **I 10 posti contendono**: resta l'avvertenza che `AVVERTENZE_GRIGLIA` ristampa ogni
  volta. Parte di qualunque differenza fra due griglie è riassegnazione di posti, non
  qualità di previsione.
