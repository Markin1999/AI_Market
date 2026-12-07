# `giudica2.md` — il secondo giro di GIUDICA: i tre candidati di `cerca2.md` al banco

> **In una riga:** i criteri non si sono mossi (quattro impronte md5 verificate **prima** e
> **dopo**), i tre candidati **non si misuravano** come erano scritti e ho dovuto costruire
> la parte di porta che mancava, e una volta misurati sono **tutti e tre bocciati** —
> `accordo_tassi` **34° percentile** e **t appaiata 0,00** nella finestra pulita,
> `accordo_petrolio` **2°**, `accordo_tassi_forte` **47°**. Il numero che CERCA aveva
> dichiarato come condanna della sua famiglia — delta ≤ 0 in `con26` — **è scattato su
> tutti e tre**. Nessun accettato. L'asta resta dove è: per far passare il migliore
> andrebbe **abolita**, non abbassata.

Quaderno del pezzo GIUDICA, secondo giro, 07/12/2026. Il primo giro
([`giudica.md`](giudica.md)) ha chiuso tre candidati trasversali; questo chiude tre
candidati di cella su strumenti esterni.

---

## 0. I criteri non si sono mossi, e l'ho verificato due volte

Impronta presa alle 15:35, **prima di qualunque candidato**
(`scratchpad/asta/impronta_criteri.json`). Ricetta: il **testo grezzo** delle righe di
`banco.py`, md5 dei byte UTF-8 — il blocco dei criteri senza il `\n` finale, le due
funzioni con tutto il blocco.

| oggetto | righe | md5 | prima | dopo |
|---|---|---|---|---|
| `banco.py` intero | — | `7144847cb41887515f211feaca79f1cd` | ✓ | ✓ |
| blocco «i criteri, scritti prima di guardare i numeri» | 74–79 | `4be64476d6b9db242d331f6a898b4e49` | ✓ | ✓ |
| `verdetto` (il giudizio di un FILTRO) | 274–315 | `be3f582d7bb577beb5b3b2bc83c74f7e` | ✓ | ✓ |
| `verdetto_griglia` | 655–756 | `9e9a4f3d2038d79f29b2791f0e08786d` | ✓ | ✓ |

E i cinque valori riletti dal file, non dall'impronta: `MIN_OP_2026 = 500`,
`PERC_MIN = 95`, `T_MIN = 2.0`, `MIN_OP_NUOVO = 200`, `RIPETIZIONI = 150`.
Si rifà con `scratchpad/giudica2/impronte.py`.

**`banco.py` non è stato toccato: zero byte di differenza, prima e dopo tre verdetti.**

---

## 1. La cosa che ho trovato prima di poter giudicare: i candidati non si misuravano

Le tre regole chiedono `m.esterno("TLT", "roc")` (tutte e tre) e
`m.esterno("TLT", "atr")` / `m.esterno("TLT", "close")` (la terza). La porta
implementata in `matrici.py:esterno` serve **solo i byte grezzi** della tabella `esterni`:
`open, high, low, close, volume, vwap`. La tabella non ha indicatori — 8 colonne, e
`roc`/`atr` non ci sono. Quindi, lanciati come stavano:

    accordo_tassi        KeyError: colonna 'roc' inesistente per uno strumento esterno
    accordo_petrolio     KeyError: colonna 'roc' inesistente per uno strumento esterno
    accordo_tassi_forte  KeyError: colonna 'roc' inesistente per uno strumento esterno

Non è un difetto di CERCA (dichiara la ricetta in `cerca2.md` §6: `bars` 15 min IEX poi
`add_indicators` sulla serie intera) e non è un difetto della porta (è nuova di oggi e
verificata su ciò che espone). È una **giuntura mancante fra i due**, e l'ho trovata io
perché l'ho lanciata.

**Cosa ho fatto, e cosa NON ho fatto.** Non ho toccato `banco.py`, non ho toccato
`matrici.py`, non ho toccato le tre regole (md5 in §7). Ho scritto nello scratchpad un
`Matrici` sottoclassato — `MatriciDerivate` — che serve le colonne derivate di uno
strumento esterno calcolandole con `shared/indicators/calculate.add_indicators`, la
**stessa unica copia** che `iex/data_pipeline/scarica_iex.py:prepara` usa sui 77 titoli, e
allineandole con lo stesso `reindex(idx, method="ffill")` copiato parola per parola da
`matrici.esterno`. Al banco l'ho passata con una sostituzione a runtime
(`banco.Matrici = MatriciDerivate`), e il verdetto e la riga del quaderno li ha scritti
**`banco.main()`**, non io a mano.

