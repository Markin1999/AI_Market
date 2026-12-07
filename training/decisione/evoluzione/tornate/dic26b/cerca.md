# `cerca.md` — i candidati per `gbm_fisso` che portano informazione NUOVA

> ## ⚠️ CORREZIONE DEL 07/12, DOPO IL PRIMO VERDETTO — leggere prima del resto
>
> `mercato_mosso` è **BOCCIATA** (banco, griglia `gbm_fisso`): con26 **84,0°** percentile
> (serve ≥95°), live26 t appaiata **−0,64**, `nuovo` 33,3° e **peggio del base** (+8$ contro
> +285$), e nemmeno `sco26` arriva al 95° (90,0°). Forma della morte: **non si distingue dal
> caso**, nemmeno dentro la finestra in cui l'ho scelta.
>
> **L'errore era nel mio criterio di ordinamento, e lo scrivo per intero perché è riusabile.**
> Ho ordinato i candidati con la *t appaiata contro il base*. Il banco chiede *meglio dei
> tagli casuali della stessa taglia*. Non è la stessa cosa, e si vede al centesimo: il mio
> +2,26 esplorativo e il +2,10 del banco combaciano (la misura era giusta), ma in `sco26` la
> mediana dei tagli casuali che bloccano gli stessi segnali vale **−167$** contro un base di
> **−723$** → **+556$ dei miei +1.022$ appaiati, il 54%, li incassa un taglio a sorte**, solo
> perché toglie operazioni dove il conto perde. La memoria del progetto si chiama
> `taglio-casuale-come-metro`: la conoscevo e non l'ho applicata all'ordinamento.
>
> ### La conseguenza che vale più della bocciatura: **ho scelto nella finestra sbagliata**
>
> Il base per operazione, periodo per periodo (griglia `gbm_fisso`, misure del pezzo GIUDICA):
>
> | periodo | base $/op | che cosa può mostrare un filtro | decide? |
> |---|---|---|---|
> | 1sem25 | **+0,4603** | niente: tagliare *perde* gratis | no |
> | **sco26** | **−0,0920** | niente: tagliare *vince* gratis | sì |
> | con26 | +0,0232 | **discrimina** | sì |
> | nuovo | +0,1213 | discrimina | sì |
> | **2sem25** | **+0,0209** | **discrimina** (quasi identico a con26) | **no** |
>
> Cioè: **`sco26`, dove ho pre-vagliato tutto, è l'unica finestra del 2026 in cui un filtro
> non può distinguersi**, e `2sem25` è l'unica finestra che è insieme *discriminante* e
> *pulita*. Scoprire su `2sem25` lascia puliti tutti e quattro i periodi del 2026, invece di
> bruciarne uno. **È lì che va fatta la scoperta di un filtro per questo conto**, e il motivo
> non è statistico: è che il base ha lo stesso guadagno per operazione di `con26`.
>
> La §8 in fondo riporta la ricerca rifatta su `2sem25`, e la sua conclusione: **nessun
> candidato nuovo**, e la previsione — scritta prima dei verdetti — che anche
> `mercato_concorde` e `mercato_giu_e_mosso` cadranno.


Quaderno del pezzo CERCA, 07/12/2026. Compito: proporre regole che tagliano le operazioni
di `gbm_fisso` portando **informazione che il modello oggi non vede**. Non le giudico io:
il giudice è `banco.py` lanciato dal pezzo GIUDICA.

Il motivo per cui questo pezzo esiste: oggi sono state bocciate due candidate con la stessa
radice — `stoch_estremi` ([`filtro.md`](filtro.md)) e `-dist_vwap` ([`viste.md`](viste.md)) —
ed erano due modi diversi di rileggere **la stessa candela da 15 minuti di un titolo solo**.
Quel pozzo ha un tetto misurato (~+2 punti, `brain/06`, memoria `occhio-predittore-tetto-info`)
e l'edge del conto è **1,04 punti base per operazione** contro **2,8** di errore dello
strumento. Un'esplorazione più fine sugli stessi dati non lo trova.

---

## 0. Il vincolo che decide la forma di tutto il resto: cosa è *esprimibile*

Prima di cercare: ho guardato cosa una regola può chiedere. `matrici.Matrici.__call__`
legge **solo colonne della tabella `candles`** dei 77 titoli (53 colonne, escluse
`ticker`/`sector`/`ts`), più `m.minuti`, `m.settore`, `m.previsione`. Quindi:

