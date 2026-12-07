# Lavagna — tornata `dic26b` su `gbm_fisso`

Aperta il 2026-12-07. Si spunta mentre si lavora. Chi non è spuntato non è fatto.

## I quattro bot

Ognuno è `gbm_fisso` con **una cosa sola** cambiata. `gbm_fisso` resta vivo e intatto: è
il metro esterno.

| bot | cosa cambia |
|---|---|
| `gbmfisso_stop_dic26b` | solo lo stop vero a −$6 — il METRO |
| `gbmfisso_filtro_dic26b` | stop + un filtro che taglia operazioni |
| `gbmfisso_vista_dic26b` | stop + un altro modo di guardare gli stessi dati |
| `gbmfisso_doppio_dic26b` | stop + filtro + vista insieme |

Il metro non è un doppione: tutti e quattro portano lo stop, quindi senza un bot che
cambia **solo** lo stop gli altri tre misurerebbero due cose insieme e nessuno dei tre
sarebbe leggibile. Per sottrazione: filtro − metro = il filtro, vista − metro = la vista,
doppio − metro = le due leve insieme.

## Decisioni prese (non si ridiscutono senza un motivo nuovo)

- La leva `vista` **non è un riaddestramento**. Gli stessi alberi su candele più fresche
  sono un aggiornamento, non un passo avanti: nella famiglia ATR la differenza fra il
  modello di settembre e quello riallenato al 04/12 era t = 0,49 su 233 giorni appaiati,
  cioè niente. Si cerca un modo diverso di **leggere** gli stessi prezzi.
- La vista deve battere `gbm_fisso` **al banco, appaiata sugli stessi giorni e a pari
  selettività**, prima di andare dal vivo. Un cervello nuovo non si giudica in un mese:
  condivide poche operazioni col vecchio (il 9% nella famiglia ATR) e servirebbero ~3.800
  giorni di borsa. Il mese dal vivo serve a scoprire le rotture che il banco non vede.
- Un titolo fermato dallo stop non si riapre per quella giornata, su quel conto.
- `nato_il` si scrive solo dopo aver visto il primo giro vero della `dic26a` (07/12).
- Niente deploy su Hetzner da parte degli agenti. Si costruisce e si prova in locale.
- Nessuno tocca i 12 conti di produzione né i quattro bot della `dic26a`.

## Contratto fra i pezzi

- Il banco accetta **qualunque** griglia di previsioni: `conto_griglia(d, P, soglia)` fa
  `{**d, "P": P, "soglia": s}` e `simula_posti` non scrive mai dentro `d`. Chi inventa una
  vista deve solo produrre una `P` allineata alla griglia — il giudice non ha bisogno di
  capire da che modello è nata.
- Due modelli si confrontano a **pari selettività**, non a pari soglia: le soglie sono in
  unità diverse e non sono confrontabili. `banco.calibra_soglia` porta una griglia a pari
  numero di operazioni di `gbm_fisso`.
- Ogni modello nuovo porta nel file `fine_addestramento` (data ISO) e `feed`. Il pickle in
  produzione non li ha: senza quella data un modello allenato sul 2026 rende carta
  straccia ogni misura fatta sul 2026 e nessuno può accorgersene.
- Ogni verdetto nel quaderno dice **su quale griglia** è stato misurato. Le 184 righe
  esistenti sono tutte di `formule_atr` e vanno marcate così.
- Ogni filtro si confronta con tagli casuali della stessa dimensione; lordo = netto.
- `posti.py` e `banco.py` li modifica **solo** il pezzo del banco: gli altri li usano.
- `OMP_NUM_THREADS=1` prima di `import torch` in ogni file che unisce torch e LightGBM —
  altrimenti SIGSEGV secco, senza eccezione Python.

## I fatti di partenza

- `gbm_fisso` oggi: +533,14$ (+5,33%), 5.724 operazioni, 93 giorni di borsa
  (27/07→04/12). Mille alberi LightGBM (`models/predittore_gbm_15m_h2.pkl`, allenato il
  26/07 su candele SIP, 2026 mai visto) che leggono le 29 formule di `alpha_features`
  sull'ultima candela e stimano il rendimento in % a 30 minuti; apre sopra 0,0624
  (5% di selettività), ~61 operazioni al giorno.
- Le 29 formule del modello ATR e quelle del GBM sono **le stesse, nello stesso ordine**
  (verificato il 06/12): nel motore e nel banco il GBM costa solo il ramo `.pkl` e la
  soglia. Una vista con una riga di input diversa non ha questa fortuna.
- Il vincolo dominante, misurato il 26/07: correlazione media +0,22 fra i 77 titoli nella
  stessa candela → ~4,3 titoli scorrelati su 77, e 3,84M candele che valgono ~215.000
  esperimenti indipendenti. Il tetto informativo del singolo titolo a 15 minuti resta
  valido per chi guarda un titolo alla volta.
- Vicoli ciechi già misurati: l'occhio VQ-VAE da ricostruzione aggiunge ~0, l'occhio
  allenato a prevedere fa meno degli indicatori, il multi-zoom in parallelo non aiuta, il
  bersaglio a barriera esiste già e si chiama `gbm_barriera`.

## Quanto promette lo stop su `gbm_fisso` (misurato il 07/12 sulle 5.724 operazioni vere)