**Non l'ho creduta: l'ho verificata** (`scratchpad/giudica2/verifica_porta.py`, tutte
passate):

1. **causalità** — gli indicatori calcolati sulla serie intera (2023-12 → 2026-12) contro
   quelli calcolati sulla serie troncata al 2025-12-31: su TLT, USO, GLD e VIXY, per `roc`
   e `atr`, **0 celle diverse su 15.724 / 13.197 / 13.716 / 12.192 timestamp in comune**,
   max |delta| **0,000e+00**. Se `add_indicators` guardasse avanti, qui si vedrebbe;
2. **allineamento**, su **entrambe** le griglie (32.352 e 36.960 giri), per TLT e USO, per
   `roc` e `atr`: **0 celle** diverse dall'ultima candela con `ts <= idx[r]`, **0 anticipi**
   della candela successiva, **0,000% di NaN**, **0 NaN nei giri in cui il motore apre**;
3. **convenzione** — il ritardo in minuti fra il giro e la candela servita: mediana **0,0**
   per i 77 titoli e **0,0** per TLT su entrambi gli anni, **0 valori dal futuro**. Lo
   strumento esterno è cieco esattamente come i titoli, non di più e non di meno.

E il controllo che conta più di tutti, perché è l'unico che prova che **sto misurando la
regola di CERCA e non una mia variante** (`verifica_maschere.py`):

| | `tiene` CERCA | `tiene` mio | | Jaccard CERCA | Jaccard mio |
|---|---|---|---|---|---|
| `accordo_tassi` `2sem25` | 50,2% | **50,3%** | con `mercato_mosso` | 0,320 | **0,315** |
| `accordo_tassi` `1sem25` | 49,3% | **49,4%** | con `mercato_giu_e_mosso` | 0,187 | **0,184** |
| `accordo_tassi` `sco26` | 52,0% | **52,2%** | con `mercato_concorde` | 0,451 | **0,450** |
| `accordo_petrolio` `2sem25` | 47,3% | **47,3%** | | | |
| `accordo_tassi_forte` `2sem25` | 39,7% | **39,6%** | | | |

Segnali del 2026: **27.203**, lo stesso numero del banco e di CERCA. I conteggi di
`con26`/`nuovo`/`live26` dei suoi file stanno ~5% sotto i miei in modo uniforme (3.963
contro 4.161 · 2.167 contro 2.288 · 5.190 contro 5.466): è la differenza fra «segnali» e
«segnali con esito calcolabile», non un disaccordo sulla maschera.

