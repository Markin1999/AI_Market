# `filtro2.md` — il settimo giro: l'ORDINAMENTO dei posti, non il taglio

> ## ⚠️ ESITO, SCRITTO IN TESTA — leggere prima del resto
>
> **Due candidati, nessun bot: uno `non_misurabile` prima del banco, uno `bocciata` dal
> banco.** `posto_al_fresco` è morto al controllo 1, pre-registrato (§1): la priorità **non
> varia** — ritardo 0 sul **97,0%** dei candidati, spread 0 nel **94,3%** dei giri.
> `posto_allo_scivolato` è **bocciata** (§6): `con26` **45,3°** percentile contro 150
> permutazioni casuali della coda, `sco26` 32,7°.
>
> **E la riga che vale più dei due candidati.** In `con26` — la finestra che decide —
> `posto_allo_scivolato` fa **+169,14$ appaiati**, il $/op gira da **−0,0237 a +0,0132** nel
> verso pre-registrato, e `live26` ha **t = 2,41, che PASSA `T_MIN`** (nessuno dei sei
> candidati bocciati ci era arrivato). Contro il metro giusto è il **45,3° percentile: 75
> permutazioni casuali su 150 fanno meglio.** **Senza il metro nuovo questo candidato si
> leggeva come una promozione.** È `taglio-casuale-come-metro` tradotto all'ordinamento, e
> ora ha il suo numero.
>
> **Lo strumento che non c'era, aggiunto (§3):** `banco.py --ordine`, contratto
> `priorita(d, m)`, metro = **permutazioni casuali della coda**, base `alfabetico`, e **due
> cancelli in più** (a pari operazioni; riordina qualcosa), mai uno in meno. **I cinque
> criteri non si sono mossi**: le tre impronte verificate prima e dopo sono **invariate** e
> le **righe 1-853 di `banco.py` sono identiche byte per byte**; `collaudo.py` passato. Non
> ho avuto bisogno di toccare nessuno dei cinque valori e **non chiedo di toccarli**: per far
> passare questo candidato servirebbe portare `con26` da 95° a 45°, cioè promuovere una
> regola che fa peggio del sorteggio. **`posti.py` non è stato toccato**: la priorità passa
> dalla porta che aveva già, verificata **trade per trade** su due anni.
>
> **I due numeri strutturali da non ri-derivare.**
> (a) **Dove la coda decide** (§2): nel **17,0%** dei giri, e **l'apertura non è il posto** —
> alle **09:15** `gbm_fisso` ha 7,0 candidati per **10** posti liberi e la coda decide nel
> 10,7%; alle **09:30** ha **26,0** candidati per 3 posti e decide nell'**80,7%**. Il «68,2%
> a 10/10 all'apertura» è occupazione **ereditata** dalla seduta prima.
> (b) **Il tetto della leva** (§4): l'oracolo che bara fa **+1,46 $/op in `con26`** contro un
> base di −0,024, **a pari numero di operazioni** — **60-70 volte** l'edge del conto. Quindi
> una bocciatura di questa famiglia si legge *il pozzo è profondo e questa corda è corta*,
> non *il pozzo è vuoto*: ed è l'opposto della famiglia dei tagli, dove quella tabella **non
> può esistere**.
>
> **Il mio errore di metodo, e la correzione per chi viene dopo:** avevo pre-registrato la
> condanna sul **delta contro il base** («delta ≤ 0 in `con26`») e **non è scattata** — il
> delta era +169$. A edge zero la condanna va scritta sul **percentile contro il metro**,
> perché il base è esso stesso una estrazione del sorteggio: in `con26` l'alfabeto sta al
> **56,7°, sopra il candidato**.
>
> **La domanda che consegno** (§7), con il §4 dietro invece di un'opinione: l'informazione
> per avvicinare quel tetto non sta in niente che si possa calcolare dalle colonne di oggi —
> l'unica cosa che potrebbe saperlo è **un predittore migliore**. Un **ordinamento sulla
> griglia nuova** non è un doppio del filtro: è l'unica forma in cui una previsione migliore
> si trasforma in conto **senza cambiare quante operazioni si fanno**. Lo strumento ora c'è.
> **Lo decide Marco.**

> **Com'era in una riga, prima dei verdetti:** la famiglia che nessuno aveva provato, dedotta
> da un numero che i sei giri precedenti avevano misurato ma non usato — **i 10 posti sono
> saturi, quindi bloccare un segnale non toglie un'operazione: libera un posto**. Il
> contratto `tiene(d, m)` non può esprimere un ordinamento; un ordinamento non toglie niente
> e a pari operazioni il confondimento col taglio casuale **non esiste**.

Quaderno del pezzo FILTRO2, 07/12/2026, su `gbm_fisso`. Riprendo la leva del filtro dopo
sei bocciature ([`cerca.md`](cerca.md), [`cerca2.md`](cerca2.md),
[`giudica.md`](giudica.md), [`giudica2.md`](giudica2.md)) **senza consegnare un settimo
taglio**, perché il motivo per cui i sei sono morti è strutturale e misurato:

1. l'edge di `gbm_fisso` è **1,04 bp per operazione**: con l'edge a zero togliere
   operazioni a caso migliora il conto da solo, e fra il **57% e il 69%** del delta che i
   candidati esibivano in `sco26` era «ho fatto meno operazioni»;
2. **i 10 posti sono saturi** (eseguito il **64,8%** dei segnali nel 2026, il **59,6%** nel
   2025): bloccare un segnale non toglie un'operazione, **libera un posto che va al titolo
   dopo in alfabeto**. Un taglio rimescola più di quanto tagli;