Scaricate da Hetzner in `data/processed/dic26b/gbm_fisso_operazioni_vere.csv`. Attenzione:
quel CSV ha due righe di piè di lista (`TOTALE`, `TOTALE_STOP_-6$`) — chi lo somma senza
scartarle ottiene il doppio. Nessuno in `operativo/` lo fa (la colonna del riepilogo nasce
dalla lista dei trade, il cruscotto legge solo il CSV dell'equity), ma gli script della
tornata devono saperlo.

| | |
|---|---|
| guadagno vero, uscita solo a tempo | +533,14$ |
| colonna ipotetica `-6$` (scrive −6,00 esatti) | +1.625,20$ |
| operazioni che lo stop avrebbe fermato | 873 su 5.724 (15,3%) |
| quelle 873 oggi, senza stop | −6.330,06$ |
| le stesse con −6,00 esatti | −5.238,00$ |
| loro guadagno vero: minimo / mediana | −46,68$ / −6,63$ |

Il guadagno dello stop non viene dal fermare operazioni mediocri — la mediana di quelle 873
è −6,63$, cioè finiscono comunque appena sotto la soglia — viene dal **tagliare la coda**,
fino a −46,68$ su una singola operazione.

**CORRETTO il 07/12 dal pezzo BANCO: la forchetta contiene lo zero.** La mia stima a
+1.100$ (colonna ottimista meno $0,60 per stop, preso dalla memoria di progetto) era
l'estremo ottimista. Misurato sulle 5.146 operazioni che hanno `min_pnl_osservato`: 870
(16,9%) hanno toccato −$6, guadagno vero −6.306,93$. Con riempimento a −6,00 esatti fa
**+1.086,93$**; con riempimento al minimo che il bot ha davvero visto fa **−3.017,54$**.
Forchetta larga 4.104$: **il segno del guadagno dello stop non è stabilito**, e il +1.087$
è il massimo teorico, non l'aspettativa. Lo sforamento misurato su questo conto è **2,91$
mediani** (media 4,72$, peggiore 47,56$), quasi cinque volte gli 0,60$ che la memoria di
progetto porta dallo studio sui tick. Nel quaderno come
`stop_6_forchetta_dal_riempimento_vero`.

Per il bot METRO, una cosa da non confondere: la griglia ferma il 20,1% delle operazioni
contro il 16,9% vero, perché la griglia vede il minimo dentro la candela mentre il bot
campiona a 60 secondi. I due numeri non sono confrontabili: conta il 16,9%.

E resta un conto controfattuale, che il bot `gbmfisso_stop_dic26b` serve a sostituire con
un numero vero: qui si suppone tutto il resto identico, mentre dal vivo una posizione
fermata **libera un posto** che il motore riempie con un altro titolo, e la regola "il
titolo fermato non si riapre oggi" cambia la giornata. Il controfattuale dice solo che la
domanda vale la pena di essere fatta.

## Imparato il 07/12 — correzioni e trappole

**Il banco riproduce la struttura, non il livello.** Rigiocando `gbm_fisso` sulla griglia:
5.735 operazioni contro 5.724 vere, 93 giorni contro 93, finestra esatta — ma +275,73$
contro +533,14$ (il 52%). Non è un bug: sulla stessa griglia `formule_atr` ridà al
centesimo il controllo del 17/09 (+212,32$ contro +212,29$ scritti allora), e anche là il
conto vero era più alto. Il perché: l'edge è **1,04 punti base per operazione** mentre la
differenza di prezzo fra simulazione e riempimenti veri è **2,8 punti base** — l'edge è
più piccolo dell'errore di misura dello strumento. Basta una distorsione sistematica di
0,50 bp a favore del bot per spiegare tutto lo scarto.

**L'appaiamento cella per cella, col CSV vero: le decisioni combaciano.** 5.687 operazioni
appaiate su `(ticker, ts_entrata)` — il 99,2% della griglia e il 99,4% delle vere — con
**direzione concorde al 100,00%** e quantità identica nel 99,2%. Il banco rigioca le
decisioni di `gbm_fisso`, non una loro approssimazione.

**Lo scarto di −257,41$ si ricostruisce esattamente**: prezzo d'entrata 85,19$, prezzo
d'uscita 94,95$, quantità 0,75$, operazioni non appaiate 78,84$. Il prezzo è il 70%.

**E non è una distorsione sistematica: è rumore.** Il riempimento vero sta a +0,397 punti
base a favore del bot, ma con **mediana esattamente 0,000** e deviazione standard 28,48 bp
→ t = 1,05, e le differenze sono correlate dentro il giro, quindi la t vera è più bassa.
Il vantaggio di prezzo del bot **non è distinguibile dalla fortuna**. E il ritardo non
c'entra: la correlazione fra i secondi di ritardo e i punti base a favore è **+0,0068**.
(Confermato intanto che `ts_entrata` è l'apertura della candela, passo della griglia 900 s:
i 973 s sono 73 s dopo la chiusura.)

**La conclusione che conta, e che cambia come si leggono i conti.** L'edge di `gbm_fisso` è
1,04 bp per operazione; il rumore di dove cade il riempimento ha deviazione standard
28,5 bp. Lo strumento ha un errore 25 volte più grande della cosa che misura. Quindi
**257$ dei 533$ veri sono dove sono caduti i riempimenti, e statisticamente sono zero: la
parte riproducibile di `gbm_fisso` sulla finestra live è +275,73$ (+2,76%), non +5,33%.**
Va saputo prima di giudicare i quattro bot per sottrazione da un metro che per metà è
fortuna.

**Decisione della tornata:** il banco si usa per **differenze appaiate sulla stessa griglia
e con la stessa convenzione di prezzo**. Mai per prevedere il livello di un conto dal vivo,
mai per confrontare un totale del banco con un totale vero. Una distorsione di 0,50 bp
sposta il livello di 514$ e la differenza appaiata di 20,71$: venticinque volte meno. È la
ragione per cui il conto-metro esiste. Nel quaderno come
`decisione:il_banco_misura_differenze_non_livelli`.

**Il controllo anti-divergenza dei filtri era cieco — chiuso il 07/12.** `filtri_tornate.verifica_non_divergenza`
sonda con **un solo titolo**: una regola trasversale passa il controllo e dal vivo decide
un'altra cosa. Dimostrato con una regola finta: banco 50,1% delle celle, live 0,0%, e la
verifica dice «identici», senza nessuna eccezione. Chiuso: la matrice finta
ora è N giri × 4 titoli con i bordi sfasati di titolo in titolo, i settori sono diversi
fra loro e il confronto è cella per cella (800 celle, 83 ms, `titoli < 2` è un errore).
La regola finta trasversale adesso viene beccata al giro 3; `stoch_alto`, `nulla` e
`fine_giornata` passano; le 45 prove di `motore_tornate.py --prove` passano e nessuno
stato è stato scritto. Sistemata anche una seconda cecità sugli assi: `_MatriceFinta`
passava `settore` lungo quanto i giri invece che quanto i titoli.

**Il giro a due passate è gratis, e forse non serve.** La contesa dei dieci posti **non è
fra i bot**: `ContoVirtuale.apri` guarda solo sé stesso e nel `giro` i bot non condividono
nulla tranne i prezzi. Spostare un bot in una seconda passata sugli stessi titoli nello
stesso ordine è un'identità per ogni conto; tenere l'ultima riga di formule dei 77 titoli
costa 2,9 MiB (i dataframe interi 26,4) e il GBM in blocco su 77 righe fa 2 ms contro 27.
Il rischio non sono i posti: sono i **tre cancelli** del ciclo (due saltano prima delle
uscite, due dopo), che la passata 1 deve registrare come motivo e la passata 2 rispettare
nella stessa posizione.
E prima di scrivere una riga: se la vista si limita a **ordinare** i titoli, la sezione
trasversale della candela precedente basta (su 397 giri veri: correlazione di rango 0,995,
primi dieci al 96%) e il motore **non si tocca affatto**. Solo se i numeri trasversali
entrano nel modello come feature serve la passata — lì la correlazione scende a 0,565, e
crolla proprio nelle candele a dispersione alta. Quindi `giro` non si riscrive prima di
sapere che forma ha la vista.

**Numeri da correggere.** Il pickle di `gbm_fisso` ha **277 alberi**, non mille
(`best_iteration_ = 277`, il resto è early stopping). I messaggi orari con due tornate vive
sono **14**, non 13 (12 conti + un blocco per famiglia); 17 è il caso in cui i bot restano
dimenticati nel registro. E il tetto dei 38 caratteri lo decide la **prima colonna**:
`GBM fisso (rif)` fa 43 caratteri, `GBM (rif)` ne fa 37 — quindi etichette dei bot
invariate (METRO/FILTRO/VISTA/DOPPIO), famiglia nella testa del blocco (prosa, senza
tetto), etichetta corta da ≤4 caratteri solo per la riga del riferimento, e il riferimento
dichiarato nel registro.

**Fragilità trovata di passaggio:** `models/decisione/filtro_gbm_15m_h2.json` non è in git.
È la soglia di un conto di produzione: su un clone pulito cadrebbero sia
`esperti.soglia_migliore` sia `posti.soglia_al_5`.

**Cose da non fare**, misurate: non toccare `soglia_del_bot` (funziona così com'è, incrocio
compreso, purché `carica` metta `soglie` e `soglia_5` nel dizionario); non mettere la vista
in un processo nuovo (il solo `import lightgbm` costa +67 MiB sopra numpy+pandas+torch);
non allungare le etichette dentro il `<pre>`; non tenere i dataframe interi; e **non usare
`--collaudo` per provare** — scrive uno stato per ogni bot vivo, ed è così che sono nati
gli stati fantasma del 05/12. Gli strumenti giusti sono `--prove` e `prova_telegram.py`,
che però si rompe appena i quattro nomi entrano nel registro (`KeyError: None`, poi
`KeyError: 'vista'`) e va rimesso in piedi per primo: è l'unico che può spuntare la casella
«i 12 conti e la `dic26a` identici a prima».

**Due buchi di copertura**, da chiudere prima del deploy: `giro` non ha nessun test
(`prove()` prova registro, filtro, conto e modelli, non il ciclo — ed è lo strumento di
misura dei quattro bot `dic26a` già vivi); e il riferimento è uno solo in sette posti
(`notifiche_telegram.py:40,121-128`, `resoconti_periodici.py:79-84`,
`bot_comandi.py:239-245,255-256,300`, `confronto_tornate.py:111,160`), quindi i bot GBM
finirebbero appaiati con `formule_atr` e la riga appaiata spariría senza avviso.

## Le viste candidate (consegnate il 07/12 — `dic26b/viste.md`)

Il metro misurato sul pre-vaglio (solo sco26, `con26` e i giorni freschi lasciati intatti
per il banco): `gbm_fisso` indovina il 50,07% e rende **$0,044 per operazione** su prezzi
tradeable.

**La prima in lista non è un modello: è `-dist_vwap`.** Si vende la candela che ha chiuso
sopra il suo prezzo medio scambiato. Zero parametri stimati, nessun addestramento.
**$0,260/op su IEX e $0,172 su SIP** contro $0,044 (t = 2,72 e 1,73 su 123 giorni; 55/77 e
44/77 titoli positivi). Costa **meno di 1 ms** su 77 titoli, zero chiamate in più, zero
RAM, nemmeno i +67 MiB di lightgbm, e non tocca il motore. Attacca il vincolo dal lato
della capacità, strada mai provata in questo progetto.

Le tre avvertenze, scritte e non nascoste: il feed vale **−34%** dell'edge (il conto
virtuale su IEX mostrerà più del vero); entrando **15 minuti tardi l'edge è zero**
($−0,002/op), quindi il costo vero è la latenza e non la CPU; e con Bonferroni su 29
formule il p sale a 0,22 — non è un verdetto, è la candidata col pre-vaglio migliore e la
conferma ancora intatta.

**Parcheggiate, non scartate:** lo stato lento a 200 giorni (7-39 s una volta al giorno
fuori dai giri, l'unico asse dove la ridondanza fra titoli migliora, ma in sco26 non
condiziona niente) e gli strumenti nuovi — tassi, dollaro, oro, petrolio, volatilità
(0,33 s per giro misurati, storico gratis su Alpaca, informazione davvero nuova, pre-vaglio
dichiaratamente non fatto).

**Scartate con il numero:** `P` meno la media di candela (la parte comune della previsione
è solo il 7,7%); bersaglio ripulito dal mercato (+0,12 punti, un quinto dell'errore
standard); ampiezza del libro (non monotona, dentro il rumore); **rango trasversale delle
29 formule** (|IC| medio da 0,0058 a 0,0025, migliora in 7 su 29 — il segnale sta nella
grandezza, non nella classifica: è la risposta negativa alla direzione che avevo messo
prima in lista nel piano).

**Scartate col motivo:** multiframe (una candela da 60 minuti è derivabile dalle quattro da
15 già scaricate), macro e VIX (tabella ferma al 2026-06-08 e un numero uguale per tutti i
77 titoli → è un filtro di regime, va al pezzo del filtro), l'occhio in ogni forma,
microstruttura a tick, coppia/spread (cambia il compito). Le notizie non sono state
tentate, e non sono bocciate.

**Il risultato strutturale:** tutte e tre le candidate che chiederebbero di toccare il
motore hanno pre-vaglio nullo o contrario, e quella col pre-vaglio migliore non lo tocca
affatto. Quindi `giro` non si riscrive.

## La latenza — e una sintesi mia che il banco ha smontato

Avevo scritto che il buco fra simulazione e realtà e il decadimento di `-dist_vwap` erano
lo stesso fatto visto da due lati. **Non lo sono.** Il banco ha misurato che il vantaggio
di prezzo del conto vero ha mediana zero e non correla col ritardo (+0,0068): entrare 15
minuti più tardi **non costa sistematicamente** a `gbm_fisso`, il cui edge da 1 bp è
sepolto nel rumore da 28 bp. Il decadimento a 15 minuti misurato dal pezzo viste è una
proprietà di **quel segnale** (`-dist_vwap`), non della meccanica dei riempimenti. Le due
misure restano valide separatamente; la sintesi era mia e sbagliata.

Resta vero che per `-dist_vwap` il costo è la latenza e non la CPU, e che c'è il modo di
accorciare: `trades/latest?symbols=` con 77 titoli risponde in **0,45 s**
contro 25,8 s a chiamarli uno per uno, e con un buffer in RAM che scarica solo la coda
nuova un giro passerebbe da 73-86 s a **sotto i 5**. Non è nello scopo della `dic26b`, ma
è la leva più grande emersa oggi **per quel segnale**, e si misura in settimane come un
cambio di uscita, non in anni come un cervello nuovo.

## Le altre misure del banco (07/12)

**La sovrapposizione è 31%, non il 9% che avevo scritto nel piano.** `gbm_fisso` e
`formule_atr` condividono 4.560 operazioni su ~14.500 (concordi di verso al 99,5%), il
35-46% dei segnali, e le previsioni correlano a +0,629. Un terzo delle operazioni sono
letteralmente le stesse. Il 9% era la sovrapposizione fra il modello ATR su SIP e su IEX,
cioè due versioni dello stesso cervello: un'altra cosa.

Conseguenza: il quaderno esistente è **informazione utile** per il GBM, ma **un verdetto
non si trasferisce**. `stoch_alto` è al 93° percentile in con26 su `formule_atr` e al
**77°** sulla griglia del GBM; sui giorni freschi passa da 67° a 47°, e la t appaiata nella
finestra live da +0,21 a **−0,52**. Quello che si trasferisce è la **taglia** di un filtro
sugli indicatori: blocca l'83,5% dei segnali su entrambe le griglie.

