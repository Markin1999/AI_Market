# `giudica.md` — il pezzo GIUDICA della tornata `dic26b`

> **L'esito, in una riga: tre candidati, tre bocciature, e tre volte lo stesso disegno** —
> numeri spettacolari dentro la finestra in cui l'ipotesi è stata scelta (98°, 99° percentile,
> t appaiate +2,10 / +3,08 / +2,53) e niente nelle tre finestre pulite (69-88° percentile, t
> fra −0,64 e +0,54). Nessuno è vicino all'asta: per promuovere il migliore servirebbe portare
> il percentile da 95° a **87°** e la t della finestra live da 2,0 a **+0,17** — cioè abolire
> il criterio, non allargarlo. Le tre impronte dei criteri combaciano col codice **all'inizio
> e alla fine** del giro: nessuno ha spostato l'asta mentre si misurava.
>
> Il mio compito non è trovare un filtro per `gbm_fisso`: è che un'eventuale promozione sia
> **vera**. Chi propone si giudica male, ed è per questo che CERCA e GIUDICA sono due pezzi
> distinti. Qui dentro: le impronte dei criteri (verificate, non dichiarate), lo sfondo
> contro cui si legge ogni candidato, la prova che l'impianto regge una regola trasversale,
> e il verdetto di ogni candidato — anche quando è negativo, **specialmente** quando è
> negativo.

## 0. I criteri non si muovono, e l'ho verificato