3. le tre porte dell'informazione (settore, sezione dei 77, strumenti esterni) sono chiuse
   con un numero ciascuna, e la macro non è promovibile per costruzione (`con26`: 0 righe).

Dal punto 2 segue la famiglia che nessuno ha provato: **se i segnali sono più dei posti,
qualcosa decide chi entra, e oggi è l'alfabeto.** Una regola di ordinamento non toglie
operazioni: cambia **quali**. A pari numero di operazioni il confondimento col taglio
casuale non esiste — ed è l'unico difetto di metodo che ha ucciso tutti e sei.

---

## 0. LA PRE-REGISTRAZIONE — scritta prima di guardare un solo numero di P/L

> Da qui alla fine del §0 non ho ancora misurato niente del candidato. Lo scrivo adesso
> perché la lezione di `giudica2.md` §6 è che un candidato dichiarato consistente **dopo**
> aver visto le finestre non vale niente.

### L'ipotesi, e il suo meccanismo

`gbm_fisso` è un **modello di rientro**: il 91,3% delle sue previsioni va contro il
movimento proprio dell'ultima candela (misurato in `cerca2.md` §1 e riprodotto in
`giudica2.md` §7). Scommettere sul rientro è scommettere che **quello spostamento appena
avvenuto** si riassorba nei 30 minuti successivi.

Ma la previsione non è calcolata sulla candela «appena avvenuta»: è calcolata sull'**ultima
candela chiusa disponibile per quel titolo**, e su IEX non tutti i 77 titoli hanno una
candela a ogni quarto d'ora. `posti.md` lo documenta per il giro d'apertura: i titoli senza
pre-market su IEX entrano portando `ts_entrata` = **la candela di chiusura della seduta
precedente**, cioè una previsione calcolata su un movimento di 17 ore prima.

**L'ipotesi:** un rientro previsto su una candela vecchia è già avvenuto (o già fallito)
prima che l'operazione apra. Quindi, **a parità di tutto il resto, il posto deve andare al
segnale più FRESCO** — quello calcolato sulla candela più recente.

**Perché è un ordinamento e non un taglio:** non toglie nessun segnale. Quando i candidati
sono più dei posti riordina la coda; quando sono meno, non fa niente. Il numero di
operazioni resta quello di oggi (da verificare: ±0,1% atteso).

**Perché non è nessuna delle quindici famiglie morte:** non usa la sezione trasversale dei
77 titoli, non usa il settore, non usa la macro, non usa uno strumento esterno, non usa
`|previsione|` (la priorità per convinzione è già morta: correla **−0,015** col guadagno).
Usa **il ritardo dello strumento di misura**, cioè una proprietà dell'apparato, non del
mercato. E non chiede nessun dato nuovo: `ts_segnale` è già in mano al motore
(`motore_tornate.py:752`), e la coda dichiarata per bot esiste già
(`tornate.ORDINI`): il costo di deploy è **una funzione d'ordine di una riga**, non un
percorso live nuovo.

### Come si demolisce — i controlli, scritti prima

| # | il controllo | cosa lo fa fallire |
|---|---|---|
| 1 | **esiste la materia prima?** la freschezza deve VARIARE fra i candidati che si contendono un posto | se nei giri contesi i candidati hanno tutti lo stesso ritardo, la regola è un no-op: niente da ordinare → `non_misurabile`, e va detto così |
| 2 | **a pari operazioni?** il candidato deve fare lo stesso numero di operazioni della coda alfabetica | se ne fa meno di ~0,5% in meno, il confronto è contaminato dal regalo del taglio e il candidato non vale più del metro dei tagli casuali |
| 3 | **il metro giusto**: percentile contro **150 permutazioni casuali della coda** (`ordine="casuale"`, semi diversi), non contro il base | sotto il 95° in `sco26` **o** in `con26` → bocciata. `posti.md` §6 ha misurato che un seme casuale arriva a **t = +2,41**: la banda è larga, e chi non la batte non ha misurato niente |
| 4 | **non è «i titoli liquidi», travestito** | se la priorità coincide con una lista fissa di titoli (corr alta fra rango di priorità e identità del titolo), è una scommessa sull'identità del titolo scelta sul passato: va dichiarata così e non è questa ipotesi |
| 5 | **la finestra pulita decide**: `con26` | delta ≤ 0 in `con26` → **la famiglia «freschezza del segnale» è morta per `gbm_fisso`** e va scritta così nel quaderno. Non chiedo un'altra soglia, non chiedo più dati |
| 6 | il verso | se il verso che paga è quello OPPOSTO (il posto al segnale più VECCHIO), l'ipotesi è falsa anche se il numero è grande: un meccanismo che funziona al contrario di come è stato dedotto è una pesca |

**La condanna, pre-registrata:** controllo 1 o 5 fallito → la famiglia è morta e lo scrivo.
Controllo 4 fallito → il candidato cambia nome e non è questa ipotesi.

### Dove si scopre, e con quale onestà

- **`2sem25`** è la finestra di scoperta. **Non è vergine: è la VALIDAZIONE di `gbm_fisso`**
  (`training/config.py:21-22`, `training/data/windows.py:76-81`), dove l'early stopping ha
  scelto i suoi 277 alberi su 1000 richiesti. Base +0,0209 $/op, quasi identico a `con26`:
  togliere operazioni non regala niente, e non brucia nessuna finestra d'esame.
- `1sem25` è l'**addestramento** (base +0,4603 $/op): si riporta e non decide.
- `sco26` ha il base negativo (−0,0920 $/op): **non si scopre là**.
- **si decide su `con26`** (base +0,0232 $/op): test, mai usata per scegliere niente.
- `nuovo` è 35 giorni contro i ~77 che servono: si riporta, non ci dipende un verdetto.