| fonte di informazione nuova | esprimibile nel contratto di oggi? |
|---|---|
| gli **altri 76 titoli** nella stessa candela (medie, dispersioni, ranghi, conteggi) | **sì**, con `axis=1` sulla matrice (giri × titoli) |
| il **settore** del titolo | sì (`m.settore`), ma è un'etichetta statica |
| **altri strumenti** (TLT, UUP, GLD, USO, VIXY — la §6 di `viste.md`) | **no**: non sono nella tabella `candles`. Serve una colonna in più in `matrici.py`, che è del pezzo BANCO |
| la tabella **`macro`** del DB | **no**, stessa ragione — e comunque è ferma al 2026-06-08 e giornaliera |
| lo **stato lento** (200 giorni, la §5 di `viste.md`) | solo come aggregazione lungo i giri, che dal vivo non esiste (`filtro.md` §6.3) |

Quindi: **in questa tornata «informazione nuova» significa, in pratica, gli altri 76
titoli nella stessa candela.** Gli strumenti esterni e la macro sono porte chiuse da una
riga di codice in `matrici.py`, non da un verdetto: vanno riaperte da chi tocca quel file,
e lo scrivo qui perché non si perda.

### Misurabile ≠ deployabile, e il guasto è rumoroso

Il banco giudica una regola trasversale senza una riga di modifica (verificato dal pezzo
GIUDICA con una regola usa-e-getta). Dal vivo no: `filtri_tornate.MatriceLive` è **1×1** e
dal 07/12 `verifica_non_divergenza` sonda **4 titoli**, quindi una trasversale viene
**rifiutata all'avvio del motore**, con un messaggio che dice esattamente perché. L'ho
provato su tutte e tre le mie candidate: tutte e tre rifiutate, nessuna passa in silenzio.
È il guasto giusto.

**Costo per renderle eseguibili: un float per giro, non la seconda passata.** Le mie tre
candidate hanno bisogno di **medie dei 77**, cioè di un numero per giro, non della sezione
per titolo. Quel numero si calcola nella passata di oggi e si usa al giro dopo (la sezione
ritardata di una candela ha correlazione di rango **0,995**, misura del pezzo CODICE), o
nella passata di raccolta se arriva il giro veloce della §1 di `viste.md`. Due medie su 77
numeri = microsecondi, **zero chiamate HTTP, zero MiB, nessun modello da caricare**. Non è
il «gruppo B» di `viste.md` (passata + tre cancelli): è additivo e piccolo. Serve solo che
`MatriceLive` porti il float e che `_MatriceFinta` lo porti nella verifica.

---

## 1. Il metro e la disciplina

**La griglia.** La stessa del banco: `posti.carica(2026)` con
`posti.previsioni(d, "models/predittore_gbm_15m_h2.pkl")`, soglia **0,0624**. Conta
**27.203 segnali** nel 2026 — lo stesso numero del banco, cella per cella.

**I prezzi.** Entrata all'open della candela DOPO il segnale, uscita 30 minuti dopo
(`O[u+1]` → `O[u+3]`), come `posti.simula_posti`. Mai il close della candela di segnale.

**La finestra.** Ogni scelta è fatta **solo su `sco26`** (2026-01-01 → 06-30). Di `con26` e
`nuovo` ho guardato **solo il conteggio** dei segnali tenuti, per il cancello delle 500
operazioni: **mai il P/L**. Chi li apre per scegliere brucia l'unica conferma pulita.
Il **2025** l'ho usato come **riscontro**, non per scegliere — e quindi i suoi numeri in
questo file sono informazione out-of-sample vera, non selezione.

**Il rumore.** L'errore standard su una percentuale di direzione non è `50/√celle`: le celle
della stessa candela sono correlate (+0,133 su IEX 2026), quindi il numero efficace è
`candele × 6,9`. Tutti i `±` di questo file sono corretti così.

**Cosa questo tavolo NON è.** Sono **segnali**, non operazioni: non ci sono i 10 posti né la
coda alfabetica. Il pezzo FILTRO l'ha imparato a sue spese — in `sco26` i segnali di
`gbm_fisso` valgono **+$161** mentre il conto fa **−$723,53**: una stima fatta sui segnali
sbaglia di scala **e di segno**. Tutto quello che segue serve a generare ipotesi.

---

## 2. La prova che ho preteso da ogni candidata: sopravvive al CONTROLLO?

Il modo più facile di illudersi con una colonna «di mercato» è che sia una colonna del
titolo travestita: la volatilità di mercato e la volatilità del titolo sono correlate, e
`atr_pct`, `rv20`, `hl_pct`, `rsi`, `roc` **sono già nel modello**. Quindi per ogni
candidata ho fatto la **doppia divisione**: terzili della colonna PROPRIA del titolo ×
fasce della colonna di MERCATO, e ho chiesto che il margine resti dentro ogni terzile.