Le tre impronte md5 prese prima di cominciare **combaciano** con il codice che ho in mano.
La ricetta esatta, perché il controllo si rifaccia senza indovinare (ci ho perso un giro:
col `.strip()` due impronte su tre non tornano, e sembra una manomissione quando non c'è):
**il testo grezzo** delle righe indicate di `banco.py`, md5 dei byte UTF-8 — per il blocco
dei criteri senza il `\n` finale, per le due funzioni **con** tutto il blocco così com'è.

| oggetto | righe di `banco.py` | md5 | esito |
|---|---|---|---|
| blocco «i criteri, scritti prima di guardare i numeri» | 74–79 (senza `\n` finale) | `4be64476d6b9db242d331f6a898b4e49` | ✓ |
| `verdetto` (il giudizio di un FILTRO) | 274–315 grezze | `be3f582d7bb577beb5b3b2bc83c74f7e` | ✓ |
| `verdetto_griglia` (il giudizio di una GRIGLIA) | 655–756 grezze | `9e9a4f3d2038d79f29b2791f0e08786d` | ✓ |

I numeri: **500** operazioni minime in `sco26`+`con26`, **95°** percentile contro **150**
tagli casuali della stessa dimensione in `sco26` **E** `con26`, **t ≥ 2** sulla differenza
appaiata in `live26`, `nuovo` riportato e fuori dal giudizio sotto 200 operazioni.

Se un candidato passa solo spostando uno di questi numeri, **non lo sposto**: scrivo di
quanto andrebbe spostato e chi passerebbe con lui. È una decisione di Marco. Un bot
promosso con l'asta abbassata finisce su un server e brucia un mese di misura: è peggio di
nessun bot.

## 1. La base di `gbm_fisso`, periodo per periodo

Misurata il 07/12/2026 sulla griglia del GBM (`--sopra models/predittore_gbm_15m_h2.pkl`,
soglia **0,0624**), con la regola `nulla`: conto identico al base, differenza appaiata
**0,00** in tutti e sei i periodi — collaudo 1 superato anche su questa griglia.

| periodo | finestra | giorni | segnali | operazioni | op/g | $ griglia | $/op | vinte% |
|---|---|---|---|---|---|---|---|---|
| `sco26` | 02/01 → 30/06 | **123** | 14.456 | **7.863** | 63,9 | −723,53 | −0,0920 | 49,3 |
| `con26` | 01/07 → 15/10 | **75** | 8.094 | **4.478** | 59,7 | +103,74 | +0,0232 | 51,6 |
| `nuovo` | 16/10 → 04/12 | **35** | 4.653 | **2.350** | 67,1 | +285,01 | +0,1213 | 52,1 |
| `live26` | 27/07 → 04/12 | **93** | 10.723 | **5.735** | 61,7 | +275,73 | +0,0481 | 51,7 |
| `1sem25` | 02/01 → 30/06 | 121 | 19.384 | 8.384 | 69,3 | +3.858,94 | +0,4603 | 52,0 |
| `2sem25` | 01/07 → 31/12 | 128 | 12.720 | 7.140 | 55,8 | +149,26 | +0,0209 | 51,1 |

Tre letture che servono a chi propone, e che non si vedono dalla tabella:

1. **Il cancello delle 500 operazioni non morde quasi mai.** `sco26`+`con26` fanno
   **12.341** operazioni: 500 è il **4,05%**. Un filtro resta *misurabile* anche tenendo un
   venticinquesimo del conto. Chi propone non deve trattenersi per paura di quel cancello —
   deve trattenersi solo davanti ai tagli casuali, che non perdonano.
2. **Bloccare segnali non è bloccare operazioni.** I 10 posti sono saturi (~112 segnali al
   giorno, ~61 operazioni): `stoch_estremi` ha bloccato il **61,5%** dei segnali e le
   operazioni al giorno sono scese da 63,9 a 35,4, cioè **−45%**, non −61%. Un segnale
   bloccato **libera un posto** che va al titolo successivo in ordine alfabetico: la stima
   «quanto taglio» fatta sui segnali sbaglia sempre nello stesso verso, e il verso del
   **guadagno** può addirittura capovolgersi (in `sco26` i segnali di `gbm_fisso` valgono
   +$161, il conto **−$723,53**).
3. **`1sem25` è l'addestramento del GBM** (`TRAIN_END` 2025-06-30): +$0,4603 per operazione,
   20 volte il 2026. Lì il metro ricorda, non prevede. Si riporta, non decide — in nessuno
   dei due versi.

## 2. La prova dell'impianto: una regola TRASVERSALE si può scrivere senza toccare il banco

La domanda non era se l'ipotesi fosse buona (non lo era, ed era irrilevante): era se il
contratto `tiene(d, m)` → matrice (giri × titoli) regga una regola che confronta i **77
titoli fra loro nella stessa candela**, senza una riga di modifica al giudice.

Regola usa-e-getta, buttata subito dopo e **mai** entrata nel quaderno (`--no-quaderno`;
`quaderno.leggi()` resta a 195 voci, `senza("misurato_su")` a 0):

```python
def tiene(d, m):
    r = m("close") / m("open") - 1.0
    media = np.nanmean(r, axis=1, keepdims=True)   # la media dei 77 nello STESSO giro
    return r > media
```

**L'impianto regge.** Il banco l'ha accettata e giudicata senza inciampi: 27.203 segnali,
**14.119 bloccati (51,9%)**, operazioni al giorno 63,9 → 38,8 in `sco26`, 30 tagli casuali
della stessa dimensione generati e confrontati, verdetto meccanico `bocciata` (17° e 20°
percentile, t live −1,45) — esattamente ciò che si aspetta da una regola senza contenuto.
Non ho dovuto cambiare niente, né nei criteri né altrove.

Due avvertenze per chi scriverà una trasversale vera:

- **le righe tutte-NaN esistono** (prima della prima candela): `np.nanmean` ci avvisa con
  `Mean of empty slice` e restituisce NaN. Non è un problema — `NaN > NaN` è `False`, e il
  banco tratta già `False`/NaN come «non so = non apro» — ma l'aggregazione va scritta
  tollerante, non difesa da un `if`;
- **il confronto trasversale al giro `r` confronta ultime candele chiuse**, riportate in
  avanti colonna per colonna (`Matrici` fa `ffill`, ed è giusto così: riproduce la cecità
  del motore). Se un titolo non ha stampato, entra nella media con una candela più vecchia.
  È una proprietà della griglia, non un difetto, ma va dichiarata.

E una terza che **non** è mia, con una correzione importante arrivata a metà giro:
`verifica_non_divergenza` **non** è più cieca. Fino al 07/12 sondava un titolo solo (su una
trasversale finta il banco teneva il 50,1% delle celle, il percorso live lo 0,0%, e la
verifica diceva «identici»); è stata riscritta e oggi sonda **200 giri × 4 titoli**, con
settori diversi e un `raise` se qualcuno le passa meno di 2 titoli. Quindi è proprio il
controllo che **prenderebbe** una regola trasversale spacciata per locale: non è più il
punto cieco, è la rete.

Il limite vero è a valle e resta: dal vivo `operativo/virtuale/filtri_tornate.py` valuta la
regola **una riga per volta**, quindi una regola che ha bisogno dei 77 titoli nella stessa
candela **si misura al banco e oggi non si sa eseguire in produzione**. Misurabile ≠
deployabile. Se un candidato trasversale passasse i criteri, il verdetto che consegno è
«promossa al banco, **non** deployabile finché il percorso live non vede più di una riga» —
ed è un'informazione **diversa** da una bocciatura, da non confondere con essa.

## 3. Il protocollo con cui giudico, scritto prima dei candidati

**Lo strumento è controllato prima dell'uso.** `python training/decisione/evoluzione/collaudo.py`
→ **COLLAUDO PASSATO**, tutte le prove verdi, 07/12/2026 (fra le altre: la griglia del GBM
riproduce `gbm_fisso` su `live26` al centesimo — 5.735 operazioni, +275,73$, 93 giorni; le
5.724 operazioni vere sommano +533,14$, 5.687 appaiate, direzione concorde 100,00%; e il
cancello della prova 9 tiene `sco26` fuori dal giudizio di una vista scelta il 30/06).

**Il comando canonico** (nessuna variante, nessuna scorciatoia):

```bash
OMP_NUM_THREADS=1 python training/decisione/evoluzione/banco.py \
    --regola <nome> --sopra models/predittore_gbm_15m_h2.pkl
```

150 tagli casuali, 2026 **e** 2025, verdetto scritto da `banco.main()` nel quaderno — non a
mano: una riga scritta a mano è già arrivata una volta senza `misurato_su`. Costo ≈ 6 minuti.

**La data in cui il candidato è stato SCELTO va con il candidato.** Non la data di
addestramento: la data della **scelta**. Una formula a zero parametri è selezionata quanto
una rete allenata, e il periodo su cui è stata scelta non la giudica. Il percorso a griglie
lo inchioda nel codice (`verdetto_griglia` butta i periodi coperti da
`fine_addestramento`, e il collaudo 9 fallisce se qualcuno svuota il campo: senza quella
data `-dist_vwap` saliva da «perde» a **t +4,25**). Il percorso di un **filtro** non ha quel
cancello: `verdetto` giudica sempre `sco26` **e** `con26`. Quindi, per ogni candidato:

1. chiedo a CERCA la data di scelta e **su quali dati** la scelta è stata fatta. **È
   vincolante, non facoltativo**: un candidato che arriva senza quelle due cose non lo
   giudico, lo rimando indietro. Non è pignoleria — stamattina quella casella vuota avrebbe
   ribaltato una bocciatura in un **t +4,25**, e una formula a zero parametri è esattamente
   il caso in cui viene naturale lasciarla vuota («nessun addestramento»);
2. dopo il verdetto del banco, la registro nel quaderno con
   `quaderno.annota("scelta", ..., nomi=[<nome>])` — append-only, la via già usata per
   `misurato_su`, nessuna riga riscritta;
3. se un periodo che decide è coperto dalla scelta, **scrivo il giudizio a mano accanto a
   quello meccanico**, e la prova deve stare in piedi sui soli periodi puliti. Questo è un
   cancello **in più**, non uno spostato: rende più difficile passare, mai più facile.

Portarlo nel codice vorrebbe dire cambiare `verdetto`, e **non si fa in questo giro** —
decisione presa esplicitamente, con una ragione che vale più del comodo: l'impronta md5 di
quella funzione è lo strumento con cui si prova che **nessuno ha spostato l'asta durante il
giro**. Cambiarla adesso, anche solo per stringere, distrugge la prova. Se alla fine resta
la convinzione che il cancello vada nel codice, si propone a Marco col giro chiuso.

**Il limite noto del banco che dichiaro ogni volta che scatta**: `verdetto_griglia` non
distingue «non lo so» da «si sgonfia», perché il cancello della potenza scatta prima e
scrive `non_misurabile` nei due casi. Quando capita, il giudizio va scritto a mano accanto
(come `giudizio:vista_dist_vwap_non_regge`) e detto.

**Come consegno ogni verdetto a CERCA** — il verdetto meccanico coi suoi numeri, e la causa
della morte in una delle quattro forme, perché è la sola parte che serve al giro successivo:

| forma | che cosa significa | che cosa cambia nel giro dopo |
|---|---|---|
| **degrada piano** (95° → 92° → 65°) | era selezione: rumore che ha passato il filtro che gli abbiamo costruito addosso | non cercare in quella famiglia una soglia nuova: serve una ragione nuova |
| **crolla fuori dalla finestra di scelta** (100° → 13°) | artefatto della selezione, non del caso | la famiglia può avere qualcosa di vero: serve un dato diverso, non più giorni dello stesso |
| **tiene troppo poco** (< 500 op) | non misurabile, nessun giudizio | allargare la regola, non cercare conferme |
| **non si distingue dal caso** (percentile ~50°) | i tagli casuali fanno lo stesso | la colonna non porta informazione su questa griglia |

## 4. I verdetti dei candidati

Tre candidati dal pezzo CERCA, tutti **trasversali** (guardano gli altri 76 titoli nella
candela) e tutti con la data di scelta dichiarata: **`sco26`, 2026-01-01 → 2026-06-30**.
Quindi, per tutti e tre, `sco26` è **pre-vaglio e non prova**: decidono `con26` (75 giorni),
`live26` (93 giorni, comincia il 27/07, dopo la fine della finestra di scelta) e `nuovo`
(35 giorni). Il 2025 è riscontro, non selezione.

### `mercato_mosso` → **BOCCIATA** (griglia `gbm_fisso`, 150 tagli casuali, 2026 e 2025)

«Tieni il segnale solo se il listino si è mosso più di una candela»
(`|media dei 77 di roc| > media dei 77 di atr/close`). Blocca il 51% dei segnali e porta il
conto da 63,9 a **23,1 operazioni al giorno** in `sco26` (22,0 in `con26`, 24,4 in `live26`).

| periodo | base $ | regola $ | caso mediana | caso 95° | percentile | appaiata $ | t |
|---|---|---|---|---|---|---|---|
| `sco26` (scelta) | −723,53 | +298,01 | −167,33 | +488,64 | **90,0°** ✗ | +1.021,54 | +2,10 |
| `con26` | +103,74 | +181,18 | −37,01 | +429,34 | **84,0°** ✗ | +77,44 | +0,20 |
| `nuovo` | +285,01 | +8,31 | +113,03 | +408,90 | 33,3° | −276,70 | −0,65 |
| `live26` | +275,73 | −58,19 | −43,22 | +439,54 | **48,0°** ✗ | −333,92 | **−0,64** |
| `1sem25` (addestr.) | +3.858,94 | +2.342,17 | +2.426,82 | +3.007,25 | 43,3° | −1.516,77 | −1,97 |
| `2sem25` | +149,26 | +587,90 | +99,14 | +605,18 | 94,0° | +438,64 | +1,08 |

**Cade su tutti e tre i criteri**, e cade nei periodi che decidono: `con26` all'84° percentile
(serve ≥95°), `live26` con t appaiata **−0,64** e −334$ appaiati, `nuovo` al 33° percentile e
**peggio del base** (+8$ contro +285$). Nemmeno `sco26` — la finestra su cui è stata scelta —
arriva al 95°.

**Perché ha fallito, in una frase**: *non si distingue dal caso*. E c'è un numero che spiega
anche perché sembrava forte: in `sco26` la differenza appaiata è +1.021,54$ con t +2,10, ma la
**mediana dei tagli casuali** della stessa dimensione è −167,33$ contro un base di −723,53$,
cioè **+556$ che un taglio a caso incassa da solo** togliendo operazioni in un periodo dove il
conto perde. Dei +1.022$ apparenti, 54% è «ho fatto meno operazioni». Il resto non basta a
uscire dalla nuvola del caso.

La `t` appaiata contro il base — il numero con cui CERCA ha ordinato i candidati — **non è il
metro**, ed è il motivo per cui il suo +2,26 esplorativo e il +2,10 del banco combaciano
mentre il verdetto è negativo: la t misura «meglio del base», il criterio chiede «meglio dei
tagli casuali della stessa taglia». Con l'edge a ~0 e un base negativo le due cose divergono
di centinaia di dollari. Calibrazione misurata su questa griglia, mediana dei tagli casuali in
`sco26`: **−167$ bloccando il 51% dei segnali**, −227$ al 52%, −64$ al 61,5% (contro −723,53$
di base). Chi propone può sottrarre quella mediana prima di credere a un numero.

E dove vive quel regalo, perché CERCA ha avuto ragione a correggermi: **non** al livello dei
segnali (la media di un sottoinsieme casuale di segnali è non distorta, quindi un delta in
$/segnale non lo contiene) ma dentro `simula_posti`, nei 10 posti e nella coda alfabetica. È
la ragione per cui un pre-vaglio sui segnali può essere misurato bene e ordinare male. La
conseguenza che ne ha tratto, e che vale per la prossima regola di questo conto: `sco26` è
l'unica finestra del 2026 in cui il base **perde** (−$0,0920/op), quindi è l'unica in cui
tagliare vince da solo — ed è la peggiore su cui scegliere. `2sem25` (+$0,0209/op) ha
praticamente lo stesso guadagno per operazione di `con26` (+$0,0232), discrimina, e **non
decide**: scoprire là lascia puliti tutti e quattro i periodi del 2026 invece di bruciarne uno.

### `mercato_concorde` → **BOCCIATA** (griglia `gbm_fisso`, 150 tagli casuali, 2026 e 2025)

«Tieni il segnale solo se il titolo e il listino stanno dalla stessa parte di 50 nell'`rsi`».
Regola **di cella**, non di candela: tiene il 62% dei segnali e il **72,6%** delle operazioni
(op/g 63,9 → 46,4), perché un segnale bloccato libera un posto che va al titolo dopo in
alfabeto.

| periodo | base $ | regola $ | caso mediana | caso 95° | percentile | appaiata $ | t |
|---|---|---|---|---|---|---|---|
| `sco26` (scelta) | −723,53 | +517,09 | −363,34 | +161,81 | **99,3°** ✓ | +1.240,62 | **+3,08** |
| `con26` | +103,74 | +301,52 | +15,94 | +375,44 | **87,3°** ✗ | +197,78 | +0,54 |
| `nuovo` | +285,01 | +360,81 | +180,61 | +490,53 | 85,3° | +75,80 | +0,25 |
| `live26` | +275,73 | +347,84 | +45,59 | +530,92 | 86,0° | +72,11 | **+0,17** |
| `1sem25` (addestr.) | +3.858,94 | +2.823,75 | +2.903,78 | +3.371,39 | 40,0° | −1.035,19 | −2,31 |
| `2sem25` | +149,26 | +56,60 | +110,09 | +510,84 | 42,7° | −92,66 | −0,27 |

**Questo è il caso che il cancello sulla data di scelta esiste per prendere.** Il verdetto
meccanico stampa un ✓ spettacolare — 99,3° percentile, p = 0,007, +1.240,62$ appaiati con
**t +3,08** su 123 giorni — e quel ✓ sta **dentro la finestra su cui la regola è stata
scelta**. Non è una prova: è il pre-vaglio che si rivede allo specchio. Fuori da lì, nei tre
periodi puliti, la regola è **sempre nel verso giusto e mai distinguibile**: 87°, 85°, 86°
percentile (serve ≥95°), e differenze appaiate di +198$, +76$, +72$ con t **+0,54 / +0,25 /
+0,17**. Su `2sem25` — out-of-sample vero, e con lo stesso $/op di `con26` — sta al **42,7°
percentile** e perde 93$ appaiati: cioè niente.

**Perché ha fallito, in una frase**: *degrada piano* — era selezione. Non crolla (il verso
resta positivo in tutte le finestre pulite) e non manca di operazioni: semplicemente l'unico
numero che grida sta dove non vale, e dove vale non si stacca dal caso. La previsione che
CERCA aveva scritto **prima** del verdetto («bocciata, non si distingue dal caso in con26,
sco26 passa o sfiora perché là tagliare paga da solo») è esatta in tutti e tre i punti.

Nota di lettura che vale per il quaderno: senza la data di scelta registrata, questa riga si
riletterebbe fra tre mesi come «una regola con t +3,08 bocciata per un pelo su con26», e
qualcuno la riproverebbe. Con la data, dice quello che è: una regola il cui solo numero forte
è nella finestra in cui è stata pescata.

### `mercato_giu_e_mosso` → **BOCCIATA** (griglia `gbm_fisso`, 150 tagli casuali, 2026 e 2025)

«Tieni il segnale solo se il listino è **scivolato** più di una candela» — la metà GIÙ di
`mercato_mosso` (Jaccard 0,46 con lui: non un candidato indipendente, la sua metà buona).
Molto selettiva: porta il conto da 63,9 a **11,1 operazioni al giorno** in `sco26`, 9,8 in
`con26` (≈2.100 operazioni nel 2026, sopra il minimo di 500: misurabile).

| periodo | base $ | regola $ | caso mediana | caso 95° | percentile | appaiata $ | t |
|---|---|---|---|---|---|---|---|
| `sco26` (scelta) | −723,53 | +530,62 | −39,28 | +351,67 | **98,0°** ✓ | +1.254,15 | **+2,53** |
| `con26` | +103,74 | +110,69 | +5,34 | +354,32 | **69,3°** ✗ | **+6,95** | **+0,02** |
| `nuovo` | +285,01 | +222,54 | +41,77 | +339,83 | 77,3° | −62,47 | −0,15 |
| `live26` | +275,73 | +298,74 | +11,87 | +402,34 | 88,0° | +23,01 | **+0,04** |
| `1sem25` (addestr.) | +3.858,94 | +1.069,51 | +2.074,47 | +2.683,19 | **0,0°** | −2.789,43 | −2,29 |
| `2sem25` | +149,26 | +379,97 | +85,08 | +495,25 | 84,0° | +230,71 | +0,52 |

Terza volta lo stesso disegno: **l'unico ✓ è nella finestra di scelta** (98° percentile,
+1.254$ appaiati, t +2,53), e nelle tre finestre pulite non resta niente — in `con26` la
differenza appaiata è **+6,95$ su 75 giorni**, cioè nove centesimi al giorno. E `1sem25` allo
**0,0° percentile**: su 150 tagli casuali della stessa dimensione, *nessuno* fa peggio della
regola. È la stessa firma di `stoch_estremi` (6,7°) — la struttura compare solo dove il
modello non sa niente.