**Avvertenza per la prima vista, da scrivere nel registro:** `gbm_fisso` meno `formule_atr`
sulla finestra live fa −86,24$ su 93 giorni con sd 44,34$ al giorno → t = −0,20, e per
arrivare a |t| = 2 servirebbero **9.145 giorni di borsa, circa 36 anni**. `verdetto_griglia`
scriverà `non_misurabile` da solo, ed è giusto così.

**Igiene del quaderno:** da 184 a 191 righe, nessuna riscritta, e ogni verdetto nuovo porta
`misurato_su`. `quaderno.senza("misurato_su")` ora torna vuoto (184 `formule_atr`, 4
`gbm_fisso`, 1 entrambe). Chi scrive un verdetto passa da `banco.main()`, altrimenti la
voce nasce senza quel campo — è già successo una volta oggi ed è stata annotata a posteriori.

## Il filtro: BOCCIATO. `gbmfisso_filtro_dic26b` non nasce (07/12)

Proposta unica, `stoch_estremi`: tieni `stoch_k < 20` oppure `>= 80`, salta il centro.
Nata da un fatto che nessuna riga del quaderno conteneva — sul GBM rende anche la coda
**bassa** (0-10: +$0,32 per segnale; 90-100: +$0,37; centro 20-80: −$0,06) — e con le
soglie non cercate (80 è quella di `stoch_alto`, 20 il suo specchio).

Tiene 10.472 segnali su 27.203 (38,5%): il conto passa da 61,7 a 34,1 operazioni al giorno
nella finestra live. Guadagno per operazione: sco26 da −0,0920 a **+0,1431**, con26 da
+0,0232 a +0,1275, live26 da +0,0481 a +0,0591, giorni freschi da +0,1213 a **+0,1057,
cioè peggio**.

Contro 150 tagli casuali della stessa dimensione: sco26 **95,3° percentile** (appaiata
+$1.347, t +3,16 su 123 giorni) ✓, con26 92,0° ✗, finestra live appaiata −$88 con t −0,25
✗, giorni freschi 64,7° e sotto il base ✗, e **1° semestre 2025 al 6,7°, cioè perde contro
il caso** — la stessa firma di `stoch_alto`. Bocciata.

**Perché una sola ipotesi e non venti.** Su 1.125 tagli esplorati (30 colonne comparabili)
solo 9 hanno l'insieme bloccato in perdita in tutti e tre i periodi, e **nessuno** soddisfa
insieme il percentile in sco26+con26 e la t della finestra live: i due criteri tirano in
versi opposti. Le tre sole con t live ≥ 2 regalano sco26. Unire `stoch` e `aroon` sarebbe
passato sulla carta e **non è stata proposta**: è la macchina che nell'autopsia del 16/10
produsse 83 regole positive in scoperta e 0 su 10 in conferma.

**Cosa resta vero.** La struttura di `stoch_k` non è rumore puro (95,3° percentile, t +3,16,
51 titoli su 77, 10 settori su 11, robusta da 10/90 a 30/70) ma è **temporalmente
instabile**: c'è nel primo semestre 2026, si attenua nel secondo, scompare dopo il 16/10,
è rovesciata nel 2025. Con l'edge a 1,04 punti base e l'errore dello strumento a 2,8, un
filtro per `gbm_fisso` non lo trova un'esplorazione più fine sugli stessi dati: lo trova
informazione nuova, o una finestra live più lunga.

**Avvertimento che vale oltre questo pezzo:** l'esplorazione sui segnali dava sco26 a
+$161, il conto rigiocato fa −$723,53. I dieci posti e la coda alfabetica cambiano il
**segno**, non solo la scala. Nessuna misura fatta sui segnali vale come misura sul conto.

## Dove siamo alla chiusura dei quattro pezzi (07/12)

| bot | stato |
|---|---|
| `gbmfisso_stop_dic26b` — il METRO | **in piedi**, ed è l'unico che un mese può giudicare |
| `gbmfisso_filtro_dic26b` | **non nasce**: nessuna ipotesi ha passato il banco |
| `gbmfisso_vista_dic26b` | **non nasce**: `-dist_vwap` crollata in conferma |
| `gbmfisso_doppio_dic26b` | **non nasce**: senza filtro non c'è niente da incrociare |

Sul bot `vista` c'è una cosa da dire con precisione, perché è una distinzione e non un
dettaglio. La candidata col pre-vaglio migliore, `-dist_vwap`, **non è un altro modo in cui
`gbm_fisso` guarda i dati**: è un segnale che non usa il GBM e nemmeno un modello. Come
leva su `gbm_fisso` vale zero; come **esperto nuovo** è la cosa più interessante uscita
oggi, e va misurata e decisa come tale, non infilata in questa tornata. Quindi la leva
`vista`, per come l'avevamo definita, oggi **non ha una candidata**.

## `-dist_vwap`: la conferma l'ha smontata (07/12, 14:12)

Misurata dal percorso canonico del banco, a pari selettività e a pari numero di operazioni,
con 150 griglie finte come analogo dei tagli casuali. Nel quaderno come
`griglia:vista_dist_vwap`, esito **`non_misurabile`**.

| periodo | `gbm_fisso` | `-dist_vwap` | t appaiata |
|---|---|---|---|
| sco26 (il pre-vaglio) | −723,53$ | **+1.813,98$** (a pari op. +2.331$) | +3,67 · percentile 100° |
| con26 (la conferma) | — | — | **−1,06** |
| giorni freschi | — | — | **−0,23** |
| finestra live | — | — | −0,40 (per \|t\|=2 servirebbero ~9,2 anni) |

Guadagno per operazione in scoperta: da −0,092 a **+0,292**, vinte dal 49,3% al 52,5%,
centesimo percentile contro le griglie finte. Poi, nei periodi che il pre-vaglio non aveva
toccato, il segno si rovescia e la differenza non è distinguibile dal rumore in **nessun
verso**.

**E il quaderno lo aveva già detto.** Quattro regole della famiglia `dist_vwap` sono già
bocciate dall'autopsia del 16/10, tutte con la stessa motivazione — «scoperta +300,4$ ·
conferma −94,9$. Non tiene in conferma». L'uso era diverso (filtro allora, segnale adesso),
quindi non era una ripetizione vietata, ma la famiglia aveva una storia.

## La lezione della giornata — e una differenza che avevo appiattito

Avevo messo `stoch_estremi` e `-dist_vwap` nella stessa tabella come se fossero la stessa
curva. **Non sono lo stesso difetto**, e la distinzione cambia cosa si fa dopo:

| | pre-vaglio | conferma | giorni freschi | che forma ha |
|---|---|---|---|---|
| `stoch_estremi` | 95,3° | 92,0° | 64,7° | **degrada piano** — selezione e basta |
| `-dist_vwap` | 100,0° | **12,7°** | 69,3° | **crolla e risale** — qualcos'altro |

`stoch_estremi` è rumore che ha passato il filtro che gli abbiamo costruito addosso.
`-dist_vwap` ha qualcosa di vero nel 2025 e in `sco26` (99,3° e 100,0° percentile contro le
griglie finte) che **si spegne proprio nei 110 giorni puliti**. Per questo è `bocciata` ma
non è un vicolo cieco da chiudere: per riaprirla servono candele **SIP** e la prova di
decadimento sui tick di `data/prezzi_live/`, non altri giorni di IEX.

**Il numero che decide.** A pari operazioni di `gbm_fisso`: l'edge è +$0,2909 per operazione
**dentro** la finestra su cui la formula è stata scelta (sco26, 123 giorni, 8.013 operazioni)
e **+$0,0430 fuori** (2026 H2 più tutto il 2025, 22.161 operazioni). Sei volte e otto più
piccolo: cioè come `gbm_fisso`, non più di `gbm_fisso`.

**E nell'unica finestra pulita per entrambi** — il 2026 dal 01/07, perché la vista è scelta
su sco26 e il GBM ha `TRAIN_END` 2025-06-30 e `VAL_END` 2025-12-31 — la vista **perde**:
−$0,0529 per operazione contro +$0,0569, −$740,16 appaiati su 110 giorni, t −0,98, meglio
solo nel 42,7% dei giorni, direzione 51,07% contro 51,76%.

**Il pre-vaglio è riprodotto**, ed è questo che rende credibile il resto: lo stesso codice
che dà +0,29 dove il pezzo viste ha guardato dà −0,11 dove non ha guardato. La caduta non è
un artefatto dell'impianto di misura.

## Due cose di metodo che valgono oltre questa tornata

**Quello che sporca un periodo non è l'addestramento: è la selezione.** `-dist_vwap` ha zero
parametri, quindi sarebbe stato naturale scrivere «nessun addestramento» nel suo
`fine_addestramento`. Sarebbe stato il buco peggiore della tornata: il banco esclude dal
giudizio i periodi coperti da quel campo, e con il campo vuoto `sco26` sarebbe rientrato e
il verdetto sarebbe diventato spettacolare (t +4,25) invece che negativo. Il campo è stato
scritto `2026-06-30` — la data in cui la formula è stata **scelta** — e la cosa è inchiodata
nel collaudo (prova 9), che fallisce se qualcuno lo svuota.

**Una trappola evitata sul 2025.** La t appaiata −2,66 sul primo semestre 2025 non è una
prova contro la vista: quel semestre è il **training di `gbm_fisso`**, dove il metro ricorda
invece di prevedere (+$0,4603 per operazione, con aprile 2025 a +$1,47). È proprio perché il
baseline studia il 2025 che i periodi che decidono sono sco26 e con26.

**E un limite del giudice, da sanare:** `verdetto_griglia` non distingue «non lo so» da «si
sgonfia» — il cancello della potenza scatta prima e scrive `non_misurabile` in entrambi i
casi. Qui il giudizio è stato scritto a mano accanto (`giudizio:vista_dist_vwap_non_regge`,
`bocciata`), ma è un cancello che manca al banco.

## Il meccanismo probabile (ipotesi dichiarata, non misura)

Su un feed che vede il 5% del volume, la distanza del close dal baricentro della candela è
in buona parte **rumore di stampa**, e il rumore di stampa non si scambia: il cancello di
questa tornata ha misurato che il riempimento vero si scosta dall'apertura di candela con
deviazione standard 28,5 punti base — la stessa grandezza che quella formula legge. Il
riempimento è pescato dalla stessa distribuzione rumorosa che genera il segnale. Due pezzi
indipendenti sono arrivati a scriverlo.

