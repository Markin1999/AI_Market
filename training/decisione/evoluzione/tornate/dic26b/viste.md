# `dic26b` — le VISTE: altri modi di guardare gli stessi dati

> ## ⛔ VERDETTO DEL BANCO (07/12/2026): la §1 NON REGGE — leggere questo prima del resto
>
> Il pre-vaglio qui sotto è corretto e l'ho riprodotto: sulla **sua** finestra `sco26` la §1
> fa **+$0,2909/op** contro −$0,0920 di `gbm_fisso`, t appaiata **+4,25**, **100° percentile**
> contro 150 griglie finte. Il problema è fuori da quella finestra.
>
> | | dentro la scelta (`sco26`) | fuori (2026 H2 + tutto il 2025) |
> |---|---|---|
> | $/op della §1, a pari operazioni | **+0,2909** | **+0,0430** |
> | operazioni | 8.013 | 22.161 |
>
> **6,8 volte più piccolo**, cioè come `gbm_fisso` e non più di `gbm_fisso`. E nell'**unica
> finestra pulita per entrambi** (2026 dal 01/07: la §1 è scelta su `sco26`, il GBM ha
> `TRAIN_END` 2025-06-30 e `VAL_END` 2025-12-31) la §1 **perde**: −$0,0529/op contro
> +$0,0569, differenza appaiata **−$740,16 su 110 giorni, t −0,98**, meglio solo nel **42,7%**
> dei giorni. Su `con26` da sola: **12,7° percentile** contro le finte, t −1,18.
>
> Il 2025 non la salva, e va letto con cura: +$0,0507/op in `1sem25` e +$0,1214 in `2sem25`,
> entrambi sotto il numero di selezione — e la t negativa del `1sem25` **non** è una prova
> contro la §1, perché `1sem25` è il **training del GBM**, dove il metro ricorda (+$0,4603/op).
>
> Le due correzioni che il file dichiara da sé spingono ancora giù e non sono nei numeri
> sopra: il **feed −34%** (la griglia del banco è IEX, quella che la gonfia; su SIP t = 1,73,
> sotto il `T_MIN`) e il **decadimento** (a +15 min l'edge è −$0,002/op, e il cancello di
> questa tornata ha misurato che il motore riempie **73 s mediani** dopo la chiusura della
> candela, in ordine alfabetico).
>
> **Non è un vicolo cieco da chiudere** — i percentili 99,3 (`1sem25`) e 100,0 (`sco26`)
> contro le finte dicono che un effetto c'è. È una candidata che **non vale un mese di conto
> finto adesso**: per promuoverla servono le candele **SIP** e la prova di decadimento sui
> tick di `data/prezzi_live/`, non altri giorni di IEX.
>
> Quaderno: `griglia:vista_dist_vwap` (verdetto canonico, `non_misurabile` per il cancello
> della potenza) e `giudizio:vista_dist_vwap_non_regge` (il giudizio, `bocciata`).
> Dettagli e comandi in [`banco.md`](banco.md).
>
> Le §2, §3, §4, §5 **non** le ho misurate: il file le pre-vaglia già negative o nulle e il
> banco non ha speso giorni su di loro. Restano valide per sottrazione, come dice il §632.

Quaderno del pezzo "viste". Compito: proporre, in ordine, modi diversi di **leggere** gli
stessi prezzi per il compito invariato di `gbm_fisso` ("questo titolo sale o scende nei
prossimi 30 minuti?"). Non un riaddestramento: nella famiglia ATR gli stessi alberi su
candele più fresche hanno dato t = 0,49 su 233 giorni appaiati, cioè niente.

Chi misura è il banco. Qui dentro c'è, per ogni candidata: **a quale gruppo appartiene** (cioè
se il motore si tocca o no — vedi §0, è la voce di costo che conta più dei secondi), **cosa
vedrebbe il modello che oggi non vede**, da quali dati nasce, **quanto costa dal vivo** (col
conto che l'ha prodotto), perché non è un vicolo cieco travestito, e un **pre-vaglio
misurato** — il numero che dice se vale la pena spenderci un bot.

Ogni cifra qui sotto viene da un file o da uno script che ho lanciato il 07/12/2026. Dove
è una stima, c'è scritto "stima".

---

## 0. Il metro con cui ho pre-vagliato (serve per leggere tutto il resto)

**La griglia.** Ho ricostruito la previsione di `gbm_fisso` cella per cella: pickle
`models/predittore_gbm_15m_h2.pkl` (**277** alberi LightGBM — `n_estimators` dice 1.000 ma
`best_iteration_` è 277 e `booster_.num_trees()` ne conta 277: il resto l'ha tagliato
l'early stopping, verificato il 07/12 — 29 formule, `horizon: 2`,
`target: fisso`; **il pickle non contiene né `fine_addestramento` né `feed`** — verificato,
ha solo `model`, `names`, `horizon`, `timeframe`, `target`) applicato alle candele di
`data/raw/market_iex_2026.duckdb` (472.799 candele, 77 titoli, 2026-01-02 → 2026-12-04:
il feed che i bot vedono davvero). Pipeline identica al motore: `add_indicators` →
`dropna(_SOURCE_COLS)` → `alpha_features` → `predict`. Risultato: 457.476 righe, 455.474
previsioni finite. Candele in cui il motore apre (9:15 → 15:00 NY): **5.410 giri**, di cui
5.144 con almeno 60 titoli presenti. Alla soglia 0,0624: **24.666 segnali su 395.676 celle
valide = 6,23% di selettività** (coerente col 5% dichiarato, misurato sul 2026 IEX).

**I prezzi.** Ogni $/op di questo file è su **prezzi tradeable**: entrata all'apertura
della candela DOPO il segnale, uscita 30 minuti dopo — la stessa semantica di
`posti.simula_posti` (`prezzo = O[r+1, j]`, fallback `C[r, j]`). Dove serve il confronto,
riporto anche la versione "finta" (close della candela di segnale), che è quella che nel
2026 ha già illuso una volta.

**La finestra.** Le statistiche descrittive sono su tutto il 2026. **Ogni pre-vaglio di
candidata è calcolato SOLO su `sco26` (2026-01-01 → 06-30).** `con26` e `nuovo` non li ho
guardati: restano intatti come finestra di conferma per il banco. Chi li apre per scegliere
una candidata brucia l'unica conferma pulita che c'è.

**Il vincolo, ricontrollato sul feed dei bot.** Correlazione media fra i 77 titoli nella
stessa candela, rendimenti 15 min, IEX 2026: **+0,133 → 6,9 titoli scorrelati equivalenti
su 77** (2.926 coppie). Su SIP 2021-2026 brain/13 misura +0,22 → 4,3: la differenza è
attesa, il rumore di campionamento di IEX è idiosincratico e **diluisce** la correlazione,
quindi +0,133 è un limite inferiore della ridondanza vera. Il vincolo regge: siamo fra 4 e
7 esperimenti indipendenti per candela, non 77.

**Quanto vale l'edge di partenza.** Su `sco26`, a pari selettività (6,23%, n = 12.643
segnali): `gbm_fisso` indovina la direzione **50,07%** delle volte e rende **+0,0044% per
operazione = $0,044 su $1.000**. Questo è il numero da battere, e è bassissimo: coerente
con la memoria `conti-virtuali-feed-iex` ("edge 2026 onesto ~0"). Per confronto, la
correlazione fra la previsione e il rendimento a 30 min su tutto il 2026 è **+0,0045**.