**Perché ha fallito, in una frase**: *non si distingue dal caso*, e non per mancanza di
giorni. La previsione di CERCA («forma: i giorni non bastano») è la sola delle tre a non
cogliere il punto, e il numero lo dice.

### «Non lo so» o «si sgonfia»? La potenza, che per un filtro il banco non stampa

`verdetto_griglia` dichiara la propria potenza e si rifiuta di decidere quando i giorni che
servirebbero superano quelli disponibili; `verdetto`, il percorso di un **filtro**, non lo fa —
quindi per un filtro «bocciata» può nascondere un «non ho potuto misurare». L'ho calcolato a
mano con `banco.potenza`, sulle sole finestre pulite, dai numeri appaiati del banco:

| regola | periodo | $/giorno | sd $/giorno | t | giorni | giorni per \|t\|=2 | anni |
|---|---|---|---|---|---|---|---|
| `mercato_mosso` | `con26` | +1,03 | 44,71 | +0,20 | 75 | 7.500 | 30 |
| | `live26` | −3,59 | 54,10 | −0,64 | 93 | — (verso sbagliato) | |
| `mercato_concorde` | `con26` | **+2,64** | 42,29 | +0,54 | 75 | **1.029** | **4,1** |
| | `nuovo` | +2,17 | 51,25 | +0,25 | 35 | 2.240 | 8,9 |
| | `live26` | +0,78 | 43,99 | +0,17 | 93 | 12.872 | 51 |
| `mercato_giu_e_mosso` | `con26` | **+0,09** | 40,13 | +0,02 | 75 | **750.000** | **2.976** |
| | `live26` | +0,25 | 59,65 | +0,04 | 93 | 232.500 | 923 |

