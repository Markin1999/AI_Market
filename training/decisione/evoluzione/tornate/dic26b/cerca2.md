# `cerca2.md` — il secondo giro di CERCA: informazione che sta FUORI dai 77 titoli

> ## ⚠️ ESITO, SCRITTO IN TESTA — leggere prima del resto
>
> **Tutti e tre i candidati sono BOCCIATI** (§8), e la condanna che avevo pre-registrato
> nelle loro intestazioni è scattata su tutti e tre: **delta ≤ 0 in `con26`**. Con 93
> giorni su 93 coperti, quelle t si leggono **«si sgonfia»**, non «non misurabile».
>
> **L'errore mio che vale per il giro dopo:** ho ordinato i tre per **delta per segnale**
> e il banco li ha ordinati quasi all'inverso in `con26` (47° > 34° > 2°). Credevo che il
> livello dei segnali fosse al sicuro perché la media di un sottoinsieme casuale è non
> distorta — vero, e irrilevante: **il regalo del taglio casuale vive in `simula_posti`**
> (10 posti saturi, coda alfabetica), **non al livello dei segnali**. E la mia
> «consistenza su tre finestre» non valeva niente perché **due di quelle tre le avevo
> guardate**: un candidato si dichiara consistente solo su finestre mai viste.
>
> **Le due misure fatte dopo i verdetti (§9) valgono più dei tre candidati:** la porta
> esterna com'è costruita **non può esprimere un indicatore** (4,6-5,5 giri per ogni
> candela dello strumento: 10 passi di giro sono ~2 candele, non 10), e **i 10 posti sono
> saturi — eseguono il 64,8% dei segnali eseguibili nel 2026, il 59,6% nel 2025**, quindi
> una regola che blocca un segnale non toglie un'operazione: ne riassegna una.
>
> Delle tre porte del brief restano **zero** (§10). **Non consegno un quarto candidato in
> questo giro**, e il motivo è di metodo: non ho un'ipotesi con un meccanismo **e** un dato
> mai guardato.
>
> **E una correzione che riguarda tutta la tornata, non solo me** (§2, verificata nel
> codice): **`2sem25` — la finestra in cui tutti e sei i candidati sono stati scoperti — è
> la VALIDAZIONE di `gbm_fisso`**, dove sono stati scelti `k` **e** il numero di alberi
> (early stopping). Non cambia nessun verdetto (sono decisi su `con26`, che è test) e non
> intacca il pre-vaglio, ma `2sem25` non è una finestra vergine e va chiamata col suo nome.
> L'unica finestra insieme pulita e non bruciata è **`nuovo`: 35 giorni contro i ~77** che
> servono perché un filtro dica qualcosa.

> **Com'era in una riga, prima dei verdetti:** tre candidati, tutti di **cella**, tutti
> costruiti su un numero che nessuno aveva misurato in questa tornata — **`gbm_fisso` è un
> modello di rientro (91,5%)** — e su strumenti che non sono azioni. Il primo è
> **`accordo_tassi`**. La **macro è morta con un numero strutturale**, non con un'opinione.
> Le mie prime due ipotesi sugli strumenti esterni erano **sbagliate, misurate e sepolte**
> prima di proporre qualcosa.

Quaderno del pezzo CERCA, secondo giro, 07/12/2026. Il primo giro
([`cerca.md`](cerca.md)) ha chiuso con tre bocciature e una conclusione da cui parto senza
rifarla: **la sezione trasversale dei 77 titoli, presa come «il mercato», è vuota per
`gbm_fisso`** (12 famiglie, 2 finestre pulite, controllo per segno).

---

## 0. Le due correzioni al mio mandato, e cosa resta

Il brief mi dava **tre porte**. Una era già aperta e già misurata, e me l'ha corretta il
coordinatore: `matrici.py:101` espone già `m.settore`, la griglia porta già `d["settore"]`
(`posti.py:144`), e il **residuo di settore** è già stato provato e è **piatto**
([`cerca.md:223`](cerca.md)). Non ci torno, e non ho trovato nessun difetto *numerico*
nella misura di prima che giustifichi riaprirla.

Restano due porte, e **una delle due l'ho chiusa io, con numeri**.

### La macro è morta, e non per gusto: per copertura

| finestra | righe nella tabella `macro` | vix non nulli | fed_rate distinti | cpi | unemp |
|---|---|---|---|---|---|
| 1sem25 | 181 | 181 | **1** | 6 | 4 |
| 2sem25 | 184 | 184 | 11 | 5 | 3 |
| sco26 | 159 | 159 | **3** | 4 | 2 |
| **con26** | **0** | **0** | 0 | 0 | 0 |
| **nuovo** | **0** | **0** | 0 | 0 | 0 |