**La conseguenza per il deploy, e va detta anche se nessuno è passato:** se un candidato di
questa famiglia passasse, il verdetto onesto sarebbe «promossa al banco, **non deployabile
oggi**». Mancano `MatriceLive.esterno` e `_MatriceFinta.esterno` (CERCA lo dichiara, e
l'`AttributeError` è vero), **e** manca la parte che ho dovuto costruire io: nessuno dei due
percorsi sa calcolare `roc`/`atr` di uno strumento che non è nei 77.

---

## 2. Come si leggono questi tre verdetti — le regole di lettura erano fissate prima

(Questo file l'ho scritto dopo le misure, e lo dico invece di far finta. Ma le quattro
regole di lettura qui sotto non sono mie e non sono di oggi: tre le ha pre-registrate CERCA
in `cerca2.md` e nelle intestazioni delle regole **prima** di consegnare, la quarta è una
regola del progetto. Nessuna è stata scelta dopo aver visto il verdetto.)

**`sco26` non è una conferma pulita per questi tre candidati, e non perché lo dico io: lo
dichiara CERCA.** Ha confermato il **verso** dell'ipotesi avendo `sco26` sotto gli occhi,
ed è lì che ha scartato GLD e VIXY (`cerca2.md` §4 e la demolizione 1 di ogni regola).
Questo **non abbassa l'asta**: i criteri chiedono il 95° percentile in `sco26` **e** in
`con26`, l'impronta è `4be64476d6b9db242d331f6a898b4e49`, e restano quelli. Cambia **cosa
significa passarla**: passare una finestra che è stata vista prova meno di passare una
finestra mai guardata. Il peso del verdetto sta su **`con26`**, **`nuovo`** e **`live26`**.

**`1sem25` è la finestra di addestramento di `gbm_fisso`: si riporta e non decide.**

**La lettura pre-registrata di CERCA, rispettata.** Copertura piena (128/128 giorni in
`2sem25`, 122/122 in `sco26`, **93/93 in `live26`** — il banco conferma 93 giorni in tutti
e tre i confronti appaiati). Quindi una `t` sotto 1,0 si legge **«si sgonfia»**, non «non
misurabile». È il modo di non far dire a una bocciatura due cose diverse a seconda di cosa
conviene, e vale anche adesso che la bocciatura è arrivata.

**Il banco misura differenze, non livelli.** CERCA dichiara che il livello del suo harness
non combacia col banco (base per segnale +0,0206 contro +0,0118 in `sco26`, causa non
trovata). Ho usato il banco, e i livelli non combaciano: mezzo punto base muove il totale
di 514$ e il confronto appaiato di 20,71$. **Nessun totale di questo file va messo accanto
a un totale di Hetzner.**

**lordo = netto.** Nessuna commissione ipotetica, in nessuna riga.

---

## 3. I tre verdetti

Comando canonico, nessuna variante, più la sola sostituzione dichiarata in §1:

```bash
OMP_NUM_THREADS=1 python training/decisione/evoluzione/banco.py \
    --regola <nome> --sopra models/predittore_gbm_15m_h2.pkl
```

150 tagli casuali della stessa dimensione **in segnali**, 2026 **e** 2025, verdetto scritto
da `banco.main()` nel quaderno. ~7 minuti a candidato. Base di `gbm_fisso` periodo per
periodo: [`giudica.md`](giudica.md) §1 (`sco26` −723,53$ · `con26` +103,74$ ·
`nuovo` +285,01$ · `live26` +275,73$ · `1sem25` +3.858,94$ · `2sem25` +149,26$), riprodotta
identica in tutte e tre le corse di oggi.

### `accordo_tassi` → **BOCCIATA**

Blocca **13.210 segnali su 27.203 (48,6%)**; il conto passa da 63,9 a **42,1 operazioni al
giorno** in `sco26`.

| periodo | base $ | regola $ | caso mediana | caso 95° | percentile | appaiata $ | t |
|---|---|---|---|---|---|---|---|
| `sco26` (**vista**) | −723,53 | +177,64 | −210,96 | +304,89 | **86,0°** ✗ | +901,17 | +1,61 |
| **`con26`** (pulita) | +103,74 | **−108,11** | −39,45 | +282,53 | **34,0°** ✗ | −211,85 | −0,64 |
| `nuovo` (pulita) | +285,01 | +215,28 | +121,25 | +472,92 | 63,3° | −69,73 | −0,15 |
| **`live26`** (pulita) | +275,73 | +276,87 | +29,27 | +405,44 | 82,7° | **+1,14** | **0,00** |
| `1sem25` (addestr.) | +3.858,94 | +2.225,44 | +2.354,03 | +3.025,11 | 30,7° | −1.633,50 | −1,66 |
| `2sem25` (scelta) | +149,26 | +378,14 | +123,31 | +596,22 | 82,7° | +228,88 | +0,50 |

**Il numero che la decide: `con26` al 34° percentile, e un $/op che passa da +0,0232 a
−0,0370.** CERCA aveva scritto: «se in `con26` il delta per segnale è ≤ 0 … la famiglia
*propensione al rischio esterna* è morta per `gbm_fisso` e va scritta così nel quaderno».
È scattato: non solo il delta è negativo, la regola sta **sotto la mediana dei tagli
casuali** della stessa taglia (−108$ contro −39$). Nella finestra pulita, scegliere con TLT
fa **peggio che scegliere a caso**.

**E il numero che chiude il discorso sulla potenza: `live26` t appaiata = 0,00**, con
+1,14$ di differenza appaiata su **93 giorni su 93** coperti e ~5.500 segnali tenuti. Con
copertura piena non esiste la scusa dei giorni: è **assenza di differenza misurata**, non
assenza di misura. Per la lettura pre-registrata di CERCA: **si sgonfia**.

**Forma della morte: _non si distingue dal caso_** (86° → 34° → 63° → 83°, t live 0,00).
Degrada fuori dalla finestra vista e nella finestra che decide va sotto il caso.

### `accordo_petrolio` → **BOCCIATA**

Blocca **12.914 su 27.203 (47,5%)**; da 63,9 a **42,4 operazioni al giorno** in `sco26`.

| periodo | base $ | regola $ | caso mediana | caso 95° | percentile | appaiata $ | t |
|---|---|---|---|---|---|---|---|
| `sco26` (**vista**) | −723,53 | +368,60 | −212,49 | +281,27 | **99,3°** ✓ p=0,007 | +1.092,13 | +1,97 |
| **`con26`** (pulita) | +103,74 | **−515,69** | −17,85 | +300,64 | **2,0°** ✗ | −619,43 | −1,78 |
| `nuovo` (pulita) | +285,01 | +148,39 | +159,43 | +543,43 | 48,0° | −136,62 | −0,43 |
| **`live26`** (pulita) | +275,73 | −222,43 | +0,49 | +491,40 | 21,3° | −498,16 | −1,20 |
| `1sem25` (addestr.) | +3.858,94 | +2.073,99 | +2.378,91 | +2.974,44 | 18,0° | −1.784,95 | −1,33 |
| `2sem25` (scelta) | +149,26 | +536,10 | +51,92 | +507,07 | 96,0° ✓ | +386,84 | +0,75 |

**Questo è il caso più netto di tutta la tornata, e vale più dei numeri in sé: 99,3° dove
la finestra era stata vista, 2,0° dove non lo era.** Non «degrada»: si **capovolge**. Passa
il 95° in `sco26` **e** in `2sem25` — le due finestre che CERCA ha guardato — e nella
finestra pulita finisce **sotto il 2% dei tagli casuali**, cioè 148 tagli a caso su 150
fanno meglio di lui. $/op in `con26`: da +0,0232 a **−0,1703**, otto volte il base con il
segno rovesciato.

CERCA aveva previsto che cadesse, e aveva previsto **perché**: il terzile firmato alto del
`roc` proprio era −0,239 in `sco26`, «la firma che ha ucciso `concordi_roc`». La previsione
era giusta e il motivo era quello giusto.

**Forma della morte: _crolla fuori dalla finestra di scelta_.**

### `accordo_tassi_forte` → **BOCCIATA**

Blocca **15.738 su 27.203 (57,9%)**; da 63,9 a **33,7 operazioni al giorno** in `sco26`.

| periodo | base $ | regola $ | caso mediana | caso 95° | percentile | appaiata $ | t |
|---|---|---|---|---|---|---|---|
| `sco26` (**vista**) | −723,53 | +146,03 | −120,72 | +372,92 | **79,3°** ✗ | +869,56 | +1,55 |
| **`con26`** (pulita) | +103,74 | **−76,08** | −60,02 | +366,71 | **47,3°** ✗ | −179,82 | −0,49 |
| `nuovo` (pulita) | +285,01 | +126,19 | +95,30 | +462,33 | 55,3° | −158,82 | −0,33 |
| **`live26`** (pulita) | +275,73 | +201,42 | −53,90 | +427,79 | 78,0° | −74,31 | −0,13 |
| `1sem25` (addestr.) | +3.858,94 | +1.605,08 | +2.296,71 | +2.889,39 | **4,0°** | −2.253,86 | −2,26 |
| `2sem25` (scelta) | +149,26 | +445,31 | +106,72 | +465,45 | 93,3° | +296,05 | +0,63 |

**Il suo esame non era il percentile: era battere la piana in `con26`**, e CERCA l'aveva
scritto («se in `con26` il suo delta per segnale non è superiore a quello di
`accordo_tassi`, questa regola non ha ragione di esistere, qualunque percentile
raggiunga»). Risposta: $/op in `con26` **−0,0310** contro **−0,0370** della piana, e
percentile **47,3°** contro **34,0°**. Cioè la versione forte è **marginalmente meno
peggio**, con entrambe sotto il base e dentro la nuvola del caso (il 5°–95° dei tagli
casuali in `con26` va da −481$ a +367$: una differenza di 104$ fra le due regole sta
dentro quella nuvola e non è una misura).

**Quindi la domanda «conta l'intensità o conta il segno?» ha una risposta, e non è né l'una
né l'altra: a questa scala non si distingue.** Era la ragione per cui la regola era stata
portata al banco invece di essere decisa da CERCA, ed è giusto che ci sia venuta: il banco
l'ha separata, e il risultato è che il raddoppio del delta su `2sem25` (+0,1988 contro
+0,1111) era rumore della finestra di scoperta. Il 4° percentile in `1sem25` (t −2,26) dice
la stessa cosa dall'altro lato.