Le due correzioni note e non ancora contate spingono nello stesso verso: il feed vale −34%
dell'edge e la griglia del banco **è IEX**, cioè quello che lo gonfia (su SIP il pre-vaglio
dava già t 1,73, sotto la soglia di 2,0); e l'edge è spento a +15 minuti, mentre il motore
riempie a 73 secondi mediani dopo la chiusura, in ordine alfabetico.


## I compiti

### 0 — La griglia del GBM e la prova che significa qualcosa
- [x] ramo `.pkl` in `posti.previsioni` (pickle, nessuna normalizzazione) — il ramo `.pt` resta bit-esatto
- [x] la griglia riproduce la STRUTTURA del conto vero (99,2% appaiate, direzione 100%); il livello no, e il perché è misurato —
  appaiate 5.687 su (ticker, ts_entrata), **direzione concorde 100,00%**, qty identica
  99,23%; scarto di 257,41$ decomposto al centesimo (70% prezzo di riempimento, 31%
  operazioni non appaiate). Il riempimento vero sta a **+0,397 bp** a favore del bot, con
  mediana 0 e **t = 1,05**: fortuna, non vantaggio. Il banco non è rotto — su `formule_atr`
  ridà il controllo del 17/09 al centesimo (2.511 op, +212,32$ contro +212,29$ documentati).
- [x] quante operazioni condividono `gbm_fisso` e `formule_atr` (quanto vale il quaderno) —
  **31%** delle operazioni (4.560 su 14.496/14.691, concordi di verso 99,5%), 35-46% dei
  segnali, correlazione delle previsioni +0,629. Molto più del 9% fra ATR su SIP e su IEX:
  il quaderno esistente è informazione utile, ma un verdetto **non** si trasferisce
  (`stoch_alto`: con26 al 93° percentile su `formule_atr`, al 77° sul GBM).
- [x] in più: `giudica()` parte da una griglia scelta (`--sopra`), `misurato_su` in ogni
  verdetto nuovo, le 184 righe vecchie marcate con un'annotazione (append-only, mai
  riscritte), 3 blocchi di prove nuovi nel collaudo (6, 7, 8)

### 1 — Le viste
- [x] le candidate, in ordine, ognuna col costo dal vivo su 77 titoli in 60 secondi → `dic26b/viste.md`
- [x] `-dist_vwap` misurata appaiata a pari selettività **e a pari operazioni**, contro
  `gbm_fisso` (`--sopra`), 150 griglie finte, 2026 + 2025 → verdetto canonico
  `non_misurabile` (cancello della potenza) + giudizio **NON REGGE**
- [x] verdetto di ognuna nel quaderno, bocciature comprese → `griglia:vista_dist_vwap`
  (canonico) e `giudizio:vista_dist_vwap_non_regge` (`bocciata`), entrambi con
  `misurato_su: gbm_fisso`

**ESITO DELLA LEVA VISTA — si sgonfia.** L'edge di `-dist_vwap` è **+$0,2909/op dentro**
la finestra su cui è stata scelta (`sco26`) e **+$0,0430 fuori** (2026 H2 + tutto il 2025,
22.161 operazioni): **6,8 volte più piccolo**, cioè come `gbm_fisso` e non più di lui.
Nell'**unica finestra pulita per entrambi** (2026 dal 01/07 — la vista è scelta su `sco26`,
il GBM ha `TRAIN_END` 2025-06-30) la vista **perde**: −$0,0529/op contro +$0,0569,
**−$740,16 appaiati su 110 giorni, t −0,98**, meglio solo nel 42,7% dei giorni; su `con26`
da sola **12,7° percentile** contro le finte. Il pre-vaglio è riprodotto (`sco26` +0,2909,
100° percentile, t +4,25): lo stesso codice che lo riproduce dà −0,11 dove il pre-vaglio non
ha guardato. Il 2025 **non** la salva e la sua t −2,66 non è una prova contro di lei:
`1sem25` è il **training** del GBM. Due correzioni note spingono ancora giù: **feed −34%**
(la griglia è IEX, su SIP t = 1,73 sotto il `T_MIN`) e l'edge **spento a +15 min** mentre il
motore riempie a 73 s mediani in ordine alfabetico. Dettagli → [`dic26b/banco.md`](dic26b/banco.md) §5.2.

→ **la tornata `dic26b` resta col solo conto-metro**: il filtro è bocciato e la vista non
regge. Non è un vicolo cieco da chiudere (percentili 99,3 in `1sem25` e 100,0 in `sco26`
dicono che un effetto c'è): per riaprirla servono candele **SIP** e la prova di decadimento
sui tick di `data/prezzi_live/`, non altri giorni di IEX.

### 2 — Il filtro — CHIUSO: bocciato, il bot non nasce
- [x] ipotesi lette contro il quaderno, non riproposte da zero
- [x] giudicate sulla griglia del GBM, contro tagli casuali della stessa dimensione
- [x] verdetto nel quaderno (righe 189, 192, 193)

### 3 — I pezzi che mancano nel codice
- [x] elenco verificato per un bot GBM
- [x] elenco verificato per un bot con una riga di input diversa (il giro a due passate)

### 4 — Motore, registro, Telegram — COSTRUITO (07/12, → `dic26b/costruzione.md`)
- [x] ramo `.pkl` in `ModelliCondivisi` e in `previsione` — `carica` smista sul suffisso e
  mette una `stima` già pronta nel dizionario, `previsione` è una riga sola. Il percorso
  `.pt` è **bit-esatto** (uguaglianza `==` su righe casuali contro la funzione di prima), e
  la previsione del `.pkl` è identica a quella del conto in produzione (`esperti.py`).
- [x] `soglia_del_bot` incrocia la soglia dichiarata con `filtro_gbm_15m_h2.json` —
  **diff zero righe** su quella funzione, come previsto: le basta trovare `soglie` e
  `soglia_5`, e il ramo `.pkl` glieli mette dallo sweep. Torna 0,0624. Se quel JSON manca,
  errore che lo nomina → bot SALTATO col motivo nel log, gli altri quattro girano (provato).
- [x] la riga nel registro — **un bot solo**, `gbmfisso_stop_dic26b`, con 277 alberi, soglia
  0,0624 dichiarata, filtro `None`, stop 6,0, `riapre_dopo_stop=False`, `da_confermare=True`,
  la data del 26/07/2026 e il feed SIP nella `nota` (unica copia). `nato_il` =
  `NASCITA_DA_DECIDERE` ("2099-01-01") e `verdetto_il` = `None`: **li scrive Marco**, e
  finché la data è nel futuro il bot non gira e non scrive niente su disco.
- [x] il riferimento si dichiara nel registro (`FAMIGLIE`) e i sette posti lo leggono da lì
  — più un **ottavo** che l'elenco non aveva: `telegram_formato:1124`, il riepilogo di un bot
  diceva «METRO = ATR con lo stop vero» a chiunque. Trovato guardando l'output della prova.
- [x] `leva()` aperto alle famiglie del registro (ripiego `{"atr"}`), un blocco per
  `(famiglia, tornata)`, famiglia in prosa nella testa del blocco, `GBM (rif)` da 4 caratteri
  nella tabella (`etichetta_riferimento`), `vista` NON aggiunta a `LEVE`. `etichetta()` dei
  bot **invariata**. La legenda viene dal campo `legenda` del `Bot`: `LEGENDA_LEVE` non
  descrive più lo `stoch_alto` della `dic26a`.
- [x] i messaggi orari: **13 oggi** (12 conti + 1 gruppo vivo, perché `dic26b` aspetta la
  data) e **14** il giorno in cui Marco la scrive. Misurati col registro vero. 17 resta il
  caso «dimenticati nel registro» e per questo bot non è più possibile.
- [x] in più: `_prove_giro` (il ciclo non aveva **nessun** test), `_prove_modello_pkl`, e
  l'impronta md5 dello stato reale attorno a tutte le prove. Da 45 a **78 prove**, tutte
  passate. `prova_telegram.py`: 30 messaggi, tutte le tabelle entro 38 caratteri.

### 5 — Il collaudo
- [x] lo fa chi non ha costruito, a mercato chiuso, senza lasciare stati fantasma —
  rilanciate da me (che non ho scritto quel codice) il 07/12 alle 14:40, a mercato chiuso:
  `--prove` **78/78**, `prova_telegram.py` **30 messaggi** con ogni tabella entro i 38
  caratteri. Impronta di `operativo/stato/virtuali/` presa da fuori, prima e dopo: 412 file,
  md5 `242154670127af1238a99d67d8d7d864` identico. Le date dei file che il costruttore dice
  di non aver toccato lo confermano (`conti.py` e `motore_virtuale.py` al 05/12,
  `esperti.py` a settembre), e il cancello c'è: `nato_il = 2099-01-01`, `verdetto_il = None`,
  `da_confermare = True`.
- [x] **la memoria del server, rimisurata (il punto (d) del costruttore).** L'archivio diceva
  +67 MiB per `import lightgbm`: in un processo vuoto sono **+131 MiB**, ma il numero che
  conta è il costo dentro un processo che torch e numpy li ha già, e lì sono **+98 MiB**
  (misurato sul server, `lightgbm 4.7.0`). `motore_tornate` passerebbe da 98 a ~196 MiB con
  821 MB liberi: affrontabile. Il costruttore ha scritto «zero swap» — lo swap c'è, 1,4 GB
  liberi dei 2 GB aggiunti il 05/12. `models/decisione/filtro_gbm_15m_h2.json` sul server è
  **presente** (resta fuori da git: è una soglia di produzione, vedi le trappole sopra).
- [x] `gbm_fisso`, i 12 conti e i bot della `dic26a` identici a prima — **dimostrato**: 412
  file sotto `operativo/stato/virtuali/` con md5 **e** mtime identici a prima del lavoro
  (impronta presa prima di scrivere una riga, riconfrontata alla fine, fuori dagli script
  che la verificano da sé); nessun `--collaudo` lanciato; e il diff dell'output di
  `prova_telegram.py` sulla `dic26a` è **una riga sola**, il `· su ATR` voluto nella testa
  del blocco. Tutto il resto dei suoi messaggi è carattere per carattere quello di prima.

## Secondo giro: una bocciatura non chiude la tornata (07/12, 15:40)

Marco: «non puoi bocciare devi sempre migliorare finché non accetti un qualcosa, con
verifiche dovute non puoi accettare a caso». Quindi il giro non si chiude su `bocciata`: si
continua a produrre candidati finché uno passa, e l'asta non si muove per farlo passare.

**L'asta, inchiodata prima di iniziare** (`banco.py`, blocco «i criteri, scritti prima di
guardare i numeri»): 500 operazioni minime nei due periodi 2026, 95° percentile contro 150
tagli casuali in **sco26 E con26**, t ≥ 2 sulla differenza appaiata in `live26`. Impronte
md5 prese alle 15:35, prima di qualunque candidato, in
`/private/tmp/claude-501/s/567958992900/scratchpad/asta/impronta_criteri.json`:
`blocco_criteri = 4be64476d6b9db242d331f6a898b4e49`, `verdetto = be3f582d7bb577beb5b3b2bc83c74f7e`,
`verdetto_griglia = 9e9a4f3d2038d79f29b2791f0e08786d`. Se per accettare un candidato
servisse spostare uno di questi numeri, lo si scrive e si chiede a Marco — non si sposta.