La tabella `macro` di `market.duckdb` è giornaliera, ha 1.826 righe dal 2021-06-09 e si
ferma al **2026-06-08** (ultimo valore: vix 21,51, fed_rate 3,62). Quindi:

- **`con26` e `nuovo` hanno zero righe.** Riportata in avanti, una regola macro in `con26`
  porta una costante del 2026-06-08: o tiene tutto (e blocca 0 segnali → il banco non ha
  niente da mettere al percentile) o blocca tutto (→ 0 operazioni, sotto il cancello di
  500 → `non_misurabile`). **`con26` è una delle due finestre che DECIDONO** (`banco.py`
  `DECIDONO`). Non è che la macro sia debole: **non può essere promossa**, per costruzione.
- `fed_rate` prende **1 valore in 1sem25 e 3 in sco26**; `cpi` e `unemployment` 2-6 per
  semestre. Una soglia su una serie che cambia 3 volte in sei mesi è **un filtro sulla
  data**, non sul mercato.
- `vix` è l'unica che varia davvero (109-123 valori distinti per semestre), ma è una
  **chiusura giornaliera FRED**: dal vivo il valore disponibile dentro la candela è quello
  di ieri, e **nessun percorso live aggiorna quella tabella** (`download_macro.py` è uno
  script del pipeline, lanciato a mano). In più il «livello di volatilità del listino» è
  già stato misurato **piatto** (`cerca.md` §5: −0,016 / +0,114 / +0,014).

**Nel quaderno come `nota:macro_non_promovibile_con26_zero_righe`.** Non è «da riprovare
quando la tabella si aggiorna»: anche fresca, resta giornaliera e uguale per tutti i 77.

### La porta che è vera, e il numero che lo dimostra

Gli **strumenti esterni**. Non erano nei DB in nessuna forma, quindi li ho scaricati
**nello scratchpad** (15 min, IEX, 2023-12 → 2026-12; niente scritto nel progetto) e la
prima cosa che ho misurato è se la porta esiste:

| strumento | corr(\|mov\|/sua ATR, \|mov listino\|/sua ATR) | corr con segno | degeneri su IEX |
|---|---|---|---|
| **TLT** | **+0,029** (2025) · **+0,030** (2026) | +0,016 · +0,231 | **4,7%** |
| GLD | +0,139 · +0,139 | +0,200 · +0,341 | 3,9% |
| **USO** | −0,054 · +0,091 | +0,070 · −0,220 | **7,1%** |
| VIXY | +0,240 · +0,195 | **−0,539 · −0,601** | **12,8%** |

**Il +0,03 di TLT è la riga che apre tutto**: il movimento dei titoli di Stato condivide
con il movimento del listino azionario lo **0,1% della varianza**. Qualunque cosa una
regola su TLT misuri, **non può essere `mercato_mosso` travestita** — e quello era il modo
in cui erano morti tutti e tre i candidati del primo giro.

**VIXY è l'opposto e si scarta per questo**: corr con segno **−0,54 / −0,60** col listino.
È quasi il listino girato di segno, cioè l'informazione che è già dentro. Più il 12,8% di
candele degeneri. (Il metro è UUP, scartato a 60,8%: tutti e quattro passano quel
cancello, ma VIXY è il peggiore dei quattro su entrambe le cose.)

---

## 1. Il numero su cui poggiano tutti e tre i candidati, e che non era mai stato misurato

Non è un P/L — e per questo scegliere il verso di un'ipotesi a partire da lui **non è
pesca**.

| | contro il movimento proprio dell'ultima candela | contro le ultime 4 |
|---|---|---|
| 2026 (27.167 segnali) | **91,5%** (corr di segno **−0,830**) | 82,9% (−0,658) |
| 2025 (33.445 segnali) | 92,6% (−0,852) | 83,5% (−0,668) |

**`gbm_fisso` è un modello di rientro, e basta.** Non è un modello di tendenza con qualche
rientro dentro: in nove casi su dieci la previsione va contro lo spostamento appena
avvenuto.

**Il meccanismo che quel numero scrive.** Scommettere sul rientro è scommettere che lo
spostamento **non ha una causa che persiste**. Un rimbalzo al rialzo si completa nei 30
minuti successivi se la propensione al rischio è presente; se sta evaporando, il rimbalzo
viene rivenduto. Simmetricamente per lo short.