**Forma della morte: _non si distingue dal caso_**, più il suo esame specifico non superato.

---

## 4. Il metro, verificato invece che creduto

Il metro non è il base: sono i **tagli casuali della stessa dimensione**. Due cose andavano
controllate, e le ho controllate.

**(a) Quanto regala un taglio a caso in `sco26`.** Mediana dei 150 tagli: **−211$**,
**−212$**, **−121$** per i tre candidati, contro un base di **−723,53$**. Cioè in `sco26`
**+512$ / +511$ / +603$ arrivano da soli**, solo perché si fanno meno operazioni in un
periodo in cui il conto perde. Le differenze appaiate che i tre esibiscono là valgono
+901$, +1.092$, +870$: fra il **57% e il 69%** di ciò che sembra merito è «ho fatto meno
operazioni». È la memoria `taglio-casuale-come-metro` e la nota
`dove_si_scopre_un_filtro_per_gbm_fisso`, misurate una terza volta.

**(b) La crepa dichiarata:** `nota:stessa_taglia_in_segnali_non_e_in_operazioni` — i tagli
bloccano lo stesso numero di **segnali** della regola, non di **operazioni**. Per una regola
di **candela** il primo giro l'aveva misurata grossa (36,1% di operazioni tenute contro
58,5% dei tagli). Per queste tre, che sono di **cella**, era attesa piccola. **Verificata,
non creduta** (`scratchpad/giudica2/crepa_operazioni.py`, 40 tagli, griglia 2026 = tutte le
finestre che decidono):