**Il pre-vaglio prima del banco** (`giudica2.md` §6): `simula_posti` + ~30 permutazioni
casuali, **solo `2sem25`**. Due su tre dei candidati di ieri non arrivavano al 95° nemmeno
nella finestra su cui erano stati scelti, e sono stati consegnati comunque.

**lordo = netto.** Nessuna commissione in nessuna riga.

---

## 1. Candidato 1 — `posto_al_fresco`: **morto al controllo 1**, senza arrivare al banco

**L'ipotesi** (quella del §0): il posto al segnale calcolato sulla candela più recente,
perché un rientro previsto su una candela vecchia è già avvenuto o già fallito prima che
l'operazione apra.

**Il controllo 1 l'ha uccisa in due minuti**, ed era pre-registrato: *la freschezza deve
VARIARE fra i candidati che si contendono un posto.* Non varia.

| | 2026 | 2025 |
|---|---|---|
| candidati con ritardo **0** (la loro candela è quella del giro) | **97,0%** | 96,8% |
| giri in cui lo **spread** di ritardo fra i candidati è 0 | **94,3%** | 89,5% |
| … solo nei giri **contesi** (>10 candidati per 10 posti) | **94,8%** | 90,7% |
| ritardo mediano dei candidati · q99 · max (minuti) | 0,0 · 1.005 · 5.370 | 0,0 · 1.050 · 5.550 |

E il colpo finale: il giro in cui il ritardo è grande — **09:15**, ritardo mediano 22,5
minuti, i titoli senza pre-market su IEX che portano la candela di ieri — è **l'unico giro
in cui `gbm_fisso` non è conteso**: 7,0 candidati medi per 10 posti liberi (§4).

**Quindi il verdetto giusto è `non_misurabile`, non `bocciata`**: ordinerebbe un giro su
venti, e nessuno di quelli che contano. L'ipotesi non è stata smentita — non è stata
provata. Confondere le due cose fa morire due volte un'idea che nessuno ha misurato, ed è
per questo che `verdetto_ordine` ha il cancello «riordina qualcosa» scritto dentro (§3).

**Cosa serve al prossimo, da questa morte:** prima di scrivere una priorità, misurare che
**vari dentro il giro conteso**. Una priorità costante dentro il giro non riordina niente,
qualunque meccanismo abbia dietro — e se la si porta al banco, il verdetto parla della sua
copertura, non della sua ipotesi. Costa un conteggio e zero minuti di banco.

Il file resta in `regole/posto_al_fresco.py` con questa condanna in testa, perché il numero
sia rifacibile. Nel quaderno come `posto_al_fresco` → `non_misurabile`.

---

## 2. DOVE la coda decide davvero — e una correzione al mio stesso mandato

Prima di giudicare un ordinamento serve sapere **in quanti giri la coda apre bocca**. I 10
posti non sono liberi all'inizio di ogni giro: una posizione dura 30 minuti = 2 giri, quindi
al giro `r` sono occupati i posti presi a `r−1` e `r−2`. Ricostruito dalle operazioni del
conto rigiocato (`ordine="motore"`), non da una copia del ciclo.

| | 2026 | 2025 |
|---|---|---|
| giri in cui il motore può aprire | 5.592 | 6.288 |
| posti liberi: mediana · a **zero** | 6 · nel **18,1%** dei giri | 6 · nel 20,4% |
| candidati per giro: mediana · media | 3 · 4,9 | 2 · 5,3 |
| **la coda DECIDE** (candidati > posti liberi > 0) | **952 giri = 17,0%** | 1.019 = 16,2% |

E spaccato per ora di New York, 2026 — è qui che sta la cosa che non sapevo:

| ora NY | giri | candidati medi | posti liberi (mediana) | la coda decide | posti assegnati |
|---|---|---|---|---|---|
| **09:15** | 233 | 7,0 | **10** | **10,7%** | 1.502 |
| **09:30** | 233 | **26,0** | 3 | **80,7%** | 1.745 |
| 09:45 | 233 | 14,5 | **0** | 0,0% | 532 |
| 10:00 | 233 | 10,5 | **0** | 12,9% | 1.521 |
| 10:15 | 233 | 8,5 | 1 | 41,6% | 650 |
| 10:45 | 233 | 5,3 | 2 | 47,2% | 749 |
| 11:30 | 233 | 3,3 | 4 | 21,0% | 601 |
| 13:00 → 15:00 | 233 ciascuno | 1,5-1,9 | 7-8 | 2,6-6,0% | ~300 |

**La correzione, e vale per chi legge il «68,2% a 10/10 nel giro d'apertura»:** quel numero
è di **occupazione**, e l'occupazione all'apertura è ereditata dalle posizioni della seduta
prima. Nel giro d'apertura vero — **09:15** — `gbm_fisso` ha **7,0 candidati per 10 posti
liberi** e la coda decide nel 10,7% dei giri: **l'apertura non è dove l'alfabeto decide.**
Lo è il giro delle **09:30** (26,0 candidati, 3 posti liberi, la coda decide nell'80,7% dei
giri), e poi la prima ora. Dalle 13:00 in poi la coda è quasi muta.

Due conseguenze pratiche, e la seconda spiega un'altra cosa:

- **la leva è concentrata**: ~950 giri all'anno su 5.592, dominati da uno solo dei 24 giri
  della giornata. Un ordinamento che non dice niente alle 09:30 non dice niente;
- **alle 09:45, 10:00 e 10:30 i posti liberi mediani sono ZERO**: il conto è pieno e la coda
  non arriva nemmeno a scegliere. Il tetto dei 10 posti morde prima della coda, e questo è
  il motivo per cui 14,5 candidati alle 09:45 producono solo 532 posti assegnati contro i
  1.745 delle 09:30. Chi vuole più leva sulla **selezione** deve guardare il numero di
  posti, che è una decisione di Marco, non un filtro.