**E qui sta l'informazione nuova, detta con precisione:** un listino azionario che scende
può essere un ri-prezzamento macro o un flusso di vendite forzate — **dal lato azionario
i due casi sono identici**, e per questo i 77 titoli messi insieme non li distinguono (è
il motivo profondo per cui `mercato_mosso` è piatta fuori dalla finestra di scelta). Il
mercato dei titoli di Stato li distingue, perché non è azionario.

---

## 2. I TRE CANDIDATI, in ordine

Tutti e tre di **cella** (non di candela), tutti con `tiene` verificata **0 celle diverse
su 5.337.024** contro la maschera ricostruita a mano nel pre-vaglio, su entrambe le
griglie.

Scoperta **solo su `2sem25`** (base +$0,0209/op: togliere operazioni non regala niente, e
non brucia nessun periodo d'esame). `con26`, `nuovo`, `live26`: **solo conteggi, mai il
P/L**.

> ### Correzione del 07/12, dopo i verdetti: `2sem25` è la **VALIDAZIONE** di `gbm_fisso`
>
> Segnalata da GIUDICA e **verificata da me nel codice**, perché cambia come va chiamata
> la finestra in cui ho scoperto tutto. `training/config.py:21-22` dà
> `TRAIN_END = "2025-06-30"` e `VAL_END = "2025-12-31"`, e `training/data/windows.py:76-81`
> assegna `val` esattamente a `TRAIN_END+1 → VAL_END`: **`2sem25` è la VAL, carattere per
> carattere.**
>
> E un passo più in là di come me l'ha detta GIUDICA: su quella finestra non è stato scelto
> solo `k` (`gbm_predittore.py:104-119`, `scegli_k` fa lo sweep «SOLO sulla validazione») —
> è stato fissato anche il **numero di alberi**, perché l'early stopping gira sullo stesso
> insieme (`gbm_predittore.py:98`, `eval_set=[(X[va], y[va])]`, e la riga 150 stampa
> «alberi usati: … (early stopping su val)»). Quindi la **capacità** del modello è stata
> tarata là.
>
> **Cosa non cambia:** nessun verdetto. I tre candidati sono decisi su `con26`, che è
> **test** e non è stata usata per scegliere niente — né dal modello né da me. E non cambia
> il pre-vaglio che adotto in §8: `2sem25` fa quello che deve fare (base +$0,0209/op quasi
> identico a `con26`, +$0,0232, quindi togliere operazioni non regala niente, al contrario
> di `1sem25` con +$0,4603) e non brucia nessun periodo d'esame.
>
> **Cosa cambia:** il nome. `2sem25` **non è una finestra vergine**, è la VAL del modello,
> e va descritta così ogni volta. La memoria `finestra-di-scoperta-2sem25` va letta con
> questa riga accanto. Nel quaderno come
> `nota:inventario_finestre_e_2sem25_e_la_validazione`.
>
> **E il motivo per cui non esiste una scorciatoia**, dall'inventario di GIUDICA che
> sottoscrivo: dati non bruciati ce ne sono ~4,4 anni (`market_iex.duckdb` dal 2020-08-03),
> ma sono **dentro il train** — lo stesso difetto di `1sem25`, che è precisamente dove i
> miei tre hanno fatto il peggio contro i tagli casuali (30,7° / 18,0° / 4,0°) — e per
> quegli anni **non esiste griglia**: farne una vuol dire toccare `posti.py`, il simulatore
> validato al 99,8%. L'unica finestra insieme pulita e non bruciata è **`nuovo`: 35
> giorni**, contro i **~77** che `gerarchia-misurabilita` prezza perché un filtro dica
> qualcosa. **35 < 77, e non cambia prima di fine gennaio.** Misure per **segnale**, prezzi tradeable `O[u+1]` → `O[u+3]`, griglia `gbm_fisso`
soglia 0,0624, **27.203 segnali nel 2026** (lo stesso numero del banco).

| | tiene 2sem25 | delta 2sem25 | delta 1sem25 | delta sco26 | op con26 | op nuovo |
|---|---|---|---|---|---|---|
| **1 `accordo_tassi`** | 50,2% | **+0,1111** | **+0,1089** | **+0,1320** | ~2.155 | ~1.178 |
| **2 `accordo_petrolio`** | 47,3% | **+0,2327** | +0,0644 | +0,1189 | ~2.222 | ~1.259 |
| **3 `accordo_tassi_forte`** | 39,7% | **+0,1988** | +0,1229 | +0,1265 | ~1.827 | ~942 |

**Perché `accordo_tassi` è primo, e non è il mio gusto.** Tre finestre, tre delta fra
**+0,109 e +0,132** — un fattore 1,2 fra la più piccola e la più grande. È la proprietà
che **nessuno** dei candidati morti aveva: `mercato_concorde` faceva 99,3° percentile nella
finestra in cui era stata scelta e 42,7° in `2sem25`; `concordi_roc` si capovolgeva nei
terzili firmati; `accordo_petrolio` qui ha un fattore 3,6 fra le sue tre finestre. E
`accordo_tassi` è l'unico che passa **tutti** i controlli strutturali:

| controllo (quello che ha ucciso chi) | `accordo_tassi` | `accordo_petrolio` |
|---|---|---|
| terzili **firmati** del `roc` proprio in `sco26` (`concordi_roc`) | **+0,207 / +0,139 / +0,040** tutti positivi | +0,486 / +0,079 / **−0,239** |
| quartili del movimento firmato del listino in `sco26` (`mercato_mosso`) | **tutti e quattro positivi** | +0,524 / +0,111 / **−0,163 / −0,078** |
| ora del giorno (`tod` **è** nelle 29 colonne) | 6 fasce su 8 | **8 su 8** |
| mensile su `2sem25` (`concordi_roc`: settembre da solo) | 4 su 6, nessuno domina | 5 su 6, novembre grosso |
| Jaccard con le tre bocciate | 0,187 / 0,320 / 0,451 | 0,182 / 0,318 / 0,432 |

### Il cancello che ha ucciso tutti e tre i candidati di ieri, e che questi coprono

`t ≥ 2` sulla differenza appaiata in `live26`. `mercato_giu_e_mosso` copriva **71 giorni su
123** e il primo giro aveva previsto che sarebbe caduta lì.

    giorni con almeno un segnale tenuto
    accordo_tassi      2sem25 128/128 · sco26 122/122 · live26 93/93
    accordo_petrolio   2sem25 128/128 · sco26 122/122 · live26 93/93

**Copertura piena.** E lo scrivo prima del verdetto perché cambia come si legge una t
bassa: con 93 giorni su 93 e ~5.200 segnali tenuti, **una t sotto 1,0 significa «sgonfia»,
non «non misurabile»**. È la lezione §8.4 del primo giro, applicata in anticipo invece che
dopo.

### Di cella, e perché conta per il metro

`mercato_mosso` e `mercato_giu_e_mosso` erano regole di **candela**: buttavano i 77 titoli
insieme e toglievano operazioni in blocco, mentre i tagli casuali del banco bloccano
**celle** (lo squilibrio misurato dal pezzo GIUDICA: 36,1% di operazioni contro 58,5%).
Questi tre decidono cella per cella, perché il loro ingrediente è il segno della previsione
di *quel* titolo: **il metro del banco gli è appaiato di struttura, non per fortuna.**

---

## 3. Misurato e MORTO — le mie due ipotesi sbagliate, e due famiglie sepolte

Questa è la parte che vale più dei candidati, perché chi ripensa a una di queste deve
portare una ragione nuova, non una soglia nuova.

**(a) «Tieni quando lo strumento esterno è FERMO» — il verso che avevo PREVISTO, ed è
sbagliato.** Dedotto dal meccanismo (il rientro muore quando c'è una causa macro → tieni
quando non ce n'è). Delta per segnale su `2sem25`: TLT **−0,0443**, GLD +0,0603, USO
**−0,1225**, VIXY +0,0566. **Non unanime**: due strumenti dicono una cosa e due l'opposta,
e «una famiglia che non è unanime su quale sia il suo verso non è un meccanismo»
(`cerca.md` §8.2). Morta.

**(b) «Fuga verso la qualità» — la mia seconda ipotesi, falsa e misurata.** Dentro
l'evento della regola già bocciata (listino giù più di 1 ATR), la gamba obbligazionaria
dovrebbe dividerlo in due animali: TLT su (fuga, flusso che strappa → il rientro paga) e
TLT giù (shock di tasso → persiste). Misurato:

| | evento | TLT SU | TLT GIÙ |
|---|---|---|---|
| 2sem25 | +0,7673 (1.990) | +0,7879 (861) | +0,6863 (1.104) |
| sco26 | +0,4949 (2.588) | +0,4774 (836) | **+0,5408** (1.731) |

La differenza è piccola e **l'ordine si capovolge fra le due finestre**. La gamba
obbligazionaria **non** divide l'evento morto. Morta.

**(c) La gamba esterna «dentro il ribasso del listino», per i tre strumenti.** Delta
(giù − su) dentro i quartili della grandezza del ribasso, su `2sem25` e `sco26`:

| | esito |
|---|---|
| TLT | +0,178 / −0,183 / +0,260 / −0,119 e −0,149 / −0,026 / −0,282 / +0,418 → **segni sparsi, in entrambe** |
| VIXY | −0,565 / +0,656 / +0,170 / +0,118 e −0,015 / −1,002 / +0,178 / +0,456 → **lo stesso disordine** |
| USO | −0,303 / −0,343 / −0,233 / −0,204 e −0,414 / −0,033 / −0,799 / −0,242 → **8 celle su 8 nello stesso verso** |

È qui che la forma «condizionata al listino» si è rotta per TLT e VIXY, e che è nato il
sospetto che la forma giusta non fosse «listino × strumento» ma «**scommessa** ×
strumento» — cioè di cella, senza il listino dentro. La forma dei tre candidati viene da
questo numero.

**(d) GLD e VIXY, scartati con il loro numero.** Nella forma di cella: GLD delta
**−0,0461 / −0,2531 / −0,0407** (negativo in tutte e tre le finestre) e tutti i terzili
firmati negativi. VIXY **+0,0029** su `2sem25` (niente) e **−0,1411** in `sco26`. Più
corr −0,54/−0,60 col listino e 12,8% di candele degeneri. **Non sono «da riprovare»: sono
misurati e morti.**

**(e) La doppia conferma NON compone — e questo è il punto debole della mia tesi.** Se il
meccanismo fosse «la propensione al rischio esterna condiziona il rientro», pretendere che
TLT **e** USO siano d'accordo dovrebbe rafforzare il margine (e sono conferme quasi
indipendenti: corr fra i due roc +0,018 nel 2025, −0,315 nel 2026). Misurato: `2sem25`
+0,2391, `sco26` +0,1310, **`1sem25` −0,4612**. **Non compone.** Lo scrivo in testa alla
demolizione di entrambi i candidati invece di lasciarlo fuori dal file.

---

## 4. L'onestà che costa: dove ho guardato prima di scegliere

**Il verso dei candidati l'ho confermato avendo `sco26` sotto gli occhi.** La mappa che me
l'ha suggerito — i quattro quadranti segno(listino) × segno(strumento) — l'ho letta su
`2sem25` **e** su `sco26`, e su `sco26` ho anche scartato GLD e VIXY. La direzione «TLT su
= fuga dal rischio» è un fatto da manuale e non è stata adattata ai dati, e la tesi
«l'accordo paga» l'ho scritta nell'intestazione dello script prima di lanciarlo — ma il
periodo l'ho visto.

**Quindi: per questi tre candidati `sco26` non è una conferma pulita.** Le finestre pulite
sono **`con26`, `nuovo`, `live26`**. Il banco applicherà il suo criterio come è scritto
(95° in `sco26` **e** `con26`, impronta `4be64476d6b9db242d331f6a898b4e49`) e va bene così:
ma **il numero a cui credo è quello di `con26`**, e lo dichiaro prima di vederlo.

Il campo del quaderno: `scelta: 2sem25 (sco26 e 1sem25 viste)`, data **2026-12-07**.

**Una differenza dai numeri del primo giro, dichiarata.** Il mio harness dà base per
segnale +0,0206 in `sco26` e +0,0562 in `2sem25`; il primo giro pubblicava +0,0118 e
+0,0604. Non ho trovato la causa (non è l'attraversamento di giornata: verificato, 0 casi)
e non la inseguo, perché **dentro il mio harness i delta sono confrontabili fra loro** ed è
l'unica cosa che uso. Vale la regola del progetto: il banco misura differenze, non livelli,
e **nessun totale di questo file va messo accanto a un totale di Hetzner**.

---

## 5. Il costo dal vivo su 77 titoli in 60 secondi — dichiarato prima del collaudo

**Gruppo 0 più un preambolo.** Nessuno dei tre guarda gli altri titoli: serve il segno
della previsione di *quel* titolo (già calcolata) e **un numero per giro**, identico per
tutti i 77.

| voce | costo | riferimento |
|---|---|---|
| una pagina `bars?symbols=TLT,USO,GLD,VIXY&timeframe=15Min` (~3 giorni = 312 candele < 1.000) | **0,33 s** | misurato dal pezzo VISTE |
| `add_indicators` su ~80 candele di un simbolo | ~18 ms | misurato |
| modelli nuovi, `import lightgbm` | **0 MiB** | nessun modello |
| giro a due passate | **non serve** | il valore è uno scalare per candela |
| cancelli del ciclo (`motore_tornate` 330-333, 359-364) | **non si toccano** | non è «gruppo B» |

Su un giro che oggi dura **73-86 s** (misurato; 83 s su un giro vero), il preambolo è
**+0,4%**. Se si scaricasse per simbolo come fa oggi il motore: +0,92 s, ancora irrilevante.

**Il costo vero non è il tempo, ed è questo:** `MatriceLive.esterno` e
`_MatriceFinta.esterno` **vanno scritti**, e il motore deve scaricare lo strumento prima
del ciclo dei 77 e passarlo. Oggi la verifica fallisce così, e l'ho provato:

    AttributeError: '_MatriceFinta' object has no attribute 'esterno'

È **codice sul percorso live**, piccolo ma reale. Lo dichiaro qui perché non lo scopra il
collaudo — e perché è **molto meno** di quello che costavano i tre candidati trasversali di
ieri: quelli chiedevano il pre-passaggio per candela, questi no.

---

## 6. Come si rifanno i conti di questo file

Script usa-e-getta in `/private/tmp/claude-501/s/567958992900/scratchpad/cerca2/`
(si perdono al riavvio: la memoria del progetto è il quaderno, non i miei script).
La ricetta:

1. **strumenti**: `bars` 15 min IEX di TLT/GLD/USO/VIXY, poi `add_indicators` sulla serie
   intera — **identico** a quello che `iex/data_pipeline/scarica_iex.py:prepara` fa sui 77,
   quindi `roc`, `atr`, `close` hanno la stessa semantica;
2. **allineamento ai giri**: `reindex(idx).ffill()`, verificato uguale a `C[ultima[r], j]`
   al **100,00%** su ~20.000 celle per anno — la stessa cecità di `matrici.py`;
3. **segnali**: `posti.carica(anno)` + `posti.previsioni(d, "models/predittore_gbm_15m_h2.pkl")`,
   soglia 0,0624, maschera `|pred| ≥ soglia` sui giri con `d["apre"]` → 27.203 nel 2026;
4. **esito**: `O[u+1]` → `O[u+3]`, `pnl = 1000 · segno(pred) · (uscita/entrata − 1)`;
5. **collaudo delle regole**: `banco.carica_regola(nome).tiene(d, m)` con un `Matrici`
   sottoclassato che stubba `esterno` dai pickle → **0 celle diverse su 5.337.024**.

---

## 7. Se cadono tutti e tre

La lettura corretta **non** sarà «proviamo un quinto strumento». Sarà che la propensione al
rischio esterna, letta come segno su candele da 15 minuti, non condiziona il rientro di
`gbm_fisso` — e allora delle tre porte del brief restano **zero**, con la macro chiusa
strutturalmente (§0), il settore chiuso da una misura (`cerca.md:223`) e gli strumenti
esterni chiusi da questa.

Quello che **non** andrebbe concluso è che serve spostare l'asta: i criteri sono
impronta-tati e non si muovono. Se dopo questi tre il pozzo è vuoto, la domanda da portare
a Marco non è «abbassiamo il 95°», è **«per `gbm_fisso` esiste un filtro?»** — e la
risposta onesta potrebbe essere no, con la leva che resta altrove (l'uscita, che la
memoria `gerarchia-misurabilita` dà misurabile in settimane).

---

## 8. Esito dei tre candidati: **tutti e tre BOCCIATI**, e la mia condanna è scattata

Verdetti del pezzo GIUDICA, 07/12 ([`giudica2.md`](giudica2.md)). Base `con26`:
**+0,0232 $/op**. 150 tagli casuali della stessa taglia in segnali.

| | verdetto | forma della morte | il numero che la racconta |
|---|---|---|---|
| `accordo_tassi` | **BOCCIATA** | non si distingue dal caso | **con26 34,0°** (−0,0370 $/op, sotto la mediana dei tagli: −108$ contro −39$) · **live26 t 0,00** · nuovo 63,3° · 1sem25 30,7° |
| `accordo_petrolio` | **BOCCIATA** | si capovolge fuori dalla finestra di scelta | **sco26 99,3° → con26 2,0°** (148 tagli a caso su 150 fanno meglio) · −0,1703 $/op · live26 t −1,20 · 1sem25 18,0° |
| `accordo_tassi_forte` | **BOCCIATA** | non risponde alla sua domanda | **con26 47,3°** contro 34,0° della piana: 104$ di differenza dentro una nuvola che in `con26` va da −481$ a +367$ · 1sem25 4,0° (t −2,26) |

**La condanna che avevo pre-registrato è scattata su tutti e tre: delta ≤ 0 in `con26`.**
L'ho scritta in tutte e tre le intestazioni («non chiedo un'altra soglia e non chiedo più
dati: la famiglia è morta»), e la tengo. E la lettura pre-registrata ha funzionato: con
**93 giorni su 93** coperti in tutti e tre i confronti appaiati, quelle t si leggono
**«si sgonfia»**, non «non misurabile». Nessuno ha usato la scusa dei giorni.

Due previsioni mie azzeccate, e vanno messe a verbale perché non sono un merito generico:
`accordo_petrolio` è caduta **dove avevo detto e per il motivo che avevo detto** (il
terzile firmato alto a −0,239 in `sco26`, la firma di `concordi_roc`), ed è il motivo per
cui l'avevo messa seconda invece che prima nonostante il delta più grande.

### Gli errori miei che i verdetti hanno dimostrato

**(a) Ho ordinato i tre col metro sbagliato — di nuovo, e in un modo nuovo.** Li avevo
ordinati per **delta per segnale** (+0,2327 > +0,1988 > +0,1111); il banco li ha ordinati
quasi **all'inverso** in `con26` (47° > 34° > 2°). Il primo giro aveva già sbagliato
l'ordinamento (t contro il base invece dei tagli casuali) e io ho sbagliato **un piano più
sotto**: credevo che il livello dei segnali fosse sicuro perché «la media di un
sottoinsieme casuale è non distorta» (`cerca.md` §8.3b — ed è vero). Il difetto non è lì:
**il regalo del taglio casuale vive in `simula_posti`** — 10 posti saturi, coda alfabetica
— **non al livello dei segnali.** Si può misurare benissimo sui segnali e ordinare male il
conto. Numero di contorno: in `sco26` la mediana dei 150 tagli vale −211$ / −212$ / −121$
contro un base di −723,53$, cioè fra il **57% e il 69%** della differenza appaiata che i
tre esibiscono là arriva da «ho fatto meno operazioni».

**(b) «Consistente su tre finestre» non valeva niente, perché due le avevo viste.** I
+0,1111 / +0,1089 / +0,1320 di `accordo_tassi` erano la cosa di cui andavo più fiero e non
hanno predetto niente: `2sem25` era la finestra di scelta, `sco26` e `1sem25` le avevo
guardate mentre scartavo GLD e VIXY (dichiarato in §4 — e la dichiarazione era giusta, è
la **fiducia** che era sbagliata). **Un candidato si dichiara «consistente» solo su
finestre mai guardate**, e in questa tornata `con26` era l'unica.

**(c) Non si porta al banco una versione più stretta come domanda separata** finché la
piana non ha passato una finestra pulita. A edge ~zero la nuvola dei tagli casuali
(−481$ → +367$ in `con26`) è **più larga della differenza fra le due versioni** (104$): la
domanda «conta il segno o l'intensità?» non è rispondibile a questa scala, e provarle
entrambe è stato un morso e mezzo — lo stesso errore che il primo giro aveva fatto con
`mercato_giu_e_mosso` annidata in `mercato_mosso`, e che avevo citato nell'intestazione
credendo di non ripeterlo.

### Il pre-vaglio che adotto, e cosa avrebbe detto

Rigiocare il candidato con `posti.simula_posti` contro 30 tagli casuali della stessa
taglia, guardando **solo `2sem25`**. Costa un minuto e non brucia nessuna finestra. Sui
miei tre avrebbe dato **82,7° / 96,0° / 93,3°**: **due su tre non arrivavano al 95° nemmeno
nella finestra su cui li avevo scelti**, e li avrei consegnati comunque. Non è un previsore
del verdetto (il petrolio fa 96° e poi 2°): è un filtro contro i candidati **già** morti, e
da ora passa prima della consegna.

---

## 9. Due cose che ho misurato DOPO i verdetti, e che valgono più dei tre candidati

### (a) La porta esterna, com'è costruita, non può esprimere un indicatore — misurato

`matrici.esterno` serve i byte grezzi della tabella `esterni` (open/high/low/close/volume/
vwap) e le mie tre regole chiedevano `roc` e `atr` → `KeyError`. GIUDICA ha costruito la
giuntura nello scratchpad e riprodotto le mie maschere a **0,1 punti**, quindi i numeri
sopra sono validi. Ma il ripiego ovvio — «calcola il `roc` dentro `tiene` spostando la
serie di 10 passi» — **è sbagliato, e non per comodità**:

    giri per ogni candela dello strumento (ffill)
    TLT  4,58 (2025) · 4,74 (2026)        USO  5,52 (2025) · 5,03 (2026)

La serie arriva **allineata ai giri**, e un giro non è una sua candela: 10 passi di giro
sono ~2 candele, non 10. Quindi una regola che vuole un indicatore di uno strumento esterno
ha bisogno che l'indicatore sia calcolato **sulle candele dello strumento** prima
dell'allineamento — con `shared/indicators/calculate.add_indicators`, l'unica copia, come
si fa per i 77. Nel quaderno come `nota:porta_esterna_serve_roc_e_atr`.

E la conseguenza operativa, da scrivere sempre: una regola di questa forma **oggi non è
eseguibile dal vivo in nessun modo** — mancano `MatriceLive.esterno`,
`_MatriceFinta.esterno` **e** il calcolo degli indicatori su uno strumento fuori dai 77.
Se una passasse, si consegna come **«promossa al banco, non deployabile oggi»**, mai come
«promossa» liscia.

### (b) I 10 posti sono SATURI, e questo spiega perché un filtro non sposta il conto

Misurato sulla griglia `gbm_fisso`, `posti.simula_posti` con 10 posti contro posti
illimitati:

| | 10 posti | illimitati | eseguito |
|---|---|---|---|
| 2026 | 14.691 operazioni | 22.659 | **64,8%** |
| 2025 | 16.161 operazioni | 27.099 | **59,6%** |

**Un segnale su tre non trova posto già oggi.** Quindi, nel contratto attuale, quando una
regola blocca un segnale **non toglie un'operazione: libera un posto che va al titolo
successivo in alfabeto**. Il primo giro l'aveva scritto come intuizione («è un altro
sorteggio», `cerca.md` §9) e l'aveva misurato sul singolo caso; questi due numeri dicono
che è la **condizione normale del conto**, non un caso particolare.

