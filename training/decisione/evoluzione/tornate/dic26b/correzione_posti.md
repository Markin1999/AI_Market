# `correzione_posti.md` — la correzione dell'assegnazione dei posti

Scritto il 07/12/2026, il giorno del primo giro vero dei quattro bot della `dic26a`. I
numeri che mi hanno fatto decidere li ha misurati il pezzo MISURA e stanno in
[`posti.md`](posti.md): qui c'è **cosa ho scelto, perché, cosa cambia per i 12 conti di
produzione e cosa resta non rispondibile**.

## La risposta in quattro righe

La coda dei 10 posti ora **si dichiara per bot** nel registro (`tornate.CODE`), e il
valore di default è il comportamento di oggi bit per bit. I due bot col cervello
riallenato — gli unici che saturano — passano alla coda `"rotazione"`: i candidati del
giro si raccolgono tutti e i posti si assegnano dopo, partendo da un titolo diverso a ogni
candela. **I 12 conti di produzione non cambiano, e nemmeno il metro `atr_stop_dic26a`.**
La correzione ripara l'**accesso al listino** (misurato: dal 95,7% di aperture nei primi
13 titoli al 16,2%, con parità al 16,9%) e **non** ripara la leggibilità della leva filtro,
che resta non rispondibile per sottrazione: quello è un problema del disegno della tornata,
non della coda.

## 1. Il difetto, in una riga e un numero

Il motore apre dentro il ciclo per titolo, in ordine di lista (alfabetico): quando i 10
posti sono pieni il posto va al titolo che viene prima nell'alfabeto, non al segnale più
convinto. Fino al 07/12 questo era cosmetico, perché nessun bot delle tornate saturava.
`atr_cervello_dic26a` satura: al primo giro del giorno ha **64 candidati su 77 titoli**,
riempie i 10 posti dentro i primi 13 nomi e non guarda gli altri 64 (dal vivo si è fermato
su CAT, posizione 13). In un anno di griglia, il giro d'apertura non ha **mai** aperto 56
titoli su 77.

Due cose che all'inizio sembravano la causa e non lo sono:

- **non è la soglia "undici volte più bassa"**. 0,025371 e 0,284459 sono quantili di due
  distribuzioni di previsione diverse: non sono confrontabili fra modelli. La causa è la
  **selettività**: al 10% arrivano 9,63 candidati per giro contro ~5 posti che si liberano
  (al 5% del modello in produzione: 3,35);
- **non è la prima candela del giorno**. Lo è in forma estrema (99,1% dei giri d'apertura
  saturi), ma anche nel resto della giornata il bot satura nel 41,4% dei giri, ed è saturo
  almeno una volta in 232 giorni su 233.

## 2. Le quattro strade, e perché ho scartato tre

| strada | perché no (o sì) |
|---|---|
| ordinare per \|previsione\| prima di assegnare i posti, **per tutti** | tocca i conti vivi, e la regola è misurata inutile: \|pred\| sopra soglia correla −0,015 col guadagno dell'operazione; la coda per convinzione è peggio in 3 periodi su 4 (`agente_posti.md`), e sulla griglia del cervello **peggiora** la sovrapposizione fra i due bot della leva doppia (3,3% all'apertura contro 21,6%). In più cambierebbe la selettività del bot: prendere i 10 più convinti di 64 non è più "il modello al 10%" |
| alzare la soglia del cervello perché non saturi | cambia l'esperimento, e il motivo per cui la selettività è il 10% è scritto nel registro: `formule_atr_iex` gira al 10% da mesi ed è il solo gemello vivo per un cambio di predittore; al 5% `atr_doppio` (che tiene il 17% dei segnali) scenderebbe sotto la soglia di misurabilità in un mese |
| non toccare l'assegnazione e dichiarare il confronto non rispondibile | è vero per la leva filtro (vedi §5) ma non basta: un bot che in un anno non apre mai 56 titoli su 77 al giro d'apertura **non misura il suo modello**, e il suo motivo di esistere è proprio la coerenza del percorso dati del modello riallenato |
| **coda dichiarata per bot, rotazione sui due bot col cervello** | ✅ ripara l'accesso (§4), costa zero ai conti vivi e al metro (§3), e non pretende che \|previsione\| dica qualcosa |

## 3. Cosa cambia per i 12 conti di produzione: **niente**, e qui c'è la prova

La prova non è "ho guardato e mi pare": è di tre tipi, perché il motore è condiviso e una
modifica sbagliata su un motore condiviso costa più del difetto.