**Cos'è «informazione nuova», definito e non a sentimento.** Le 29 colonne di
`alpha_features` (`training/predittore/formule/alpha_predittore.py:59-99`) sono **tutte
interne al singolo titolo**, più `tod` (l'ora del giorno). Quindi nuovo = richiede di
guardare gli altri titoli nella stessa candela, il mercato nel suo insieme, o la macro. È la
lezione delle due bocciature di oggi: erano due riletture della stessa riga di dati.

**La cosa che rende la caccia possibile senza riscrivere il banco.** Il contratto di una
regola riceve `m("colonna")` come matrice **(giri × titoli)**: una regola cross-sectional è
già esprimibile (`np.nanmean(m("ret_1"), axis=1, keepdims=True)` è la media di mercato per
candela). GIUDICA lo verifica con una regola usa-e-getta prima che arrivino i candidati.

### I compiti del secondo giro
- [x] l'asta inchiodata con un'impronta md5, prima di vedere qualunque numero
- [x] definito cosa conta come informazione nuova, leggendo le 29 colonne vere
- [x] CERCA: lista ordinata di candidati che portano informazione fuori dal singolo titolo,
  ognuno con meccanismo, quanto taglia (≥500 op nel 2026 o è non misurabile in partenza) e
  costo dal vivo su 77 titoli in 60 secondi → `dic26b/cerca.md` — **primo giro** (3 candidati
  trasversali, tutti bocciati); **secondo giro** → [`dic26b/cerca2.md`](dic26b/cerca2.md):
  `accordo_tassi`, `accordo_petrolio`, `accordo_tassi_forte` in `regole/`, tutti di **cella**,
  su **strumenti esterni** (TLT, USO). Costo dichiarato: gruppo 0 + preambolo, **0,33 s** per
  giro (+0,4% su 83 s), nessun giro a due passate; da scrivere sul percorso live
  `MatriceLive.esterno` e `_MatriceFinta.esterno` (oggi: `AttributeError`). Operazioni stimate
  in `con26`: ~2.155 / ~2.222 / ~1.827, tutte sopra il cancello di 500. `tiene` verificata
  **0 celle diverse su 5.337.024**. Richiedono `m.esterno(...)` in `matrici.py`
  → **tutti e tre BOCCIATI** il 07/12 (`con26` 34,0° / 2,0° / 47,3°, `live26` t 0,00 /
  −1,20 / −0,13): la condanna pre-registrata da CERCA (delta ≤ 0 in `con26`) è scattata su
  tutti e tre. Dopo i verdetti, due misure che valgono più dei candidati: la porta esterna
  **non può esprimere un indicatore** (4,6-5,5 giri per candela dello strumento) e **i 10
  posti sono saturi** (eseguono il 64,8% dei segnali eseguibili nel 2026, 59,6% nel 2025),
  quindi una regola che blocca un segnale **ne riassegna** una invece di toglierla.
  Delle tre porte del brief restano **zero**; 2 giri, 15 famiglie, 6 candidati, 0 accettati
- [x] CERCA: la **macro è chiusa strutturalmente**, non per gusto — `con26` e `nuovo` hanno
  **0 righe** nella tabella (ferma al 2026-06-08), e `con26` è una delle due finestre che
  DECIDONO: una regola macro non è promovibile per costruzione. `fed_rate` prende 1 valore in
  `1sem25` e 3 in `sco26` → è un filtro sulla data. Dettagli in `cerca2.md` §0
- [x] GIUDICA: l'impianto cross-sectional regge nel contratto del banco (regola usa-e-getta,
  poi buttata — non va nel quaderno come ipotesi) — fatto nel **primo** giro,
  [`dic26b/giudica.md`](dic26b/giudica.md) §2: 27.203 segnali, 14.119 bloccati, verdetto
  meccanico `bocciata` con `--no-quaderno`, zero modifiche al giudice
- [x] GIUDICA: la base di `gbm_fisso` periodo per periodo, operazioni e giorni —
  [`dic26b/giudica.md`](dic26b/giudica.md) §1, e **riprodotta identica** in tutte e tre le
  corse del secondo giro (`sco26` −723,53$ / 7.863 op / 123 gg · `con26` +103,74$ / 4.478 /
  75 · `nuovo` +285,01$ / 2.350 / 35 · `live26` +275,73$ / 5.735 / 93)
- [x] ogni candidato appaiato a pari selettività **e** a pari operazioni, contro tagli
  casuali della stessa dimensione, con la data di **selezione** dichiarata → quaderno —
  **fatto, con un limite che va detto**: a pari selettività sì (150 tagli della stessa
  taglia **in segnali**, 2026 e 2025); «a pari operazioni» nel percorso di un filtro **non
  esiste** e costruirlo come criterio sarebbe una decisione sui criteri, non una misura
  (`nota:stessa_taglia_in_segnali_non_e_in_operazioni`). Al suo posto: la crepa **limitata**
  — ≤ **5$** in `con26` contro differenze appaiate di −212$/−619$/−180$, quindi non può aver
  spostato nessun verdetto — e il percentile fra i soli tagli con le stesse operazioni dove
  esiste (`accordo_petrolio` in `con26`: **0,0°**, 14 su 14 meglio della regola).
  Data di selezione nel quaderno come `annotazione:scelta` → `2sem25 (sco26 e 1sem25
  viste), 2026-12-07`. Dettaglio: [`dic26b/giudica2.md`](dic26b/giudica2.md) §4
- [x] il motivo di ogni bocciatura rimandato a CERCA in una frase usabile, così il giro dopo
  non ripete l'errore — [`dic26b/giudica2.md`](dic26b/giudica2.md) §6, mandato a CERCA e nel
  quaderno come `nota:propensione_rischio_esterna_morta_per_gbm_fisso`
- [ ] almeno un candidato **accettato** dal banco con i criteri di prima, riga per riga —
  **non raggiunto al secondo giro**: tre bocciature su tre, e per promuovere il migliore
  servirebbe portare `con26` da 95° a **47°** e la t di `live26` da 2,0 a **−0,13**. L'asta
  **non è stata toccata** (quattro impronte md5 verificate prima e dopo, identiche). Lo
  decide Marco, non il banco
- [ ] il bot del candidato accettato, nome che dice cosa cambia e di quale tornata — niente
  da costruire: nessun accettato
- [ ] collaudo di chi non ha costruito; `gbm_fisso`, i 12 conti e la `dic26a` identici —
  niente da collaudare: nessun bot nuovo, niente scritto sul percorso di produzione

### Secondo giro al banco: tre bocciature su tre (07/12, 19:00 → `dic26b/giudica2.md`)

I tre candidati di [`cerca2.md`](dic26b/cerca2.md), di cella su strumenti esterni, misurati
sulla griglia `gbm_fisso` con 150 tagli casuali:

| candidato | blocca | `sco26` (**vista**) | **`con26`** (pulita) | `nuovo` | `live26` t | `2sem25` (scelta) | verdetto |
|---|---|---|---|---|---|---|---|
| `accordo_tassi` | 48,6% | 86,0° | **34,0°** · $/op −0,0370 | 63,3° | **0,00** | 82,7° | **bocciata** |
| `accordo_petrolio` | 47,5% | **99,3°** ✓ | **2,0°** · $/op −0,1703 | 48,0° | −1,20 | 96,0° ✓ | **bocciata** |
| `accordo_tassi_forte` | 57,9% | 79,3° | **47,3°** · $/op −0,0310 | 55,3° | −0,13 | 93,3° | **bocciata** |

Base `con26`: **+0,0232 $/op**. Tutti e tre lo portano **negativo**, ed è esattamente il
numero che CERCA aveva pre-registrato come condanna della sua famiglia. Con 93 giorni su 93
coperti in `live26`, le t si leggono **«si sgonfia»**, non «non misurabile» (lettura
pre-registrata da CERCA, rispettata).

**Due cose trovate per strada, e vanno nella lavagna perché toccano il prossimo giro:**

1. **I tre candidati non si misuravano come erano scritti.** Chiedono
   `m.esterno(sim, "roc")` e `m.esterno(sim, "atr")`; `matrici.py:esterno` serve solo i byte
   grezzi della tabella `esterni` (OHLCV), e la tabella non ha indicatori → `KeyError` su
   tutti e tre. I verdetti sono stati prodotti con un `Matrici` sottoclassato **nello
   scratchpad** (`add_indicators`, la stessa unica copia dei 77; causalità, allineamento e
   convenzione verificati; maschere identiche a quelle di CERCA a 0,1 punti). `banco.py`,
   `matrici.py` e le tre regole **non sono stati toccati**. Nel quaderno come
   `nota:porta_esterna_serve_roc_e_atr`: una regola su un **indicatore** di uno strumento
   esterno oggi non si misura col solo codice del progetto e **non si esegue dal vivo in
   nessuna forma** (mancano `MatriceLive.esterno`, `_MatriceFinta.esterno` **e** il calcolo
   degli indicatori fuori dai 77)
2. **`accordo_petrolio` è il capovolgimento più netto della tornata: 99,3° dove la finestra
   era stata vista, 2,0° dove non lo era** — 148 tagli casuali su 150 fanno meglio di lui in
   `con26`. Sei candidati in un pomeriggio, sei volte lo stesso disegno

**E la risposta alla domanda con cui CERCA ha chiuso («esiste una finestra pulita che non ho
bruciato?»): no, non del tipo che servirebbe**, e con una scoperta per strada
([`dic26b/giudica2.md`](dic26b/giudica2.md) §8, quaderno
`nota:inventario_finestre_e_2sem25_e_la_validazione`):

