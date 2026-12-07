# `doppio.md` — la terza leva: un ORDINAMENTO sulla griglia nuova

Quaderno del pezzo FILTRO2, secondo mandato, 07/12/2026, su `gbm_fisso`. Il primo
([`filtro2.md`](filtro2.md)) ha chiuso con due candidati morti e uno **strumento**:
`banco.py --ordine`, il metro delle permutazioni casuali della coda, la mappa di dove la
coda decide, e il tetto dell'oracolo. Qui lo strumento incontra la cosa che gli mancava —
**informazione che non sta nelle colonne di oggi** — perché il pezzo CERVELLO ha consegnato.

## ESITO, SCRITTO IN TESTA

**Due candidati al banco, due bocciature. Zero bot. E due difetti del mio metro, trovati dai
controlli e non dal banco — che è il lascito di questo giro.**

| | |
|---|---|
| `posto_al_cervello` (la convinzione di `boostsez` sui segnali di `gbm_fisso`) | **BOCCIATA**: `sco26` 96° (p 0,040), **`con26` 20°**, `live26` t 1,99 contro 2,0. La condanna pre-registrata scatta: la sorgente «cervello boostato sulle trasversali» è chiusa per questa leva |
| `posto_al_solitario` (il posto a chi non ha compagni di settore e verso nel giro) | **BOCCIATA**: **`con26` 6,7°**, **`1sem25` 0,0°**, `live26` t 0,55 — e il 91,3° di `sco26` è ereditato dal base (differenza appaiata **−2,08$**, t −0,01) |

**I due difetti del metro, entrambi misurati:**

1. **le permutazioni della coda sono un nullo troppo debole per una priorità grossolana**: lo
   stesso criterio **con le etichette di settore mescolate** fa **86,7°** sulla finestra
   intera e **98,0° alle 09:30** contro il 96,0°/98,7° del criterio vero. Quel percentile
   misurava «ho rimescolato il 18% della coda», non il contenuto;
2. **un pre-vaglio su una finestra sola non è un metro**: **0,0° in `1sem25` e 96,0° in
   `2sem25`** — due metà dello stesso anno, stesso criterio, stesso metro.

Rimedio, scritto e lasciato nel progetto: `evoluzione/meccanismo.py` (screen di meccanismo su
tre finestre con `con26` non guardata, 40 s invece di 386) e `--gemelli N` (il nullo del
gemello finto). **`banco.py` non toccato in questo giro; i cinque criteri intatti e
riverificati.**

---

---

## 0. LA PRE-REGISTRAZIONE — scritta prima di guardare un solo numero di P/L

### Perché questa è la forma giusta della leva, e non un'opinione

Tre numeri già misurati la impongono:

1. **i 10 posti sono saturi**: la coda decide nel **17,0%** dei giri, e alle **09:30**
   `gbm_fisso` ha **26,0 candidati per 3 posti liberi** e la coda decide nell'**80,7%** dei
   giri. Bloccare un segnale non toglie un'operazione: **ne riassegna una**;
2. **il tetto dell'oracolo** è **+1,4622 $/op in `con26`** contro un base di −0,0237, **a
   pari numero di operazioni**: 60-70 volte l'edge del conto. Quel tetto **non esiste** per
   la famiglia dei tagli;
3. il cervello nuovo `boostsez` **non è promuovibile come cervello** (`live26` t = 0,04,
   `con26` 69,3° cioè dove sta `gbm_fisso` — `non_misurabile`), ma condivide il **36,7%**
   delle operazioni di `gbm_fisso` con l'**87,2% concordi di verso**: è **d'accordo su dove
   va il prezzo e in disaccordo su quali titoli**. È esattamente la materia prima che un
   ordinamento consuma, e che nessuna colonna di oggi mi aveva dato.

### Il candidato A, e la sua aritmetica dichiarata PRIMA

`boostsez` boosta **sopra `gbm_fisso` congelato** (`init_score = p_fisso`), quindi la sua
previsione è, per costruzione:

    P_boostsez = P_fisso + correzione        (la correzione è il contributo delle 7 trasversali)

Il candidato chiesto è «i segnali di `gbm_fisso`, ordinati dalla convinzione di `boostsez`»,
cioè priorità `segno(P_fisso) · P_boostsez`. **E qui c'è una cosa che va detta prima di
misurare, non dopo**: su una cella in segnale `segno(P_fisso) · P_fisso = |P_fisso|`, che è
**la priorità per convinzione — il criterio già dichiarato morto** (correla −0,015 col
guadagno) e che nel pre-vaglio di `2sem25` fa **93,3°**, cioè il **pavimento** di questa
famiglia. Quindi:

    A1  priorità = segno(P_fisso) · P_boostsez   =   |P_fisso|  +  segno(P_fisso) · correzione
                                                     ~~~~~~~~~     ~~~~~~~~~~~~~~~~~~~~~~~~~~
                                                     il pavimento   l'informazione nuova

**A1 è il pavimento più la correzione.** Se A1 vince, non si sa di chi è il merito. Quindi
porto con lui, **come controllo e non come secondo candidato**, la correzione da sola:

    A2  priorità = segno(P_fisso) · (P_boostsez − P_fisso)   =   segno(P_fisso) · correzione

A2 **non contiene** il criterio morto: è solo quello che le 7 colonne trasversali aggiungono.
Il controllo è la coppia, e si legge così, **deciso adesso**:

| A1 contro il pavimento (93,3°) | A2 | lettura |
|---|---|---|
| sopra | sopra | l'informazione nuova c'è, e si somma alla convinzione |
| sopra | **piatta** | **A1 è il criterio morto travestito**: il merito è di `\|P_fisso\|`, e va scritto così |
| piatta | sopra | la convinzione **diluisce** l'informazione nuova: il candidato giusto è A2, e lo dico senza portarlo al banco in questo giro |
| piatta | piatta | le 7 trasversali non ordinano: la famiglia è chiusa per questa sorgente |

Al banco va **uno solo**, scelto su `2sem25` col pre-vaglio, e la scelta va dichiarata nel
quaderno come `scelta: 2sem25`. Porto l'altro al banco **solo** se il coordinatore o Marco lo
chiedono: `giudica2.md` §6 ha pagato caro il «due versioni come domande separate».

### Il candidato secondo, dichiarato come scoperta