Lettura, che è il giudizio a mano accanto a quello meccanico:

- `mercato_mosso` e `mercato_giu_e_mosso` **si sgonfiano**: l'effetto nelle finestre pulite non
  è «piccolo e rumoroso», è ~zero (9 e 25 centesimi al giorno) o del segno sbagliato. Servirebbero
  da 900 a 750.000 giorni di borsa: non è un problema di potenza, è un problema di effetto.
- `mercato_concorde` è il solo caso in cui «**non lo so**» è onesto per una finestra: con
  +2,64$ al giorno in `con26` servirebbero ~1.029 giorni (4 anni) per arrivare a \|t\|=2. Ma le
  altre due finestre pulite dicono 9 e 51 anni, e `2sem25` — out-of-sample vero — va nel verso
  **opposto** (42,7° percentile, −93$). Un effetto che chiede 4 anni in una finestra e si
  capovolge in un'altra non è un effetto che si aspetta: è il profilo della selezione.

### Il controllo in più: «stessa taglia» in segnali non è «stessa taglia» in operazioni

CERCA ha posto una domanda tecnica precisa — *quante operazioni lasciano i tagli casuali, a
pari segnali bloccati?* — e l'ho misurata invece di ragionarci. Su `mercato_mosso`, 2026,
16.311 segnali bloccati su 27.203 (60,0%), 40 tagli di celle e 40 di **giri interi**
accumulati fino a bloccare lo stesso numero di segnali:

| `sco26` | operazioni | % del base |
|---|---|---|
| base | 7.863 | 100% |
| **la regola** (blocca interi giri) | **2.839** | **36,1%** |
| tagli casuali di **celle** (il metro del banco) | 4.596 | 58,5% |
| tagli casuali di **giri interi**, a pari segnali | 3.769 | 47,9% |

**La sua ipotesi è confermata e quantificata**: a pari segnali bloccati, la regola toglie il
**64%** delle operazioni dove un taglio casuale di celle ne toglie il **42%**. Con i 10 posti
saturi un taglio sparso lascia in ogni candela abbastanza segnali da riempire i posti; una
regola di candela porta via la candela intera. «Stessa dimensione» vale per i segnali, non per
la cosa che muove il conto.

Il controllo strutturalmente appaiato (tagli di **giri interi**, stesso numero di segnali
bloccati, stessa forma a grumi nel tempo) dà però lo stesso verdetto, ed è questo che rende la
bocciatura solida: `sco26` **95,0°** percentile (p = 0,050, su 40 ripetizioni: numero rumoroso),
`con26` **82,5°**, `nuovo` **35,0°**, `live26` **47,5°**. Nelle finestre pulite i due metri
sono d'accordo — 84°/82,5° in `con26`, 33°/35° in `nuovo`, 48°/47,5° in `live26`: la
bocciatura **non dipende dalla scelta del controllo**. Resta vero che nemmeno i tagli di giri
appaiano le operazioni (3.769 contro 2.839): un confronto a pari operazioni non esiste in
questo banco, e non l'ho costruito — l'avrei dovuto far decidere, e non è mio.