- dati non bruciati ce ne sono ~**4,4 anni** (`market_iex.duckdb`: 2020-08-03 → 2025-12-31,
  77 ticker), ma sono **dentro l'addestramento** (`config.TRAIN_END = 2025-06-30`) — lo
  stesso difetto di `1sem25`, che è dove i tre candidati hanno fatto il peggio contro i
  tagli casuali (30,7° / 18,0° / 4,0°, base +0,4603 $/op: tagliare perde gratis). Anni
  in-sample in più **anti-discriminano**. E non esiste griglia per quegli anni:
  `posti.costruisci` conosce solo 2025 e 2026, e farne una vuol dire toccare il simulatore
  validato al 99,8%
- **`2sem25` è la finestra di VALIDAZIONE di `gbm_fisso`** (`TRAIN_END+1 → VAL_END` =
  2025-07-01 → 2025-12-31, `windows.py:76-81`): è dove sono stati scoperti tutti e sei i
  candidati della tornata. E là non è stato tarato un iperparametro accanto al modello, è
  stata fissata la sua **capacità**: l'early stopping gira sulla val
  (`gbm_predittore.py:98`), e nel `.pkl` in produzione **n_estimators 1000 →
  `best_iteration_` 277 → 277 alberi nel booster**, cioè il 72% della capacità richiesta è
  stato tagliato da `2sem25` — e i «277 alberi» del bot `gbmfisso_stop_dic26b` sono quel
  numero. **Nessun verdetto cambia** (i tre sono decisi su `con26`, test, mai usata per
  scegliere niente da nessuno) e il pre-vaglio resta utile, ma `2sem25` va chiamata col suo
  nome: la memoria `finestra-di-scoperta-2sem25` va letta con questa riga accanto
- l'unica finestra insieme **pulita e non bruciata** è `nuovo`: **35 giorni**, 2.350
  operazioni di base, contro i **~77 giorni** che `gerarchia-misurabilita` prezza per far
  dire qualcosa a un filtro. Non c'è scorciatoia prima di fine gennaio

## Terzo giro: l'ORDINAMENTO, non il taglio (07/12, 20:10 — → [`dic26b/filtro2.md`](dic26b/filtro2.md))

Dopo sei bocciature la leva del filtro è ripartita da una forma nuova, e la ragione è un
numero che i sei giri precedenti avevano misurato ma non usato: **i 10 posti sono saturi**.
Il contratto `tiene(d, m)` → matrice booleana può **solo togliere**, e con i posti pieni al
60-65% togliere un segnale **libera un posto che va al titolo dopo in alfabeto**. Quindi un
taglio rimescola più di quanto tagli, e con l'edge a 1,04 bp fra il 57% e il 69% del suo
delta apparente in `sco26` era «ho fatto meno operazioni». Un **ordinamento** no: cambia
*quali* segnali diventano operazioni, a pari numero.

**Esito: nessun bot. Un candidato morto a un conteggio, uno bocciato dal banco — e tre cose
che alla famiglia dei tagli mancavano.**

| | |
|---|---|
| `posto_al_fresco` | **non_misurabile**: la priorità non varia. Ritardo 0 sul **97,0%** dei candidati, spread di ritardo 0 nel **94,3%** dei giri (94,8% dei contesi). No-op, non ipotesi smentita |
| `posto_allo_scivolato` | **BOCCIATA**: `con26` **45,3°** percentile contro 150 permutazioni casuali della coda (sotto la mediana del caso), `sco26` 32,7° (sotto l'alfabeto, che sta al 34,0°) |

**La riga che vale più dei due candidati.** In `con26` — la finestra che decide —
`posto_allo_scivolato` fa **+169,14$ appaiati** contro il base, il $/op gira da **−0,0237 a
+0,0132** nel verso pre-registrato, e `live26` ha **t = 2,41, che PASSA `T_MIN`** (nessuno
dei sei candidati bocciati ci era arrivato). Contro il metro giusto è il **45,3° percentile:
75 permutazioni casuali su 150 fanno meglio.** Senza il metro nuovo questo candidato si
leggeva come una promozione. È `taglio-casuale-come-metro` tradotto all'ordinamento, e ora
ha il suo numero.

### Lo strumento nuovo: `banco.py --ordine` (e i criteri non si sono mossi)

Contratto: `priorita(d, m)` → matrice (giri × titoli), più alto = il posto prima. Metro:
**permutazioni casuali della coda** (`simula_posti(ordine="casuale")`), base
`ordine="alfabetico"` (lo stesso ramo a due tempi del candidato, non `"motore"`, che
intreccia chiusure e aperture). **Due cancelli in più, non uno in meno**: *a pari operazioni*
(il conteggio deve cadere dentro la banda delle permutazioni, altrimenti sta tagliando) e
*riordina qualcosa* (altrimenti `non_misurabile`).

- **impronte verificate prima e dopo, invariate**: `blocco_criteri`
  `4be64476d6b9db242d331f6a898b4e49`, `verdetto` `be3f582d7bb577beb5b3b2bc83c74f7e`,
  `verdetto_griglia` `9e9a4f3d2038d79f29b2791f0e08786d`. Le **righe 1-853 di `banco.py` sono
  identiche byte per byte**; md5 del file intero da `7144847c…` a **`1877d4e8…`**
  (07/12/2026). `collaudo.py` **passato**. Nessuno dei cinque valori toccato, e non si chiede
  di toccarlo;
- **`posti.py` non toccato**: la priorità passa dalla porta che aveva già
  (`ordine="nervosi_no"` ordina su `-|pred|/nervo`, quindi `nervo = |P|/peso` → chiave
  `−peso`), verificata **trade per trade** contro `alfabetico` e `convinzione` su due anni;
- il collaudo di equivalenza **ha trovato un difetto vero alla prima corsa**: con i pesi in
  pareggio il `sort` riordinava per **rumore di virgola mobile** invece di lasciare
  l'alfabeto (9 operazioni su 15.054 nel 2026; sul 2025 passava). Ora il peso si costruisce
  senza pareggi.

### I due numeri strutturali da non ri-derivare

**1. Dove la coda decide — e l'apertura NON è il posto.** La coda decide (candidati > posti
liberi > 0) nel **17,0%** dei giri del 2026. Spaccato per ora di New York:

| ora NY | candidati medi | posti liberi (mediana) | la coda decide |
|---|---|---|---|
| **09:15** (apertura) | 7,0 | **10** | **10,7%** |
| **09:30** | **26,0** | 3 | **80,7%** |
| 09:45 / 10:00 / 10:30 | 14,5 / 10,5 / 6,5 | **0 / 0 / 0** | 0,0 / 12,9 / 31,3% |
| 10:15 → 11:30 | 8,5 → 3,3 | 1 → 4 | 41,6 → 21,0% |
| 13:00 → 15:00 | 1,5-1,9 | 7-8 | 2,6-6,0% |

Il «68,2% a 10/10 nel giro d'apertura» è **occupazione ereditata** dalla seduta prima: nel
giro delle 09:15 `gbm_fisso` ha 7,0 candidati per 10 posti liberi. **L'alfabeto decide alle
09:30**, e alle 09:45/10:00/10:30 i posti liberi mediani sono **zero** — il tetto dei 10
posti morde prima della coda, ed è una decisione di Marco, non un filtro.

**2. Il tetto della leva — il numero che rende leggibile una bocciatura.**
`simula_posti(ordine="oracolo")` bara ordinando sul guadagno vero dell'operazione: non è un
candidato, è il massimo che vale scegliere meglio chi entra, **a pari numero di operazioni**.

| periodo | base $/op | **ORACOLO $/op** | ORACOLO $ |
|---|---|---|---|
| `sco26` | −0,0440 | **+1,4421** | +11.640 |
| **`con26`** | −0,0237 | **+1,4622** | **+6.707** |
| `live26` | −0,0288 | **+1,6756** | +9.834 |
| `2sem25` | +0,0286 | **+1,2717** | +9.281 (appaiata t **+19,17**) |

**60-70 volte l'edge del conto** (1,04 bp per operazione), senza fare un'operazione in più.
Quindi una bocciatura di questa famiglia si legge *il pozzo è profondo e questa corda è
corta*, non *il pozzo è vuoto* — ed è l'opposto della lettura con cui si è chiusa la famiglia
dei tagli, dove questa tabella **non può esistere** (un taglio non può ri-selezionare a pari
operazioni).

### Due cose di metodo, da questo giro

- **una previsione mia, sbagliata e misurata**: sospettavo che un criterio **fisso** e senza
  senso (una ri-alfabetizzazione casuale) avesse una banda più larga della permutazione
  rimescolata a ogni giro. Misurato su 400 estrazioni: sd **0,0674** contro **0,0644** —
  **rapporto 1,0**, le due bande sono la stessa cosa. Il metro delle permutazioni basta;
- **l'alfabeto è una estrazione della banda, non un riferimento**: su `gbm_fisso` in `2sem25`
  sta al **74,5-77,5°** percentile (*fortunato*), mentre su `formule_atr` `posti.md` lo
  trovava all'estremo *sfortunato*. In `con26` sta al **56,7°, sopra il candidato**.
  Misurare contro l'alfabeto significa chiamare merito la fortuna di un sorteggio — ed è il
  motivo per cui la condanna va pre-registrata **sul percentile**, non sul delta contro il
  base (la mia era sul delta, e non è scattata: il delta era +169$).

### I compiti del terzo giro
- [x] ripresa della leva filtro in una forma che non è un settimo taglio: l'**ordinamento**,
  dedotto dalla saturazione dei posti → [`dic26b/filtro2.md`](dic26b/filtro2.md)
- [x] il metro che mancava, **aggiunto** a `banco.py` (`--ordine`): permutazioni casuali
  della coda, base alfabetico, due cancelli in più. I cinque criteri **invariati**, le tre
  impronte verificate prima e dopo, `collaudo.py` passato
- [x] la porta della priorità **senza toccare `posti.py`**, verificata trade per trade su due
  anni contro le code che il simulatore ha già
- [x] pre-vaglio (`simula_posti` + 30 permutazioni, solo `2sem25`) usato **prima** di spendere
  il banco: 73,3°, sotto l'asta — e ha trovato che la priorità per **convinzione**, già
  dichiarata morta, fa 93,3°, cioè è il pavimento di questa famiglia
- [x] dove la coda decide (17,0% dei giri, 80,7% di quelli delle 09:30) e il **tetto** della
  leva (+1,46 $/op in `con26`), entrambi misurati