---

## 3. LO STRUMENTO: il metro di un ordinamento, aggiunto a `banco.py`

Il metro di un taglio sono i **tagli casuali della stessa taglia**. Quello di un
ordinamento non esisteva, e il mandato mi autorizzava ad aggiungerlo. L'ho aggiunto come
**percorso nuovo** (`--ordine`), in fondo al file, senza spostare una riga di quelli che
c'erano.

### Le impronte: verificate PRIMA e DOPO, invariate

Ricetta di [`giudica2.md`](giudica2.md) §0, riprodotta identica (righe 74-79 senza il `\n`
finale; le due funzioni con il `\n`):

| oggetto | md5 prima | md5 dopo | |
|---|---|---|---|
| blocco «i criteri, scritti prima di guardare i numeri» (74-79) | `4be64476d6b9db242d331f6a898b4e49` | `4be64476d6b9db242d331f6a898b4e49` | **invariata** ✓ |
| `verdetto` (274-315) | `be3f582d7bb577beb5b3b2bc83c74f7e` | `be3f582d7bb577beb5b3b2bc83c74f7e` | **invariata** ✓ |
| `verdetto_griglia` (655-756) | `9e9a4f3d2038d79f29b2791f0e08786d` | `9e9a4f3d2038d79f29b2791f0e08786d` | **invariata** ✓ |
| `banco.py` intero | `7144847cb41887515f211feaca79f1cd` | **`1877d4e8684558ba4f63d5cabf23f604`** | cambiata, 07/12/2026 |

> Il md5 del file intero l'ho preso **due volte**: `28ae550be676d40dd4854aa0f1dafb5b` sulla
> prima versione di `con_priorita`, che il collaudo di equivalenza ha bocciato (sotto), e
> `1877d4e8684558ba4f63d5cabf23f604` su quella finale. Il primo è finito in una riga di
> quaderno prima della correzione, e il quaderno è append-only: la correzione è la voce
> `nota:correzione_md5_di_banco_dopo_il_percorso_ordine`, non una riscrittura. **Le tre
> impronte dei criteri sono invariate in entrambe le versioni.**

E la prova più forte delle tre impronte: **le righe 1-853 di `banco.py` sono identiche byte
per byte** a prima (`diff` vuoto). Tutto il mio codice sta dopo, più due righe
nell'`argparse` e un ramo in `main()`. I cinque valori riletti dal file:
`MIN_OP_2026 = 500`, `PERC_MIN = 95.0`, `T_MIN = 2.0`, `MIN_OP_NUOVO = 200`,
`RIPETIZIONI = 150`. **`collaudo.py` passato** dopo la modifica (COLLAUDO PASSATO, tutte le
nove sezioni). Si rifà con `scratchpad/filtro2/impronte.py`.

**`verdetto_ordine` non abbassa niente, e aggiunge due cancelli.** Legge le stesse costanti
dallo stesso posto — non ne copia nessuna — e ha in più:

1. **a pari operazioni**: il conteggio del candidato deve cadere dentro la banda delle
   permutazioni (o entro l'1% del base). Se fa meno operazioni **sta tagliando**, e un
   taglio si giudica contro i tagli casuali: con l'edge a 1,04 bp il solo operare meno vale
   più di qualunque candidato visto in questa tornata;
2. **riordina qualcosa**: se le operazioni coincidono col base la priorità è un no-op, e il
   verdetto è `non_misurabile`, non `bocciata`.

Non ho avuto bisogno di toccare nessuno dei cinque valori, e non lo chiedo.

### La porta: `posti.py` non è stato toccato

Il simulatore è validato al 99,8% e non si modifica — ma una delle code che ha già,
`nervosi_no`, ordina i candidati con la chiave `-|pred| / max(nervo[u, j], 1e-4)`, e
`d["nervo"]` è **solo una voce del dizionario**: nessun'altra riga del percorso la legge
(`posti.py:488` e `585`; l'altra lettura, in `taglie()`, è un esperimento di dimensione che
qui non gira). Passando `nervo[u, j] = |P[u, j]| / peso[u, j]` la chiave diventa
**esattamente `−peso`**, e la coda segue una priorità qualunque senza che il simulatore
sappia che esiste.

**Non l'ho creduta: due controlli di equivalenza contro le code che `posti.py` ha già,
trade per trade, a ogni corsa.**

| controllo | atteso | 2026 | 2025 |
|---|---|---|---|
| peso **costante** | `ordine="alfabetico"` | 15.054 op, −341,95$ **identici** | 16.512 op, +3.305,29$ **identici** |
| peso monotòno in `\|P\|` | `ordine="convinzione"` | 15.059 op, −299,30$ **identici** | 16.501 op, +4.273,28$ **identici** |

### E il difetto che quel collaudo ha trovato alla prima corsa — che è il motivo per cui esiste

La prima versione normalizzava la priorità col rango percentuale. Con un peso **in pareggio**
la divisione `|pred| / (|pred| / peso)` non torna esattamente `peso`: torna
1,4999999999999998 su una cella e 1,5000000000000002 su un'altra, e il `sort` **riordina per
rumore di virgola mobile invece di lasciare l'alfabeto**. Il controllo «peso costante =
alfabetico» è fallito sul 2026 con **9 operazioni diverse su 15.054** — e sul 2025 era
passato, cioè senza il controllo su due anni ci sarei passato attraverso.

La correzione: il peso non si normalizza, si costruisce **senza pareggi**. Ogni cella va in
fila per (priorità decrescente, indice del titolo crescente) — cioè i pareggi all'alfabeto,
come fa il conto di oggi — e il peso è la sua posizione in quella fila. Due pesi vicini
differiscono di 1/N (~4·10⁻⁷ su una base di 1,5), cioè **10⁹ volte** il rumore dell'ultimo
bit. Dopo la correzione i quattro controlli passano tutti e quattro.

Nel quaderno come `nota:metro_dell_ordinamento_e_la_porta_della_priorita`.

---

## 4. IL TETTO DELLA LEVA — il numero che rende leggibile tutto il resto

Questo è, secondo me, il numero più importante del file, e nessuno dei sei giri precedenti
l'ha posto in questa forma per la famiglia dei tagli.

`simula_posti(ordine="oracolo")` **bara**: ordina i candidati di ogni giro sul guadagno
**vero** dell'operazione (il prezzo d'uscita fra 30 minuti). Non è un candidato e non è
proponibile — è il **tetto**: quanto potrebbe valere, al massimo, scegliere meglio chi entra
fra i candidati che ci sono già.