Per chi proporrà la prossima regola **di candela**: aspettati che il percentile del banco ti
confronti con tagli che tolgono metà delle operazioni che togli tu, e che in un periodo dove
il base perde questo ti aiuti. Nelle due finestre che decidono (`con26`, `live26`) il base
**non** perde, e là il vantaggio gratis non c'è: è per quello che sono le finestre che
decidono.

Per memoria, il già misurato su questa griglia che restringe il campo (pezzo FILTRO, 07/12):
`stoch_estremi` **bocciata** — `sco26` 95,3° ✓, `con26` 92,0° ✗, `live26` t **−0,25**,
`nuovo` peggio del base, `1sem25` al 6,7° percentile. Forma: **degrada piano**. Le due code
dell'escursione sono misurate e chiuse per `gbm_fisso` sui dati del 2026.

## 5. Esito della tornata per il pezzo GIUDICA: **nessun candidato accettato**

| candidato | verdetto | tiene (op/g in `sco26`) | il solo ✓ | forma della morte |
|---|---|---|---|---|
| `mercato_mosso` | **bocciata** | 23,1 su 63,9 | nessuno | non si distingue dal caso |
| `mercato_concorde` | **bocciata** | 46,4 su 63,9 | `sco26` (scelta) 99,3° | degrada piano: era selezione |
| `mercato_giu_e_mosso` | **bocciata** | 11,1 su 63,9 | `sco26` (scelta) 98,0° | non si distingue dal caso (e non per pochi giorni) |