**Il metro del rumore.** L'errore standard su una percentuale di direzione non è
`50/√celle`: le celle della stessa candela sono correlate (+0,133), quindi il numero
efficace è ~ `candele × 6,9`. Esempi calcolati: 3.213 celle su 221 candele → n efficace
~1.525 → **±1,28 punti**; 3.285 celle su 120 candele → ~828 → **±1,74 punti**. Tengo questo
metro per bocciare i gradienti che "sembrano" qualcosa.

### Il costo di un giro, misurato (non a occhio)

Misurato sul Mac il 07/12/2026 a mercato chiuso, con le funzioni del motore
(`broker_alpaca.recent_bars`, `latest_price`) su 6 titoli (AAPL, JPM, XOM, NEE, TMUS, PG):

| voce | misura | ×77 titoli |
|---|---|---|
| `recent_bars(giorni=35, feed="iex")` | 585 ms (mediana; 613-737 candele) | **45,0 s** |
| `latest_price(feed="iex")` | 335 ms (mediana) | **25,8 s** |
| `add_indicators` su quella fetta | 17,8 ms | 1,4 s |
| `alpha_features` | 5,7 ms | 0,4 s |
| `predict` del pickle, 1 riga | 0,5 ms (77 righe in blocco: 1,3 ms) | 0,04 s |
| **totale** | **~944 ms per titolo** | **~72,7 s** |

Riscontro indipendente: `logs/predittore.log` (552 giri di una corsa locale di
`motore_virtuale.py`) dà **86 s di mediana** per giro, min 50, p90 103, max 9.044. Il conto
sopra ne spiega 73 su 86.

**Il numero che conta per tutte le candidate: il giro è a rete, non a CPU.** Il 97% del
tempo è attesa HTTP. Quindi:

- una vista che aggiunge **solo calcolo** sui dati già scaricati costa **millisecondi**: il
  calcolo totale di oggi è 24 ms per titolo, 1,9 s su 77. Qualunque formula in più sta nel
  rumore di misura;
- una vista che aggiunge **una chiamata HTTP per titolo per giro** costa **+26 a +45 s**
  (misurato sopra): raddoppia il giro. Bocciata per costo, qualunque cosa prometta;
- una vista che aggiunge **una chiamata sola per giro** (multi-simbolo) costa **0,33-0,45 s**
  — misurato: `trades/latest?symbols=` con tutti i 77 titoli risponde in **0,45 s** (contro
  25,8 s a farle una per volta), e una pagina di `bars?symbols=` costa **0,33 s**;