| periodo | base $/op | **ORACOLO $/op** | ORACOLO $ | op base | op oracolo |
|---|---|---|---|---|---|
| `sco26` | −0,0440 | **+1,4421** | +11.640,57 | 8.060 | 8.072 |
| **`con26`** | −0,0237 | **+1,4622** | **+6.707,29** | 4.587 | 4.587 |
| `nuovo` | +0,0504 | **+2,0583** | +4.964,64 | 2.407 | 2.412 |
| `live26` | −0,0288 | **+1,6756** | +9.833,98 | 5.871 | 5.869 |
| `2sem25` | +0,0286 | **+1,2717** | +9.281,00 | 7.284 | 7.298 |

**A pari numero di operazioni** (8.072 contro 8.060; 4.587 contro 4.587): zero regalo da
«ho fatto meno operazioni», tutta ri-selezione. Su `2sem25` la differenza appaiata
dell'oracolo vale **+9.072$ con t = +19,17** su 128 giorni.

Letto con l'edge del conto a **1,04 punti base per operazione**: scegliere perfettamente
*quali* 10 dei candidati entrano vale **60-70 volte** il vantaggio che il conto ha oggi.

**Cosa autorizza a concludere, e cosa no.** Non autorizza a sperare: l'oracolo guarda il
futuro, e fra i criteri honesti e lui c'è tutta la distanza fra una previsione e un fatto.
Autorizza una sola cosa, ma è quella che cambia come si legge una bocciatura: **se una
priorità non trova niente, non ha provato che la leva non valga nulla — ha provato che quella
priorità non sa dov'è.** Il pozzo non è vuoto: è profondo. È l'opposto della lettura con cui
`cerca2.md` ha chiuso la famiglia dei tagli, e la differenza non è un'opinione — è questa
tabella, che per i tagli non esiste perché un taglio non può ri-selezionare a pari
operazioni.

Nel quaderno come `nota:tetto_della_leva_ordinamento`.

---

## 5. Il metro giusto: due nulli, e una mia previsione SBAGLIATA e misurata

Il mandato dice che il metro di un ordinamento è una permutazione casuale della priorità.
Prima di fidarmene ho sospettato che **non fosse abbastanza severo**, e lo scrivo perché la
previsione era mia e si è rivelata falsa.

Il sospetto: un criterio **fisso** e senza senso — una **ri-alfabetizzazione casuale**, cioè
un peso casuale per titolo costante nel tempo — scommette sempre sullo stesso tipo di
titolo, quindi le sue estrazioni sono correlate fra i giri e la sua banda dovrebbe essere
più **larga** di quella della permutazione rimescolata a ogni giro. Se fosse vero, battere
il metro del mandato non basterebbe.

Misurato su `2sem25`, 310 giri contesi, 400 estrazioni per banda:

| nullo | media $/op | **sd** | 5°-95° |
|---|---|---|---|
| **A** permutazione rimescolata a ogni giro (il metro del mandato) | +0,0521 | **0,0644** | [−0,056, +0,156] |
| **B** ri-alfabetizzazione fissa (peso casuale per titolo) | +0,0594 | **0,0674** | [−0,054, +0,169] |

**Rapporto 1,0: le due bande sono la stessa cosa.** La mia previsione era sbagliata, il
metro del mandato basta, e non serve un secondo nullo. Lo scrivo invece di cancellarlo
perché chiude una scorciatoia per chi viene dopo.

**E la cosa che quella tabella mi ha insegnato per caso, che vale più del controllo:**
l'alfabeto di oggi è **una estrazione della banda B**, e su `gbm_fisso` in `2sem25` sta al
**74,5°-77,5° percentile** — cioè *fortunato*. Su `formule_atr`, `posti.md` §6 lo trovava
all'estremo *sfortunato*. In nessuno dei due casi è una scelta: **un candidato deve battere
la banda, non l'alfabeto.** Se avessi misurato contro l'alfabeto avrei chiamato merito la
sfortuna di un sorteggio.

Nel quaderno come `nota:i_due_nulli_di_un_ordinamento_sono_equivalenti`.

---

## 6. Candidato 2 — `posto_allo_scivolato`: il pre-vaglio l'ha bocciato, e l'ho portato al banco comunque

**Il meccanismo.** `gbm_fisso` scommette sul rientro (91,3% dei segnali). Ma fra il close
della candela su cui la previsione è stata calcolata e il prezzo a cui l'operazione entra
c'è un salto — ed è il salto su cui questo progetto ha imparato la lezione più costosa: il
+103% del filtro di confidenza spariva entrando al prezzo vero del prossimo open (memoria
`edge-testa-illusione-entrata`). Quel salto non è rumore neutro: è una parte del rientro
già pagata, o non ancora.

    scivolamento = segno(previsione) · (prezzo di entrata − close del segnale) / close