1. **Nessun file dei motori di produzione è stato toccato.** md5 prima e dopo, identici:
   `motore_virtuale.py`, `motore_virtuale_gbm_rank.py`, `motore_virtuale_settori.py`,
   `motore_virtuale_settori_iex.py`, `conti.py`, `esperti.py`, `settori.py`,
   `operativo/motore.py`, `notifiche_telegram.py`, `telegram_formato.py`. I file cambiati
   sono due e solo due: `operativo/virtuale/tornate.py` e
   `operativo/virtuale/motore_tornate.py`, che nessun servizio di produzione esegue (di
   `tornate.py` leggono solo i nomi e le famiglie per i messaggi, con l'import protetto).
2. **Il percorso di default è lo stesso codice di prima.** Un bot che non dichiara la coda
   passa dalle stesse righe: l'apertura dentro il ciclo per titolo, intrecciata alle
   chiusure. La prova `la CODA` lo inchioda nel modo più diretto possibile: un bot con la
   coda del motore apre **le stesse posizioni da solo e accanto a un bot con la
   rotazione** — i due percorsi non si vedono.
3. **Il costo che avrei pagato se avessi toccato la coda a tutti, misurato.** Dando una
   coda diversa al metro, il **7,3-10,1%** delle sue operazioni smette di coincidere con
   quelle di `formule_atr` (`posti.md` §5). Il metro esiste perché quelle operazioni
   coincidono: lasciandolo sul default quel costo è zero. **Non è una contraddizione con
   lo "0,1%" di `agente_posti.md`**, ed è importante non rileggerla come tale fra tre
   mesi: i due numeri misurano cose diverse e convivono. La coda non cambia **quante**
   operazioni fai (0,1% di differenza nel conteggio), cambia **a chi** vanno i posti
   (7,3-10,1% di identità diversa). Per il metro conta la seconda, perché il suo confronto
   si appaia per (titolo, candela).

### Ma due conti vivi hanno lo stesso difetto, e non è una decisione mia

MISURA l'ha misurato sui CSV veri dei 12 conti: nove su dodici arrivano a 10 posti su 10
in qualche giro, quindi una modifica all'assegnazione **li toccherebbe**. Su sette di loro
il pregiudizio alfabetico è però piccolo (17,3-23,6% nei primi 13 contro il 16,9% di
parità). Due fanno eccezione e hanno esattamente il difetto dei miei due bot, perché sono
la stessa combinazione — percorso IEX al 10% di selettività:

| conto vivo | giri d'apertura a 10/10 | aperture nei primi 13 | corr(posizione, op) | long all'apertura |
|---|---|---|---|---|
| `formule_atr_iex` | 85,4% | 32,5% | −0,694 | 99,7% |
| `settori_iex` | 69,0% | a parità (ordina per forza di settore) | — | 100,0% |

Limiti di quei numeri, dichiarati da chi li ha misurati e da non perdere per strada: i CSV
contengono solo le operazioni **chiuse**, e "il conto era a 10 posti su 10" è un **tetto
superiore** alla frequenza con cui il cancello morde davvero — dal CSV non si vede se
esisteva un 11° candidato, e per saperlo servirebbe la griglia di previsioni di tutti e 12
i modelli, che non è stata costruita. La griglia, a sua volta, non contiene lo stop vero a
−$6: dal vivo lo stop libera posti prima dei 30 minuti, quindi la coda viene interpellata
**più** spesso di così, non meno.

**Non ho toccato niente di tutto questo e non propongo di toccarlo in questa correzione.**
Cambiare un conto di produzione che misura da mesi è una decisione di Marco, e va con una
sua misura di quanto quel conto cambierebbe — non con un travaso dalla `dic26a`.

## 4. Quello che la correzione ripara davvero: l'accesso

Misurato sulla griglia 2026 del modello riallenato (`posti.md` §3), giro d'apertura:

| coda | aperture nei primi 13 | corr(posizione, n. op) | titoli mai aperti |
|---|---|---|---|
| ordine di lista (oggi) | 95,7% | −0,639 | **56 su 77** |
| rotazione | 16,2% | +0,038 | 0 |
| parità teorica | 16,9% | 0 | 0 |

E serve anche fuori dall'apertura: nel resto della giornata la correlazione fra posizione
in lista e numero di operazioni passa da −0,515 a −0,082. Il P/L **non** è un argomento né
a favore né contro: tutti i rimescolamenti stanno dentro la banda delle code sorteggiate
(un seme arriva a t = +2,41), cioè l'ordine alfabetico è l'estremo sfortunato di una banda
larga, non un costo misurato. Sulla griglia del modello in produzione cambiare coda è
gratis (t fra −0,03 e +0,24).

**Perché "rotazione" e non "motore_rotazione"** (l'offset dentro il ciclo, una riga sola).
Sull'accesso le due forme sono indistinguibili (16,2% e +0,038 entrambe), quindi la scelta
la decide il vincolo del motore, non i numeri: il ciclo per titolo è **condiviso** fra i
quattro bot (le candele si scaricano una volta sola, per tutti), e un ordine per-bot non
può stare dentro un ciclo solo. `motore_rotazione` cambierebbe l'ordine a tutti e quattro
insieme — compreso il metro, con il costo del §3.

**Cosa la rotazione porta dietro, dichiarato:** in due tempi il bot vede tutte le uscite a
tempo del giro prima di aprire, quindi ha davanti tutti i posti che si liberano, non solo
quelli dei titoli già scorsi (il banco chiama questa differenza "motore" contro
"alfabetico", e la misura dentro la banda del caso). Sulla griglia fa ~2% di operazioni in
più nel resto della giornata (19.088 contro 18.665).

**Il passo della rotazione — qui avevo scritto una cosa falsa, e la correggo io perché
l'ho scritta io.** Avevo scritto che l'offset avanza «di uno per candela eseguita, 24 al
giorno», che 24 e 96 sono coprimi con 77 e che quindi il giro d'apertura visita tutti e 77
i punti di partenza in 77 giorni. **Il codice non fa quello.** `offset_coda` legge
l'**orologio** (`int(ts.timestamp()) // 900`), non conta le candele: dentro la seduta il
passo è +1, ma l'orologio corre anche di notte, quindi fra la stessa candela di due giorni
di fila il passo è +96, nel fine settimana +288 e sui ponti +384. Una settimana di borsa
fa 672 quarti d'ora, `672 mod 77 = 56` e `gcd(56, 77) = 7`: il giro d'apertura cammina su
un **reticolo** e non vede tutti i punti di partenza. Misurato dal pezzo PROVA su un
calendario NYSE vero (feste e ora legale incluse): **21 punti su 77 in 21 giorni di borsa**
(il mese di vita di questi bot), **56 su 77 in 77 giorni**, 74 in 126, 76 in 252. Quindi
«21 in un mese» era giusto e «tutti i 77 in 77 giorni» era falso. Dentro la giornata invece
le 24 candele danno 24 partenze diverse: l'accesso intra-giornata è pieno.

**I numeri dell'accesso restano validi, ma per la ragione opposta a quella che avevo
scritto.** Non valgono perché «entrambi i passi sono coprimi con 77»: valgono perché la
griglia di MISURA avanzava di 96 al giorno, notti comprese, cioè **sullo stesso orologio**
che il codice legge. Misura e implementazione usano lo stesso passo, non due passi diversi
che si pensavano equivalenti. 16,2%, +0,038 e 56→0 sono quindi i numeri di questo codice.

**La cosa che vale più del numero:** io e MISURA ci siamo verificati a vicenda su questo
punto e ci siamo confermati — **su un modello del codice che il codice non ha**. Il
controllo incrociato fra due pezzi non è una garanzia se entrambi controllano la proprietà
sbagliata invece di leggere la riga. La riga è una: `int(t.timestamp()) // 900`. Chi
rilegge questo diario tenga il doppio controllo per quello che è, e vada a vedere la riga.

**Il limite che resta, ora misurato:** dentro il mese di vita del bot il giro d'apertura
vede 21 punti di partenza su 77, e questo valeva con qualunque passo — quindi il verdetto
a un mese non cambia. Se questi bot vengono tenuti più a lungo e si vuole la copertura
piena del giro d'apertura, la strada è un offset **mescolato** (per esempio un hash
dell'orologio) e non un contatore, che un riavvio azzera. Sull'anno una coda **sorteggiata**
dà lo stesso accesso della rotazione (15,6% / −0,017), quindi non c'è un motivo misurato
per preferirla; se un giorno il mese diventasse il giudice, è l'alternativa da provare.

## 5. Cosa resta non rispondibile (e non lo rende rispondibile nessuna coda)

1. **La leva FILTRO sul cervello riallenato.** Era la ragione per cui `atr_doppio` esiste
   («dice quale delle due leve ha fatto il lavoro») e **non si legge per sottrazione**. Il
   confronto fra le due coppie, sull'anno, è il numero da ricordare:

   | coppia | operazioni del bot col filtro che esistono anche nell'altro |
   |---|---|
   | `atr_filtro` ∩ `atr_stop` (modello in produzione) | **77,9%** |
   | `atr_doppio` ∩ `atr_cervello` (cervello riallenato) | **37,8%** → 39,9% con la rotazione |

   Spaccato apertura/resto: 21,6% e 46,1% con l'ordine di oggi, 20,9% e 49,5% con la
   rotazione — **la rotazione non le muove**. (Nota: nemmeno `filtro` ∩ `stop` è un
   sottoinsieme esatto sull'anno; il 100% visto dal vivo il 07/12 era su 3 operazioni.) La
   causa non è la coda: `stoch_alto` cambia **quanti** segnali passano, non solo quali, e
   il bot filtrato pesca su tutto il listino proprio perché i posti di testa gli restano
   liberi. Per leggere quella leva servirebbe un'altra cosa — una selettività che non
   satura, o un bot in più — cioè una decisione sul **disegno della tornata**.
2. **La leva CERVELLO.** Già non rispondibile prima di questa storia (~3.800 giorni di
   borsa, t = +0,49 su 233 giorni appaiati), e con due motivi in più scoperti oggi: al
   primo giro del giorno le previsioni del modello IEX stanno sopra soglia sull'**85% dei
   titoli** (il modello SIP: 8%), e il cervello riallenato è **lungo nel 91,6%** delle sue
   aperture contro il 47,1% del modello in produzione. La coda non tocca niente di questo.
3. **Il confronto appaiato per operazione fra due bot con lo stesso cervello è muto per
   costruzione**, e vale la pena scriverlo perché la tabella Telegram sembra dire il
   contrario: girando nello stesso processo, due bot che aprono lo stesso titolo alla
   stessa candela hanno lo stesso prezzo, la stessa quantità e lo stesso verso, quindi la
   differenza sulle operazioni in comune è **esattamente zero** (`confronto_tornate`
   scrive "—" con il motivo "differenze tutte identiche"). Il filtro si misura sulle
   operazioni **non** fatte, non su quelle comuni.
4. **Il giro d'apertura decide su una candela vecchia.** `recent_bars` tiene solo candele
   complete, quindi alle 14:30 UTC l'ultima candela chiusa è quella della sessione
   precedente (dal vivo oggi: `ts_entrata` 2026-12-04 20:45, cioè 17 ore e 45 minuti
   prima) per i titoli senza stampe pre-market su IEX. Lo fanno **tutti** i conti, i 12
   compresi: non l'ho toccato, e non è un pezzo di questa correzione.
5. **Il prezzo del monitor non guarda il feed, e questa è una trovata da scrivere, non da
   correggere adesso.** `motore_virtuale.py:152` chiama `br.latest_price(tk)` **senza**
   passare il feed, quindi usa sempre il default (IEX); il motore delle tornate il feed lo
   passa. Finché le tornate girano su IEX — come girano su Hetzner — i due coincidono e
   non cambia niente. Ma con `--feed sip` il metro `atr_stop_dic26a` prenderebbe i prezzi
   del monitor da SIP mentre `formule_atr` li prende da IEX, e il metro smetterebbe di
   essere il metro: è esattamente la trappola già scritta nel quaderno
   («`formule_atr` su IEX ≠ SIP»). È **precedente** a questa correzione e non l'ho toccata:
   chi in futuro lancerà le tornate con `--feed sip` deve sistemare quella riga prima,
   non dopo.

## 6. La discontinuità nella storia dei due bot

`atr_cervello_dic26a` e `atr_doppio_dic26a` hanno le operazioni del 07/12 fatte con la
coda vecchia. Non ho resettato nessuno stato (non tocco `operativo/stato/`, e quello che
conta sta su Hetzner): la data è scritta nella `nota` dei due bot nel registro, e
`confronto_tornate` accetta `--dal AAAA-MM-GG` per far partire il confronto dal giorno in
cui la coda è cambiata. Un mese di vita che comincia il 07/12 perde un giorno: è il prezzo
più basso fra quelli disponibili.

## 7. Come si verifica

```bash
python operativo/virtuale/motore_tornate.py --prove   # 122 prove, erano 78
python operativo/prova_telegram.py                    # 30 messaggi, tabelle entro 38 car
python operativo/virtuale/tornate.py                  # il registro in chiaro, con la coda
```

Le 44 prove nuove stanno in `_prove_coda` (più il caso `NaN`, che sta nel gruppo del giro
perché è un cancello e non una coda) e sono scritte per cadere se la correzione si rompe,
non per confermarla:

- l'offset lo decide l'**orologio della candela** e non un contatore in memoria (un
  riavvio a metà giornata non rimette davanti l'alfabeto), non si muove dentro la stessa
  candela, e in 77 candele **consecutive** ognuno dei 77 titoli è primo della fila
  esattamente una volta. Una prova a parte inchioda che fra una seduta e l'altra il passo
  **non** è +1 (+71 dall'ultima candela di oggi alla prima di domani, +96 fra la stessa
  candela di due giorni di fila): è la riga che smentisce quello che avevo scritto nel §4;
- il ciclo con un bot **saturo** (due posti, quattro titoli tutti sopra soglia): con la
  coda del motore apre sempre i primi due di lista e i titoli in fondo non entrano **mai**
  — è il difetto del 07/12 in piccolo — con la rotazione li tocca tutti;
- un bot con la coda del motore apre le stesse posizioni **da solo e accanto** a un bot
  con la rotazione;
- rotazione **più filtro** (la combinazione di `atr_doppio`): in coda entrano solo i
  titoli che passano il filtro, e la rotazione gira su quelli;
- una coda sconosciuta **alza** invece di ripiegare sull'alfabeto in silenzio, e il
  registro la rifiuta all'avvio;
- **ogni coda dichiarabile ha il suo ordine, per costruzione**: `CODE` non è più scritta a
  mano, nasce da `ORDINI` (`CODE = (CODA_MOTORE,) + tuple(ORDINI)`), e una prova cade se
  qualcuno torna a scriverla a mano aggiungendo una coda senza ordine. Era la mina che ha
  trovato PROVA: prima l'ordine stava nel motore e l'elenco nel registro, due posti da
  tenere in pari senza che nessuno lo controllasse — e il modo in cui divergevano era il
  peggiore possibile (sotto);
- **il guasto di un bot resta del suo bot**: se l'assegnazione di un bot alza, il giro lo
  scrive nel log, salta quel bot e **arriva comunque a `salva()`**. Senza questa rete, una
  sola eccezione in fondo al giro lasciava le uscite a tempo solo in memoria (già fatte) e
  non su disco (dove la posizione restava aperta), e `main()` — che cattura tutto e ritenta
  fra 60 s — non moriva nemmeno: smetteva solo di salvare, per **tutti** i bot del
  processo, metro compreso. Verificato togliendo la rete per una corsa sola: il giro si
  interrompe subito dopo `CHIUSA DDD`, prima di salvare;
- i candidati che trovano i posti pieni si **contano**: `giro` ora scrive a ogni candela
  `⚠️ N segnali senza posto (10 posti, tutti occupati)`. È lo strumento che mancava — il
  difetto del 07/12 nel log sembrava solo un bot con poche aperture;
- una lista con un **titolo doppio** non fa dire al contatore che i posti erano pieni: la
  seconda volta la posizione è già aperta, che è un'altra cosa.

Due cose le ho corrette prima di consegnare, perché guardando i casi limite si vedevano:

- **l'offset si fissa all'inizio del giro**, non quando si assegnano i posti in fondo. Un
  giro dura ~83 secondi, ma se Alpaca rallenta può sforare nella candela dopo, e due giri
  di fila riceverebbero lo stesso primo della fila: la rotazione si fermerebbe proprio nei
  giorni in cui il motore fa fatica;
- **il doppione non si conta fra i "senza posto"** (vedi sopra).

E una terza, trovata guardando i casi limite, su cui **avevo sbagliato la diagnosi** — la
scrivo per esteso perché come l'avevo capita io avrebbe mandato qualcuno a mettere una
guardia nei 12 conti vivi, che non ne hanno bisogno.

**Una previsione `NaN` apriva uno SHORT, e la divergenza era dalla parte delle tornate.**
Il cancello era scritto `if abs(pred) < soglia: continue`: con `NaN` ogni confronto è
falso, quindi il bot **non** saltava, e `"buy" if pred > 0 else "sell"` dava `sell`. Avevo
concluso che fosse un difetto antico e condiviso con la produzione, e che correggerlo qui
avrebbe fatto divergere il metro da `formule_atr`. **È il contrario**, verificato nel
codice: la produzione gata nel verso opposto — `esperti._verdetto` scrive
`"agire": abs(pred) >= soglia` e `motore_virtuale.py` fa `if not v["agire"]: continue`, e
con `NaN` quell'`agire` è `False`, quindi il conto vivo **non apre niente**. Era il motore
delle tornate l'unico a divergere, e la guardia non allontana il metro dalla produzione:
lo **riallinea**.

Corretto in `motore_tornate.py` e in nessun altro file, nella forma **esatta** della
produzione (`agire = abs(pred) >= soglia`, poi `if not agire: continue`) e non con un
`if NaN: continue` davanti al cancello negativo: sui numeri buoni sono equivalenti, ma
così fra sei mesi nessuno deve chiedersi perché i due motori dicono la stessa cosa in due
modi diversi. La prova nuova è nel gruppo del giro: «una previsione NaN non apre NIENTE,
né long né short». Che inchiodi davvero l'ho verificato rimettendo il cancello vecchio per
una corsa sola: con quello, `NAN` finisce fra le posizioni aperte e cadono tre prove. PROVA
ci ha aggiunto il secondo danno, quello che non si vede: su un bot che satura quello short
fantasma **rubava un posto** a un segnale vero — nella sua prova il titolo `T11` entra col
cancello nuovo e non entra con quello vecchio.

### Il cancello sul prezzo, e l'asimmetria che avevo creato io

Il contenimento del paragrafo sopra protegge `_assegna_coda`, cioè **solo** i bot con la
coda dichiarata. PROVA ha fatto notare che lo stesso guasto dentro il ciclo per titolo —
dove aprono i bot con la coda `"motore"` — non era contenuto da niente, e che gli scoperti
erano `atr_stop_dic26a` (il metro), `atr_filtro_dic26a` e `gbmfisso_stop_dic26b`: cioè
**l'unico confronto di questa tornata che può chiudersi in poche settimane**. Il
contenimento stava dove serve meno. L'asimmetria l'avevo creata io in questo giro, quindi
l'ho chiusa.

**Non allargando il `try`.** Un `try` attorno al ciclo trasformerebbe qualunque errore di
programmazione nel percorso d'apertura in una riga di log e in un bot che non apre — che è
la forma esatta del difetto del 07/12 (un bot saturo sembrava un bot con poche aperture).
Quindi: **validare, non catturare**. Subito dopo il calcolo di `prezzo_ora`, e **prima**
sia dell'uscita a tempo sia dell'apertura, un prezzo che non si può usare salta quel
titolo per **tutti** i bot, con una riga `log.error` che dice **quale dei due valori** non
è valido (non quale dei due è stato scelto: con la chiusura NaN e `latest_price` buono,
scrivere «da latest_price» manderebbe a guardare il feed invece delle candele). Un prezzo
non usabile è un dato mancante, ed è trattato come tale: il titolo resta fuori anche da
`prezzi`, come ogni titolo saltato prima delle uscite, così `snapshot()` ed `equity()` non
vedono un NaN né uno zero.

**«Usabile» è finito E maggiore di zero, e la prima versione di questo cancello
controllava solo la finitezza.** `prezzo_usabile(v)` è `math.isfinite(v) and v > 0`,
perché il consumatore a valle è `conti.apri` → `int(self.notional / prezzo)`: con NaN alza
`ValueError: cannot convert float NaN to integer`, con zero `ZeroDivisionError`. Avevo
scritto nel commento del codice che «uno `0` cadrebbe sul `or`»: è vero per `latest_price`
(`0 or chiusura` → chiusura) e **falso per la chiusura stessa**, perché `(None or 0.0)` è
`0.0` — offline, o quando `latest_price` ritorna `None`, non c'è niente dietro su cui
cadere. `math.isfinite(0.0)` è `True`, quindi il cancello non scattava e il giro moriva
come prima sul percorso del metro. Sul percorso in rotazione il `try` conteneva
l'eccezione, ma `prezzi['CCC'] = 0.0` **entrava** in `prezzi` (e da lì in `equity()` e
`snapshot()`) e il candidato dietro in fila si perdeva: il `> 0` chiude anche quello,
perché il titolo esce prima di `prezzi`.

**Perché prima dell'uscita e non solo prima dell'apertura:** con un prezzo NaN `apri` alza
(`int(notional / prezzo)`), e questo si vede; ma `chiudi()` **non alza**, scrive un `pnl`
NaN nel trade. Un numero sbagliato in silenzio nel CSV da cui si legge il verdetto è
peggio di un'eccezione. Un `try` attorno all'apertura non l'avrebbe coperto: il cancello
sul prezzo sì.

**Quanto è reale l'innesco, e su cosa è contato** (la seconda metà della frase è il punto
di questo paragrafo). Contato su **tutti e tre i DB di candele**, 7.150.323 righe in tutto:

| DB | candele | `close` NaN/NULL | `close` = 0 |
|---|---|---|---|
| `data/raw/market.duckdb` (Polygon + Alpaca SIP) | 3.973.676 | 0 | 0 |
| `data/raw/market_iex.duckdb` | 2.703.848 | 0 | **8** |
| `data/raw/market_iex_2026.duckdb` | 472.799 | 0 | 0 |

Le otto: T il 17-20/05/2021 (sei candele), LOW il 19/05, KO il 07/06, volumi da 25 a 750
azioni — barre di pre-mercato. Nello stesso DB ci sono anche 6 `open`, 3 `high` e 10 `low`
a zero. **Il motore delle tornate legge i DB IEX**, quindi la chiusura a zero non è
un'ipotesi: è un caso che il feed ha già prodotto. Il NaN invece non si vede in nessuno dei
tre, e resta assicurazione.

**Come ho sbagliato, e come è stato trovato.** Avevo contato solo su `market.duckdb`, visto
0 e 0, e scritto che «su dati veri questo ramo non scatta mai». Il pezzo PROVA ha
ricontrollato il mio conteggio senza fidarsi e l'ha confermato **esatto — sullo stesso DB
sbagliato**: verificare che un numero sia esatto non è verificare che misuri la cosa
giusta. Il buco è stato trovato dalla misura del pezzo che coordina, su una strada dove il
mio argomento diceva «qui non serve guardare». Da qui la regola che ho applicato alla
tabella sopra: **un conteggio si scrive con la cosa su cui è contato, nella stessa riga**,
altrimenti la verifica successiva ripete l'errore invece di trovarlo.

Che prima morisse per davvero lo mostrano le prove, verificate per mutazione: togliendo
tutto il cancello, `ValueError: cannot convert float NaN to integer` e 109/110; togliendo
solo il `> 0`, `ZeroDivisionError: float division by zero` e 111/113; rimettendo la
conversione fuori dal `try`, `ValueError: could not convert string to float` e 114/115.

**Una regola sola, quattro cause.** La frase che il percorso del prezzo può dire adesso è
intera: *un titolo di cui non si riesce a stabilire il prezzo viene saltato per questo
giro, e la sua uscita è rinviata al giro dopo.* Le cause sono quattro ed enumerate — ed è
intera **perché sono enumerate, non perché nessuno riesce a immaginarne una quinta**:

| causa | com'era prima | prova |
|---|---|---|
| `recent_bars` che alza | già saltava («dati non disponibili») | preesistente |
| `close` che non diventa un numero | **alzava e usciva dal ciclo** | «n/d» sul terzo titolo |
| prezzo inutilizzabile (NaN, inf, ≤ 0) | **alzava in `apri`**, in fondo al ciclo | NaN e zero sui due percorsi |
| `latest_price` che alza (rete) | **alzava e usciva dal ciclo** | `URLError` e `TimeoutError`, due percorsi |

**La quarta è la più probabile di tutte, e capovolge l'argomento con cui ho mosso la
seconda.** Il `close` non convertibile l'ho spostato dichiarando che *non* è plausibile e
che il motivo era la verificabilità. Il prezzo dal vivo è il contrario: `br.latest_price`
è una chiamata di rete, **1.848 volte al giorno** (77 titoli × 24 candele) da un VPS che
parla con Alpaca, e `broker_alpaca._req` cattura `HTTPError` ma **non** `URLError`, né il
DNS che non risolve, né la connessione rifiutata, né il timeout di `urlopen(timeout=30)`.
Quella riga stava fuori dal `try`: una rete che cade al titolo 40 su 77 si portava dietro
le uscite a tempo dei 39 già scorsi. Il precedente era nello stesso file, scritto dalla
stessa mano: il monitor dello stop (`aggiorna_e_chiudi_stop`) avvolge **quella stessa
funzione** in un `try/except` e salta il titolo. Chi ha scritto il monitor sapeva che la
rete cade; nel ciclo no. Trovata da PROVA, misurata su entrambi i percorsi.

**Saltare e non ripiegare sulla chiusura** — la decisione è del pezzo che coordina, e la
ragione è che il ripiego sembra più gentile (`recent_bars` è riuscito, il `close` c'è) ma
introdurrebbe una **terza** semantica del prezzo nello stesso ciclo, mentre il rinvio
dell'uscita è già una promessa dichiarata e protetta da una prova. Una regola sola, in una
riga, invece di tre casi da ricordare.

**Quello che il salto costa, dichiarato:** un titolo saltato rinvia la sua uscita a tempo
di una candela (15 minuti) invece di essere ritentato da `main()` dopo 60 secondi. Sul
caso probabile — la rete che cade su **un** titolo — è un guadagno netto anche per la
parità: gli altri 76 si comportano esattamente come `formule_atr`, mentre oggi morivano
tutti e 77 e il ritento li spostava di un minuto. Sul caso improbabile — la rete giù per
tutto il giro — il metro salta la candela mentre `formule_atr` la scambia in ritardo: è
una divergenza, vale solo per i bot delle tornate, e la scrivo qui perché sia una scelta
e non una scoperta.

**La seconda metà di quel costo, verificata da PROVA e ben definita:** un titolo saltato
non entra in `prezzi`, e `prezzi` arriva così a `snapshot()` ed `equity()`. Non ci finisce
spazzatura: `unrealized` fa `prezzi.get(p["ticker"], p["entrata"])`, quindi una posizione
senza prezzo è valutata **al costo** e l'equity di quella candela vale
`capitale + realizzato`. È il ripiego che esisteva già per ogni titolo saltato da
`recent_bars`, è conservativo, e vale per tutti i conti da sempre: l'unica conseguenza è
che la riga di CSV di quella candela mostra le aperte al costo invece che a mercato. Non è
un difetto di questa correzione, ma è parte di quello che il salto comporta, quindi sta
scritto qui e non in un messaggio.

**Una cosa che NON ho toccato:** se `latest_price` ritorna `None` (nessun trade nel feed)
resta il ripiego di sempre sulla chiusura (`dal_vivo or chiusura`). È il comportamento dei
12 conti e la parità del metro. Solo il caso in cui **alza** salta il titolo.

Il dettaglio della seconda causa: prima era vera per tutto tranne una riga:
`recent_bars` stava dentro un `try` («dati non disponibili») ma
`chiusura = float(bars["close"].iloc[-1])` stava **fuori**, quindi un `close` che non
diventa un float — colonna di tipo oggetto con una stringa, un `None` in una colonna non
numerica — alzava e si portava dietro le uscite a tempo dei titoli **già scorsi**, in
memoria e non ancora salvate: il danno di sempre, al titolo 40 su 77. La conversione è
ora dentro quel `try`, l'`except` logga e salta il titolo (un `close` che non è un numero
*è* un dato non disponibile), e una prova lo inchioda con il guasto sul terzo titolo e
l'uscita pendente sul primo: se l'uscita di AAA non arriva su disco la prova cade. Questa
riga non è plausibile come lo zero — Alpaca manda numeri, e un `null` JSON diventa NaN in
pandas, che il cancello prende — e il motivo per spostarla è lo stesso del `> 0`: una
promessa intera si può verificare, una a metà fa concludere al lettore più di quello che
c'è.

**Il cancello rinvia l'uscita, non la cancella** (e c'è una prova, perché è una promessa
che nessuno proteggeva: chi un domani chiudesse comunque, al prezzo vecchio, non farebbe
cadere niente). Giro col feed rotto: la posizione sul titolo saltato resta aperta e nessun
trade viene scritto — meglio tenerla che chiuderla a un prezzo rotto. Giro dopo col feed
guarito: si chiude `30min` al prezzo vero. È la stessa semantica del ramo «dati non
disponibili» che c'era già, e misurata prima dal pezzo PROVA.

**L'innesco è raggiungibile anche dall'altro lato, non solo nel DB** (trovata di PROVA, e
chiude la domanda «ma quelle 8 candele sono dati vecchi?»): `broker_alpaca.recent_bars`
**non filtra le barre di pre-mercato**, toglie solo la candela in costruzione
(`ts + 15min <= adesso`). Quindi una barra di pre-mercato con la chiusura a zero può
essere l'ultima candela chiusa che il motore vede — e il giro d'apertura è proprio quello
dove la candela può venire dalla seduta precedente (§5 punto 4). Le 8 candele del DB non
sono solo storia: sono la stessa forma di dato che `recent_bars` restituisce dal vivo.

**Il conteggio dopo un guasto a metà** (anche questo di PROVA): `_posti_di_un_bot` ora
scrive quante ne ha aperte e quanti candidati ha trattato in un dizionario condiviso
invece di ritornare il numero, così se alza a metà il log dice `aperte prima del guasto 2
(e salvate), segnali persi 1` invece di `0 aperti, 4 persi`, e `aperti` nel riepilogo non
sotto-conta. Non sposta un conto: sposta quello che leggerà chi un giorno dovrà capire
cosa è successo, ed è lo stesso motivo per cui il difetto del 07/12 è rimasto invisibile.

**Una cosa da sapere sul `try` che resta** (segnalata da PROVA e non risolta): il
contenimento in `_assegna_coda` converte qualsiasi guasto del percorso della coda in una
riga `log.error` e in un bot che non apre. È meglio che far morire il giro, ma è anche la
forma del difetto del 07/12: un bot che smette di aprire non urla. Il `log.error` sta nel
file, e le notifiche Telegram non guardano il livello del log. Lo strumento che resta è la
classifica giornaliera: un bot con zero operazioni per giorni si vede lì, ed è lì che va
guardato.

## 8. Dove sta il codice

| file | cosa |
|---|---|
| `operativo/virtuale/tornate.py` | `_ordine_rotazione` e `ORDINI` (la sorgente unica: `CODE` nasce da lì), il campo `coda` del `Bot` (default `"motore"`), il controllo in `verifica()`, la coda `rotazione` sui due bot col cervello e il perché con i numeri |
| `operativo/virtuale/motore_tornate.py` | `offset_coda`, `ordina_coda` (che delega a `tornate.ORDINI`), `_apri_segnale`, `_assegna_coda` + `_posti_di_un_bot` (contenimento e conteggio), il cancello della soglia e quello sul **prezzo non finito** nel `giro`, e `_prove_coda` |