- [x] ogni tentativo nel quaderno con il suo `misurato_su` e `leva: ordinamento` — da 210 a
  217 righe, nessuna riscritta
- [x] **la terza leva, il «doppio»: un ordinamento SULLA GRIGLIA NUOVA** — fatta, su via
  libera del coordinatore. `posto_al_cervello` (la convinzione di `boostsez` sui segnali di
  `gbm_fisso`) **bocciata**: `con26` **20°** percentile. Dettaglio nel quarto giro qui sotto

## Il CERVELLO: dieci cervelli, zero promossi, e tre numeri che valgono più dei dieci (07/12, 20:30 → [`dic26b/cervello.md`](dic26b/cervello.md))

Codice in [`evoluzione/cervello/`](../cervello/) (README dentro), modelli in
[`models/dic26b/`](../../../../models/dic26b/) (README dentro), verdetti in
`data/processed/dic26b/cervello_*.json` e nel quaderno (da 220 a 225 righe, nessuna
riscritta). **`banco.py`, `posti.py`, `matrici.py`, i motori: non toccati** —
`collaudo.py` **passato** dopo tutto il lavoro, `blocco_criteri` md5
`4be64476d6b9db242d331f6a898b4e49` identico prima e dopo.

Il produttore di griglia è **mio** (`cervello/griglia.py`), perché una colonna che non
nasce da `alpha_features + extra_features` del singolo titolo fa `KeyError` dentro
`posti.previsioni`. **Validato bit a bit**: applicato a `gbm_fisso` stesso ridà la stessa
`P` di `posti.previsioni` — 470.797 celle, maschere identiche, differenza massima **0,0**,
`array_equal` vero. E `d` non si ricostruisce: prezzi, `ultima`, `apre`, `idx_ns`,
`righe_giro`, `giorni_borsa` sono gli stessi oggetti.

### 1. I 277 alberi di `gbm_fisso` non sono una proprietà dei dati

La sua ricetta **identica** (29 colonne, % grezza, L2, 1000 alberi, early stopping a 50 su
`2sem25`) su candele IEX tiene **UN albero su 1000**. Col bersaglio in ATR: 1. La L2 su
validazione va da 0,337304 (1 albero) a 0,337011 (25): la quarta cifra decimale. E il
numero dipende solo da quanti dati vecchi entrano nel train — 2020-08 → 1, 2021-06 → 3,
2022-01 → 16, 2023-01 → 25. Coerente col BANCO: edge 1,04 punti base contro 28,5 di
rumore, la L2 non ha niente da cui scendere. **La capacità di `gbm_fisso` non è stata
misurata, è stata pescata.** (Era la direzione 4 del brief: non il 72%, il 99,9%.)

Due conseguenze usabili subito:
- **il bersaglio di SEGNO** (log-perdita su sale/scende, peso `|rendimento %|`) ritrova
  capacità: 35-50 alberi. Il conto incassa `segno × rendimento` con posizione fissa in
  dollari, quindi la L2 spende la capacità sull'ampiezza, che a 30 minuti è rumore;
- **le candele fuori orario annegavano il segnale**: il DB IEX parte dalle 7:00 di New
  York e il motore apre 9:15–15:00; `tod` era la colonna più tagliata. Ristretto alle ore
  del motore, **lo stesso L2 passa da 1 albero a 15**.

### 2. TLT è piatto: il meccanismo degli strumenti esterni è refutato, non «debole»

Pre-vaglio sul **solo train** (1.229 giornate, errore standard **per giornata**):
`tlt_ret_1` **t = +0,19** (unità di ATR) e **+0,01** (% grezza). Degli altri 15: passano in
4, ma `gld_dist_ema20` e `vixy_atr_pct` hanno i terzili estremi in comune su **141 e 25**
giornate su 1.229 — sono **filtri sulla data**, lo stesso difetto della macro; `vixy_*` è
quasi il listino girato di segno; con Bonferroni su 16 colonne il p di 2,46 sale a 0,22.
**Le colonne esterne non danno un candidato forte**, e nel cervello che le usa (`sezest`)
pesano il 56,9% dei tagli e il risultato è **bocciato**.

La sezione trasversale dei 77 dà **gli stessi t con il 99,4% di copertura del train**
(`set_ret_1` −1,94/−2,03, `rel_ret_1` −1,89/−2,07) e `rel_ret_1` è **un numero diverso per
ogni titolo nella stessa candela**, quindi nessun cancello trasversale lo può esprimere.
È la distinzione filtro/colonna nella forma più netta.

### 3. **7 su 7: il segno della differenza è la finestra, non il cervello**

Differenza appaiata **a pari numero di operazioni**, dieci cervelli con una variabile
cambiata alla volta:

| cervello | colonne | alberi | `sco26` | `con26` | `live26` | esito |
|---|---|---|---|---|---|---|
| `iex` (metro del feed) | 29 | 1 | +1.962$ | −312$ | −859$ | non_misurabile |
| `iexatr` | 29 | 1 | +822$ | −373$ | +144$ | non_misurabile |
| `segno` | 29 | 35 | +1.520$ | −297$ | −684$ | non_misurabile |
| `sezione` | 36 | 50 | +831$ | −969$ | −1.389$ | bocciata |
| `sezest` | 39 | 37 | +963$ | −935$ | −1.291$ | bocciata |
| `orario` | 29 | 34 | +2.058$ | −305$ | −921$ | non_misurabile |
| `orariopct` | 29 | 15 | +1.882$ | −744$ | −1.251$ | bocciata |
| `orariosez` | 36 | 16 | +1.895$ | −133$ | −546$ | non_misurabile |
| `residuo` | 30 | 19 | — | — | t −0,20 | non_misurabile |
| **`boost`** | 29 | 95 | +821$ | −117$ | −509$ | non_misurabile |

Sette ricette che differiscono per **bersaglio**, **colonne**, **ore di addestramento** e
**capacità** (da 1 a 95 alberi): **tutte** positive in `sco26`, **tutte** negative in
`con26`. Correlazione fra le due colonne **+0,549**: vanno nello stesso verso.

Il numero che lo spiega: **`gbm_fisso` sta al 7-10° percentile contro le SUE STESSE
griglie finte in `sco26` e al 73-80° in `con26`** (−724$ e +104$). In `sco26` è peggio di
sé stesso mescolato; in `con26`/`nuovo`/`live26` sta sopra il 73%. Quindi **qualunque**
griglia diversa, che per costruzione torna verso la mediana delle rotazioni, lo batte
nella prima e perde nella seconda — senza dire niente su chi prevede meglio.

**Il cancello «≥95° in `sco26` E in `con26`» non è una misura della qualità del cervello
finché l'incumbent sta ai due estremi opposti nelle due finestre.** Non chiedo di
spostarlo: lo scrivo e mi fermo, come da brief. **Lo decide Marco.**

### 4. La leva sulla POTENZA funziona (ed è la cosa che consegno)

Il banco scrive da sé che l'unica leva che rende avvicinabile un confronto fra griglie è la
**sovrapposizione**. `boost` — LightGBM che parte da `p_fisso` come `init_score`, cioè
impara il **residuo** di `gbm_fisso` congelato — la alza da **4-21% a 42,9%** (concordi di
verso 92,9%) e porta la sd della differenza giornaliera su `live26` a **$61,50**, la più
bassa misurata (le altre 72-98). I giorni necessari per |t| = 2 scendono da **14.532 a
8.436** — ancora 36 volte quelli che ci sono, ma è il primo movimento nella direzione
giusta, e non è un filtro: la previsione è `p_fisso + correzione`, quindi **può girare il
segno** dove la correzione supera la previsione di partenza.

`boost` è anche il **primo che rompe il 7 su 7**: a pari selettività è positivo in tutte e
quattro le finestre (+162$, +258$, +37$, +151$ contro −724$, +104$, +285$, +276$) e la
differenza appaiata è **positiva sia in `sco26` (+885$, t +1,36) sia in `con26` (+154$,
t +0,31)**. A pari **operazioni** `con26` torna −117$: il vantaggio è nel fare qualche
operazione in più, non nello scegliere meglio. Verdetto: **non_misurabile**.

### 5. Per la leva ORDINAMENTO — la misura, e chi la passa

`cervello/ordine.py`: correlazione **dentro il giro** fra convinzione e guadagno firmato a
prezzi tradeable (`O[r+1]→O[r+3]`), media **sui giri**, giri con ≥4 candidati.

In **`con26`** `orariosez` fa **+0,0676 (t 2,70)** e sui **ranghi +0,0677 (t 2,71)**, contro
`gbm_fisso` +0,0194 (t 1,10) e +0,0067 (t 0,41): il 54,8% dei giri positivo contro il
49,4%. **Ma**: `sco26` è zero (+0,0006), `nuovo` è negativo (−0,0301), e **alle 09:30 —
dove la coda decide nell'80,7% dei giri — è +0,0089 con t = 0,30, cioè niente.** Una
finestra su tre non è consistenza.

(Nota di definizione: il BANCO misura `gbm_fisso` a −0,015 dentro il giro, io a +0,0046 su
tutto il 2026. Non pretendo di aver riprodotto quel numero — le due misure non hanno la
stessa definizione, probabilmente loro restringono ai giri **contesi**. Il confronto che
vale è nuovo-contro-`gbm_fisso` **dentro la stessa definizione**.)

### I compiti del CERVELLO
- [x] produttore di griglia proprio, validato **bit a bit** contro `posti.previsioni`,
  `d` non ricostruita, `banco.py`/`posti.py` non toccati, `collaudo.py` passato
- [x] `fine_addestramento` **nel checkpoint** (2025-06-30 = `training/config.TRAIN_END`):
  `verdetto_griglia` dichiara «tutto l'esame 2026 è fuori dall'addestramento ✓» su tutti e dieci
- [x] nomi con timeframe e orizzonte in una cartella nuova: nessun file di `models/` sovrascritto
- [x] gli strumenti esterni provati **come colonne** (non come cancello) — pre-vaglio sul
  solo train, TLT refutato, verdetto nel quaderno