- scivolamento **> 0** → il prezzo si è già mosso **nel verso** della scommessa: parte del
  rientro è già avvenuta prima che tu entri, e ne resta meno;
- scivolamento **< 0** → il prezzo è andato **ancora contro**: entri più in basso su un
  long, il bersaglio è più lontano, il rientro è intatto.

**Verso pre-registrato: il posto allo scivolamento più BASSO.** E non è nessuna delle
quindici famiglie morte: non usa la sezione dei 77, non il settore, non la macro, non uno
strumento esterno, non `|previsione|`. Usa lo scarto fra il prezzo del segnale e il prezzo
che si paga, che è una proprietà dell'**esecuzione**.

**L'idealizzazione, dichiarata prima del banco:** nel simulatore il prezzo di entrata è
`O[u+1]`, il riempimento; dal vivo è `prezzo_ora`, lo stesso prezzo visto un istante prima.
I due differiscono in media di **0,397 bp**, mediana 0, t = 1,05 ([`banco.md`](banco.md)).
**Non è il prezzo d'uscita**: quello resta futuro e nessuna riga della regola lo guarda —
ordinare sull'uscita è l'ORACOLO del §4, che il banco stampa a parte e marca BARA.

**Il costo dal vivo, gruppo 0.** Nessun dato nuovo: il motore ha già `prezzo_ora` e la
candela del segnale in mano al momento della decisione (`motore_tornate.py:752` e `790`), e
la coda dichiarata per bot **esiste già** (`tornate.ORDINI`, `tornate.CODE`, aggiunte il
07/12 dal pezzo CORREGGE). Il deploy sarebbe **una funzione d'ordine** in `tornate.ORDINI`,
un campo in più nel dizionario del candidato (il close del segnale) e un bot che la
dichiara. Zero righe sul percorso dei bot che esistono, zero download, zero modelli — cioè
**molto meno** di quello che costavano i sei candidati bocciati, che chiedevano
`MatriceLive.esterno`, `_MatriceFinta.esterno` e il calcolo degli indicatori fuori dai 77.

### Il pre-vaglio, su `2sem25` soltanto: **73,3° percentile**

`simula_posti` + 30 permutazioni casuali della coda, come [`giudica2.md`](giudica2.md) §6,
adattato all'ordinamento. Un minuto, nessuna finestra bruciata.

| conto, su `2sem25` | $ | op | $/op | percentile fra le 30 permutazioni |
|---|---|---|---|---|
| `alfabetico` (il base) | +208,63 | 7.284 | +0,0286 | 53,3° |
| `motore` (il conto di oggi) | +149,26 | 7.140 | +0,0209 | 36,7° |
| **`posto_allo_scivolato`** | **+295,91** | **7.296** | **+0,0406** | **73,3°** ✗ |
| convinzione — *già morta* (corr −0,015) | +469,14 | 7.297 | +0,0643 | **93,3°** |
| permutazioni: mediana · 5°/95° | +207,31 | 7.290 | +0,0284 | −79,54 / +468,24 |

**Due righe che valgono più del candidato.** (a) **73,3° nella finestra su cui è stato
scelto**: sotto l'asta, e il pre-vaglio ha fatto esattamente il lavoro per cui esiste. (b) La
priorità **per convinzione**, che il progetto ha già dichiarato morta con un numero
(`|previsione|` correla −0,015 col guadagno), fa **93,3°** — meglio del mio meccanismo. Cioè
in questa finestra parecchi criteri plausibili arrivano a 85-93° e **nessuno arriva a 95°**:
non è che il mio candidato sia debole, è che **l'informazione per ordinare non c'è in niente
di quello che si può calcolare**, e il 93,3° della convinzione è la misura di quanto sia
facile confondersi guardando una finestra sola.

**Perché l'ho portato al banco comunque, e lo dichiaro prima del verdetto:** non perché lo
meriti — il pre-vaglio dice che non lo merita — ma perché il percorso `--ordine` deve fare
la sua prima corsa intera, e perché la famiglia merita un verdetto su `con26`, l'unica
finestra pulita. **Mi aspetto `bocciata`.**

### Il verdetto del banco: **BOCCIATA** — e il metro si è guadagnato il suo posto

Comando canonico, nessuna variante:

```bash
OMP_NUM_THREADS=1 python training/decisione/evoluzione/banco.py \
    --ordine posto_allo_scivolato --sopra models/predittore_gbm_15m_h2.pkl
```

150 permutazioni casuali della coda, 2026 **e** 2025, 386 s. Riordina il **19,3%** delle
operazioni del base nel 2026 (21,1% nel 2025): non è un no-op.

| periodo | base $ | regola $ | motore $ | caso mediana | caso 5°/95° | **perc. regola** | perc. motore | appaiata $ | t |
|---|---|---|---|---|---|---|---|---|---|
| `sco26` | −354,51 | −746,46 | −723,53 | −616,16 | −961/−315 | **32,7°** ✗ | 34,0° | −391,95 | −1,16 |
| **`con26`** (decide) | −108,74 | **+60,40** | +103,74 | **+72,09** | −175/+339 | **45,3°** ✗ | 56,7° | **+169,14** | +0,63 |
| `nuovo` (35 giorni) | +121,30 | +484,11 | +285,01 | +260,35 | +10/+529 | 89,3° | 56,0° | +362,81 | +1,70 |
| `live26` | −169,05 | +567,06 | +275,73 | +261,40 | −68/+627 | 90,0° | 54,0° | +736,11 | **+2,41** ✓ |
| `1sem25` (addestr.) | +3.198,52 | +3.530,72 | +3.858,94 | +2.862,47 | +2.456/+3.308 | 98,0° | **100,0°** | +332,20 | +0,93 |
| `2sem25` (scelta) | +208,63 | +317,88 | +149,26 | +138,74 | −72/+461 | 80,0° | 53,3° | +109,25 | +0,43 |