- una vista che aggiunge **una chiamata per titolo una volta al giorno** (es. candele
  giornaliere, prima dell'apertura) costa 39 s una volta, fuori dai giri: **gratis**.

Il budget dichiarato nel compito è 60 s; il giro **oggi** ne usa 73-86 (il pezzo CODICE
misura 83 s su un giro vero). Nessuna candidata di questo file aggiunge più di 0,5 s — ma il
paragrafo §1 spiega perché quei 73-86 s sono loro stessi il problema, e cosa costa toglierli.

### Il costo che conta davvero non è il tempo: è quante righe del motore si toccano

Il pezzo CODICE ha misurato il giro a due passate e costa **2,9 MiB e zero secondi** (i
dataframe interi costerebbero 26,4 MiB; l'ultima riga di formule dei 77 titoli, 2,9). Il
motivo è che **la contesa dei dieci posti non è fra i bot**: `ContoVirtuale.apri`
(`operativo/virtuale/conti.py:155-172`) guarda solo sé stesso e nel `giro` i bot condividono
solo il dizionario dei prezzi, quindi spostare un bot in una seconda passata sugli stessi
titoli nello stesso ordine è un'**identità** per ogni conto. Quindi il vecchio spauracchio
("la passata costa") è morto, e al suo posto c'è una distinzione più dura, sempre dal pezzo
CODICE, che **riordina questo file**:

- **Gruppo A — la vista ORDINA i titoli.** Basta la sezione trasversale della **candela
  precedente**: su 397 giri veri la correlazione di rango con la candela corrente è **0,995**
  e i primi dieci coincidono al **96%**. Il motore **non si tocca affatto**: zero righe
  cambiate, zero rischio sui quattro bot già vivi.
- **Gruppo B — un numero trasversale entra nel modello come FEATURE.** La candela precedente
  **non basta**: la correlazione scende a **0,565** di media e crolla proprio nelle candele a
  dispersione alta, cioè quelle in cui la vista dovrebbe servire. Serve la passata vera: è
  gratis in RAM e in secondi, ma va scritta con cura, e il rischio non sono i posti, sono i
  **tre cancelli** del ciclo (`motore_tornate.py` 330-331 e 332-333 saltano *prima* delle
  uscite, 359-360 e 363-364 *dopo*): la passata 1 deve registrare il motivo dello scarto e la
  passata 2 rispettarlo nella stessa posizione, altrimenti due bot vedono giornate diverse e
  il confronto appaiato si slaccia senza che nessuno se ne accorga.
- **Gruppo 0 — nessuna sezione trasversale.** La vista guarda un titolo alla volta. Non le
  serve né la passata né il trucco della candela precedente. È il gruppo della candidata §1.

Quindi, come dice il pezzo CODICE: **una candidata di gruppo A con metà del guadagno di una di
gruppo B può essere la scelta migliore**, e una di gruppo 0 vince ancora più facilmente. Ogni
candidata qui sotto dichiara il suo gruppo prima di tutto il resto.

Due costi in più da tenere a mente, misurati dal pezzo CODICE:

- **`import lightgbm` pesa +67 MiB** sopra numpy+pandas+torch. Oggi `motore_tornate.py` non
  importa lightgbm (importa solo torch): li paga il **primo** bot a pickle, cioè `gbm_fisso`
  stesso quando arriva il ramo `.pkl` del compito 0. Un secondo modello LightGBM dopo quello
  costa solo il suo booster (863 KB il pickle attuale). Una vista **senza modello** (§1) non
  paga nemmeno i 67 MiB.
- **La comparabilità non si baratta.** `gbm_rank` ha potuto prendersi un motore separato
  perché ha **rinunciato** a essere confrontabile: riordina per convinzione invece che per
  alfabeto, cancello a 30 candele invece di 64, ingresso al close del pannello. Nessuna
  candidata di questo file chiede quelle rinunce, e lo dico perché è la cosa che rende
  leggibile la tornata: la §1 tiene ordine alfabetico, cancello a 64 (`config.WINDOW`) ed
  entrata all'apertura della candela dopo. Se una candidata futura le chiede, non è più un
  confronto con `gbm_fisso` ed è un altro esperimento.

---

## Il criterio con cui le ho ordinate

Due domande, in quest'ordine:

1. **La colonna nuova è una funzione deterministica dei dati che il modello già riceve?**
   Se sì, non è informazione nuova: è una **ri-codifica**, e il progetto ha già misurato tre
   volte che le ri-codifiche non pagano (occhio da ricostruzione ~0, occhio predittivo sotto
   gli indicatori, multi-zoom in parallelo zero). Se no (serve un altro titolo, un altro
   strumento, o una finestra fuori dai 35 giorni scaricati), è informazione nuova.
2. **Attacca il vincolo misurato?** Il vincolo non è "manca informazione" in astratto: sono
   **4-7 titoli indipendenti su 77** e ~215.000 esperimenti indipendenti su 3,84M candele. Si
   attacca da due lati: dal lato **informazione** (una dimensione in cui i 77 non sono
   ridondanti) o dal lato **capacità** (un modello con meno parametri da stimare, perché i
   dati indipendenti sono pochi). Il secondo lato in questo progetto non è mai stato provato:
   si è sempre andati verso modelli più grandi.

---

# LE CANDIDATE

## 1. La riga al posto dei 277 alberi — il ritorno alla media dentro la candela

> **Gruppo: 0 — nessuna sezione trasversale.** Non guarda gli altri 76 titoli, né adesso né
> nella candela prima. Il motore non ha bisogno della passata; gli serve solo un ramo "vista
> senza modello". È la candidata che rischia meno di tutte.

**Cosa vedrebbe che oggi non vede.** Niente di nuovo nei dati: **cambia chi guarda.** Oggi
277 alberi con 29 ingressi stimano un rendimento; questa vista legge **un solo numero,
senza nessun parametro stimato**: dove ha chiuso il prezzo rispetto al prezzo medio a cui si
è scambiato *dentro quella stessa candela da 15 minuti*. Se il prezzo ha chiuso sopra la sua
media, si vende; sotto, si compra. È una misura di microstruttura: la candela che finisce
lontana dal proprio baricentro ci torna.

Attacca il vincolo **dal lato della capacità**: con 6,9 titoli indipendenti per candela,
277 alberi × 29 ingressi sono tanta libertà per ~215.000 esperimenti indipendenti. Zero
parametri stimati è l'estremo opposto, e a questa scala di dati è la scommessa coerente con
la Fase 0 del 26/07 — che finora ha guidato solo verso modelli *più* grandi.

**Da quali dati nasce.** Dalle candele che il motore **già scarica**:
`recent_bars(giorni=35, feed="iex")` restituisce la colonna `vwap`, e nel DB c'è la stessa
colonna. Attenzione: è la **VWAP della singola candela da 15 minuti** (il campo `vw` di
Alpaca / Polygon), **non** la VWAP di seduta. Niente download nuovo, nessun file nuovo.

```python
# la vista, per intero. df = le candele già scaricate dal motore (ordine crescente).
vista = -(df["close"].iloc[-1] / (df["vwap"].iloc[-1] + 1e-9) - 1.0)
# identica a:  -alpha_features(df)["dist_vwap"].iloc[-1]
# long se vista > +soglia · short se vista < -soglia · tenuta 30 min · 10 posti · ordine alfabetico
soglia = 0.00314     # pari selettività di gbm_fisso (6,23%) su IEX sco26; da ricalibrare
                     # con banco.calibra_soglia sulla griglia del banco
```

Per il file del modello: `fine_addestramento: "nessuno — zero parametri stimati"`,
`selezione: "sco26 (2026-01-01 → 2026-06-30)"`, `feed: "iex"`. Non c'è un `.pt` né un
`.pkl`: non c'è niente da addestrare e quindi niente da riaddestrare.

**Costo dal vivo.** `close[-1]/vwap[-1] - 1`: una divisione. Il calcolo di oggi è 24 ms per
titolo (misurato), questo aggiunge microsecondi — su 77 titoli **sotto 1 ms in totale**.
Zero chiamate HTTP in più, zero RAM in più: nessun modello da caricare (il pickle di
`gbm_fisso` pesa 863 KB, questa vista pesa 0) e **nessun `import lightgbm`**, quindi non paga
nemmeno i +67 MiB che il primo bot a pickle pagherà. **Gruppo 0: non serve la passata né la
sezione della candela precedente**, la vista guarda un titolo alla volta.

E qui c'è una cosa da dire ad alta voce, perché è l'unico punto in cui le due misure — la mia
e quella del pezzo CODICE — si contraddicono se lette male: **la passata è gratis in RAM e in
secondi, ma non è gratis in latenza.** Oggi AAPL viene deciso ~1 s dopo la chiusura della
candela; in un giro a due passate, con i download di oggi, *tutte* le 77 decisioni cadrebbero
dopo l'ultimo download, cioè ~73 s dopo. Per una vista il cui edge si dimezza nei minuti
(vedi il punto 2 qui sotto) quello è un peggioramento, non un pareggio. Quindi: **la §1 va
lasciata in passata singola**, e la passata va usata solo per le candidate che ne hanno
bisogno (gruppo B) o se prima si collassano i download (sotto).

**Il pre-vaglio (sco26, prezzi tradeable, pari selettività).**

| | n segnali | direzione | reso medio | $/op su $1.000 |
|---|---|---|---|---|
| `gbm_fisso` (metro) | 12.643 | 50,07% | +0,0044% | **$0,044** |
| `-dist_vwap`, feed IEX | 13.595 | **52,17%** | +0,0260% | **$0,260** |
| `-dist_vwap`, feed SIP | 14.068 | 51,38% | +0,0172% | **$0,172** |
| `-(dist_vwap+ret_12+ret_4)`, IEX | 13.538 | 51,07% | +0,0259% | $0,259 |
| `-(dist_vwap+ret_12+ret_4)`, SIP | 14.068 | 50,67% | +0,0090% | $0,090 |
| `-dist_vwap/atr_pct`, IEX | 12.643 | 51,17% | +0,0171% | $0,171 |

Robustezza su IEX `sco26`: differenza giornaliera media $+0,272/op su 123 giorni,
**t = 2,72**; **55 titoli su 77** in positivo (mediana $+0,205/op); per mese
−0,028 / +0,145 / +0,448 / −0,049 / +0,574 / +0,375. E — misurato nel §5 — è positivo in
**tutti e 15** i secchielli di stato lento in cui l'ho tagliato.

**Le tre cose che qui vanno dette e non nascoste.**

1. **Il doppio feed non è un dettaglio: è un terzo dell'edge.** Su IEX $0,260/op, su SIP
   $0,172/op (t = 1,73, sotto il `T_MIN = 2,0` del banco), 44/77 titoli in positivo invece di
   55. La differenza è il rumore del feed sottile: un close IEX "sparato" alto fa sembrare il
   prezzo lontano dal proprio baricentro, e i prezzi dopo tornano. Il conto virtuale gira su
   IEX e **mostrerà il numero IEX**; la verità tradeable è più vicina a quello SIP. Esattamente
   la lezione di `conti-virtuali-feed-iex`, qui quantificata: **−34% di edge passando al feed
   vero**.
2. **Sopravvive al prezzo d'entrata vero, ma non al ritardo.** Entrando all'apertura della
   candela dopo: $+0,260/op. Entrando **15 minuti dopo** (la chiusura di quella candela):
   **$−0,002/op**. L'edge sta tutto nei primi minuti. Il giro oggi dura 73-86 s e decide in
   ordine alfabetico, quindi XOM viene deciso ~80 s dopo XEL… cioè dopo la chiusura della
   candela: su 900 s di decadimento totale, ~9% del tempo utile è già speso prima della prima
   decisione e ~14% prima dell'ultima (il decadimento *dentro* i primi 2 minuti non è
   misurabile con candele da 15 minuti — si misura sui tick registrati, vedi sotto). **Questa
   è la vera voce di costo della candidata: non CPU, latenza.**
3. **Con la correzione per quante formule ho guardato, il t non basta.** Ho scelto fra 29
   formule (il segno l'ha fissato il meccanismo, non i dati): t = 2,72 su 123 giorni → p a due
   code 0,0075; con Bonferroni su 29 ipotesi → **0,22**, su 58 (anche i segni) → 0,43. Non è
   un verdetto. È la candidata con il pre-vaglio migliore e con la finestra di conferma
   (`con26` + `nuovo`) **intatta**, perché non l'ho guardata.

**Perché non è un vicolo cieco travestito.** Non c'è l'occhio (nessuna forma, nessuna CNN,
nessun dizionario). Non c'è il bersaglio a barriera (uscita a tempo di sempre). Non c'è il
ranking (compito invariato, soglia di magnitudine per titolo, 10 posti, ordine alfabetico).
Non è multi-zoom (stessa candela da 15 minuti). E non è un riaddestramento: con zero
parametri non esiste la versione "riallenata". È l'unica delle candidate che **toglie**
capacità invece di aggiungerne.

**Cosa serve per misurarla e poi per farla girare.**
- Al banco: una `P` allineata alla griglia. Non si può prendere dalla cache esistente —
  **la griglia di `posti.py` non porta `vwap`** (ha `O`, `H`, `L`, `C`, `C_grezzo`, `P`,
  `ultima`, `nervo`, `V`). Va costruita come fa `posti.previsioni`: per ogni titolo
  `load_clean_series` dallo stesso DB, calcolare `-(close/vwap - 1)` sulla **serie grezza**
  (mai sulla `C` della griglia, che è `ffill`-ata), e riallineare con lo stesso `idx` e la
  stessa `ultima`. Poi `conto_griglia(d, P, soglia)` come da contratto, e
  `calibra_soglia` per il confronto a pari numero di operazioni.
- Al motore: un ramo "vista senza modello" in `ModelliCondivisi`/`previsione` (oggi entrambi
  danno per scontato un `.pt` con `state_dicts`, `mu`, `sd`, `cols`) — elenco puntuale al
  pezzo del codice, non mio.
- **Prima del deploy**: la prova di decadimento sui **tick registrati** —
  `data/prezzi_live/` ha 29 giorni (2026-06-23 → 2026-08-17), 30 titoli, 309 MB, con ora al
  microsecondo e size. Misurare il reso del segnale entrando a +0 s, +30 s, +60 s, +120 s
  dalla chiusura della candela. Se a +120 s è già mezzo sparito, questa vista chiede prima
  un giro più veloce, e allora:

**Il giro più veloce (prerequisito, e si paga da solo).** Misurato: `trades/latest?symbols=`
con 77 titoli = **0,45 s** contro 25,8 s a chiamarli uno per uno; una pagina di
`bars?symbols=` = **0,33 s** (le barre multi-simbolo paginano a ~1.000 righe: 35 giorni per
tutti i 77 = 48.464 candele in 60 pagine, 37,3 s — quindi scaricare tutto in blocco rende
poco, **tenere un buffer in RAM e chiedere solo la coda nuova rende tutto**: ~2.000 candele
al giorno = 2-3 pagine ≈ 1 s, stima dalla pagina misurata). Un giro così sta **sotto 5 s**
invece di 73-86, e **tutte** le candidate di questo file ci guadagnano. Anche questo è un
giro a due passate (prima raccogli, poi decidi), e vale la stessa identità misurata dal pezzo
CODICE — **l'ordine alfabetico delle decisioni resta identico**, quindi il confronto appaiato
con `gbm_fisso` non si allenta — con in più il vantaggio che qui la passata **riduce** la
latenza invece di aumentarla, perché accorcia la raccolta da 71 s a ~1,5 s. È la differenza
fra "passata gratis" e "passata utile": la §1 non la chiede, ma se arriva in questa forma la
ringrazia. Non è compito mio scriverla: è la cosa più redditizia che il pezzo del codice può
fare in questa tornata, e sblocca anche il gruppo B.

---

## 2. La previsione letta per differenza dagli altri 76 (e il bersaglio ripulito dal mercato)

> **Gruppo: B, così come è scritta.** La soglia cade su `|P − media|`, e il **livello** della
> media di candela entra nella decisione: la correlazione di rango 0,995 della candela
> precedente garantisce l'**ordine**, non il livello, quindi non basta. Esiste una variante di
> **gruppo A** — "prendi i primi N per `|P − media|`", che è solo un ordinamento e col trucco
> della candela precedente lascerebbe il motore intatto — ma cambia la semantica della
> selettività (un numero fisso di candidati per candela invece di una soglia di magnitudine) e
> va dichiarata come tale al banco.

**Cosa vedrebbe.** Oggi il modello guarda un titolo alla volta e non sa cosa sta facendo il
mercato: la sua stima contiene una parte comune a tutti i 77. L'idea: `P - media dei 77
nella stessa candela` ("quanto è convinto su QUESTO titolo più che sugli altri"), e la
versione profonda: riallenare gli alberi su un bersaglio ripulito (rendimento del titolo
meno il rendimento medio della candela), perché la parte di mercato è rumore che un modello
a un titolo non può prevedere. Attacca il vincolo esattamente dove è stato misurato.

**Da quali dati.** Le 77 previsioni che il giro calcola comunque. Niente download nuovo.

**Costo dal vivo.** Una media su 77 numeri: microsecondi. La passata costa **2,9 MiB e zero
secondi** (misura del pezzo CODICE) ma, con i download di oggi, sposta la prima decisione da
~1 s a ~73 s dopo la chiusura della candela; e costa **i tre cancelli** da replicare in
ordine fra passata 1 e passata 2, che è l'unico punto di questa tornata in cui si può rompere
un confronto senza vederlo. Con il giro veloce del §1 costa davvero zero.

**Il pre-vaglio: misurato, e dice quasi niente.** Tutto su griglia IEX 2026:

- la parte **comune** della previsione è solo il **7,7%** della sua varianza (92,3% è
  scostamento dalla media di candela) → gli alberi sono **già** quasi neutrali al mercato,
  per come sono fatte le 29 formule (rendimenti, distanze in %, oscillatori);
- a pari numero di segnali (soglia equivalente 0,0603) `P − media` condivide **85,5%** delle
  celle di `gbm_fisso` e ribalta la direzione in **0,1%** dei casi: cambia il 14,5% delle
  operazioni, cioè poco più di un taglio casuale della stessa dimensione;
- il **bersaglio** a 30 minuti è per il **12,5%** movimento comune e per l'87,5% residuo. Ma
  la previsione attuale correla +0,0045 col rendimento totale e **+0,0042** con quello
  residuo, e sulle celle di segnale indovina 50,51% sul totale contro **50,63%** sul residuo:
  **+0,12 punti**, un quinto dell'errore standard;
- la media di candela delle previsioni correla **+0,0059** col movimento medio del mercato:
  il modello non prevede il mercato — non lo prevede nemmeno un po'.

**Verdetto mio.** L'idea è giusta sul piano del vincolo e **sbagliata sui numeri**:
l'operazione di "togliere il mercato" è già quasi fatta dalle formule. Vale come
**controprova gratis dentro il banco** (è una riga: `P - P.mean(axis=1)`), **non vale un
bot**: un mese di conto finto per spostare lo 0,1% delle direzioni non insegna niente.
Il bersaglio residuo vale un addestramento solo se prima qualcuno spiega perché +0,12 punti
dovrebbero diventare qualcosa.

**Perché non è un vicolo cieco travestito.** Non è `gbm_rank`: il compito resta per titolo e
la soglia resta di magnitudine. È però, misurato, *molto meno nuovo di quanto sembri* — ed è
il tipo di candidata che il compito chiede di smascherare.

---

## 3. L'ampiezza: la stessa previsione, sapendo quanti altri titoli sono in segnale

> **Gruppo: B, senza scampo.** L'ampiezza è un numero trasversale che entra nel modello come
> feature, ed è il caso peggiore del 0,565: l'ampiezza della candela precedente dice poco di
> quella di adesso proprio nelle candele affollate, che sono quelle di cui la colonna dovrebbe
> parlare. Passata vera, tre cancelli, modello nuovo. Il conto del rischio è alto e il
> pre-vaglio (sotto) è rumore: è la combinazione peggiore del file.

**Cosa vedrebbe.** Il modello oggi non sa se il suo segnale su AAPL è solo (3 titoli in
segnale: idiosincratico) o in mezzo a una scampanata generale (40 titoli tutti long: un
movimento di mercato, cioè la parte che nessun modello a un titolo prevede). L'ampiezza e lo
sbilanciamento del libro sono una colonna che **non** è funzione dei dati del singolo titolo
→ informazione nuova per il modello, e un'informazione che *nomina* il vincolo.

**Da quali dati.** Le 77 previsioni del giro. Niente download.

**Costo dal vivo.** Due conteggi su 77 numeri: microsecondi. Come colonna di un modello
nuovo: un `predict` in più (0,5 ms/titolo, oppure **2 ms per tutti i 77 in blocco** contro 27
ms uno alla volta, misura del pezzo CODICE, numeri identici) e un pickle in più in RAM
(~863 KB) — trascurabili. Il costo vero è altrove: **passata (2,9 MiB, 0 s) + tre cancelli +
i +67 MiB di `import lightgbm`** se non li ha già pagati il bot a pickle del compito 0.

**Il pre-vaglio (sco26, prezzi tradeable, $/op).** Direzione e reso di `gbm_fisso` tagliati
per quanti titoli sono in segnale in quella candela:

| titoli in segnale | candele | segnali | direzione | $/op |
|---|---|---|---|---|
| 1-2 | 889 | 1.261 | 50,52% | +0,050 |
| 3-5 | 581 | 2.209 | 49,48% | −0,175 |
| 6-10 | 374 | 2.879 | 51,96% | +0,211 |
| 11-20 | 221 | 3.213 | 47,81% | −0,276 |
| 21+ | 120 | 3.285 | 51,20% | +0,439 |

E per sbilanciamento del libro (|long−short|/segnali, candele con ≥4 segnali): equilibrato
50,62%, medio 50,52%, a senso unico 50,43% — **piatto**. Col gregge 50,40%, contro il gregge
49,77%.

**Verdetto mio: rumore, non gradiente.** La forchetta 47,81 → 51,96 è larga ma **non
monotona**, e l'errore standard corretto per la correlazione dentro la candela è ±1,3 / ±1,7
punti su quei secchielli (§0): i salti stanno dentro il rumore, e un ordine non c'è.
Scarterei la colonna come vista. Una cosa però la dice: il libro è davvero a senso unico nel
**20,4%** delle candele con ≥5 segnali (mediana dello sbilanciamento 0,50), quindi la parte
di mercato nel P/L del conto non si media via come si spera. Chi vuole insistere lo faccia
come **filtro** (è una maschera, metro = tagli casuali) e lo porti al pezzo del filtro, non
come vista.

---

## 4. Il rango cross-sectional delle 29 formule

> **Gruppo: B, ed è l'esempio da manuale.** Sono esattamente gli z-score/ranghi che il pezzo
> CODICE ha misurato: con la candela precedente la correlazione media è **0,565** e crolla
> nelle candele a dispersione alta. Passata vera, tre cancelli, modello nuovo, +67 MiB se il
> processo non ha già lightgbm. Costo massimo del file, pre-vaglio contrario.

**Cosa vedrebbe.** Le stesse 29 formule, ma ognuna sostituita dal suo **rango fra i 77
titoli in quella candela**: "l'RSI di NVDA non vale 0,62, vale il 9° posto su 77". Il rango
non è funzione dei dati del singolo titolo → informazione nuova, e per costruzione rimuove
la componente comune dall'**ingresso**, cioè attacca il vincolo nel punto in cui è stato
misurato. Diverso da `gbm_rank`: lì cambia l'obiettivo (lambdarank) e il compito (ordinare i
titoli); qui l'obiettivo resta la regressione sul rendimento del titolo, la soglia resta di
magnitudine, il motore resta quello.

**Da quali dati.** Le 77 righe di formule che il giro calcola comunque.

**Costo dal vivo.** Una matrice 77×29 da ordinare per colonna: ~1 ms per giro (misura
d'ordine: `pandas.rank` su 2.233 numeri). Passata vera obbligatoria (gruppo B). Serve un
modello nuovo (nuovo pickle, nuovo `fine_addestramento`, `feed`).

**Il pre-vaglio: contrario, e con un meccanismo.** Su `sco26`, 204.677 celle, IC univariata
di ciascuna formula contro il rendimento a 30 minuti, valore grezzo contro rango:

- **media |IC| grezza 0,00584 → media |IC| col rango 0,00254**: il rango **dimezza e più** la
  relazione;
- migliora in **7 formule su 29**; peggiora nelle più informative: `roc` −0,0123 → −0,0009,
  `ret_4` −0,0110 → +0,0001, `ret_12` −0,0128 → −0,0029, `dist_ema20` −0,0090 → +0,0005,
  `dist_vwap` −0,0164 → −0,0100;
- sul bersaglio residuo stessa storia: 0,00365 grezza → 0,00263 col rango.

Il perché è leggibile e vale più dei numeri: le formule che predicono qui lo fanno con la
**grandezza** (una corsa grossa torna indietro), non con la **posizione in classifica**. Il
rango butta via proprio la grandezza. Nota a margine, misurata: le prime IC grezze
(`dist_vwap`, `ret_12`, `roc`, `intrabar`, `ret_4`, tutte **negative** = ritorno alla media)
sono **2-3 volte** più grandi dell'IC della previsione dei 277 alberi su IEX 2026
(+0,0045). È da lì che nasce la candidata §1.

**Verdetto mio.** La scarterei: il pre-vaglio è contrario e il meccanismo spiega perché.
Resta una porta aperta onesta — l'IC è un metro lineare e gli alberi non lo sono, quindi non
è una dimostrazione; ma pagare un addestramento e un mese di conto finto contro un
pre-vaglio contrario, no.

---

## 5. Lo stato lento: quello che sta fuori dalla finestra di 35 giorni

> **Gruppo: 0.** È una colonna **per titolo**, non trasversale: si legge una volta al giorno
> prima dell'apertura e dentro il giro è un `join` su una tabella di 77 righe. Nessuna
> passata, nessun cancello da replicare, nessuna sezione trasversale da ricostruire.

**Cosa vedrebbe.** La finestra del modello è di 35 giorni e la sua memoria più lunga è
`ema_200` su candele da 15 minuti, cioè **~7,7 giorni di borsa**, e `ret_26` = 6,5 ore. Dove
sta il titolo nel suo intervallo di 6 mesi, se è sopra o sotto la media a 200 giorni, come si
è mosso negli ultimi 3 mesi: **non è derivabile** da quello che scarica. È informazione nuova
per davvero, non una ri-codifica.

E attacca il vincolo nel punto giusto: lo stato lento è la dimensione in cui i 77 titoli sono
**meno ridondanti** di quanto siano a 15 minuti. Misurato su `sco26`: correlazione media fra
titoli **+0,081** per la distanza dalla media a 200 giorni (→ **10,8** titoli scorrelati
equivalenti), **+0,094** per il momento a 60 giorni (9,4), **+0,081** per la posizione
nell'intervallo a 126 giorni (10,8), contro **+0,133** dei rendimenti a 15 minuti (6,9).
Non è un salto, ma è l'unico asse di questo file in cui il numero del vincolo migliora.

**Da quali dati.** Candele **giornaliere**, non in casa: `data/raw/market.duckdb` arriva al
2026-09-16 e `market_iex_2026.duckdb` ha solo il 2026, quindi per `ema` lunghe serve
l'endpoint giornaliero di Alpaca (gratis, stesso token). Si legge **una volta al giorno,
prima dell'apertura**: lo stato lento non cambia dentro la seduta.

**Costo dal vivo.** 77 chiamate giornaliere a ~0,5 s = **~39 s una volta al giorno**, fuori
dai giri (il motore aspetta comunque la candela); oppure una multi-simbolo (1 anno × 77
titoli = ~19.250 righe ≈ 20 pagine × 0,33 s ≈ **7 s**, stima dalla pagina misurata). Dentro
il giro: **0 s**, è una tabella in RAM di 77 righe. **Non serve il giro a due passate.** RAM:
trascurabile.

**Il pre-vaglio: non condiziona, almeno non così.** Ho tagliato i segnali per quintile dello
stato lento (ritardato di un giorno, come si leggerebbe dal vivo), `sco26`, $/op su prezzi
tradeable:

- `gbm_fisso` per posizione nell'intervallo a 126 giorni: +0,256 / −0,038 / −0,108 / −0,032 /
  +0,141 (n ≈ 2.530 per quintile) — a U, non monotono;
- `gbm_fisso` per distanza dalla media a 200 giorni: +0,141 / +0,145 / −0,068 / −0,261 /
  +0,262;
- `-dist_vwap` (la candidata §1): +0,424 / +0,173 / +0,357 / +0,004 / +0,498 — **positivo in
  tutti**, ma senza gradiente.

**Verdetto mio: parcheggiata, non scartata.** È l'unica candidata con informazione davvero
nuova e costo davvero nullo dal vivo, ma in `sco26` non condiziona niente in modo leggibile:
non merita un bot in questa tornata. Merita **una colonna** nel prossimo modello che
qualcuno addestra comunque — costa un `join` — e merita di essere ri-misurata su una
finestra più lunga, perché 123 giorni sono pochi per un tratto che si muove in mesi (la
`gerarchia-misurabilita` dice esattamente questo). E un regalo l'ha già fatto: i 15
secchielli positivi della §1.

---

## 6. Strumenti nuovi, non orizzonti nuovi (tassi, dollaro, oro, petrolio, volatilità)

> **Gruppo: 0 con un preambolo.** La riga che ne esce è **identica per tutti i 77 titoli**
> nella candela: non è una sezione trasversale dei 77, è un dato esterno letto una volta per
> giro prima del ciclo. Nessuna passata, nessun cancello. Serve però un modello nuovo (quindi
> i +67 MiB di lightgbm, se non già pagati) e una colonna `settore` in ingresso perché
> l'interazione abbia senso.

**Cosa vedrebbe.** Il movimento di cose che **non sono fra i 77 titoli** e che non si possono
ricostruire da loro: tassi (TLT/IEF), dollaro (UUP), oro (GLD), petrolio (USO), volatilità
(VIXY). Un indice azionario largo tipo SPY **non** conta: è quasi la media dei 77, quindi è
già dentro (ed è la parte che la §2 ha misurato valere il 7,7%). I tassi no: nel 2022-2026 un
movimento del decennale gira i settori nel giro di minuti, e un bot che guarda un'utility
senza sapere cosa fanno i tassi legge il momento al contrario. Lo schema dei settori copre
77/77 (`shared/config/settings.py: TICKERS_BY_SECTOR`, 11 settori), quindi gli alberi
possono incrociare "settore × movimento dei tassi" — un'interazione che oggi è **invisibile**
al modello.

**Da quali dati.** Da scaricare: 15 minuti per 5 simboli. Lo storico è gratis con la chiave
attuale (SIP storico = Polygon, memoria `alpaca-dati-fonte`), e sono 5 simboli, non 77:
niente che somigli al problema dei 3 anni irrecuperabili.

**Costo dal vivo.** I 5 simboli entrano nella **stessa** chiamata multi-simbolo dei 77 (o in
una loro: 1 pagina = **0,33 s** misurata), e la riga che ne esce è **identica per tutti i 77
titoli** nella candela: si calcola una volta per giro. **Non serve il giro a due passate**
sui 77 — serve un preambolo di una chiamata. Se invece si restasse al download per simbolo
di oggi: +5 × 0,92 s = **+4,6 s** su 73, accettabile. RAM: 5 buffer in più, trascurabile.

**Pre-vaglio: non fatto, e lo dichiaro.** Richiede un download che non ho fatto (non volevo
lasciare dati nuovi nel progetto fuori dal mio compito). La ricetta per chi misura, già
dimensionata:

1. scaricare 15 min 2026 di TLT, UUP, GLD, USO, VIXY (IEX per coerenza col feed dei bot, SIP
   per la verità: entrambi, come in §1);
2. per ogni candela calcolare il rendimento a 1 e a 4 candele di ciascuno;
3. **senza addestrare niente**, tagliare i segnali esistenti di `gbm_fisso` (e della §1) per
   terzile di |movimento TLT| e per segno, **dentro ciascun settore**, e guardare il $/op con
   il metro del rumore del §0: se un gradiente monotono esiste almeno in due settori opposti
   (utility/immobiliare contro banche), allora la colonna vale un addestramento;
4. solo dopo, un modello nuovo con 29 + 10 colonne, con `fine_addestramento` e `feed` nel
   file.

**Perché non è un vicolo cieco travestito.** Non è il multiframe (non è lo stesso grafico a
un altro zoom: sono altri strumenti); non è la macro di `data/raw/market.duckdb` (che è
giornaliera e si ferma al **2026-06-08** — verificato — e che per di più dà **un numero
uguale per tutti i 77 titoli**, cioè un regime, non una vista); ed è la forma economica di
quello che brain/06 chiama da giugno "la prossima leva è informazione nuova".

---

# QUELLE CHE SCARTEREI, E PERCHÉ

**Il multiframe (le 29 formule ricalcolate a 30/60/120/300 min e un giorno).** Esiste già
tutto (`multiframe/`, `data/processed/timeframes/tf_*.parquet`, e `alpha_predittore._read_series`
legge i timeframe), costa poco dal vivo, e **non porta informazione**: una candela da 60
minuti è una funzione deterministica di quattro candele da 15 che stanno già nella finestra
scaricata. È la definizione di ri-codifica del §0, ed è anche il vicolo cieco già misurato
(multi-zoom in parallelo: 52,4% contro 52,5%, nessun guadagno). Sarebbe di gruppo 0, cioè
costerebbe poco anche in rischio: non la salva, perché a costo zero di informazione zero il
prodotto resta zero. L'unico pezzo di multiframe
che **non** è derivabile è la parte lunga (200 giorni), e quella l'ho messa a parte nel §5
proprio perché è un'altra cosa.

**La macro / il VIX come vista.** Due motivi, entrambi verificabili: (a) la tabella `macro`
del DB ha 1.826 righe dal 2021-06-09 al **2026-06-08** — è ferma da sei mesi e è giornaliera,
quindi dal vivo non esiste; (b) anche fresca, è **un numero uguale per tutti i 77 titoli
nella stessa candela**: non può distinguere un titolo dall'altro, può solo accendere o
spegnere il libro intero. Quella è la definizione di filtro di regime → va al pezzo del
filtro, non qui. (La parte utile — che la volatilità di mercato stia dentro `atr_pct`/`rv20`
di ogni titolo, correlati fra loro — è già nel modello: è il +0,133.)

**Qualunque forma dell'occhio.** Già misurato due volte: VQ-VAE da ricostruzione aggiunge ~0
(ablazione 24/06), occhio allenato a prevedere fa +1,83 contro +2,49 dei soli indicatori. Non
ho un motivo nuovo da scrivere, quindi non lo riapro.

**La microstruttura vera (tick, imbalance firmato, dimensione degli scambi).** È la versione
profonda della candidata §1 e la rispetto, ma: (a) dal vivo serve una chiamata trade per
titolo per giro → **+26 a +45 s** misurati, il giro raddoppia; via multi-simbolo si scarica
un quarto d'ora di scambi di 77 titoli, che sono centinaia di migliaia di righe (AAPL da sola
fa 1,2 MB di tick in un giorno in `data/prezzi_live/`) → decine di secondi, stima; (b) per
addestrare servirebbero anni di tick e in casa ce ne sono **29 giorni su 30 titoli**; (c) su
IEX l'imbalance si misura sul ~2-3% del volume. La candidata §1 è la parte di questa idea che
il feed regala gratis: la VWAP della candela è l'unica microstruttura già pagata.

**Le notizie.** Informazione nuova vera, e l'unica che potrebbe spostare il tetto del singolo
titolo. La parcheggio per onestà di bilancio, non per sfiducia: in casa non c'è storico, il
download è un progetto a sé, l'etichetta è rada (la maggior parte dei titoli non ha notizie
in un quarto d'ora qualunque) e non sarebbe misurabile nei tempi di questa tornata. Non va
scritta come "scartata" nel quaderno: va scritta come **non tentata in `dic26b`**.

**La coppia / lo spread (long il titolo, short il suo pari di settore).** Cambia il compito
(due gambe, esposizione diversa, $ diversi): non è una vista su un compito invariato, e
romperebbe il confronto appaiato con `gbm_fisso` che è l'unica cosa che rende leggibile
questa tornata.

**La persistenza (il segnale di adesso d'accordo con quello di 15 minuti fa).** È una
maschera che toglie operazioni, non una `P` diversa: per contratto è una **regola**, va al
pezzo del filtro, con i tagli casuali come metro. Aggiungo il motivo che la rende poco
promettente anche là: le formule del modello (`ret_4`, `ret_12`, `ret_26`, le distanze dalle
EMA) riassumono già il passato recente, quindi la previsione di 15 minuti fa è quasi
derivabile da quella di adesso.

**`P` in unità di ATR del titolo.** Non è informazione nuova (è una divisione per una colonna
già nella riga), ma cambia **chi** vince i 10 posti, quindi l'ho misurata perché costa zero:
a pari numero di segnali cambia il **23,3%** delle celle, e la direzione va **50,09%** contro
50,16% di `gbm_fisso`, reso +0,0050% contro +0,0065% (close/close, `sco26`). Non migliora. La
cito perché è la prova più economica dell'intero file ed è già fatta: non rifarla.

---

# IN SINTESI

| # | candidata | gruppo → il motore si tocca? | informazione nuova? | costo dal vivo (misurato) | pre-vaglio sco26 |
|---|---|---|---|---|---|
| 1 | `-dist_vwap` a zero parametri | **0** → solo un ramo "vista senza modello" | no — **meno capacità** | **<1 ms su 77**, 0 chiamate, 0 MiB | **$0,260/op IEX, $0,172 SIP** vs $0,044 |
| 5 | stato lento (200 giorni) | **0** → un `join`, letto una volta al giorno | **sì** (fuori finestra) | 7-39 s **fuori dai giri** | nessun gradiente: parcheggiata |
| 6 | strumenti nuovi (tassi, $, oro…) | **0 + preambolo** → una lettura prima del ciclo | **sì** (fuori dai 77) | **0,33 s/giro** + 67 MiB lightgbm | non fatto, ricetta scritta |
| 2 | `P` meno la media di candela | **B** → passata + tre cancelli (variante A possibile) | sì (gli altri 76) | 2,9 MiB, 0 s; latenza 1 s → 73 s | +7,7% di varianza comune: ~niente |
| 3 | ampiezza del libro come colonna | **B** → passata + tre cancelli + modello | sì (gli altri 76) | 2,9 MiB + 67 MiB + 2 ms | non monotono: rumore |
| 4 | rango cross-sectional delle 29 | **B** → passata + tre cancelli + modello | sì (gli altri 76) | 2,9 MiB + 67 MiB + ~1 ms | \|IC\| 0,0058 → 0,0025: contrario |

Ordinata così — prima il rischio sul motore, poi l'informazione — la classifica non cambia
verdetto ma diventa più netta: **tutte e tre le candidate che chiedono di toccare il motore
(gruppo B) hanno un pre-vaglio nullo o contrario, e la candidata col pre-vaglio migliore è
anche quella che non lo tocca.** Non capita spesso, e vale la pena dirlo prima che qualcuno
proponga di pagare la passata per la §3 o la §4.

Il bot `gbmfisso_vista_dic26b` lo darei alla **§1**, in **passata singola**, con tre
condizioni scritte: la soglia la ricalibra `banco.calibra_soglia` a pari selettività e a pari
numero di operazioni; il verdetto va dichiarato su **griglia GBM** e su **feed** (IEX e SIP
sono due numeri diversi, −34%); e prima del deploy si misura il decadimento nei primi 120
secondi sui tick di `data/prezzi_live/`, perché a +15 minuti l'edge è **zero** e il giro oggi
dura 73-86 secondi. Tiene ordine alfabetico, cancello a 64 candele ed entrata all'apertura
della candela dopo: nessuna delle rinunce che hanno reso `gbm_rank` non confrontabile.

Se la §1 viene bocciata da `con26`, il file resta utile per sottrazione: §2, §3, §4 e la parte
"condizionante" della §5 sono già pre-vagliate e negative, e nessuno deve rispenderci un mese.