- [x] la sezione dei 77 e il settore provati **come colonne** — 49-57% dei tagli, bocciati
- [x] la forma del bersaglio (% grezza, ATR, segno pesato) e la capacità/validazione, isolate
- [x] confronto a pari selettività **e** a pari operazioni, 150 griglie finte sul campione
- [x] ogni tentativo nel quaderno col suo `misurato_su` — bocciature comprese
- [ ] **nessun cervello promosso.** `gbmfisso_vista_dic26b` non nasce da qui. Il `.pkl` da
  mandare alla leva ordinamento, se Marco vuole, è `models/dic26b/predittore_gbm_orariosez_15m_h2.pkl`
  (ordina meglio dentro il giro in `con26`, t 2,70) oppure
  `models/dic26b/predittore_gbm_boost_15m_h2.pkl` (sovrapposizione 42,9%, positivo in tutte
  e quattro le finestre), entrambi `fine_addestramento` **2025-06-30**. **Lo decide Marco.**

### CERVELLO — verdetto ufficiale a 150 ripetizioni (chiude il punto sopra)

`boostsez` rilanciato con le **150** griglie finte (il valore impronta; le 30 servivano solo
a scartare): **`non_misurabile`**, e il numero che decide è **t = 0,04 su `live26`** — +$0,28
al giorno con sd $67,56 su 93 giorni, **232.500 giorni** per |t| = 2 contro 233 disponibili.
Subito dietro si chiuderebbe il percentile: **69,3° in `con26`**, serve ≥95°.

Resta vero e resta scritto: **positivo in tutte e quattro le finestre, a pari selettività e a
pari operazioni** (sco26 +$2.028 t 2,83 · con26 +$114 · nuovo +$63 · live26 +$51, pari op),
**100° percentile in `sco26`**, sovrapposizione **36,7%** con `gbm_fisso`, 87,2% concordi.
Le 150 ripetizioni non hanno ribaltato niente: hanno mosso i percentili di qualche punto.

**Correzione al punto precedente:** il `.pkl` con la sovrapposizione alta **e** il segno
giusto in tutte e quattro le finestre è **`models/dic26b/predittore_gbm_boostsez_15m_h2.pkl`**,
non `boost` (quello ha `live26` t **−0,21**). I due candidati per la leva ordinamento, se
Marco vuole, sono `boostsez` (potenza/sovrapposizione) e `orariosez` (ordinamento dentro il
giro in `con26`), entrambi `fine_addestramento` **2025-06-30**. **Lo decide Marco.**

**Impronta criteri, controllo finale:** `banco.py:74-79` → md5 `4be64476d6b9db242d331f6a898b4e49`,
bit-identico a prima di qualunque candidato; valori 500 / 95,0 / 2,0 / 200 / 150.

---

## Quarto giro: il DOPPIO, e due difetti del mio metro (07/12, 21:10 — → [`dic26b/doppio.md`](dic26b/doppio.md))

Via libera del coordinatore alla terza leva: un **ordinamento** sui segnali di `gbm_fisso`
guidato dalla **griglia nuova** del pezzo CERVELLO. Mandato: non fermarsi a una bocciatura,
continuare a produrre candidati **con i criteri dove sono**; se l'unico modo per far passare
qualcosa fosse muoverli, scriverlo e fermarsi.

**Esito: due candidati al banco, due bocciature, zero bot — e i due controlli che valgono più
dei candidati.**

| | |
|---|---|
| `posto_al_cervello` | **BOCCIATA**: `sco26` 96° (p 0,040), **`con26` 20°**, `live26` t **1,99** contro 2,0, `nuovo` 99°. La condanna pre-registrata («se `con26` ≤ 50°, la sorgente è chiusa») scatta |
| `posto_al_solitario` | **BOCCIATA**: **`con26` 6,7°**, **`1sem25` 0,0°**, `live26` t 0,55; il 91,3° di `sco26` è **ereditato** (appaiata −2,08$, t −0,01) |

### I due difetti del metro che ho costruito io, trovati dai controlli e non dal banco

1. **Le permutazioni casuali della coda sono un nullo troppo debole per una priorità
   grossolana.** `posto_al_solitario` fa 96,0° su `2sem25` (98,7° alle 09:30); **lo stesso
   criterio con le etichette di settore mescolate fra i titoli** — che non può voler dire
   niente — fa **86,7°** (e **98,0°** alle 09:30), riordinando il 17,5% contro il 17,9%. Una
   permutazione rimescola *tutta* la coda di ogni giro; un criterio a poche classi muove
   blocchi e lascia il resto in alfabeto, e un riordino strutturato qualunque sta alto in una
   finestra per conto suo. **Il nullo giusto è il GEMELLO FINTO: la stessa matrice di
   priorità con le colonne permutate** (`w[:, perm]`), che tiene struttura e grana e
   distrugge solo il legame priorità↔titolo.
2. **Un pre-vaglio su una finestra sola non è un metro.** Lo stesso criterio: **0,0°
   percentile in `1sem25`** (il peggiore di 150 permutazioni) e **96,0° in `2sem25`**. Due
   metà dello stesso anno. Il «pavimento della famiglia» a 93,3°/94,7° va cancellato come
   riferimento: era un'estrazione, e il criterio sotto (la convinzione) è chiuso **per
   meccanismo** — ρ dentro il giro +0,0264 (t +2,13) in `1sem25` e **−0,0133 in `con26`**,
   col `−0,0150` di `sco26` che riproduce esattamente il −0,015 misurato su `formule_atr`.

### Lo strumento nuovo, che resta: `evoluzione/meccanismo.py`

- [x] **screen di meccanismo**, 40 s invece dei 386 del banco: ρ di rango **dentro il giro**
  fra priorità e guadagno vero a prezzi tradeable (`O[r+1]→O[r+3]`), su `1sem25`/`2sem25`/
  `sco26`, con **`con26` non stampata** senza `--decide` (è la finestra che decide);
- [x] **`--gemelli N`**: il nullo del gemello finto. Avrebbe fermato `posto_al_solitario`
  prima di spendere 380 s;
- [x] **non è un criterio di promozione, è di spesa**: i cinque criteri non si toccano e il
  sesto cancello **non** l'ho aggiunto — `banco.py` in questo giro **non è stato toccato**.

### Diciotto criteri vagliati, e il motivo di ciascuno per il giro dopo

Undici costruiti su una previsione (convinzione, `boostsez`, la correzione trasversale sola,
`orariosez`, quattro forme di consenso, `\|P\|` normalizzata per titolo, `\|P\|`/nervo) e sette
su altro (nervo nei due versi, branco nei due versi, persistenza per titolo a 20 e 60
giorni). **Nessuno sopra il pavimento tranne i solitari, e i solitari erano un
rimescolamento.** La tabella con il numero che chiude ciascuno sta in
[`dic26b/doppio.md`](dic26b/doppio.md) §7a.

- [x] verifica indipendente della dichiarazione del pezzo CERVELLO prima di appoggiarci un
  verdetto: `cervello/griglia.previsioni` su `gbm_fisso` è **bit a bit** identica a
  `posti.previsioni` (0 celle diverse su 470.797 e 517.050, max |Δ| 0,000e+00) e **`d` non
  viene ricostruita** (13 oggetti su 13 con la stessa identità in memoria). Se fosse
  ricostruita l'appaiamento sarebbe muto e nessun totale lo direbbe;
- [x] la composizione del libro misurata, previsione **pre-registrata e verificata**: il
  gruppo settore+verso medio di una posizione aperta scende (`con26` 1,402 → 1,352; quota in
  gruppi da 3+ 7,9% → 6,3%) **a libro identico** (5,59 → 5,59 posizioni aperte) — e il conto
  non se ne accorge, perché nel libro vero quel caso è raro: 0,4 compagni per posizione;
- [x] gli 11 settori hanno **tutti esattamente 7 titoli** (11 × 7 = 77): la taglia del
  settore è una costante, quindi il confondimento «preferisco i settori piccoli» non esiste
  (e una priorità costante riproduce il base a dollaro e operazione identici — terza verifica
  indipendente del collaudo della porta);
- [x] ogni tentativo nel quaderno con `misurato_su: gbm_fisso` e `leva: ordinamento` — da 226
  a **241 righe**, append-only, **correzioni comprese** (tre voci nuove che citano le vecchie
  invece di riscriverle);
- [ ] **nessun candidato accettato.** Quello che resta non è un diciannovesimo criterio: una
  priorità statica **non sa chi è già in libro**, e la domanda vera («quanto questo candidato
  assomiglia alle dieci posizioni aperte») vive nell'**assegnazione dei posti** (`posti.py`,
  non mio, validato al 99,8%) o nell'**uscita** — che la `gerarchia-misurabilita` mette a
  settimane di tempo di misura contro i 77 giorni di un filtro. Il tetto dell'oracolo resta
  **+1,4622 $/op in `con26`**: il pozzo c'è, questa forma non ci arriva.

### Tre errori miei, trovati e corretti nello stesso giro (il quaderno è append-only)

1. **`con26` finisce il 15/10, non il 31/12**, e `nuovo` (dal 16/10) è **disgiunta** da lei,
   non contenuta. Avevo scritto il contrario nel diario e avevo ridichiarato le finestre a
   mano in `meccanismo.py`: con la finestra sbagliata il base di `con26` passava da −108,74$
   su 4.587 operazioni a +12,56$ su 6.994 — plausibili entrambi, confrontabili col banco
   nessuno dei due. **Rimedio: `meccanismo.py` importa `banco.PERIODI`.** Regola: uno
   strumento nuovo non ridichiara mai le finestre, le importa.
2. **Un fattore 10 nei punti base**: dal base al 95° di `con26` ci sono +0,0977 $/op che su
   posti da 1.000$ fanno **+0,98 bp**, non 9,8 (e l'oracolo 14,6 bp, non 146). Il cancello non
   chiede dieci volte l'edge del conto: ne chiede **uno**. Verso invariato, tono diverso.
3. Lo screen di meccanismo stampava `nan` e il gemello `0,0°` nei casi **degeneri** (priorità
   piatta dentro il giro, gemelli identici al candidato). Ora dice **NO-OP** e **«= IDENTICI»**
   con il motivo: un `0,0°` che vuol dire «non c'è niente da misurare» è peggio di un errore.

**Impronta criteri, prima e dopo:** `blocco_criteri` `4be64476d6b9db242d331f6a898b4e49`,
`verdetto` `be3f582d7bb577beb5b3b2bc83c74f7e`, `verdetto_griglia`
`9e9a4f3d2038d79f29b2791f0e08786d` — **invariate**. md5 di `banco.py` intero
`1877d4e8684558ba4f63d5cabf23f604`, identico a come l'aveva lasciato il terzo giro. Valori
500 / 95,0 / 2,0 / 200 / 150. **Niente Hetzner, nessun deploy, Alpaca paper, lordo = netto.**