**E la cosa per cui questo giro valeva la pena, che non è il candidato.** Guardate la riga
`con26` con il metro di ieri e con quello di oggi:

- **contro il base**: il delta è **+169,14$**, il $/op passa da **−0,0237 a +0,0132** — il
  segno gira, nella finestra pulita, **nel verso pre-registrato**. In più `live26` ha
  **t = 2,41 e passa `T_MIN`**, cosa che nessuno dei sei candidati bocciati ha fatto;
- **contro le 150 permutazioni**: **45,3° percentile**. Cioè **75 permutazioni casuali su
  150 fanno meglio**, e la regola sta **sotto la mediana del caso** (+60$ contro +72$).

**Senza il metro nuovo questo candidato si leggeva come una promozione**: delta positivo nel
verso giusto nella finestra che decide, più la `t` live sopra l'asta. Con il metro è la
mediana del sorteggio. È la stessa trappola che `taglio-casuale-come-metro` ha chiuso per i
tagli, tradotta all'ordinamento — e ora ha il suo numero.

**I due cancelli nuovi hanno funzionato, e uno ha morso:**

| periodo | op base | op regola | banda delle permutazioni | scarto |
|---|---|---|---|---|
| `sco26` | 8.060 | 8.075 | 8.053-8.082 | **+0,19% — dentro ✓** |
| `con26` | 4.587 | 4.584 | 4.578-4.599 | **−0,07% — dentro ✓** |
| `nuovo` | 2.407 | 2.380 | 2.399-2.423 | **−1,12% — FUORI** ✗ |
| `live26` | 5.871 | 5.838 | 5.861-5.887 | −0,56% — fuori |

Nelle due finestre che decidono **il candidato ordina a pari operazioni**: il confondimento
col taglio casuale non c'è, ed è misurato, non promesso. Ma in `nuovo` e `live26` — le due
finestre in cui i suoi numeri sono buoni (89° e 90°) — fa **operazioni in meno** e cade fuori
dalla banda. Limitato: 27 operazioni in meno per il +0,0504 $/op del base valgono **+1,4$**
su +363$, quindi non spiegano il numero; ma la forma è la stessa che ha ucciso i sei
candidati, e va scritta.

**Forma della morte: _sta sotto la mediana del caso dove decide, e i suoi numeri buoni sono
dove la finestra è troppo corta._** `live26` parte dal 27/07 e `nuovo` dal 16/10, quindi
`nuovo` è **dentro** `live26`: i **35 giorni** di `nuovo` portano **+362,81$** dei +736,11$
di `live26`, cioè il **49% del guadagno in 38% dei giorni** (+10,37$ al giorno contro
+7,92$). Il `t = 2,41` che passa l'asta poggia in buona parte su quei 35 giorni — **contro i
~77** che `gerarchia-misurabilita` prezza per far dire qualcosa a un filtro. Il banco lo dice
da solo: «per \|t\|=2 servono **49 giorni**» in `nuovo` è una promessa su una finestra che
non esiste ancora, e `nuovo` è anche la finestra in cui il candidato **esce dalla banda dei
conteggi** (−1,12%).

**La mia condanna pre-registrata era «delta ≤ 0 in `con26`» e NON è scattata**: il delta è
+169$. Lo dico invece di riscriverla, e la correggo per chi viene dopo: **a edge zero la
condanna va scritta sul percentile contro il metro, non sul delta contro il base** — perché
il base è esso stesso una estrazione del sorteggio (§5), e in `con26` l'alfabeto sta al
56,7°, cioè sopra il candidato. Una condanna scritta sul delta non discrimina.

**Il verso, controllo 6:** misurato con la statistica dentro il giro (i primi 10 dei giri
contesi di `2sem25` contro 400 permutazioni, §5 — non col simulatore intero), il verso
opposto — il posto allo scivolamento più **ALTO** — fa **14,8° percentile** contro il
**91,0°** del verso dedotto, e la `rho` dentro il giro cambia segno come deve
(−0,0516 → +0,0516). Il meccanismo **non** funziona al contrario: è la sola cosa
dell'ipotesi che i numeri confermano, e non basta a farla passare.

Nel quaderno come `posto_allo_scivolato` → `bocciata`, `misurato_su: gbm_fisso`,
`leva: ordinamento`, con il `metro` e l'`ordine_base` scritti nella voce perché un verdetto
di ordinamento **non si rilegge accanto a uno di filtro**: il metro è un altro e il base è
un altro.

---

## 7. Cosa serve al prossimo — non «non regge», ma quale controllo ha fallito