`orariosez` ha una correlazione sui ranghi dentro il giro in `con26` di **+0,0677 (t 2,71)**
contro +0,0067 (t 0,41) di `gbm_fisso` — **ma alle 09:30 è t = 0,30**, cioè niente proprio
dove la coda decide nell'80,7% dei giri, e quel campione **è stato guardato dopo `con26`**.
Lo porto **secondo**, e nel quaderno come `scelta: con26 (vista)`: non è una scoperta pulita
e il suo verdetto vale meno di quello di A, qualunque numero esca.

### Come si demolisce — i controlli, scritti prima

| # | il controllo | cosa lo fa fallire |
|---|---|---|
| 1 | **a pari operazioni**: il conteggio deve cadere dentro la banda delle permutazioni | fuori banda → sta tagliando, e il suo metro sono i tagli casuali |
| 2 | **riordina qualcosa** | operazioni identiche al base → no-op, `non_misurabile`, non `bocciata` |
| 3 | **il pavimento**: deve battere il **93,3°** della priorità per convinzione su `2sem25` | sotto → non ha trovato niente che `\|P_fisso\|` non avesse già |
| 4 | **≥ 95° percentile contro le permutazioni** in `sco26` **E** `con26` | sotto → bocciata |
| 5 | **alle 09:30** | un ordinamento che vince sulla finestra intera e **non** alle 09:30 ha vinto dove non si gioca: va dichiarato, e non si promuove sulla media |
| 6 | **la condanna**, nella forma corretta nel primo giro: **percentile contro le permutazioni**, non delta contro il base | se in `con26` il percentile è ≤ 50° (la mediana del sorteggio), la sorgente `boostsez` **non ordina** per `gbm_fisso`, e va scritto così nel quaderno |

**Niente dei cinque criteri si muove.** Il coordinatore riporta che il cancello «≥95° in
`sco26` E `con26`» è dove muore quasi tutto e che **`gbm_fisso` stesso non lo passerebbe**
(5,3° in `sco26`, 64,7° in `con26`): è una decisione di Marco e non la tocco. Se l'unico modo
di far passare qualcosa fosse muoverlo, lo scrivo e mi fermo.

### Dove si scopre

`2sem25` (la **VALIDAZIONE** di `gbm_fisso` — e anche di `boostsez`, che là ha scelto i suoi
alberi: non è vergine per nessuno dei due), si **decide su `con26`** (test, mai usata per
scegliere niente da nessuno), `1sem25` è addestramento e si riporta, `nuovo` è 35 giorni
contro ~77 e non ci dipende un verdetto. **lordo = netto.**

### La verifica della dichiarazione del pezzo CERVELLO — fatta, prima di appoggiarci qualcosa