| candidato | periodo | op base | op regola | **op% regola** | **op% caso** | scarto |
|---|---|---|---|---|---|---|
| `accordo_tassi` | `sco26` | 7.863 | 5.177 | 65,8% | 68,4% | **2,6 pt** |
| | `con26` | 4.478 | 2.921 | 65,2% | 68,5% | **3,3 pt** |
| | `nuovo` | 2.350 | 1.521 | 64,7% | 70,2% | 5,5 pt |
| | `live26` | 5.735 | 3.740 | 65,2% | 69,2% | 4,0 pt |
| `accordo_petrolio` | `con26` | 4.478 | 3.028 | 67,6% | 69,3% | **1,7 pt** |
| `accordo_tassi_forte` | `con26` | 4.478 | 2.456 | 54,8% | 60,1% | 5,3 pt |
| | `sco26` | 7.863 | 4.143 | 52,7% | 60,2% | 7,5 pt |

**La crepa non morde, e adesso c'è il numero che lo dice invece della fiducia.** Per una
regola di candela lo squilibrio era di **22 punti** (36,1% contro 58,5%); qui è di **1,7–5,5
punti** per le due regole piane e **5,3–7,5** per la forte, che blocca di più. E si può
**limitare l'effetto** invece di discuterlo: lo scarto in operazioni per il $/op del base dà
il massimo che quella differenza può valere —

    accordo_tassi        sco26 +19$ (a favore)  ·  con26 −3$  ·  nuovo −16$  ·  live26 −11$
    accordo_petrolio     sco26 +22$ (a favore)  ·  con26 −2$  ·  nuovo −13$  ·  live26 −9$
    accordo_tassi_forte  sco26 +54$ (a favore)  ·  con26 −5$  ·  nuovo −32$  ·  live26 −20$

contro differenze appaiate di **−212$**, **−619$** e **−180$** in `con26`. **Nessun verdetto
di oggi può essere stato spostato dalla crepa**, e nella finestra che decide il limite è
≤ 5$ per tutti e tre.