Il risultato di questa prova ha riordinato tutto, e ha ucciso tre famiglie:

| colonna di mercato | margine dentro i terzili del titolo | esito |
|---|---|---|
| |movimento del listino| / ATR del listino | **+0,211 / +0,167 / +0,255** | regge in tutti e tre |
| rsi del listino (concordanza) | **+0,501 / +0,190 / +0,294** | regge in tutti e tre |
| **dispersione trasversale** di `dist_vwap` | +0,229 / −0,123 / −0,279 | **non regge**: è volatilità del titolo |
| **livello di volatilità** del listino (media di `atr`/`close`) | −0,016 / +0,114 / +0,014 | **non regge**: niente |

Lezione riutilizzabile: **quello che condiziona non è il livello di volatilità del mercato,
è il movimento che il mercato ha realizzato.** La dispersione trasversale — la colonna che
`gbm_rank` usa come soglia e che sembrava la più promettente — non sopravvive al controllo.

---

## 3. Il numero più forte del file: l'IC per candela

Questa è la misura su cui poggia la candidata #1, e non è fatta sui segnali: è fatta su
**tutte** le candele, con la correlazione trasversale fra la previsione di `gbm_fisso` e il
rendimento a 30 minuti dei 77 titoli, calcolata **dentro ogni candela** e poi mediata, con
la t **fra** le candele. Così la correlazione dentro la candela non gonfia niente.

| \|mkt\|/ATR mkt | sco26 — 2.829 candele | 2025 — 5.956 candele |
|---|---|---|
| [0,0 – 0,5) | IC **−0,00756**  t −1,45 | IC +0,00480  t +1,18 |
| [0,5 – 1,0) | IC −0,00149  t −0,22 | IC +0,01497  t **+3,29** |
| [1,0 – 2,0) | IC +0,00641  t +0,82 | IC +0,01644  t **+3,33** |
| [2,0 – ∞) | IC +0,00778  t +0,38 | IC +0,02459  t **+3,00** |

**Monotòno in entrambi i periodi**, e nel 2026 la previsione del modello ha IC **negativa**
dove il mercato è fermo. Differenza fermo→mosso: +0,01175 (t +1,40) in `sco26`, +0,00958
(t +1,84) sul 2025 — e il 2025 non l'ho usato per scegliere. Sul 2026, `74,1%` delle candele
sono «mercato fermo» (< 1 ATR).

Lo stesso gradiente c'è sulla reversione grezza (`-dist_vwap` → rendimento 30 min) su tutto
l'universo del 2026: **−0,0102 / +0,0108 / +0,0237 / +0,0227** su 411.194 celle. Dove il
mercato è fermo, **il segno si capovolge**: non è un rientro più debole, è un rientro che
non c'è.

---

## 4. I TRE CANDIDATI, in ordine

Tutti e tre: `tiene` scritta in `regole/`, verificata cella per cella contro il pre-vaglio
(**0 celle diverse** su 2.491.104), e rifiutata dal percorso live come deve.

| | tiene sco26 | tenuti $/seg | bloccati | base | t appaiata sco26 | giorni | 2sem25 (riscontro) |
|---|---|---|---|---|---|---|---|
| **1 `mercato_mosso`** | 38,3% | **+0,1311** | −0,0622 | +0,0118 | **+2,26** | 111/123 | delta +0,1928, **t +2,37** |
| **2 `mercato_concorde`** | 62,0% | **+0,1311** | −0,1830 | +0,0118 | **+2,68** | **122/123** | delta +0,0437, t +1,48 |
| **3 `mercato_giu_e_mosso`** | 18,4% | **+0,4833** | −0,0947 | +0,0118 | **+2,44** | 71/123 | delta +0,6625, t +0,62 |

Conteggi per il cancello delle 500 operazioni (segnali tenuti → stima operazioni a
0,544 op/segnale): `mercato_mosso` con26 3.199 → ~1.740, nuovo 2.152 → ~1.170;
`mercato_concorde` 4.911 → ~2.671 e 2.966 → ~1.613; `mercato_giu_e_mosso` 1.384 → ~750 e
980 → ~530. **Tutti e tre misurabili**, il terzo vicino al bordo.

**Perché questo ordine.** Il cancello più difficile è `t ≥ 2` sulla finestra live, che
chiede un effetto nella seconda metà del 2026 e abbastanza giorni. `con26` e `nuovo` non li
ho guardati, quindi l'unico dato che posso usare per ordinare è la **t appaiata su 2sem25**,
che non decide e che non ho usato per scegliere: **+2,37 / +1,48 / +0,62**. L'ordine è
quello, e non è il mio gusto.