Da cui la conclusione strutturale di questo giro, e non è un'ipotesi:

> Con i posti saturi al 60-65% e un edge di **1,04 punti base per operazione**, una regola
> che può **solo togliere** lavora quasi tutta in riassegnazione. Il contratto
> (`tiene` → matrice booleana) non può esprimere un **ordinamento**, che è la leva che
> `viste.md` misura come **gruppo A**: costa **zero righe del motore** e la sezione
> trasversale della candela precedente basta (correlazione di rango **0,995**, primi dieci
> coincidenti al 96%).

**Non sto proponendo di muovere l'asta** — i criteri di `banco.py` sono impronta-tati, non
li ho toccati e non chiedo di toccarli (per promuovere il migliore dei tre servirebbe
`con26` 95°→47° e `live26` t 2,0→−0,13: non è un'asta un po' alta, è l'assenza di
differenza). Sto dicendo che la **forma** di ciò che una regola può essere è il vincolo che
sospetto dominante, e **quella la decide Marco, non io e non GIUDICA.**

---

## 10. Dove sono, in una riga, dopo due giri

Delle tre porte del brief ne restano **zero**: il **settore** chiuso da una misura
(`cerca.md:223`), la **macro** chiusa strutturalmente (§0: `con26` e `nuovo` a 0 righe), gli
**strumenti esterni** chiusi da tre bocciature con la mia stessa condanna pre-registrata.
Sommando i due giri: **15 famiglie, 6 candidati al banco, 0 accettati.**

**Non consegno un quarto candidato in questo giro, e il motivo è di metodo, non di
stanchezza:** non ho un'ipotesi con un meccanismo **e** un dato mai guardato. Tutto quello
che potrei scrivere ora sarebbe scelto su finestre che ho già visto — cioè la cosa esatta
che ha ucciso `accordo_tassi`, misurata un'ora dopo averla dichiarata. La domanda onesta da
portare a Marco è quella che avevo pre-registrato in §7 **prima** dei verdetti, e la
ripeto senza cambiarla: **per `gbm_fisso` esiste un filtro?** La risposta potrebbe essere
no, e la leva resta altrove — l'uscita, che la memoria `gerarchia-misurabilita` dà
misurabile in settimane, e l'ordinamento dei posti del §9(b).