Quattro righe nuove nel quaderno (tre verdetti da `banco.main()`, una annotazione `scelta` per
tutti e tre) più tre note: la base di §1, dove si scopre un filtro per questo conto, e il metro
dei tagli casuali per una regola di candela. Quaderno a **202 voci**,
`senza("misurato_su")` = **0**.

**Di quanto andrebbe spostata l'asta perché uno passasse** — la scrivo come mi è stato
chiesto, e non la sposto. Il migliore dei tre è `mercato_concorde`: per promuoverlo servirebbe
portare il percentile minimo da **95° a 87°** e la **t minima della finestra live da 2,0 a
+0,17**. Il secondo criterio non andrebbe allargato: andrebbe **abolito** — una t di +0,17 su
93 giorni è l'assenza di differenza, non una differenza piccola. Per gli altri due servirebbe
scendere a 84° e 69° di percentile e a t **−0,64** e **+0,04**. Nessuno dei tre è vicino:
non è un caso di asta un po' troppo alta.

**Una cosa che va detta anche se nessuno è passato**: sono stati provati **tre** candidati
sulla stessa griglia nello stesso pomeriggio, e due di loro non sono indipendenti
(`mercato_giu_e_mosso` è la metà GIÙ di `mercato_mosso`, Jaccard 0,46). Se uno avesse passato
i criteri, il verdetto giusto non sarebbe stato «promossa» liscio: sarebbe stato «promossa,
una su tre provate oggi, e la terza non indipendente dalla prima». Il quaderno le registra
tutte e tre — è quello che rende possibile leggerlo così fra tre mesi.

**E una che va detta a chi sperava in un bot nuovo**: il disegno si è ripetuto tre volte su
tre. Dentro la finestra in cui l'ipotesi è stata scelta i numeri sono spettacolari (98°, 99°
percentile, t appaiate +2,10/+3,08/+2,53); nelle tre finestre pulite non resta niente
(69-88° percentile, t fra −0,64 e +0,54). Non è un giudizio sul lavoro di CERCA, che ha
misurato bene e ha previsto correttamente due bocciature su tre prima di vedere i numeri: è la
firma di un conto il cui edge (**1,04 punti base per operazione**) è più piccolo dell'errore
dello strumento che lo misura (**2,8**). La selezione, su un edge così, produce 98° percentile
dal nulla. **Nessun bot nuovo da questa tornata è la risposta vera**, e un bot promosso con
l'asta abbassata sarebbe costato un mese di misura per insegnare il contrario di quello che è
vero.