Le motivazioni, i meccanismi e **le demolizioni scritte prima del verdetto** stanno nelle
intestazioni dei tre file in `regole/`. Le tre cose che non voglio che si perdano:

- `mercato_mosso` è l'unica delle tre il cui **verso l'ho previsto prima di misurarlo**.
- `mercato_concorde` ha il verso **trovato, non previsto**: avevo scritto il meccanismo
  opposto (il rientro vive sulla parte idiosincratica → «tieni chi si muove CONTRO il
  mercato») e i dati hanno detto il contrario. Il meccanismo che spiega il segno osservato —
  un movimento informato continua, uno di flusso rientra — l'ho scritto dopo. È un verso
  pescato, che è peggio di una soglia pescata.
- `mercato_giu_e_mosso` è **annidata** in `mercato_mosso` (Jaccard 0,46): è la sua metà
  buona, non un candidato indipendente. L'altra metà (`mercato SU più di 1 ATR`) in sco26
  rende **−$0,1954** con t −0,83, ed è incoerente sul 2025 (+0,16 / −0,15). Provarle
  entrambe è un morso e mezzo.

**Nessuna soglia è un quantile pescato su questi dati.** `mercato_mosso` e
`mercato_giu_e_mosso` hanno il confine a **1**, cioè «il movimento del listino in 10 candele
pari all'ampiezza tipica di una candela» — un confine nelle unità, non nei dati; ho misurato
anche 0,5× (tiene 65%), 2× (7,5%) e 3× (1,1%) e porto quello che ha un significato.
`mercato_concorde` ha il confine a **50**, il punto fisso dell'RSI.

---

## 5. Misurato e MORTO — la parte più utile di questo file

Tutto su `sco26`, segnali di `gbm_fisso`, prezzi tradeable. Chi ripensa a una di queste
deve portare una ragione nuova, non una soglia nuova.