**E il confronto «a pari operazioni», per quel che se ne può fare.** Nel percorso di un
filtro non esiste (c'è solo in quello a due griglie) e costruirlo come criterio sarebbe una
decisione sui criteri, non una misura — quindi non l'ho costruito come criterio. Quello che
si può fare è calcolare il percentile **solo fra i tagli casuali finiti con un numero di
operazioni entro il ±2% di quello della regola**: siccome una regola di cella tiene
sistematicamente ~3 punti di operazioni in meno di un taglio della stessa taglia in
segnali, in **11 casi su 12** nessun taglio ci cade dentro e il conto non si fa. L'unico
caso con abbastanza vicini è **`accordo_petrolio` in `con26`** (14 tagli su 40), e là il
percentile a pari operazioni è **0,0°** — su 14 tagli con lo stesso numero di operazioni,
**14 su 14 fanno meglio della regola**. Il confronto appaiato in operazioni, dove esiste,
peggiora il verdetto: non lo salva.

---

## 5. Di quanto andrebbe spostata l'asta perché uno passasse — e non la sposto

Me l'avete chiesto e lo scrivo, ma la risposta non è «un po'»:

| candidato | serve `con26` | serve `live26` | oggi |
|---|---|---|---|
| `accordo_tassi_forte` (il migliore in `con26`) | 95° → **47°** | t 2,0 → **−0,13** | peggio del base in `con26` |
| `accordo_tassi` | 95° → **34°** | t 2,0 → **0,00** | sotto la mediana del caso in `con26` |
| `accordo_petrolio` | 95° → **2°** | t 2,0 → **−1,20** | 148 tagli casuali su 150 fanno meglio |

Il secondo criterio non andrebbe allargato, andrebbe **abolito**: una t di 0,00 su 93
giorni pieni è l'assenza di differenza, non una differenza piccola. E il primo andrebbe
portato **sotto la mediana del caso**, cioè si chiederebbe al banco di promuovere una
regola che fa peggio del tagliare a caso. **Non è un caso di asta un po' troppo alta: non
c'è nessun numero del 95° che si possa spostare onestamente.** Se qualcuno vuole spostarla,
lo decide Marco, e io gli consegno queste tre righe.

---

## 6. Il motivo di ogni bocciatura, nella forma che serve al giro dopo

Mandato a CERCA, e messo nel quaderno. Non «non regge»: **quale controllo ha fallito, e
cosa deve avere un candidato per non ripetere lo stesso errore.**

| candidato | controllo fallito | cosa cambia nel giro dopo |
|---|---|---|
| `accordo_petrolio` | 95° in `con26`: **2,0°**, e `con26` $/op −0,1703 contro +0,0232 | la famiglia aveva un numero vero in `sco26` (99,3°) e il **capovolgimento** dice che era selezione sulla finestra vista. Non serve un quinto strumento né una soglia: serve un dato che non sia stato guardato mentre si scriveva l'ipotesi |
| `accordo_tassi` | 95° in `con26`: **34,0°** (sotto la mediana dei tagli) e t `live26` **0,00** su 93/93 giorni | la consistenza fra le tre finestre di CERCA (+0,109 / +0,089 / +0,132 per segnale) **non ha predetto niente**: due di quelle tre finestre erano viste. Un candidato va dichiarato consistente solo su finestre **mai guardate**, e `con26` è l'unica che lo è davvero in questa tornata |
| `accordo_tassi_forte` | il suo esame: non batte la piana in `con26` (−0,0310 contro −0,0370, differenza dentro la nuvola 5°–95° che va da −481$ a +367$) | non portare al banco una versione «più stretta» di un candidato come domanda separata finché la versione piana non ha passato una finestra pulita: a edge zero la nuvola del caso è più larga della differenza fra le due, quindi la domanda non è rispondibile e costa un morso e mezzo |

**La lezione trasversale, e la più usabile delle tre.** CERCA ha ordinato i tre candidati
per **delta per segnale** (+0,2327 > +0,1988 > +0,1111) e il banco li ha ordinati in modo
**diverso e quasi inverso** in `con26` (47° > 34° > 2°: il delta più grande ha dato il
percentile più basso). Non è un difetto del suo harness: la nota
`dove_si_scopre_un_filtro_per_gbm_fisso` lo dice già — il regalo del taglio casuale vive in
`simula_posti` (10 posti saturi, coda alfabetica), non al livello dei segnali, quindi **si
può misurare bene sui segnali e ordinare male il conto**. Oggi quella frase ha i suoi
numeri.

**Il pre-vaglio che costa un minuto e che chiedo a CERCA di fare prima di consegnare.**
Rigiocare il candidato con `posti.simula_posti` sulla griglia **2025** e confrontarlo con
**30 tagli casuali della stessa taglia**, guardando **solo `2sem25`** (la finestra di
scoperta: nessuna finestra d'esame viene bruciata, e lì tagliare non regala niente, base
+$0,0209/op). Oggi avrebbe dato 82,7° · 96,0° · 93,3°: **due dei tre candidati non
arrivavano al 95° nemmeno nella finestra su cui erano stati scelti**, e si sarebbe saputo
prima di spendere 21 minuti di banco e tre righe di quaderno. Non è un previsore del
verdetto — `accordo_petrolio` passa il pre-vaglio a 96° e poi fa 2° in `con26`, e la nota
dice già che `2sem25` non predice — è un **filtro contro i candidati già morti**, e va
usato come tale.

---

## 7. Cosa ho scritto, cosa ho toccato, cosa no

**Quaderno** (append-only, `quaderno.jsonl`): tre verdetti da `banco.main()` —
`accordo_tassi`, `accordo_petrolio`, `accordo_tassi_forte`, tutti `bocciata`, tutti con
`misurato_su: gbm_fisso` — più un'annotazione `scelta` per tutti e tre
(`2sem25 (sco26 e 1sem25 viste), scelta il 2026-12-07`) e due note: la porta che manca per
`roc`/`atr` e la morte della famiglia «propensione al rischio esterna».

**File del progetto modificati per produrre questi verdetti: nessuno.** Md5 di controllo,
identici a prima e dopo:

| file | md5 |
|---|---|
| `evoluzione/banco.py` | `7144847cb41887515f211feaca79f1cd` |
| `evoluzione/matrici.py` | `54164b6d2632a362d7fd6609ab443534` |
| `regole/accordo_tassi.py` | `b86ad06ebc507ae95f838441afae19e7` |
| `regole/accordo_petrolio.py` | `3682de77a4bb0c35e5f25c76e0e4a7a6` |
| `regole/accordo_tassi_forte.py` | `92dd64df2f9d40505e33e3ec904a4ace` |

Non toccati, come da mandato: `motore_tornate.py`, `tornate.py`, i motori di produzione,
`META`, lo storico. **Niente Hetzner in nessuna forma.** Nessun ordine, nessun deploy: il
conto Alpaca resta paper e il deploy lo decide Marco.

Gli strumenti usa-e-getta e i log integrali stanno in
`/private/tmp/claude-501/s/567958992900/scratchpad/giudica2/` (con il suo `README.md`): si
perdono al riavvio, ed è giusto — la memoria del progetto è il quaderno, non i miei script.

### Il numero del rientro, con l'insieme dichiarato

CERCA misura 91,5% sul 2026, il coordinatore ha misurato una variante al 99,6%, e i due
contano insiemi diversi. Misurato **sulle 27.203 celle in segnale della griglia `gbm_fisso`
(soglia 0,0624, solo i giri in cui il motore apre)**, con tre definizioni di «movimento
proprio dell'ultima candela»:

| definizione | 2026 | 2025 |
|---|---|---|
| `close` contro `close` precedente | **91,3%** (corr −0,826) | **92,6%** (−0,851) |
| corpo dell'ultima candela (`close − open`) | 89,5% (−0,789) | 91,0% (−0,819) |
| `roc` a 10 candele (la colonna che il modello vede) | 76,2% (−0,524) | 76,4% (−0,526) |

La prima riga riproduce il 91,5% / 92,6% di CERCA a 0,2 punti: **il suo numero è «close
contro close precedente, sulle celle in segnale»**, e la sua famiglia di numeri è solida.
Il 99,6% resta su un insieme diverso e **non l'ho riconciliato**: se qualcuno cita il
numero, dichiari quale insieme ha contato.

---

## 8. «Esiste una finestra pulita che non ho bruciato?» — la domanda di CERCA, con un numero

CERCA l'ha chiesto chiudendo il suo giro, e meritava una misura invece di un'opinione.
**Risposta: no, non del tipo che servirebbe** — e per strada ho trovato una cosa che
nessuno dei due aveva detto.

**Dati non bruciati: ce ne sono, ~4,4 anni.** `market_iex.duckdb` tiene candele dal
**2020-08-03** al **2025-12-31**, 77 ticker, ~6.460 candele per ticker per anno dal 2021.
Su **2020-08 → 2024-12** nessun filtro è mai stato scoperto né giudicato, perché nessuna
griglia `posti` esiste per quegli anni.

**Ma non sono una finestra pulita, per due ragioni separate.**

1. **Sono dentro l'addestramento.** `training/config.py`: `TRAIN_END = "2025-06-30"`,
   `VAL_END = "2025-12-31"`; lo split per data lo assegna
   `training/data/windows.py:78-80`, e `gbm/gbm_predittore.py:146` usa quello
   (`scegli_k()` scegle `k` sulla VAL). Quindi tutto **2020-08 → 2025-06-30 è TRAIN**, e è
   lo stesso difetto di `1sem25` — che è precisamente dove i tre candidati hanno fatto il
   **peggio** contro i tagli casuali (**30,7° · 18,0° · 4,0°**), perché là il base fa
   **+0,4603 $/op** e tagliare perde gratis. Anni in-sample in più non discriminano:
   **anti-discriminano**. (Questa è un'inferenza da `1sem25`, non una misura su 2021-2024:
   la misura non si può fare senza la griglia, vedi il punto 2.)
2. **Non c'è la griglia, e farla costa il simulatore.** `posti.costruisci` conosce solo
   2025 e 2026, con `dal`/`al` fissi. Costruire una griglia per il 2023 o il 2024 vuol dire
   toccare `posti.py` — il simulatore validato al 99,8%, che non si modifica — oppure
   scriverne uno parallelo, che non sarebbe più la cosa che è stata validata. Non è un
   lavoro: è un cambio di strumento di misura a metà tornata.

**E la cosa nuova, che vale per il giro dopo: `2sem25` è la finestra di VALIDAZIONE di
`gbm_fisso`.** `2025-07-01 → 2025-12-31` è esattamente `TRAIN_END+1 → VAL_END`
(`windows.py:76-81`, carattere per carattere). Tutti e sei i candidati della tornata sono
stati scoperti là.

**E là non è stato tarato un iperparametro accanto al modello: è stata fissata la sua
CAPACITÀ.** Lo ha alzato CERCA dopo il verdetto, l'ho verificato nel codice e poi sul
checkpoint in produzione, e il numero è più duro di quanto suonasse la frase:
`gbm_predittore.py:_allena` passa `eval_set=[(X[va], y[va])]` con
`lgb.early_stopping(50)`, e la riga 150 stampa «alberi usati: `best_iteration_` (early
stopping su val)». Nel `.pkl` che gira:

    n_estimators richiesti    1000
    best_iteration_            277   ← scelto su 2sem25
    alberi nel booster         277

**Il 72% della capacità richiesta è stato tagliato via da `2sem25`**, e i «277 alberi» del
bot `gbmfisso_stop_dic26b` sono quel numero.

**Cosa non cambia:** nessun verdetto — i tre di oggi sono decisi su `con26`, che è test e
non è stata usata per scegliere niente, né dal modello né da CERCA — e **non cambia il
pre-vaglio** di §6, che fa quello che deve fare (base +0,0209 $/op quasi identico ai
+0,0232 di `con26`: togliere operazioni non regala niente, al contrario di `1sem25` a
+0,4603). **Cosa cambia: il nome.** `2sem25` non è una finestra vergine, si chiama VAL, e
la memoria `finestra-di-scoperta-2sem25` va letta con questa riga accanto.

**La sola finestra che è insieme pulita (test, mai usata per scegliere) e non bruciata è
`nuovo`: 35 giorni, 2.350 operazioni di base.** La memoria `gerarchia-misurabilita` prezza
un filtro a **~77 giorni** per dire qualcosa. 35 < 77: **non c'è scorciatoia**, e non ce ne
sarà una prima di fine gennaio. Nel quaderno come
`nota:inventario_finestre_e_2sem25_e_la_validazione`.

## 9. Dove siamo

**Nessun accettato, e la tornata non si chiude su questo** (è la regola di Marco: una
bocciatura non chiude il giro). Ma dopo sei candidati in un pomeriggio — tre trasversali e
tre di cella su strumenti esterni — il disegno è **sei volte su sei** lo stesso: numeri
spettacolari dentro la finestra guardata, niente fuori. E delle tre porte del brief di
CERCA restano **zero**: il settore chiuso da una misura (`cerca.md`), la macro chiusa
**strutturalmente** (`con26` e `nuovo` hanno 0 righe nella tabella, e `con26` decide), gli
strumenti esterni chiusi da queste tre righe.

La domanda da portare a Marco non è «abbassiamo il 95°». È quella che CERCA ha scritto
prima di vedere il verdetto, e che oggi ha tre numeri in più a sostenerla: **«per
`gbm_fisso`, a questa scala di dati, esiste un filtro?»** — con la risposta onesta che
potrebbe essere no, e la leva che resta altrove (l'uscita, che la memoria
`gerarchia-misurabilita` dà misurabile in settimane, contro un filtro che ne chiede 77
giorni per dire qualcosa).