| controllo | esito |
|---|---|
| `cervello/griglia.previsioni` su `gbm_fisso` stesso contro `posti.previsioni` | **bit a bit identiche**: 0 celle diverse su 470.797 (2026) e 517.050 (2025), max \|delta\| **0,000e+00**, maschere diverse in **0** celle, `soglia_5` 0,062400 contro 0,062400 |
| **`d` non viene ricostruita** (il rischio che renderebbe muto l'appaiamento) | **13 oggetti su 13 con la stessa identità in memoria** prima e dopo la chiamata (`O`, `H`, `L`, `C`, `ultima`, `idx_ns`, `righe_giro`, `apre`, `data_ny`, `minuti`, `nervo`, `tickers`, `giorni_borsa`), forme invariate |
| i due cervelli hanno previsione **nelle stesse celle** di `gbm_fisso` | maschere diverse in **0** celle su entrambi gli anni: l'ordinamento è sugli stessi segnali, non su un insieme diverso |
| `fine_addestramento` | **2025-06-30** in entrambi i checkpoint: `sco26`, `con26`, `nuovo` e `live26` sono **tutti** fuori dall'addestramento |

Si rifà con `scratchpad/filtro2/verifica_cervello.py`.

---

## 1. IL PRE-VAGLIO DEL DOPPIO — tre candidati, tre bocciature, su `2sem25`

Prima di spendere il banco (386 s a corsa) ho misurato i tre candidati su `2sem25` con
`simula_posti` e le permutazioni, come nel primo giro. 30 permutazioni al primo colpo, poi
**150**: fra due campioni da 30 il pavimento ballava di 10 punti di percentile (83,3° →
94,7°), e un riferimento che oscilla di 10 punti non è un riferimento. **Tutti i percentili
di questo diario sono a 150 permutazioni**, tranne dove è scritto il contrario.

### 1a. I tre candidati del mandato

`2sem25`, 150 permutazioni, finestra intera e poi il solo giro delle **09:30** (dove la coda
decide nell'80,7% dei giri):

| criterio | $ | op | $/op | perc. | riord. |
|---|---|---|---|---|---|
| `alfabetico` (base) | 208,63 | 7.284 | 0,0286 | 63,3° | — |
| **pavimento** `\|P_fisso\|` | 469,14 | 7.297 | 0,0643 | **94,7°** | 21,7% |
| **A1** `segno(Pf)·P_boostsez` | 168,00 | 7.294 | 0,0230 | **57,3°** | 21,4% |
| **A2** `segno(Pf)·(P_boostsez−Pf)` — la correzione sola, CONTROLLO | −102,57 | 7.286 | −0,0141 | **3,3°** (30 perm.) | 21,6% |
| **B** `segno(Pf)·P_orariosez` | −401,33 | 7.294 | −0,0550 | **0,0°** (30 perm.) | 20,7% |
| permutazioni: mediana | 138,74 | 7.291 | | banda op 7.280–7.302 · 5°/95° −72/+461 | |

Solo le **09:30**: base 49,3°, pavimento **92,0°**, A1 **36,0°** (−9,42 $ su 1.117
operazioni), A2 13,3°, B 0,0°.

**La tabella a quattro celle che avevo pre-registrato in §0 dà la casella in basso a
destra, quella che non avevo previsto come la più probabile**: A1 **sotto** il pavimento e
A2 **sotto il caso**. Cioè la correzione delle 7 trasversali non solo non ordina: **peggiora
l'ordine che il pavimento aveva già**. 29 permutazioni casuali su 30 fanno meglio di lei.

Letto accanto a quello che il pezzo CERVELLO ha misurato, è coerente e non è una sorpresa a
posteriori: `boostsez` «è d'accordo sul verso (87,2%) e in disaccordo su quali titoli
(36,7% di operazioni in comune)». **Il disaccordo su quali titoli è esattamente la parte
che qui si misura, ed è rumore.** La concordanza sul verso, che è la parte buona, un
ordinamento non la può usare: il verso lo ha già scelto `gbm_fisso`.

### 1b. Non mi sono fermato lì: il consenso fra cervelli

Quattro criteri in più, costruiti sul **consenso di verso** invece che sulla convinzione —
`acc = segno(segno(Pf)·P_altro)`, cioè +1 se l'altro cervello è d'accordo su dove va il
prezzo, −1 se contrario, 0 se indeciso:

| criterio | perc. (intera) | perc. (09:30) | riord. |
|---|---|---|---|
| **C1** consenso binario con `boostsez` (i concordi prima) | **94,0°** | 74,0° | **8,3%** |
| **C2** consenso a tre (quanti cervelli d'accordo) | 26,7° | 20,0° | 12,7% |
| **C3** consenso a tre, pareggi alla convinzione | 18,0° | 2,7° | 21,3% |
| **C4** consenso con `boostsez`, pareggi alla convinzione | 77,3° | 60,0° | 21,6% |

`C1` arriva a 94,0° riordinando solo l'**8,3%** delle operazioni — ma non supera il
pavimento (94,7°) e alle 09:30 crolla a 74,0°. **Nessuno dei sette criteri costruiti su una
previsione supera il pavimento della famiglia.** Portare `C1` al banco sarebbe prendere il
migliore di sette su una finestra vista per 0,7 punti di percentile sotto il riferimento:
non è un candidato, è il massimo di un campione.

## 2. ALLORA IL PAVIMENTO: il criterio «morto» è il più forte che abbiamo, e perché muore comunque

Il pavimento `|P_fisso|` è la priorità **per convinzione**, che il quaderno porta come
`chiusa` (`posto_al_convinto`, autopsia del 16/10, −0,015 di correlazione col guadagno). Ma
**quella voce non ha `misurato_su`**, e l'annotazione della tornata assegna a `formule_atr`
tutte le 184 voci precedenti: è stata chiusa su un'**altra griglia**, e i due cervelli
condividono il 31% delle operazioni. Sulla griglia del GBM non era mai stata giudicata, ed
è il criterio più forte di tutti e sette: **94,7°**, e **92,0° alle 09:30**.

Prima di portarla al banco ho misurato il suo **meccanismo** sulla griglia del GBM, cioè lo
stesso numero dell'autopsia ma dentro il giro, dove la coda decide: la correlazione di rango
fra `|P_fisso|` e il **guadagno vero del candidato** (quello dell'oracolo:
`segno(pred)·(O[r+3]−O[r+1])/O[r+1]`), giro per giro, con la t sui giri.

| finestra | giri | cand./giro | ρ dentro il giro | t |
|---|---|---|---|---|
| `1sem25` (addestramento) | 1.520 | 11,3 | **+0,0264** | **+2,13** |
| `1sem25` 09:30 | 121 | 27,1 | **+0,0464** | **+2,02** |
| `2sem25` (validazione) | 1.241 | 8,4 | +0,0124 | +0,85 |
| `2sem25` 09:30 | 128 | 22,5 | **+0,0399** | **+2,03** |
| `sco26` | 1.421 | 8,8 | **−0,0150** | −1,12 |
| `sco26` 09:30 | 122 | 25,9 | +0,0236 | +1,12 |
| `con26` | 1.246 | 8,7 | **−0,0133** | −0,95 |
| `con26` 09:30 | 110 | 26,2 | **−0,0291** | −1,36 |

**Il segno si ribalta fra l'anno su cui il modello è stato costruito e l'anno che decide.**
Positivo e significativo nel 2025 (dove `gbm_fisso` ha visto i dati e scelto i suoi 277
alberi), negativo nel 2026, e negativo anche alle 09:30 di `con26`, che è il punto esatto
dove la leva agisce.

E c'è il numero che chiude il cerchio: in `sco26` la correlazione vale **−0,0150**, cioè
**lo stesso −0,015 che l'autopsia del 16/10 aveva misurato su `formule_atr`**. Il criterio
non era chiuso sulla griglia sbagliata: era chiuso su un numero che **si riproduce**
identico su una griglia che condivide con quella il 31% delle operazioni. Il 94,7° di
`2sem25` è la finestra su cui il cervello è stato tarato, non una scoperta.

> **Lezione, e vale per chiunque riapra una voce `chiusa` priva di `misurato_su`:** che un
> criterio sia stato chiuso su un'altra griglia è un motivo valido per **ri-misurarlo**, non
> per aspettarsi un esito diverso. E il modo di ri-misurarlo non è il percentile sulla
> finestra di scoperta — è il **meccanismo sull'anno che decide**, che costa 40 secondi
> invece di 386 e qui ha dato la risposta prima del banco.

---

## 3. IL BANCO SUL CANDIDATO A — bocciato, e la condanna pre-registrata scatta

```
BANCO · ORDINAMENTO 'posto_al_cervello' · 150 permutazioni · griglia gbm_fisso
  collaudo porta · w costante contro ordine=alfabetico:    15.054 op = 15.054 · −341,95$ = −341,95$ · PASSA (2026)
  collaudo porta · w = |previsione| contro ordine=convinzione: 15.059 op = 15.059 · −299,30$ = −299,30$ · PASSA (2026)
  (e identici sul 2025: 16.512 = 16.512 · +3.305,29$; 16.501 = 16.501 · +4.273,28$)

VERDETTO: BOCCIATA
  · riordina il 19,3% delle operazioni del base alfabetico (21,4% nel 2025)
  · sco26: 8.073 operazioni, dentro la banda 8.053–8.082 delle permutazioni ✓
  · sco26: 96° percentile contro le permutazioni (l'alfabeto di oggi al 34°), p = 0,040 ✓
  · con26: 4.581 operazioni, dentro la banda 4.578–4.599 ✓
  · con26: 20° percentile (serve ≥95°) — regola −96$ contro caso mediana +72$; l'alfabeto al 57°
  · live26: t appaiata 1,99 (serve ≥2,0) su 93 giorni
  · nuovo (dal 16/10, mai usato per scegliere): 99° percentile, regola +699$ contro base +121$
```

| periodo | media $/g | sd $/g | t | giorni per \|t\|=2 |
|---|---|---|---|---|
| `sco26` | +0,45 | 29,40 | +0,17 | 17.025 (67,6 anni) |
| `con26` | +0,18 | 30,37 | +0,05 | 120.000 (476 anni) |
| `nuovo` | +16,50 | 34,73 | **+2,81** | 18 |
| `live26` | +6,74 | 32,67 | **+1,99** | 94 |
| `1sem25` | +18,04 | 79,04 | +2,51 | 77 |
| `2sem25` | −0,32 | 23,94 | −0,15 | 22.756 |

**La condanna che avevo scritto in §0 e nell'intestazione della regola scatta:** «se in
`con26` il percentile è ≤ 50°, `boostsez` non ordina per `gbm_fisso`, e la sorgente
"cervello boostato sulle trasversali" è morta per questa leva. Non chiedo un'altra soglia,
non chiedo un terzo cervello.» È al **20°**. La rispetto: chiuso.

### Le tre cose che questo verdetto insegna, e che non sapevo prima di spenderlo

**1. Il 96° di `sco26` con p = 0,040 non è un quasi-successo: è il profilo che il pezzo
CERVELLO aveva già descritto.** Il suo `nota:il_cancello_percentile_e_asimmetrico_sull_incumbent`
ha misurato che **dieci cervelli su dieci** stanno meglio in `sco26` e piatti in `con26`, e
che `gbm_fisso` stesso sta al 5,3° in `sco26` e al 64,7° in `con26`. Qui lo stesso profilo
si riproduce **su una leva diversa, con un metro diverso** (permutazioni della coda invece
di griglie finte): 96° in `sco26`, 20° in `con26`. Due leve indipendenti che trovano la
stessa asimmetria sono un fatto sulle **finestre**, non sui candidati.

**2. `nuovo` al 99° e `live26` a t = 1,99 non salvano niente, e il motivo va scritto una
volta per tutte.** `nuovo` sono **35 giorni** contro i ~77 che servono, ed è **contenuto in
`live26`** (che fa t = 1,99 su 93 giorni, cioè il voto largo che contiene quello stretto). Un
candidato che fa 20° in `con26` e 99° in `nuovo` ha un pezzo di finestra fortunato, non un
regime nuovo — e i 35 giorni non hanno la potenza per dire altro: il banco stesso calcola che
a quella dispersione servirebbero **18 giorni** per |t| = 2 in `nuovo` ma **120.000** in
`con26`, che è il modo numerico di dire «qui la media è rumore». Il `t = 1,99` contro una
soglia di 2,0 è la tentazione più grande di tutta la tornata, e si guarda esattamente come si
guarderebbe un 1,2: **il criterio non si muove.**

> **CORREZIONE, scritta appena me ne sono accorto (e il motivo per cui è grave):** avevo
> scritto qui che «`con26` contiene `nuovo` a sua volta». **È falso.** `banco.PERIODI` dice
> `con26` = **01/07 → 15/10**, e `nuovo` parte il **16/10**: le due finestre sono
> **disgiunte**, e `nuovo` è il periodo che comincia dove `con26` finisce. Quindi il 99° di
> `nuovo` è un voto su dati che `con26` non contiene — resta debole perché 35 giorni non
> bastano e perché sta dentro `live26`, ma non è «lo stesso voto guardato da vicino» come
> avevo scritto. Lo stesso errore mi era entrato nello strumento: `meccanismo.py` dichiarava
> `con26` fino al 31/12, e con quella finestra sbagliata il base di `con26` passava da
> **−108,74$ a +12,56$** su 6.994 operazioni invece di 4.587 — numeri non confrontabili col
> banco, senza che niente lo segnalasse. Ora `meccanismo.py` **legge le finestre da
> `banco.PERIODI`** invece di ridichiararle.

**3. Il collaudo della porta è l'unica cosa che ha reso leggibile il resto.** Le due
equivalenze trade-per-trade (peso costante = `alfabetico`, peso monotòno in `|P|` =
`convinzione`) passano **a dollaro e operazione identici su entrambi gli anni**. Senza di
loro un 20° in `con26` sarebbe indistinguibile da un difetto nel mio strumento.

---

## 4. CAMBIARE FAMIGLIA: nove criteri che non sono «una previsione migliore»

Dopo A, A2, B e i quattro consensi — sette criteri costruiti su una previsione, nessuno che
superi il pavimento — ho smesso di chiedere previsioni. Il mandato era «continui a produrre
e provare candidati finché uno passa»: produrre il nono criterio della stessa famiglia non è
produrre, è ripetere. Nove famiglie nuove, misurate prima col **meccanismo** (40 s) e poi,
solo le superstiti, col percentile (386 s):

| famiglia | cos'è, e perché non è qualità della previsione |
|---|---|
| **NER±** | il **nervo** del titolo (ampiezza media dell'ultimo giorno), nei due versi |
| **BRA±** | il **branco**: quanti candidati dello stesso settore **e verso** nello stesso giro |
| **PER** | la **persistenza** causale per titolo del guadagno teorico (60 e 20 giorni, shift di 1) |
| **SOR** | `\|P\|` diviso la media **causale** di `\|P\|` su quel titolo: la sorpresa di convinzione, che separa «il modello è convinto» da «il titolo è volatile» |
| **SHA** | `\|P\|` diviso il nervo: convinzione per unità di agitazione |

### 4a. Lo screen di meccanismo — `1sem25`, `2sem25`, `sco26`, e `con26` NON guardata

ρ di rango dentro il giro fra priorità e guadagno vero del candidato, t sui giri:

| criterio | `1sem25` | `2sem25` | `sco26` | `sco26`@09:30 |
|---|---|---|---|---|
| `P` pavimento `\|P\|` (riferimento, chiuso) | +0,0255 **+2,14** | +0,0082 +0,59 | −0,0038 −0,30 | +0,0236 +1,12 |
| `NER+` i più agitati prima | +0,0279 **+2,18** | +0,0115 +0,79 | +0,0201 +1,48 | +0,0174 +0,88 |
| `BRA−` i solitari prima | +0,0154 +1,18 | −0,0007 −0,04 | +0,0148 +1,00 | +0,0091 +0,37 |
| `PER20` persistenza 20 g | +0,0293 **+2,57** | −0,0212 −1,61 | −0,0151 −1,18 | −0,0092 −0,44 |
| `PER60` persistenza 60 g | +0,0124 +1,05 | −0,0014 −0,11 | −0,0243 −1,80 | −0,0028 −0,13 |
| `SOR` sorpresa di convinzione | +0,0203 +1,61 | +0,0250 +1,77 | −0,0089 −0,63 | **+0,0378 +1,62** |
| `SHA` `\|P\|`/nervo | +0,0053 +0,45 | +0,0013 +0,09 | −0,0137 −1,06 | +0,0190 +0,89 |

Due letture che valgono più dei singoli numeri:

- **`PER20` è il caso di scuola del quaderno**: +0,0293 con **t +2,57** in `1sem25`, e poi
  **negativo** in `2sem25` *e* in `sco26`. La persistenza per titolo è l'unico criterio con
  una t sopra 2 fuori dal pavimento, ed è quella che si ribalta più netta. «La strategia
  funziona su questo titolo di recente» è una selezione a 77 vie sul passato: in
  addestramento è un'informazione, fuori è un ricordo.
- **`SOR` era l'idea migliore che avessi** — il GBM prevede rendimenti, quindi i titoli
  volatili prendono `|P|` più grandi *per costruzione*, e normalizzare per titolo separa la
  convinzione dalla volatilità. Regge due finestre su tre (+1,61, +1,77) e alle 09:30 di
  `sco26` è il più alto di tutti (+0,0378), ma in `sco26` sulla finestra intera cambia
  segno. Non passa il criterio di spesa, e non l'ho portato al banco: è la stessa materia
  del pavimento, e il pavimento si ribalta.

**Nessuna delle nove passa il criterio di spesa** (stesso segno su tre finestre e |t| ≥ 2 in
almeno una) tranne `NER±`, che lo passa per via del `+2,18` di `1sem25` — l'anno di
addestramento — con `sco26` a +1,48 e `2sem25` a +0,79. Lo screen è un filtro di spesa, non
un oracolo: il percentile li ha giudicati tutti comunque.

### 4b. Lo strumento è rimasto, e serve al prossimo pezzo

Lo screen di meccanismo è ora un file del progetto, non uno script del mio scratchpad:
**[`evoluzione/meccanismo.py`](../../meccanismo.py)**, con il protocollo
(`con26` non si stampa senza `--decide`) e il motivo della sua esistenza nella docstring.

    python training/decisione/evoluzione/meccanismo.py --ordine <nome> --sopra models/predittore_gbm_15m_h2.pkl

Costa 40 s invece di 386 e **non sostituisce il banco**: non è un criterio di promozione (i
cinque non si toccano), è un criterio di **spesa**. Su `posto_al_convinto` ha dato la
risposta giusta prima di spendere il banco; su `posto_al_cervello` l'avrebbe data prima
(il banco l'ha poi confermata), ma l'ho scritto dopo averlo già lanciato, e il verdetto del
banco su A era dovuto al mandato.

### 4c. Il percentile sulle nove, e il primo criterio che supera il pavimento

`2sem25`, 150 permutazioni, base `alfabetico` 63,3°, pavimento `|P|` 94,7° (92,0° alle 09:30):

| criterio | $ | op | $/op | perc. | 09:30 | riord. |
|---|---|---|---|---|---|---|
| **`BRA−` i solitari prima** | **490,20** | 7.290 | **0,0672** | **96,0°** | **98,7°** | 17,9% |
| `BRA+` i più accompagnati prima | 0,84 | 7.284 | 0,0001 | 16,7° | 43,3° | 17,0% |
| `PER60−` persistenza al rovescio | 396,88 | 7.286 | 0,0545 | 90,0° | 84,7° | 20,2% |
| `N+` i più agitati prima | 153,22 | 7.291 | 0,0210 | 54,0° | 11,3° | 22,0% |
| `N−` i più calmi prima | 124,23 | 7.282 | 0,0171 | 41,3° | 62,7° | 20,4% |
| `C60` persistenza 60 g | −30,96 | 7.291 | −0,0042 | 13,3° | 36,7° | 19,0% |
| `C20` persistenza 20 g | −93,91 | 7.290 | −0,0129 | 4,7° | 44,7° | 20,3% |

**`BRA−` è il primo criterio della tornata che supera il pavimento**, e l'unico sopra il 95°
**alle 09:30**, dove la coda decide: 98,7°, +348,00$ su 1.115 operazioni, riordinando il
17,9%. I due versi stanno ai due estremi (96,0° contro 16,7°), che è il minimo che si deve
chiedere a un criterio con un senso.

E il contrappeso, scritto prima del banco nell'intestazione della regola: **18 criteri
vagliati su una finestra vista** (9 famiglie × 2 versi), a p ≈ 0,04 l'uno, fanno **0,7
superamenti del 95° attesi per puro caso**. Averne trovato uno è quello che il caso promette.

---

## 5. IL CANDIDATO AI SOLITARI — i controlli pre-registrati, prima del verdetto

### 5a. La previsione falsificabile: la concentrazione del libro DEVE scendere

Scritta nell'intestazione della regola prima del banco: se il meccanismo è la
**composizione** e non «scelgo operazioni migliori», allora la correlazione dentro il giro
resta ~0 (`−0,0007` su `2sem25`: è così) e deve scendere la **concentrazione del libro** —
quante posizioni aperte in contemporanea condividono settore **e** verso.

Misura: una posizione sta aperta 30 minuti (due candele); per ogni riga si guarda ogni
posizione aperta e la taglia del gruppo settore+verso a cui appartiene.

| finestra | conto | gruppo medio | in gruppo ≥3 | aperte medie |
|---|---|---|---|---|
| `sco26` | base `alfabetico` | 1,425 | 8,7% | 5,68 |
| `sco26` | **`posto_al_solitario`** | **1,372** | **6,7%** | 5,69 |
| `con26` | base `alfabetico` | 1,402 | 7,9% | 5,59 |
| `con26` | **`posto_al_solitario`** | **1,352** | **6,3%** | 5,59 |
| `2sem25` | base `alfabetico` | 1,373 | 7,6% | 5,18 |
| `2sem25` | **`posto_al_solitario`** | **1,322** | **5,8%** | 5,19 |

**La previsione si verifica, nel verso dichiarato e a libro identico** (5,68 → 5,69 posizioni
aperte: non sta cambiando quante ne tiene, sta cambiando quali). Il gruppo medio scende del
3,6% e la quota in gruppi da 3 o più scende di circa un quinto.

**E qui c'è il numero che mi ridimensiona l'ipotesi, scritto prima di sapere l'esito del
banco.** Avevo scritto «cinque candidati dello stesso settore e verso sono una scommessa
ripetuta cinque volte». Nel libro vero quel caso è **raro**: la posizione media condivide
settore e verso con **0,4 altre**, e solo il **7,9%** sta in un gruppo da 3 o più. Il
candidato toglie una parte di quel 7,9%. Qualunque cosa dica il percentile, l'esposizione
che questo criterio rimuove è **piccola** — e questo è un tetto alla parte del 96,0° che può
essere causale, misurato e non argomentato.

### 5b. Il confondimento della taglia del settore: non esiste, e il controllo nullo invece uccide il candidato

Il dubbio, scritto prima: `−branco` potrebbe essere una preferenza **statica per i settori
piccoli** (un titolo in un settore da 3 è strutturalmente più solitario di uno in un settore
da 12), cioè la stessa famiglia della persistenza per titolo che si ribalta. Tre criteri per
separare le storie, su `2sem25`, 150 permutazioni:

| criterio | $ | perc. | 09:30 | riord. |
|---|---|---|---|---|
| base `alfabetico` | 208,63 | 63,3° | 49,3° | — |
| `B−` il candidato: `−branco` | 490,20 | 96,0° | 98,7° | 17,9% |
| `S−` `−dimensione del settore` (statico) | 208,63 | 63,3° | 49,3° | **0,0%** |
| `F−` `−(branco / dimensione)`: la folla normalizzata | 490,20 | 96,0° | 98,7° | 17,9% |
| **`R−` `−branco` a settori MESCOLATI (controllo nullo)** | **366,72** | **86,7°** | **98,0°** | 17,5% |

- **Il confondimento non esiste**: i settori hanno **tutti esattamente 7 titoli** (11 × 7 =
  77), quindi la taglia è una costante, `S−` è una priorità costante e riproduce il base **a
  dollaro e operazione identici** (0,0% riordinate — che è anche una terza verifica
  indipendente del collaudo «peso costante = `alfabetico`»), e `F−` coincide con `B−`.
- **E il controllo nullo demolisce il candidato più del banco.** `R−` è lo stesso criterio
  con le **etichette di settore mescolate fra i titoli**: un criterio che non può voler dire
  niente. Fa **86,7°** sulla finestra intera e **98,0° alle 09:30** contro il 98,7° del
  candidato vero, riordinando il 17,5% contro il 17,9%.

Cioè: quel 96,0° non misurava «i solitari rendono di più». Misurava **«ho rimescolato il 18%
della coda in un modo strutturato»**, e un rimescolamento strutturato qualunque sta alto in
quella finestra per conto proprio.

### 5c. Il gemello finto generico: la stessa cosa, con un nullo che vale per qualunque candidato

Il controllo a settori mescolati è specifico di questo candidato. La forma **generica** dello
stesso nullo — che ho messo in `meccanismo.py --gemelli N` — è la stessa matrice di priorità
con le **colonne permutate** (`w[:, perm]`): tiene la struttura temporale e la grana del
criterio, e distrugge **solo** il legame priorità↔titolo. 30 gemelli:

| finestra | base $ | candidato $ | gemelli (mediana) | perc. sui gemelli |
|---|---|---|---|---|
| `1sem25` | 3.198,52 | 1.919,47 | 3.136,32 | **0,0°** |
| `1sem25`@09:30 | 697,57 | 145,69 | 659,48 | **0,0°** |
| `2sem25` | 208,63 | 490,20 | 241,07 | 93,3° |
| `2sem25`@09:30 | 45,10 | 348,00 | 66,36 | **100,0°** |
| `sco26` | −354,51 | −356,59 | −636,39 | 86,7° |
| `sco26`@09:30 | 396,21 | 393,08 | 208,02 | 86,7° |
| `con26` | −108,74 | −163,87 | — | **56,7°** |

Il verdetto del gemello è lo stesso delle permutazioni, e lo dice più forte: il candidato è
**al 100° percentile dei suoi gemelli alle 09:30 di `2sem25`** e **allo 0,0° alle 09:30 di
`1sem25`**. Un criterio con un contenuto non fa questo. E la mediana dei gemelli mostra la
cosa che le permutazioni nascondevano: nel `1sem25` **i gemelli finti stanno al livello del
base** (3.136 contro 3.198) mentre **il candidato vero crolla a 1.919** — cioè nella prima
metà del 2025 l'informazione di settore vera è *attivamente dannosa*, e mescolarla la rende
innocua. Quella è la firma di un criterio che inseguiva una coincidenza.

---

## 6. IL BANCO SUL CANDIDATO AI SOLITARI — bocciato, e il numero che chiude la famiglia

```
VERDETTO: BOCCIATA
  · riordina il 15,8% delle operazioni del base alfabetico
  · sco26: 8.071 operazioni, dentro la banda 8.053–8.082 ✓
  · sco26: 91° percentile (serve ≥95°) — regola −357$ contro caso mediana −616$
  · con26: 4.587 operazioni, dentro la banda ✓ (scarto 0,00% dal base)
  · con26: 7° percentile (serve ≥95°) — regola −164$ contro caso mediana +72$
  · live26: t appaiata 0,55 (serve ≥2,0) su 93 giorni
  · nuovo: 27° percentile, regola +176$ contro base +121$
```

| periodo | base $ | regola $ | caso mediana | caso 5° | caso 95° | perc. | appaiata $ | t |
|---|---|---|---|---|---|---|---|---|
| `sco26` | −354,51 | −356,59 | −616,16 | −961,31 | −314,51 | 91,3° | **−2,08** | −0,01 |
| `con26` | −108,74 | −163,87 | +72,09 | −174,88 | +339,45 | **6,7°** | −55,13 | −0,25 |
| `nuovo` | +121,30 | +176,46 | +260,35 | +9,82 | +529,10 | 27,3° | +55,16 | +0,29 |
| `live26` | −169,05 | −24,24 | +261,40 | −68,34 | +626,69 | 7,3° | +144,81 | +0,55 |
| `1sem25` | +3.198,52 | +1.919,47 | +2.862,47 | +2.455,82 | +3.308,37 | **0,0°** | −1.279,05 | −1,80 |
| `2sem25` | +208,63 | +490,20 | +138,74 | −71,98 | +461,49 | 96,0° | +281,57 | +1,15 |

**Il numero che chiude la famiglia: 0,0° in `1sem25` e 96,0° in `2sem25`.** Due metà dello
stesso anno, lo stesso criterio, lo stesso metro: dal peggiore di 150 permutazioni al 96°
percentile. Non è un criterio che funziona in un regime e non in un altro — è un criterio
**senza contenuto**, la cui dispersione fra finestre è più grande del suo effetto. Insieme al
gemello finto a 86,7°/98,0°, i due controlli dicono la stessa cosa da due lati.

**E il 91,3° di `sco26` non è suo.** La differenza appaiata lì è **−2,08$ con t = −0,01**: il
candidato riordina il 15,8% delle operazioni e muove il conto di due dollari. Quel 91° è il
percentile **del base**, ereditato. Un percentile alto che convive con una differenza
appaiata nulla non è un risultato: è il base visto attraverso il candidato.

---

## 7. COSA SERVE AL PROSSIMO, e cosa non serve più

### 7a. Cosa è stato escluso, con il numero accanto

| cosa | numero che la chiude |
|---|---|
| la **convinzione** del cervello di casa | meccanismo che cambia segno: +0,0264 (t +2,13) in `1sem25`, **−0,0133** in `con26`; e il `−0,0150` di `sco26` è lo stesso −0,015 misurato su `formule_atr` |
| la **convinzione di un secondo cervello** (`boostsez`) | banco: `con26` **20°** percentile. La parte buona (87,2% concordi di verso) un ordinamento non la può usare: il verso l'ha già scelto `gbm_fisso` |
| la **correzione trasversale** sola | **3,3°** su 2sem25: 29 permutazioni su 30 fanno meglio |
| `orariosez` dentro il giro | **0,0°**; e alle 09:30 di `con26` il suo t è 0,30 (lo diceva il pezzo CERVELLO) |
| il **consenso** fra cervelli (4 forme) | la migliore a 94,0° su finestra vista, 74,0° alle 09:30; nessuna sopra il pavimento |
| la **persistenza per titolo** | t **+2,57** in `1sem25` e negativa in `2sem25` *e* `sco26`: una selezione a 77 vie sul passato |
| la **sorpresa di convinzione** (`\|P\|` normalizzata per titolo) | regge due finestre su tre, cambia segno in `sco26`: stessa materia del pavimento |
| il **nervo**, nei due versi | il verso che vince sulla finestra intera (agitati, 54,0°) perde alle 09:30 (11,3°) |
| il **branco / la ridondanza di settore** | banco: `con26` **6,7°**, `1sem25` **0,0°**, e il **gemello finto a settori mescolati fa 86,7°/98,0°** |
| lo **scivolamento d'entrata** | banco (primo giro): `con26` 45,3°, `sco26` 32,7° |
| la **freschezza** del segnale | no-op: ritardo 0 sul 97,0% dei candidati |

**Undici criteri su una previsione, sette su altro: diciotto vagliati, quattro al banco,
quattro bocciati, zero promossi.**

### 7b. Quello che una priorità statica NON PUÒ esprimere, ed è dove resta la carne

Il contratto `priorita(d, m)` è una matrice **(giri × titoli)**: si decide prima e non sa
**chi è già in libro**. Quindi non può esprimere la cosa che la §5a ha mostrato essere la
vera domanda: non «quanta folla c'è fra i candidati», ma **quanto il candidato assomiglia
alle posizioni aperte in questo momento**. Nel libro vero la folla fra i candidati è sottile
(0,4 compagni per posizione, 7,9% in gruppi da 3+), ma la correlazione fra le dieci posizioni
aperte non è stata misurata da nessuno di questi diciotto criteri — e non è misurabile da un
criterio di questa forma.

Quella vive in due posti, entrambi fuori dalla leva ordinamento:
- **l'assegnazione dei posti** (`posti.py`, `tetto_settore`), che è dinamica per costruzione
  e che io non ho toccato e non toccherò: è validata al 99,8% e non è mio;
- **l'uscita**, che la `gerarchia-misurabilita` mette a **settimane** di tempo di misura
  contro i 77 giorni di un filtro. Con il tetto dell'oracolo a **+1,4622 $/op in `con26`** —
  60-70 volte l'edge — il pozzo esiste; nessuno dei diciotto criteri ha saputo attingerci, e
  il metro dice che non è per mancanza di soglia.

### 7c. Il protocollo, che è il lascito vero di questo giro

Un ordinamento, prima del banco, deve passare **tre** vagli e non uno:

1. **il meccanismo su tre finestre** — `meccanismo.py`, 40 s: ρ di rango dentro il giro fra
   priorità e guadagno vero, `1sem25` / `2sem25` / `sco26`, con `con26` non guardata. Stesso
   segno e |t| ≥ 2 in almeno una;
2. **il gemello finto** — `meccanismo.py --gemelli N`: la stessa priorità con le **colonne
   permutate**. Chi non batte la banda dei suoi gemelli non ha un criterio, ha un
   rimescolamento. Questo vaglio non esisteva, e sarebbe bastato a fermare
   `posto_al_solitario` prima di spendere 380 s;
3. **il percentile su almeno DUE finestre disgiunte** — perché lo stesso criterio ha fatto
   **0,0° in `1sem25` e 96,0° in `2sem25`**: su una finestra sola il pre-vaglio non ordina i
   candidati, li sorteggia.

Il «pavimento della famiglia» va cancellato come riferimento: 93,3° a 30 permutazioni, 94,7°
a 150, e il criterio sotto è chiuso per meccanismo. Non era un pavimento, era un'estrazione.

---

## 8. QUELLO CHE HO TOCCATO (e quello che non ho toccato)

**Scritto da zero**
- `training/decisione/evoluzione/meccanismo.py` — lo screen di meccanismo e il gemello finto;
- `training/decisione/evoluzione/regole/posto_al_cervello.py`, `…/posto_al_solitario.py`;
- `training/decisione/evoluzione/regole/README.md` — i due contratti (`tiene` vs `priorita`)
  e perché confonderli vuol dire usare il metro sbagliato;
- questo diario.

**Aggiunto in coda, senza riscrivere niente**
- `training/decisione/evoluzione/README.md` — la sezione sullo screen di meccanismo;
- `training/decisione/evoluzione/quaderno.jsonl` — **15 voci nuove** (da 226 a **241**
  righe), tutte con `leva: ordinamento` e tutte con `misurato_su: gbm_fisso` tranne due
  metodologiche, che un'annotazione finale assegna comunque (append-only: niente riscritto,
  le tre correzioni di oggi sono voci nuove che citano le vecchie);
- `training/decisione/evoluzione/tornate/LAVAGNA_dic26b.md`.

**`banco.py`: NON toccato in questo giro.** Le impronte, riverificate oggi:
`blocco_criteri` `4be64476d6b9db242d331f6a898b4e49`, `verdetto`
`be3f582d7bb577beb5b3b2bc83c74f7e`, `verdetto_griglia` `9e9a4f3d2038d79f29b2791f0e08786d`
— **invariate**; md5 del file intero `1877d4e8684558ba4f63d5cabf23f604`, lo stesso con cui si
era chiuso il primo giro. I cinque valori: 500 / 95,0 / 2,0 / 200 / 150. **CRITERI INTATTI.**
Il gemello finto l'ho messo in `meccanismo.py` e **non** in `banco.py` di proposito: è un
vaglio di spesa, e un sesto cancello non si aggiunge senza che lo decida Marco.

**Non toccati**: `posti.py`, `matrici.py`, `training/predittore/`, `models/` (solo letti),
i motori di produzione, `META`, lo storico. **Nessun Hetzner in nessuna forma, nessun deploy,
nessun ordine: Alpaca resta paper. Lordo = netto in ogni numero di questo diario.**

---

## 9. LA POSIZIONE, IN UNA RIGA

La leva dell'**ordinamento** nella forma «priorità statica» è esaurita come idee difendibili —
diciotto criteri, quattro al banco, quattro bocciati, e due dei quattro bocciati da controlli
che il mio stesso metro non conteneva; il pozzo però esiste (l'oracolo bara a **+1,4622 $/op
in `con26`**, 60-70 volte l'edge), e per attingerci serve una leva che **sappia chi è già in
libro** — cioè l'assegnazione dei posti o l'**uscita**, non una matrice (giri × titoli).

## 10. QUELLO CHE NON HO FATTO, E NON HO CHIESTO

Il mandato diceva: «se l'unico modo per far passare qualcosa fosse muovere i criteri, lo
scrivi e ti fermi». **Non lo chiedo, e non è quello che è successo**: i due candidati di
questo giro non sono stati fermati dal cancello, sono stati fermati dai **controlli nulli** —
il gemello finto a 86,7°/98,0° e lo 0,0° di `1sem25`. Un cancello più basso li avrebbe fatti
passare **senza renderli veri**.

Una cosa però l'ho misurata e la riporto, perché è informazione per Marco e non una
richiesta: **il base alfabetico non sta nello stesso posto nelle due finestre che decidono.**
Misurato con le finestre del banco e il suo stesso metro (150 permutazioni, `ordine="casuale"`):

| finestra | base $ | op | perm. mediana | 5° | 95° | **perc. del BASE** | $ dal base al 95° | $/op | bp/op |
|---|---|---|---|---|---|---|---|---|---|
| `sco26` | −354,51 | 8.060 | −616,16 | −961,31 | −314,51 | **91,3°** | +40,00 | 0,0050 | **0,05** |
| `con26` | −108,74 | 4.587 | +72,09 | −174,88 | +339,45 | **19,3°** | +448,19 | 0,0977 | **0,98** |
| `nuovo` | +121,30 | 2.407 | +260,35 | +9,82 | +529,10 | 16,0° | +407,80 | 0,1694 | 1,69 |
| `live26` | −169,05 | 5.871 | +261,40 | −68,34 | +626,69 | **2,0°** | +795,74 | 0,1355 | 1,36 |

Cioè: la coda alfabetica di oggi è **fortunata in `sco26`** (batte 91 permutazioni su 100) e
**sfortunata in `con26`** (ne batte 19). Un candidato che riordina poco **eredita entrambi**, e
il cancello «≥95° in `sco26` E in `con26`» finisce per chiedergli di recuperare la sfortuna
del base in `con26`: dal base al 95° di `con26` ci sono **+448$ su 4.587 operazioni**, cioè
**+0,0977 $/op** — su posti da 1.000$, **+0,98 punti base per operazione**, cioè **quanto
l'intero edge del conto** (1,04 bp). Non è impossibile in principio (l'oracolo ne sa 14,6 bp:
il cancello chiede il **6,7%** di quello che saprebbe un oracolo), ed è lo stesso fatto che il
pezzo CERVELLO ha trovato da un'altra leva e con un altro metro — `gbm_fisso` stesso al 5,3°
in `sco26` e 64,7° in `con26`, dieci cervelli su dieci con lo stesso segno.

**Due leve indipendenti che trovano la stessa asimmetria sono un fatto sulle finestre.** Cosa
farne — niente, oppure un criterio che guardi le due finestre insieme invece che ciascuna
contro il 95° — **lo decide Marco**. Io non ho toccato nessuno dei cinque valori, e `banco.py`
in questo giro non l'ho toccato affatto.

> **CORREZIONE a §10, mia, di un fattore 10:** nella prima stesura avevo scritto «+9,8 punti
> base per operazione». **Sono +0,98 bp**: 0,0977$ su un posto da 1.000$ fa 9,77·10⁻⁵, cioè
> 0,98 punti base, non 9,8 — e l'oracolo fa 14,6 bp, non 146. La lettura **non cambia di
> verso ma cambia di tono**: il cancello non chiede dieci volte l'edge del conto, ne chiede
> **uno**. Resta una richiesta grande (raddoppiare per riordino ciò che il conto guadagna in
> tutto), e resta il 6,7% dell'oracolo. La voce sbagliata è già nel quaderno
> (`nota:percentile_alto_con_differenza_appaiata_nulla_e_il_base`): il quaderno è
> append-only, quindi la correzione è una voce nuova che cita quella, non una riscrittura.