| famiglia | cosa ho misurato | esito |
|---|---|---|
| **dispersione trasversale** (`dist_vwap`, `roc`) | fasce: non monotone; e **non sopravvive** al controllo per la volatilità del titolo (+0,229 / −0,123 / −0,279) | è la volatilità del titolo travestita. È anche la soglia che `gbm_rank` usa: là andrà riguardata |
| **livello di volatilità del listino** (media `atr`/`close`) | fasce non monotone; controllo −0,016/+0,114/+0,014 | niente |
| **quota idiosincratica** del movimento (\|res\|/(\|res\|+\|comune\|)) | fasce: +0,049 / +0,027 / −0,112 / +0,064 / +0,030 | **piatto**. Il rapporto fra parte propria e parte comune non condiziona: è la scomposizione che sembrava più promettente e non dice niente |
| **residuo di SETTORE** (titolo meno la media del suo settore, su `dist_vwap` e `roc`) | fasce: +0,036/+0,091/−0,021/+0,014/−0,061 e +0,142/−0,067/−0,064/−0,032/+0,082 | **piatto**. Il settore come riferimento trasversale non condiziona `gbm_fisso` |
| **il libro** (quanti titoli in segnale, sbilanciamento long/short) | `n_seg` −0,120/−0,081/+0,005/−0,196/+0,399 · `sbil` +0,130/+0,001/−0,043/−0,136/+0,124 | non monotoni, dentro il rumore. **Conferma la §3 di `viste.md`** su un substrato diverso (griglia del banco invece dei segnali ricostruiti): l'ampiezza del libro non è un gradiente. La fascia alta di `n_seg` è lo stesso fenomeno di `mercato_mosso` letto peggio (quando il listino si muove, molti titoli vanno in segnale) |
| **rsi di mercato sopra/sotto 50, da solo** | sopra: tenuti −0,070, t +0,04 · sotto: +0,121, t +1,39; sul 2025 i segni si invertono fra i due semestri per il verso «sopra» | il livello del mercato **da solo** non basta: serve la concordanza col titolo (candidata #2) |
| **cmf di mercato negativo** (flusso di denaro del listino) | tiene 56,4%, tenuti +0,0498, t +1,27; 1sem25 +0,399, 2sem25 +0,107 | verso coerente ma t sotto il cancello e nessun meccanismo che non sia già quello di #3 |
| **«il titolo si muove più del mercato»** (\|roc\| titolo > \|roc\| listino) | tiene 84,4%, tenuti +0,0540, t +1,77; ma **1sem25 delta −0,0637** e il controllo mostra che il terzile alto di `own_roc` è tenuto al 99,9% | è `own_roc` travestito, e il 2025 non lo sostiene |
| **concordanza su `dist_vwap`** (gemello di #2) | sco26 tenuti +0,086, t +1,54; **2sem25 delta −0,1033, t appaiata −2,10** | si capovolge fuori dalla finestra di scelta. **Questa è la ragione per cui #2 è al secondo posto e non al primo**: la stessa tesi letta su un'altra colonna non conferma |
| **mercato SU più di 1 ATR** | tenuti −0,1954, t −0,83; 1sem25 +0,16, 2sem25 −0,15 | il verso SU non c'è: l'effetto di #1 è tutto nel verso GIÙ |

E due cose che **non ho misurato e dichiaro**:

- **Strumenti esterni** (tassi, dollaro, oro, petrolio, volatilità — la §6 di `viste.md`) e
  la **macro**: non esprimibili nel contratto, vedi §0. Resta la ricetta già scritta in
  `viste.md` §6, e il fatto che la media dei 77 **è** quasi l'indice largo, quindi la mia
  candidata #1 è la versione dell'idea «regime di mercato» che **non costa nessun download**.
- Lo **stato lento** (§5 di `viste.md`): non esprimibile, e già pre-vagliato senza gradiente.

---

## 6. Una cosa che il banco, come è fatto, NON può premiare — e vale la pena saperlo

Il candidato che la memoria del progetto suggerisce per primo è il **branco**: dieci
posizioni concordanti nella stessa candela non sono dieci scommesse, sono ~1,5
(correlazione +0,22, ~4,3 titoli scorrelati su 77; su IEX 2026 ho rimisurato +0,133 →
6,9). L'idea: non aprire il settimo, ottavo, nono segnale concordante.

**Ma la diversificazione riduce la varianza, non sposta la media.** I criteri del banco sono
una **t sulla differenza appaiata** e un **percentile contro tagli casuali della stessa
dimensione**: una regola che lascia la media dove sta e abbassa la varianza del conto ha
differenza appaiata media ≈ 0, cioè t ≈ 0, cioè `bocciata`. Il banco non è cieco per
sbaglio: misura quello che deve misurare. Ma significa che **«usare il vincolo invece di
subirlo» per la via della diversificazione non è una candidata per questo banco** — va
chiesto a un metro che guardi il rischio, e quel metro oggi non esiste.

Per la via della *media*, invece, l'ho misurato (riga «il libro» della tabella sopra) e non
c'è gradiente. Quindi: il branco non lo porto, e ho scritto il numero che me lo fa
concludere invece di lasciarlo nella lista delle cose da riprovare.

---

## 7. Come si rifanno i conti di questo file

Gli script sono usa-e-getta e stanno in
`/private/tmp/claude-501/s/567958992900/scratchpad/cerca/` (si perdono al riavvio, ed è
giusto: la memoria del progetto è il quaderno, non i miei script). La ricetta per rifarli:

1. griglia + segnali: `posti.carica(anno)`, `posti.previsioni(d, "models/predittore_gbm_15m_h2.pkl")`,
   soglia `ck["soglia_5"]`, maschera `|pred| ≥ soglia` sui giri con `d["apre"]`;
2. esito: `O[ultima+1]` → `O[ultima+3]`, `pnl = 1000 · segno(pred) · (uscita/entrata − 1)`;
3. colonne trasversali: `Matrici(d, anno)("roc"/"atr"/"close"/"rsi")` e la media di riga che
   conta i presenti a mano (quella in `regole/mercato_mosso.py`);
4. IC per candela: correlazione trasversale dentro ogni giro, poi t fra i giri.

Il collaudo che conta — **le regole in `regole/` producono la maschera che ho misurato** —
si rifà confrontando `banco.carica_regola(nome).tiene(d, m)` con la maschera ricostruita a
mano: oggi **0 celle diverse su 2.491.104** per tutte e tre.

---

## 8. La ricerca rifatta sulla finestra giusta (`2sem25`) — e perché non produce un candidato

Rifatto tutto scoprendo su `2sem25` (base +$0,0209/op: tagliare non regala niente, e non
decide), con due controprove **gratis**: `1sem25` (dove nessun filtro può mostrarsi, quindi
conta solo che il delta non sia francamente negativo) e `sco26` (dove tagliare vince gratis,
quindi un delta positivo non vale niente ma uno negativo è una condanna).

### 8.1 Il miglior numero che è uscito, e come è morto

**`concordi_roc`** — il `roc` del titolo ha lo stesso segno del `roc` medio dei 77:

| | tiene | tenuti $/seg | base | delta | t appaiata |
|---|---|---|---|---|---|
| 2sem25 (scoperta) | 65,5% | +0,1307 | +0,0604 | **+0,0703** | **+2,03** (128g) |
| 1sem25 (gratis) | 72,8% | +1,2483 | +1,1198 | +0,1285 | +0,33 |
| sco26 (gratis) | 63,2% | +0,1874 | +0,0118 | +0,1755 | +3,65 |

È il t più alto che ho misurato su una finestra pulita. **Ed è morto sul controllo per
SEGNO.** Dentro i terzili *firmati* di `own_roc` — la colonna che il modello vede — il delta
è **+0,8742 / +0,0771 / −0,4476**: aiuta quando il titolo è SCESO (e il listino con lui),
danneggia quando è SALITO. Non è concordanza: è **«il mercato è scivolato» travestito**,
cioè `mercato_giu_e_mosso`. E la sovrapposizione con `mercato_concorde` è **Jaccard 0,707**:
non è nemmeno un candidato indipendente. Mensile su 2sem25: −0,50 / −0,40 / **+1,13** /
+0,51 / +0,56 / −0,19 — settembre da solo lo porta.

**Il controllo per segno è la prova che mancava alla mia prima tornata**, e la aggiungo allo
schermo: una colonna «di mercato» va tagliata nei terzili *firmati* della colonna propria,
non solo in quelli della sua grandezza. Nei terzili di |`own_roc`| `concordi_roc` passava
(+0,167 / +0,166 / +0,079): è esattamente il controllo che avevo fatto, ed è quello che non
basta.

### 8.2 Sei famiglie in più, misurate e morte su `2sem25`

Tutte di **cella** e non direzionali, cioè la forma migliore possibile (vedi §8.3). Lo
schermo: delta positivo su 2sem25 **e** delta positivo dentro tutti e tre i terzili firmati
della colonna propria. **Nessuna passa, e nessuna arriva a t +1,0.**

| famiglia (nuova informazione: la quota del titolo sul listino) | 2sem25 delta · t | controllo per segno |
|---|---|---|
| `quota_volume > 1` — il titolo porta più volume della media dei 77 | +0,1112 · **+0,53** | +0,254 / **−0,415** / +0,150 |
| `quota_volume < 1` | −0,0259 · −0,84 | — |
| `quota_atr > 1` — il titolo si agita più del listino | +0,0357 · +0,41 | +0,232 / **−0,260** / +0,089 |
| `quota_atr < 1` | −0,0420 · −0,68 | — |
| `quota_dvw > 1` — l'escursione del titolo batte la media del listino | +0,0122 · +0,89 | **−0,309** / +0,008 / **−0,153** |
| `quota_dvw < 1` | −0,0376 · −0,72 | — |

E, dalla stessa batteria, le concordanze lette su altre colonne: `concordi_stoch` delta
**−0,0137** su 2sem25 (t +0,37) — cioè la concordanza **non** si conferma sullo stocastico;
`concordi_cmf` +0,0081 (t +0,53); `concordi_dvw` **−0,1033** (t **−2,10**), e il suo
rovescio `discordi_dvw` +0,2588 (t +2,41) ma con delta **negativi in entrambe le
controprove gratis** (1sem25 −0,4959, sco26 −0,1743): condannato.

Cioè: delle cinque colonne su cui si può leggere «il titolo d'accordo col listino», sulla
finestra giusta **una va in un verso (`roc`), una è piatta (`cmf`), una è piatta/negativa
(`stoch`), una va nel verso opposto (`dvw`)**. Una famiglia che non è unanime su quale sia
il suo verso non è un meccanismo.

### 8.3 Due cose strutturali imparate, che restano vere qualunque sia il verdetto

**(a) Una regola di CANDELA e una di CELLA non sono lo stesso oggetto davanti a questo
banco — ed è vero, misurato, e non cambia nessun verdetto.** `tagli_casuali`
(`banco.py:165-180`) blocca **celle a sorte**, sparse su tutte le candele. Una regola di
candela (`mercato_mosso`, `mercato_giu_e_mosso`) butta i 77 titoli insieme e toglie
operazioni *in blocco*; una di cella (`mercato_concorde`) ne blocca una e **libera un posto**
che va al titolo successivo in alfabeto. Il pezzo GIUDICA ha chiuso la domanda con una
misura diretta — `mercato_mosso`, 16.311 segnali bloccati su 27.203 (60,0%), operazioni in
`sco26`:

| | operazioni | % del base |
|---|---|---|
| base | 7.863 | 100% |
| la regola (blocca interi giri) | **2.839** | **36,1%** |
| tagli casuali di **celle** (il metro del banco) | 4.596 | 58,5% |
| tagli casuali di **giri interi**, a pari segnali bloccati | 3.769 | 47,9% |

Cioè: a pari segnali bloccati la regola toglie il 64% delle operazioni e il taglio di celle
il 42% — **lo squilibrio esiste**. Ma il controllo strutturalmente appaiato (40 tagli di giri
interi) dà **lo stesso esito nelle finestre pulite**: con26 82,5° contro 84,0°, nuovo 35,0°
contro 33,3°, live26 47,5° contro 48,0°. **La bocciatura non dipendeva dalla scelta del
controllo**, e la mia domanda, pur legittima, non era la causa di niente.

Resta aperta per onestà una cosa che nessuno dei due controlli risolve: nemmeno i tagli di
giri appaiano le *operazioni* (3.769 contro 2.839). Un confronto a pari operazioni esiste
solo nel percorso a due griglie, non in quello di un filtro, e costruirlo sarebbe una
decisione sui criteri, non una misura — quindi non è di questo pezzo né di quello del banco.
Nel quaderno come `nota:stessa_taglia_in_segnali_non_e_in_operazioni`.

**(b) Il livello dei segnali non è inflazionato dal «tagliare è gratis»** — e questo
corregge a metà la §1 di questo file. La media di un sottoinsieme *casuale* di segnali è
non distorta, quindi il mio delta tenuti−base in $/segnale non contiene il regalo. Il regalo
vive **tutto** nella simulazione dei 10 posti, dove togliere operazioni in un periodo che
perde migliora il conto. Quindi l'errore non era misurare al livello dei segnali: era
**scegliere la finestra `sco26`**, dove il conto perde e quindi il banco non può distinguere
niente.

### 8.4 La mia previsione, scritta prima dei due verdetti che restano

> **Esito: 2 su 3 giuste, la terza sbagliata nel modo che conta.** `mercato_concorde` è
> caduta dove avevo detto. `mercato_giu_e_mosso` è caduta, ma **non** per «i giorni non
> bastano»: fa **+$0,09 al giorno** in `con26`, cioè servirebbero **750.000 giorni**
> (~2.976 anni) per arrivare a |t| = 2. Non è un effetto piccolo da misurare meglio, è
> zero. Avevo letto la copertura di giorni (71 su 123) come la causa, ed era un sintomo:
> la regola apre poco perché l'evento è raro, ma dove apre non guadagna. **Confondere
> «non misurabile» con «sgonfio» è il modo in cui una famiglia morta resta aperta per
> mesi** — la prima chiede di aspettare dati, la seconda chiede di smettere.
>
> I giorni per |t| = 2 sulle finestre pulite (`banco.potenza`, misura del pezzo GIUDICA):
> `mercato_giu_e_mosso` con26 **750.000** · live26 232.500; `mercato_mosso` con26 7.500;
> `mercato_concorde` con26 **1.029** (~4,1 anni) e live26 12.872. Il solo «non lo so»
> onesto è `mercato_concorde` su `con26` — e lì le altre due finestre pulite dicono 30 e
> 51 anni e `2sem25` va nel verso opposto.

Con la lente corretta, sulla sola finestra pulita e discriminante (`2sem25`):

- **`mercato_concorde`**: delta +0,0437, **t +1,48** su 128 giorni. Sotto il cancello. Più
  il fatto che il suo gemello su `dist_vwap` si capovolge proprio lì (t −2,10) e che
  `concordi_stoch` non lo conferma. **Mi aspetto `bocciata`**, con la forma «non si
  distingue dal caso» in `con26` — e un `sco26` che passa o sfiora, perché là tagliare paga
  da solo. Se sopravvive, l'unica ragione sarà che è di **cella**: libera posti invece di
  togliere operazioni, e quella è una leva che il mio pre-vaglio sui segnali non sa vedere.
- **`mercato_giu_e_mosso`**: delta +0,6625 su 2sem25 ma **t appaiata solo +0,62 su 63
  giorni**, e in `sco26` tiene 71 giorni su 123. **Mi aspetto `bocciata`** con la forma
  «tiene troppo poco perché i giorni bastino»: il delta è grande e i giorni sono pochi, che è
  la firma di pochi episodi, non di un meccanismo.

Se cadono entrambe: la conclusione di questo pezzo è che **la sezione trasversale dei 77
titoli, da sola, non contiene un filtro per `gbm_fisso`** — misurata su 12 famiglie, 2
finestre pulite e il controllo per segno. Quello che resta non è un'esplorazione più fine:
sono le porte chiuse dalla §0 (strumenti esterni e macro, che costano una riga in
`matrici.py`) e la finestra live che si allunga da sola.

---

## 9. Come sono andate, e l'unico numero che va portato alla prossima tornata

Entrambi i verdetti arrivati il 07/12 hanno confermato la previsione della §8.4.

| | verdetto | forma della morte | il numero che la racconta |
|---|---|---|---|
| `mercato_mosso` | **BOCCIATA** | non si distingue dal caso | 90,0° in `sco26`, 84,0° in `con26`, t live **−0,64**, `nuovo` 33,3° e peggio del base |
| `mercato_concorde` | **BOCCIATA** | degrada piano: era selezione | **99,3°** in `sco26` (la finestra di scelta) contro 87,3° / 85,3° / 86,0° fuori, t live **+0,17** |
| `mercato_giu_e_mosso` | **BOCCIATA** | si sgonfia (non «i giorni non bastano») | con26 69,3° e **+6,95$** appaiati con t **+0,02**; `1sem25` allo **0,0° percentile** |

I numeri completi stanno nelle intestazioni dei due file in `regole/`, insieme alle
demolizioni scritte prima dei verdetti.

### La riga da portarsi via: dove si scopre un filtro per questo conto

**E la scrivo nella forma corretta, non in quella in cui l'avevo proposta.** Avevo scritto
che «la finestra sbagliata non ha dato un numero più debole: ha dato il numero opposto»,
appoggiandomi a `mercato_concorde`. Il pezzo GIUDICA l'ha smontata e ha ragione: la prova
empirica è **n = 2 e i due casi non concordano**.

| | `sco26` (base −$0,0920/op) | `2sem25` (base +$0,0209/op) | verità (con26 / live26 / nuovo) |
|---|---|---|---|
| `mercato_concorde` | **99,3°** · t +3,08 | 42,7° · t −0,27 | 87,3° / 86,0° / 85,3° |
| `mercato_mosso` | 90,0° · t +2,10 | **94,0°** · t +1,08 | 84,0° / 48,0° / 33,3° |
| `mercato_giu_e_mosso` | 98,0° · t +2,53 | 84,0° · t +0,52 | 69,3° / 88,0° / 77,3° |

Su `mercato_concorde` `2sem25` è stata **pessimista** nel verso giusto (42,7° contro 85-87°
veri). Su `mercato_mosso` è stata **ottimista**: 94,0° su una regola che il 2026 pulito boccia
al 48° e al 33°. Cioè `2sem25` ha quasi gridato promossa su una morta. **Avevo generalizzato
dal caso che mi dava ragione — lo stesso errore della §1, in piccolo**, e lo lascio scritto
perché è il secondo in un giorno e il modo in cui si ripete è più istruttivo del singolo.

La ragione per scoprire su `2sem25` resta, ed è **strutturale, non predittiva**:

- **discrimina**: base +$0,0209/op, quasi identico a `con26` (+$0,0232), quindi togliere
  operazioni non regala niente. In `sco26` il base perde −$0,0920/op e la mediana dei tagli
  casuali vale −167$ contro −723$: **tagliare paga da solo**, e qualunque filtro grande
  sembra buono. `1sem25` è inutile nel verso opposto (+$0,4603/op: tagliare perde gratis).
- **non decide**: scoprire là lascia puliti tutti e quattro i periodi del 2026 invece di
  bruciarne uno. Il campo diventa `scelta: 2sem25`, che non copre nessun periodo d'esame.

Quello che `2sem25` **non** promette è di indovinare il verdetto. Nel quaderno come
`nota:dove_si_scopre_un_filtro_per_gbm_fisso`, in questa formulazione.

### La leva «di cella» esiste, è misurata, e non basta

Lo scrivo perché era la mia ipotesi di scampo per `mercato_concorde` e la risposta è
quantitativa. Una regola di **cella** blocca un segnale e **libera un posto**, che va al
titolo successivo in alfabeto: tiene il 62% dei segnali e il **72,6%** delle operazioni. Una
regola di **candela** butta i 77 titoli insieme: 38,3% dei segnali e **36,2%** delle
operazioni, proporzionale. Quindi la distinzione è reale e un pre-vaglio sui segnali non la
vede. Ma non salva niente, e il perché è aritmetico: con un edge di **1,04 punti base per
operazione**, riempire il posto liberato col titolo dopo in alfabeto non è un miglioramento,
è un altro sorteggio.