| candidato | controllo fallito | cosa deve avere un candidato per non ripeterlo |
|---|---|---|
| `posto_al_fresco` | **controllo 1**: la priorità non VARIA fra i candidati che si contendono un posto (ritardo 0 sul 97,0% dei candidati, spread 0 nel 94,3% dei giri) | **misurare la varianza della priorità DENTRO i giri contesi prima di scriverla.** Costa un conteggio. E guardare dove sono i giri contesi: per `gbm_fisso` è il giro delle **09:30** (26,0 candidati, 3 posti liberi, la coda decide nell'80,7%), **non** l'apertura delle 09:15 (7,0 candidati per 10 posti) |
| `posto_allo_scivolato` | **il percentile contro il metro**: `con26` **45,3°** (sotto la mediana del caso), `sco26` 32,7° (sotto l'alfabeto) — nonostante delta **+169$** e `t live26` **+2,41** | **non scrivere la condanna sul delta contro il base**: il base è una estrazione del sorteggio, e in `con26` l'alfabeto sta al 56,7°, sopra il candidato. La condanna va scritta sul **percentile contro le permutazioni**, prima di vedere i numeri |
| (tutta la famiglia) | **il pre-vaglio**: 73,3° su `2sem25`, con la priorità per **convinzione** — già dichiarata morta — a **93,3°** | se in `2sem25` il candidato non batte la **convinzione**, non ha informazione: la convinzione è il criterio che il progetto ha già misurato inutile (corr −0,015), ed è il pavimento, non il metro. Nessuno dei criteri provati arriva a 95° in quella finestra |

**La leva per cui non esiste ancora un candidato, e il motivo è pulito.** L'ordinamento
chiede la stessa cosa di un taglio — un numero che discrimini il guadagno atteso di un
segnale — ma la chiede **solo fra candidati dello stesso giro**, e a pari operazioni. Le
quindici famiglie morte sono morte perché quel numero non c'è nelle 29 colonne che il modello
già vede, nel settore, nella sezione dei 77, negli strumenti esterni e nella macro. **Il mio
scivolamento è l'unica cosa nuova che ho trovato fuori da quella lista** — è una proprietà
dell'esecuzione, non del mercato — e vale 45° su 100 nella finestra che decide.

**Quindi la domanda che consegno non è «abbassiamo il 95°»** (non ho toccato nessuno dei
cinque valori e non lo chiedo: per far passare `posto_allo_scivolato` servirebbe portare
`con26` da 95° a 45°, cioè promuovere una regola che fa peggio del sorteggio). È questa, e
ha il §4 dietro invece di un'opinione:

> **Il tetto della leva è +1,46 $/op in `con26` contro un base di −0,024, a pari operazioni:
> 60-70 volte l'edge del conto.** L'informazione per avvicinarlo non sta in niente che si
> possa calcolare dalle colonne di oggi. L'unica cosa che potrebbe saperlo è **un predittore
> migliore** — ed è esattamente il pezzo che sta allenando un cervello nuovo per questa
> tornata. Quando consegna una griglia, **un ordinamento sulla griglia nuova** non è un
> doppio del filtro: è l'unica forma in cui una previsione migliore si trasforma in conto
> **senza cambiare quante operazioni si fanno**. Lo strumento per misurarlo ora c'è.

---

## 8. Cosa ho toccato, cosa no

**Aggiunto** (percorso nuovo, in fondo al file, righe 1-853 identiche byte per byte):
`banco.py` → `carica_ordine`, `con_priorita`, `collaudo_ordine`, `permutazioni`,
`giudica_ordine`, `verdetto_ordine`, `stampa_ordine`, `ORDINE_BASE`, `ORDINE_METRO`,
`TOLLERANZA_OP`, `AVVERTENZE_ORDINE`, più `--ordine` nell'`argparse` e il suo ramo in
`main()`. md5: da `7144847cb41887515f211feaca79f1cd` a
**`1877d4e8684558ba4f63d5cabf23f604`** (07/12/2026).

**Impronte dei criteri, prima e dopo: invariate** (§3). **`collaudo.py` passato.**

**Scritto**: `regole/posto_al_fresco.py`, `regole/posto_allo_scivolato.py`, questo file, la
sezione «Un ORDINAMENTO invece di un taglio» in `evoluzione/README.md` (il contratto nuovo e
perché il vecchio non bastava), 7 righe nel quaderno (1 `non_misurabile`, 1 `bocciata`, 4
note, 1 annotazione `scelta`) — da 210 a 217 righe, nessuna riscritta, tutte con
`misurato_su: gbm_fisso` e `leva: ordinamento`.

**NON toccati**: `posti.py` (md5 invariato — la priorità passa dalla porta che aveva già),
`matrici.py` (`54164b6d2632a362d7fd6609ab443534`, lo stesso md5 di
[`giudica2.md`](giudica2.md) §7), `tagli_casuali`, `verdetto`, `verdetto_griglia`, i cinque
criteri, `motore_tornate.py`, `tornate.py`, i motori di produzione, `META`, lo storico.
**Niente Hetzner in nessuna forma.** Nessun ordine, nessun deploy: il conto Alpaca resta
paper e il deploy lo decide Marco.

Gli strumenti usa-e-getta e i log integrali stanno in
`/private/tmp/claude-501/s/567958992900/scratchpad/filtro2/` (con il suo `README.md`): si
perdono al riavvio, ed è giusto — la memoria del progetto è il quaderno, non i miei script.

**lordo = netto** in ogni riga di questo file. E **nessun totale qui va messo accanto a un
totale di Hetzner**: il banco misura differenze sulla stessa griglia, non livelli.

---

## 9. Dove sono, in una riga

**Un candidato morto a un conteggio prima del banco, uno bocciato dal banco, e uno strumento
che non c'era.** La famiglia dell'ordinamento non ha dato un bot — ma ha dato le tre cose che
alla famiglia dei tagli mancavano dopo sei bocciature: un **metro senza confondimento**
(misurato: a pari operazioni dentro la banda, nelle due finestre che decidono), la **mappa di
dove la leva può agire** (17% dei giri, l'80,7% di quelli delle 09:30, non l'apertura), e il
**tetto** (+1,46 $/op in `con26`, 60-70 volte l'edge del conto). Con quelle tre, una
bocciatura della famiglia si legge: *il pozzo è profondo e questa corda è corta* — non *il
pozzo è vuoto*.
