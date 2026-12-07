# `codice.md` — quali pezzi mancano davvero, per la `dic26b`

Letto il 07/12/2026. Ho solo **letto** il codice e misurato in locale: non ho modificato
nessun file del progetto, non ho lanciato nessun motore (né `--collaudo` né `--prove`: in
quel modulo l'import stesso apre `logs/virtuale_tornate.log` in scrittura), non ho
toccato Hetzner. Dove ho provato il codice vero l'ho fatto **estraendone il testo esatto**
e rieseguendolo con stub, o dal DuckDB locale in sola lettura, con gli script in
`/private/tmp/claude-501/s/567958992900/scratchpad/` (usa e getta).

Ogni cifra qui sotto viene da un file che ho letto o da una misura che ho fatto. Dove non
l'ho misurata lo dico.

---

## 1. I punti che mi hai chiesto di confermare o smentire

### 1.1 Le 29 colonne — **CONFERMATO**, sono identiche e nello stesso ordine

`models/predittore_formule_atr_15m_h2.pt` → `ck["cols"]`, 29 nomi.
`models/predittore_gbm_15m_h2.pkl` → `["names"]`, 29 nomi.
Confronto fatto elemento per elemento: `list(ck["cols"]) == list(g["names"])` → `True`.

```
ret_1 ret_4 ret_12 ret_26 intrabar atr_pct hl_pct rv20 atr_chg rel_vol dollar_vol_log
cmf pos_bb pos_dc dist_ema20 dist_ema50 dist_ema200 dist_vwap bb_width rsi stoch_k mfi
adx williams aroon_osc roc cci macd_hist tod
```

Quindi nel motore la pipeline delle formule **non si tocca**: `motore_tornate.py:358-365`
(`add_indicators` → `dropna(_SOURCE_COLS)` → `alpha_features` → `last`) resta identica.
Cambia solo la chiamata di previsione (`motore_tornate.py:187-193`) e la provenienza della
soglia. Il cancello sul numero di candele è anche lui già allineato: `MIN_CANDELE =
config.WINDOW` = 64 (`motore_tornate.py:105`) è lo stesso di `EspertiVirtuali.decide`
(`esperti.py:157`, `self.W`), che è il percorso con cui `gbm_fisso` gira davvero in
produzione. Nessun disallineamento di cancello fra il metro nuovo e il suo riferimento.

**Due dettagli che il resto della lavagna non dice** e che chi scrive il registro deve
sapere:

- il pickle **non ha** `fine_addestramento` né `feed`: le sue chiavi sono esattamente
  `['model', 'names', 'horizon', 'timeframe', 'target']` (`horizon=2`, `timeframe='15m'`,
  `target='fisso'`). `descrivi()` (`motore_tornate.py:238, 243-244`) stamperà «non
  dichiarata» / «non dichiarato» e sta bene così — ma la data (26/07/2026) e il feed (SIP)
  vanno scritti nella `nota` del registro, perché sono l'unica traccia che resta.
- gli alberi sono **277, non mille**: `n_estimators=1000` richiesti, `best_iteration_=277`,
  `booster_.num_trees()=277`. La lavagna dice «Mille alberi LightGBM»: è il numero
  configurato, non quello nel file. Il file pesa 843 KiB.

### 1.2 `ModelliCondivisi.carica` e `previsione` sono i due punti torch — **CONFERMATO**, e `soglia_del_bot` non va toccata

Ho estratto `soglia_del_bot` e `previsione` dal file vero e le ho eseguite su un
dizionario-modello costruito da un pickle. Risultati:

| cosa gli passo | cosa fa |
|---|---|
| dizionario senza `soglie`/`soglia_5` (pickle grezzo) | `KeyError: 'soglie'` — riga 167, che usa `modello["soglie"]` e non `.get` |
| idem, senza soglia nel registro | `KeyError: 'soglie'` |
| dizionario **con** `soglie` e `soglia_5` letti dallo sweep, + `soglia=0.0624` nel registro | ritorna `0.0624` |
| idem, senza soglia nel registro | ritorna `0.0624` (da `soglia_5`) |
| idem, con `chiave_soglia="5.0"` | ritorna `0.0624` |
| soglia dichiarata **sbagliata** (0.0625) | ritorna 0.0625 e scrive nel log: `⚠️ soglia dichiarata 0.0625 ma il checkpoint dice 0.0624 — il .pt è cambiato? Uso quella dichiarata` |

**Conseguenza, ed è la cosa più utile che ho trovato**: la casella «`soglia_del_bot`
incrocia la soglia dichiarata con `filtro_gbm_15m_h2.json`» **non chiede di modificare
`soglia_del_bot`**. Basta che il ramo `.pkl` di `carica` metta nel dizionario le due chiavi
che già cerca, lette dallo sweep:

```
soglie   = {"20.0": 0.0191, "10.0": 0.0376, "5.0": 0.0624, "2.0": 0.1136, "1.0": 0.169}
soglia_5 = 0.0624
```

(valori veri, letti da `models/decisione/filtro_gbm_15m_h2.json`). È la stessa furbizia che
il banco usa già in `posti._stimatore_pkl` (`training/decisione/autopsia/posti.py:259-267`:
«il `ck` che torna ha la forma di un checkpoint torch»). Diff su `soglia_del_bot`: **zero
righe** → rischio zero per i quattro bot della `dic26a`. Unica cosa cosmetica: il messaggio
d'allarme dice «il .pt è cambiato?» anche per un pickle.

La soglia `0,0624` **è** quella con cui `gbm_fisso` gira: `esperti.soglia_migliore`
(`esperti.py:62-69`) prende `max(sweep, key=netti["0.05%"])`, e i netti sono
`{20%: +4, 10%: +379, 5%: +436, 2%: +408, 1%: +307}` → vince la riga al 5%, soglia
`0,0624`. **Attenzione**: il meccanismo non è «prendi la riga al 5%», è «prendi il netto
migliore», e oggi coincidono per caso. Se qualcuno rifà lo sweep e vince il 10%, il conto
di produzione cambia soglia da solo. Per questo la soglia **va dichiarata esplicita nel
registro** (come `SOGLIA_PRODUZIONE`, `tornate.py:44`) e lasciata incrociare: è l'unico
posto in cui quel cambiamento si vedrebbe. `posti.soglia_al_5` (`posti.py:214-218`) ha già
lo stesso controllo e oggi tace, perché i due numeri coincidono.

### 1.3 `telegram_formato.leva()` e `etichetta()` — **CONFERMATO**, e il guaio è più grande di «due righe FILTRO»

`leva()` (`telegram_formato.py:89-92`) chiede tre pezzi **e** `pezzi[0] == "atr"`. Misurato
sui nomi veri della `dic26b`:

```
gbmfisso_stop_dic26b     leva=None  tornata=None  etichetta='gbmfisso_stop_dic26b'
gbmfisso_filtro_dic26b   leva=None  tornata=None  etichetta='gbmfisso_filtro_dic26b'
gbmfisso_vista_dic26b    leva=None  tornata=None  etichetta='gbmfisso_vista_dic26b'
gbmfisso_doppio_dic26b   leva=None  tornata=None  etichetta='gbmfisso_doppio_dic26b'
```

Quindi oggi non si vedrebbero «due righe FILTRO»: si vedrebbero quattro righe col nome
tecnico intero, e la tabella andrebbe a **47 caratteri** contro il tetto di 38
(`LARGHEZZA_MAX`, riga 42). Inoltre `tornata_di` → `None` fa cadere tutti e quattro nel
gruppo `'?'` di `per_tornata` (misurato: `{'dic26a': 4, '?': 4}`) — che per caso dà un
blocco solo, ma ci finirebbe dentro anche qualunque famiglia futura, due esperimenti in una
tabella sola.

**I messaggi orari: 13 è sbagliato, il numero giusto è 14.** Misurato eseguendo
`notifiche_telegram.messaggi_orari` con le due funzioni di impaginazione sostituite (conta
solo il conteggio, nessun conto vero):

| caso | messaggi |
|---|---|
| i quattro nomi **non** dichiarati in `tornate.BOT` | **17** = 12 conti + 4 schede singole + 1 blocco `dic26a` |
| i quattro nomi dichiarati, `leva()`/`tornata_di()` come oggi | **14** = 12 conti + blocco `dic26a` + blocco `'?'` |

Il 17 è esattamente «me li sono dimenticati nel registro»: `separa_tornate`
(`notifiche_telegram.py:104-110`) decide chi è di tornata **solo** leggendo
`tornate.nomi()`. Con due tornate vive un blocco per tornata fa 14, e 13 non è
raggiungibile se non mettendo le due famiglie nello stesso messaggio — che è proprio quello
che `notifiche_telegram.py:5-8` dice di non fare. **Va corretta la casella sulla lavagna**,
e va corretta `prova_telegram.py:248`, che ha `attesi = len(reali) + 1` scritto a mano:
con due tornate riporterà `14 messaggi invece di 13` come se fosse un guasto.

**La via più piccola che regge due famiglie con un riferimento diverso ciascuna.** Misurata,
non immaginata: la larghezza della tabella della tornata è decisa dalla **prima colonna**,
e la cella più lunga della prima colonna è quella del riferimento. Con i numeri di
produzione di `prova_telegram.larghezze_di_produzione` (saldo a 5 cifre, 10.480 operazioni,
120 stop):

| etichetta del riferimento | caratteri | larghezze delle 3 tabelle | esito |
|---|---|---|---|
| `ATR (rif)` (oggi) | 9 | 34 / 37 / 36 | OK |
| `GBM fisso (rif)` | 15 | 40 / **43** / 42 | **sfonda** |
| `GBMfisso (rif)` | 14 | 39 / 42 / 41 | sfonda |
| `fisso (rif)` | 11 | 36 / 39 / 38 | sfonda |
| `GBMf (rif)` | 10 | 35 / **38** / 37 | al limite esatto |
| `GBM (rif)` | 9 | 34 / 37 / 36 | OK |

Cioè: **la prima colonna non può superare 10 caratteri**, e `ETICHETTE["gbm_fisso"] = "GBM
fisso"` (riga 55) non ci sta. Quindi:

1. **`etichetta()` non si tocca** per le righe dei bot: restano `METRO / FILTRO / VISTA /
   DOPPIO` (misurato: tabella a 43 car anche scrivendo `GBM METRO`, `GBM FILTRO`… → le
   sigle lunghe sono comunque fuori). Un blocco per famiglia significa che `FILTRO` non è
   ambiguo: i due `FILTRO` stanno in due messaggi diversi.
2. La famiglia la dice la **testa del blocco** (`blocco_tornata`, riga 729), che è prosa
   **fuori** dal `<pre>` e quindi non conta per i 38 caratteri: `🧪 TORNATA dic26b · su GBM
   fisso`. Costa zero.
3. Serve una **etichetta corta solo per la riga del riferimento** (≤ 4 caratteri + `" (rif)"`):
   `GBM`. Va usata in `blocco_tornata:726` e in `coda_classifica_tornata:873`. Non si
   accorcia `ETICHETTE["gbm_fisso"]`, che serve alla classifica dei 12 e alle schede.
4. Il riferimento per famiglia si dichiara **nel registro** (`tornate.py`), che è già
   «l'unico posto in cui si dichiara un bot»: una tabellina
   `{"atr": ("formule_atr", "ATR"), "gbmfisso": ("gbm_fisso", "GBM")}` più due funzioni
   `famiglia(nome)` / `riferimento_di(nome)`. Poi `leva()` passa da `pezzi[0] == "atr"` a
   `pezzi[0] in <famiglie del registro>`, con ripiego su `{"atr"}` se il registro non
   risponde (il modulo è già scritto per sopravvivere a un registro rotto, vedi
   `_registro()` righe 546-557 e il commento alle righe 160-164 — un'eccezione lì **spegne
   tutti i 13 messaggi dell'ora**, comprese le 12 schede che del registro non sanno nulla).

Legenda: `LEGENDA_LEVE` (righe 74-78) è **scritta a mano per la `dic26a`** e dice
`filtro = "solo con lo stocastico alto"`. Appena la `dic26b` usa un altro filtro, quella
riga diventa una bugia stampata nel modulo di impaginazione — esattamente ciò che il
commento alle righe 71-73 vieta per le date. Serve un campo corto nel `Bot` (ripiego su
`LEGENDA_LEVE`). Misura del tetto, con le etichette della `dic26b`: la descrizione sta in
**31 caratteri** (`"guarda tutti i titoli insieme"`, 29 car → tabella 36; `"un altro modo
di leggere la candela"`, 35 car → tabella 42, sfonda).

Infine: `LEVE`, `ORDINE_LEVE` (righe 65-66) e `LEGENDA_LEVE` **non conoscono `vista`**.
Senza aggiungerla, `leva("gbmfisso_vista_dic26b")` resta `None` anche dopo aver aperto il
prefisso (il test è `pezzi[1] in LEVE`), e `ordina_tornata` metterebbe l'ordine
`stop, filtro, doppio, vista` invece di `stop, filtro, vista, doppio`.

### 1.4 Il giro a due passate — **la risposta è SÌ, esatta, e costa 2,9 MiB e zero secondi**

Questa è la domanda che mi hai fatto per prima e la risposta è più semplice di quanto
sembra, perché **la contesa dei dieci posti non è fra i bot: è dentro ogni singolo conto.**
`ContoVirtuale.apri` (`conti.py:155-172`) guarda soltanto sé stesso — `self.ha_posizione`,
`self.n_posizioni() >= self.max_posizioni()` (10 slot fissi, riga 64), `self.bloccato_oggi`.
Nel `giro` (`motore_tornate.py:313-412`) i bot non condividono niente tranne il dizionario
`prezzi` e due contatori. Quindi, per ciascun conto, l'unica cosa che decide chi prende lo
slot è:

> l'ordine dei titoli, con **uscita prima di apertura sullo stesso titolo**.

Ne segue il punto importante: **si possono spostare alcuni bot in una seconda passata senza
cambiare niente per nessuno.** Se la passata 2 scorre `tickers` nello stesso ordine e per
ogni titolo fa prima le uscite e poi le aperture, ogni conto vede esattamente la stessa
sequenza di eventi che vedrebbe nel ciclo intrecciato di oggi. Non è un'approssimazione: è
identità, perché fra conti diversi non c'è accoppiamento.

La forma che consiglio, quindi, **non riscrive il ciclo di oggi**:

- il ciclo attuale (righe 325-393) resta **identico** e serve i bot il cui modello guarda un
  titolo alla volta — nella `dic26b`: il METRO e il FILTRO; nella `dic26a`: tutti e quattro.
  Zero righe cambiate sul loro percorso.
- durante quel ciclo si memorizza, per titolo, quello che serve dopo: `prezzo_ora`,
  `prezzi[tk]`, `ts_ultima`, `ts_segnale`, la riga `last` delle 29 formule, `df.iloc[-1]`
  per la `MatriceLive`, **e il motivo dell'eventuale salto**.
- dopo il ciclo, una seconda passata sugli **stessi titoli nello stesso ordine** serve i bot
  con la vista trasversale (VISTA e DOPPIO), uscite-poi-aperture per titolo.

Costi, misurati (DuckDB locale, 77 titoli, 910 candele a testa = i `giorni=35` di
`recent_bars`):

| cosa | misura |
|---|---|
| tenere `last` + `df.iloc[-1]` + scalari dei 77 titoli | **2,9 MiB** (picco del blocco 3,8 MiB) |
| tenere invece i `df` **interi** dei 77 titoli (la variante ingenua) | 26,4 MiB |
| la matrice delle formule 77×29 float32 | 8,7 KiB |
| GBM, 77 `predict` da una riga | 27 ms (0,34 ms/titolo) |
| GBM, un `predict` su 77 righe | **2 ms**, e gli stessi numeri (differenza massima 0,00e+00) |
| indicatori + formule, 77 titoli | 9,8 s (127 ms/titolo) — **già pagati** nella passata 1 |
| un giro vero su 77 titoli | **83 s** (`logs/virtuale_tornate.log`, collaudo del 05/12: 22:19:44 → 22:21:07; su 12 titoli, 21 s) |

Cioè: la seconda passata non riscarica niente e il suo calcolo sta sotto i 50 ms contro un
giro da 83 secondi. **In batch è perfino più veloce** di oggi (25 ms risparmiati sui 77
`predict`). La RAM in più è 2,9 MiB.

**Il rischio vero non è nei posti, è nei tre cancelli.** Oggi il ciclo salta un titolo in
tre punti diversi, e due di questi cadono **dopo** le uscite:

| riga | cancello | effetto |
|---|---|---|
| 330-331 | `recent_bars` alza | nessuna uscita, `prezzi[tk]` **non** scritto |
| 332-333 | `bars.empty` | nessuna uscita, `prezzi[tk]` **non** scritto |
| 359-360 | `len(df) < 64` | uscite **sì**, aperture no |
| 363-364 | `last` non finito | uscite **sì**, aperture no |

Chi memorizza nella passata 1 deve registrare **quale** dei quattro casi è, e la passata 2
deve rispettarli nella stessa posizione. Sbagliarne uno sposta un'uscita e cambia la storia.
E `prezzi` deve contenere esattamente gli stessi titoli di oggi, perché va in
`snapshot(prezzi)` ed `equity(prezzi)` (righe 395-397).

**La cosa che manca di più, qui, è una rete di sicurezza.** `prove()`
(`motore_tornate.py:597-619`) prova il registro, il filtro live, il conto e la cache dei
modelli: **non prova `giro`**. Non esiste un solo test del ciclo che è l'unico strumento di
misura condiviso con i quattro bot della `dic26a` già in produzione dal 05/12. Prima di
toccarlo serve un `_prove_giro` deterministico: candele finte in memoria, nessuna rete, e
il confronto **operazione per operazione** fra il ciclo di oggi e quello nuovo su conti in
cartella temporanea. Costa poche ore e trasforma il cambiamento più rischioso dell'elenco
nel più sicuro.

### 1.5 `gbm_rank`: perché là si è potuto e qui no

Tre motivi, tutti nel codice.

1. **`gbm_rank` ha rinunciato alla comparabilità dall'inizio.** In
   `motore_virtuale_gbm_rank.py:136-144` ordina i candidati per convinzione e alterna
   long/short — cioè **riordina**, che è esattamente la cosa che cambia chi prende lo
   slot. Il progetto se l'è già scritto: `motore_tornate.py:33-35` dice che riordinare «è
   il motivo per cui `settori` non è confrontabile con `formule_atr`», e lo stesso avviso
   sta anche nel banco (`banco.py:322-324`: «una griglia diversa cambia anche CHI vince il
   posto»). `gbm_rank` è un conto solo, senza nessun gemello da appaiare: poteva.
2. **Non è nemmeno lo stesso tipo di numero.** Cancello a `len(df) < 30` invece di 64
   (riga 87), e prezzo d'ingresso preso dal `close` del pannello invece di `latest_price`
   (righe 95 e 148). Le sue operazioni non si appaiano con quelle di nessuno.
3. **Il processo nuovo oggi non c'è.** `gbm_rank` è nato a luglio, l'OOM globale è del
   09/10. Un motore costa 240-370 MB (`tornate.py:9-16`), e con sei servizi e ~900 MB
   liberi non entra. **Misurato: il solo `import lightgbm` costa ~+67 MiB** su un processo
   che ha già `numpy + pandas + torch` (215,3 → 282,2 MiB di RSS; con `scipy` già dentro,
   +59 MiB). Il pickle in sé ne costa **+4,6 MiB**, e una seconda copia dello stesso file
   +0,8 MiB. Cioè: nella `dic26b` il pezzo di RAM più grosso non è il modello, è la
   libreria, ed è 14 volte il modello. (Numeri presi sul Mac, arm64: vanno rimisurati sul
   server prima del riavvio, ma l'ordine di grandezza è quello, e `motore_virtuale.py`
   quella libreria la importa già in un altro processo — `motore_tornate` la pagherebbe una
   seconda volta.)

Per contro, `gbmfisso_stop_dic26b` è il METRO e tutto il suo valore è l'appaiamento con
`gbm_fisso`, che gira dentro il ciclo intrecciato di `motore_virtuale.py:138-196`. Quindi:
la strada di `gbm_rank` (riordina, processo a parte) qui è chiusa due volte.

---

## 2. L'elenco dei pezzi mancanti, in ordine di rischio

Il criterio dell'ordine: prima quello che **scrive un numero falso senza farsi notare**,
poi quello che rompe in modo visibile, poi il resto.

### R1 — Un filtro trasversale passa la verifica e dal vivo decide un'altra cosa
`operativo/virtuale/filtri_tornate.py:92-130` (`MatriceLive.forma()` → `(1, 1)`),
`155-186` (`_MatriceFinta.forma()` → `(n, 1)`), `195-246` (`verifica_non_divergenza`).

Il banco valuta una regola su una matrice **giri × 77 titoli** (`matrici.py:103`,
`Matrici.forma()`), dal vivo su **1 × 1**. Una regola che guarda gli altri titoli (una
media, uno z-score, un rango) nel banco dice una cosa e dal vivo un'altra — e la verifica
non lo scopre, perché anche lei sonda con **un** titolo.

Provato con una regola finta tenuta in memoria (nessun file scritto in `regole/`):
`m("rsi") > nanmean(m("rsi"), axis=1)`.

```
banco (200×77):                     50,1% delle celle tengono
verifica, percorso banco a 1 titolo:  0,0%
live, un titolo alla volta:           0,0%
verifica_non_divergenza: i due percorsi sono identici  ->  PASSA
dal vivo la regola decide 0% invece del 50% che il banco ha giudicato  ->  silenzio
```

Questo è letteralmente lo scenario «quattro conti che scrivono numeri falsi»: nessuna
eccezione, nessun log, solo un conto che non misura più la cosa giudicata.
**Dimensione:** piccola (un controllo, ~10 righe). **Cosa rischia di rompere:** niente —
è additivo. La forma più piccola: nella sonda di `verifica_non_divergenza` usare una
matrice a **più di un titolo** e, se il risultato della regola cambia quando cambiano le
colonne degli *altri* titoli, bocciarla come «non eseguibile dal vivo un titolo alla
volta», con lo stesso tono di `verifica_colonne` (riga 283). **Da fare prima** che qualcuno
scriva la prima regola della `dic26b`, non dopo.

### R2 — Un solo riferimento per tutte le famiglie: il confronto sbagliato, presentato come IL numero
Sette posti, tutti con `formule_atr` scritto dentro:

| file:riga | cosa fa |
|---|---|
| `operativo/notifiche_telegram.py:40` | `RIFERIMENTO_TORNATA = "formule_atr"`, costante di modulo |
| `operativo/notifiche_telegram.py:121-128` | costruisce `rif` **una volta** e lo passa a ogni `blocco_tornata` |
| `operativo/resoconti_periodici.py:79-84` | idem: un `rif` solo, già dentro un ciclo `per_tornata` |
| `operativo/virtuale/bot_comandi.py:239-245` | idem nel menù `/tornate` |
| `operativo/virtuale/bot_comandi.py:255-256` | il bottone «confronto con ATR», uno per tutti |
| `operativo/virtuale/bot_comandi.py:300` | `confronto_tornate.testo(NOMI_TORNATE, RIFERIMENTO_TORNATA)`: **tutti** i nomi, **un** riferimento, **una** tabella |
| `operativo/virtuale/confronto_tornate.py:111` e `:160` | `nome_rif="formule_atr"` come default |

Risultato se non si tocca niente: la tabella della `dic26b` chiude con la riga
`ATR (rif)` e il bottone del confronto appaia i bot GBM con `formule_atr`. Non si rompe
nulla, e il numero sembra giusto. In più `_riga_appaiata`
(`telegram_formato.py:672-694`) cerca `leva(n) == "stop"` e, con `leva()` a `None`,
restituisce `None` in silenzio: sparisce **la riga che risponde alla domanda per cui la
tornata esiste**, senza un avviso.
**Dimensione:** media, ma meccanica: il riferimento va spostato dentro il ciclo
`per_tornata` nei tre chiamanti, letto dalla famiglia. **Cosa rischia di rompere:** i
messaggi della `dic26a`, se si cambia il default invece di aggiungere la seconda famiglia —
`RIFERIMENTO_TORNATA` deve restare il ripiego della famiglia `atr`. Nota per i bottoni:
`callback_data` va distinto per famiglia, e il vecchio `tornata:confronto` deve continuare
a rispondere, perché «la tastiera di un messaggio vecchio resta toccabile per sempre»
(`bot_comandi.py:303-306`).

### R3 — Riscrivere `giro` senza nessun test di `giro`
`operativo/virtuale/motore_tornate.py:313-412` (il ciclo), `597-619` (`prove()`, che non
lo prova).

Vedi §1.4. **Dimensione:** media se fatta come seconda passata additiva (il ciclo di oggi
non si tocca), grande se si rifà il ciclo. **Cosa rischia di rompere:** la storia dei
quattro bot della `dic26a`, in silenzio, spostando un'uscita di un titolo. **Da fare
prima:** `_prove_giro` deterministico. Non è gold-plating: è l'unico modo di sapere che la
`dic26a` non è cambiata, e la casella 5 della lavagna («i bot della `dic26a` identici a
prima») oggi non ha nessuno strumento che la possa spuntare.

### R4 — `prova_telegram.py` si rompe appena i quattro nomi entrano nel registro
`operativo/prova_telegram.py:56-57`, `107`, `115-116`, `150-151`, `248`.

`_finta_tornata` cicla su `tf.nomi_di_tornata()` (riga 107, cioè **tutto** il registro) e
indicizza due dizionari con la leva: `CONDIVISE[l]` (riga 116) con
`CONDIVISE = {"stop", "filtro", "cervello", "doppio"}`. Con `leva()` a `None` →
`KeyError: None`; e anche dopo aver aperto `leva()` → `KeyError: 'vista'`, perché `vista`
non c'è. Quindi l'unico collaudo che guarda i messaggi senza mandarli muore, e con lui
spariscono i controlli di larghezza e il conteggio. In più `attesi = len(reali) + 1`
(riga 248) va a `len(reali) + <tornate vive>`, e `nomi_t` (righe 150-151) ha i quattro
nomi della `dic26a` scritti a mano.
**Dimensione:** piccola. **Cosa rischia di rompere:** niente in produzione — ma se non si
sistema **per prima** nasconde R2 e R5. Lo stesso file verifica anche di non aver toccato
nessun conto vero, con un'impronta md5 (righe 77-90, 267-271): è lo strumento giusto per la
casella 5 della lavagna, e va tenuto in piedi.

### R5 — `carica` e `previsione` non sanno leggere un pickle
`operativo/virtuale/motore_tornate.py:133-151` (`carica`, `torch.load` a riga 139 e
`ck["state_dicts"]` a 141), `187-193` (`previsione`, `modello["mu"]` a riga 190).

Misurato: `torch.load` sul pickle alza `RuntimeError: Invalid magic number; corrupt file?`
→ viene preso da `except Exception` in `prepara` (`:223-225`) → il bot finisce fra i
**SALTATI**, con il motivo nel log, e il motore continue con la `dic26a`. `previsione` su
un dizionario senza `mu` alza `KeyError: 'mu'`.
Quindi il guasto è **rumoroso e innocuo**: un bot a metà non gira, e
`notifiche_telegram.carica_conti_extra` (`:82-87`) salta i nomi senza file di stato, perciò
non compare nemmeno un conto fermo a $10.000. Degrada bene. Per questo lo metto qui e non
più in alto, pur essendo obbligatorio.
**Dimensione:** piccola. La forma più piccola: `carica` smista sul suffisso e **mette nel
dizionario un `stima` già pronto** (`heads` per il `.pt`, `model.predict` per il `.pkl`),
più `soglie`/`soglia_5` dallo sweep e `fine_addestramento`/`feed` a `None`; `previsione`
diventa una riga che chiama `modello["stima"](feat_row)`. Così il ramo non entra nel ciclo
caldo e il resto del motore non sa da che file viene il modello — è la stessa scelta già
fatta in `posti.stimatore` (`posti.py:277-287`). **Cosa rischia di rompere:** il percorso
dei `.pt`, se si cambia `previsione` invece di aggiungerci un ramo. Quella funzione la usano
tutti e quattro i bot della `dic26a` a ogni candela.
`OMP_NUM_THREADS=1` è **già** al posto giusto: `motore_tornate.py:75`, prima di
`import torch` a riga 81. Verificato che i due convivono in un processo solo: torch su
`mps` + `predict` di LightGBM su 77 righe, 6,9 ms, nessun SIGSEGV.

### R6 — `leva`, `tornata_di`, `vista`, e le tabelle a 47 caratteri
`operativo/telegram_formato.py:65-66` (`LEVE`, `ORDINE_LEVE`, manca `vista`), `74-78`
(`LEGENDA_LEVE`, descrive il filtro della `dic26a`), `89-92` (`leva`, `pezzi[0] == "atr"`),
`128-143` (`per_tornata`, gruppo `'?'`), `207-213` (`ordina_tornata`), `726` e `873` (la
cella del riferimento, quella che decide la larghezza), `729` (la testa del blocco).

Vedi §1.3 per i numeri. **Dimensione:** piccola, tutta dichiarativa. **Cosa rischia di
rompere:** i messaggi della `dic26a` se si cambia il significato di `etichetta()` invece di
aggiungere; e **tutti i 13 messaggi dell'ora** se un'eccezione risale dal registro — il
commento alle righe 160-164 racconta che è già successo (telefono muto, nessun errore
visibile). Ogni nuovo accesso al registro da questo modulo va protetto come gli altri.

### R7 — Il banco non sa mettere `gbm_fisso` come BASE
`training/decisione/evoluzione/banco.py:529-574` (`giudica_griglia`), `549`
(`s1 = d["soglia"]`), `557` (`posti.simula_posti(d)`), `805-818` (`main`, gli argomenti).

`giudica_griglia` confronta sempre contro `d["P"]` e `d["soglia"]`, che sono la griglia e
la soglia di **`formule_atr`** (`posti.costruisci` carica
`predittore_formule_atr_15m_h2.pt`, `posti.py:87`). Non esiste un argomento `--base`.
Quindi le caselle «la griglia riproduce il conto vero di `gbm_fisso`» e «ognuna misurata
appaiata contro `gbm_fisso` a pari selettività» **oggi non si possono spuntare**: si
misurerebbe la vista contro `formule_atr`.
Il ramo `.pkl` del banco invece **c'è già** e non va rifatto: `posti.py:171`
(`SUFFISSI_MODELLO`), `174-188` (`percorso_modello`), `191-221` (`soglia_al_5`, che legge
`filtro_gbm_15m_h2.json` e controlla contro `soglia_migliore`), `246-274`
(`_stimatore_pkl`, senza normalizzazione e solo sulle righe finite), `277-287`
(`stimatore`). Il file è stato toccato oggi alle 13:27. **La prima casella del compito 0
della lavagna è già fatta.**
La strada più piccola per la base: `giudica_griglia` accetta una `base=(P, soglia)` e la
usa al posto di `d["P"]`/`d["soglia"]`/`simula_posti(d)`, con la `P` del GBM ottenuta dalla
**stessa** `d` via `posti.previsioni` → l'appaiamento resta garantito per costruzione
(`posti.py:297-299`), che è l'unica ragione per cui questo meccanismo esiste. Non lo scrivo
io: `posti.py` e `banco.py` li tocca solo il pezzo del banco.
Collegato: `quaderno_griglia` (`banco.py:788-802`) obbliga `fine_addestramento` e
`potenza` ma **non** la griglia. Ho contato: `quaderno.jsonl` ha **184 voci, nessuna con un
campo `griglia`** — coerente con la lavagna. Aggiungere `griglia` alla lista dei campi
obbligatori è una riga, e senza quella riga la regola «ogni verdetto dice su quale griglia»
resta una buona intenzione.

### R8 — Il cruscotto non vedrà i quattro bot
`operativo/cruscotto/dati_virtuali.py:25-43` (`NOMI`, scritto a mano), `46-56` (`elenco()`,
che filtra per file di stato esistente). Quattro righe da aggiungere, come le quattro della
`dic26a` alle righe 39-42. **Dimensione:** minima. **Cosa rischia di rompere:** niente, è
solo il cruscotto locale.
Per contro `operativo/archivio_giornaliero.py:39-42` scopre i conti con una `glob` sulla
cartella: **non va toccato**, i bot nuovi entrano da soli.

### R9 — Il registro: campi che non ci sono, e un commento che mente
`operativo/virtuale/tornate.py:84-121` (`Bot`), `91-92` («percorso del **.pt** relativo a
`models/`» — da riscrivere: `.pt` o `.pkl`), `208-212` (`modelli_distinti`, che parla di
`.pt`), `215-236` (`verifica`).
Mancano: la famiglia/il riferimento (vedi R2), la legenda corta (vedi R6), e un controllo
in `verifica()` che il suffisso del modello sia uno dei due noti — meglio un errore in riga
1 del log che un bot saltato in silenzio. `CONTI_ESISTENTI` (righe 33-37) non collide con
nessuno dei quattro nomi nuovi: verificato.

### R10 — Due cose minori, da sapere e non da sistemare adesso
- `models/decisione/filtro_gbm_15m_h2.json` **non è in git** (`??` in `git status`):
  esiste su questo Mac e su Hetzner (ci gira `gbm_fisso`), ma su un clone pulito sia
  `esperti.soglia_migliore` che `posti.soglia_al_5` cadrebbero. Vale per `gbm_fisso` da
  mesi, non è un guaio della `dic26b` — ma se la soglia va nel registro, un `SystemExit`
  in meno.
- `motore_virtuale.py:152` chiama `br.latest_price(tk)` **senza** il feed, mentre
  `motore_tornate.py:335` passa `feed`. Il default è `"iex"`
  (`broker_alpaca.py:119`), quindi su Hetzner coincidono e l'appaiamento regge; divergono
  solo in un run locale con `--feed sip`. Da non «sistemare» senza pensarci: toccare quella
  riga cambia i prezzi dei 12 conti in produzione.

---

## 3. Cosa secondo me NON va fatto

**Non riscrivere `giro` per ottenere la vista.** Se la vista serve solo a normalizzare le
formule sulla sezione trasversale (media e deviazione dei 77 titoli nella stessa candela),
c'è una strada che costa **zero** righe nel ciclo: tenere la media/deviazione del giro
**precedente** e applicarla alla riga di questo titolo dentro la passata unica di oggi.
L'ho misurata, sulle candele vere del DB (397 giri con almeno 70 titoli, dal 26/08 al
16/09/2026 — la finestra che il DuckDB locale copre):

| cosa | media | mediana | minimo |
|---|---|---|---|
| correlazione dei 29 z-score, sezione di adesso vs sezione di 15 min prima | 0,565 | 0,952 | −0,183 |
| correlazione di rango fra i due **ordinamenti** dei titoli | **0,995** | 0,998 | 0,480 |
| quanti dei primi 10 titoli coincidono | **96,0%** | — | 40% |

Si legge così: se la vista **ordina** i titoli, la sezione vecchia di 15 minuti dà
praticamente la stessa classifica (rango 0,995, primi dieci al 96%) → la vista si può fare
senza toccare il ciclo. Se invece la vista dà gli z-score **in pasto al modello come
numeri**, no: i valori si muovono (correlazione media 0,565, e in qualche candela cambiano
segno) proprio nelle candele a dispersione alta, che sono quelle che contano. Quindi:
**prima si decide che forma ha la vista, poi si decide se serve la seconda passata.** Fare
il contrario significa pagare R3 (il rischio più alto dell'elenco, sui bot della `dic26a`
che stanno già misurando) per una cosa che forse non serviva. La prova è a carico del pezzo
delle viste, e si fa al banco in un pomeriggio, spostando la sezione di una riga.

**Non mettere la vista in un motore nuovo.** Misurato: ~+67 MiB di sola libreria
(`import lightgbm` sopra `numpy+pandas+torch`), e un motore intero costa 240-370 MB. Sei
servizi, ~900 MB liberi, zero swap, l'OOM del 09/10. In un OOM la vittima la scegli il
kernel e può essere il motore dei conti in produzione.

**Non allungare `ETICHETTE["gbm_fisso"]` dentro la tabella della tornata, e non allungare
le sigle dei bot.** Misurato: con `GBM fisso (rif)` la tabella va a 43 caratteri, con
`GBM METRO`/`GBM FILTRO` a 43. L'informazione «di che famiglia è questa tornata» va nella
prosa della testa del blocco, che non ha tetto di larghezza, non nelle celle.

**Non toccare `soglia_del_bot`.** Provato: funziona così com'è, incluso l'incrocio con la
soglia dichiarata, purché il dizionario del modello porti `soglie` e `soglia_5`. Ogni riga
cambiata là è una riga cambiata sotto i quattro bot della `dic26a`.

**Non fare la seconda passata tenendo i `df` interi.** 26,4 MiB contro 2,9 MiB misurati,
per un dato di cui serve solo l'ultima riga.

**Non lanciare `--collaudo` per «vedere se funziona».** Scrive stati sotto
`operativo/stato/virtuali/` per ogni bot vivo nel registro (`giro` → `salva()` +
`snapshot()`, righe 395-397). Gli stati fantasma del 05/12 sono nati così. Lo strumento
giusto esiste e va esteso, non aggirato: `--prove` (che dirotta `conti.STATO` e
`conti.CSV_DIR` in una cartella temporanea, righe 419-431 e 571-573) e
`prova_telegram.py`, che controlla con un md5 di non aver toccato niente.

---

## 4. Le misure in un posto solo

| cosa | valore | come |
|---|---|---|
| colonne del `.pt` ATR e del `.pkl` GBM | 29 = 29, stesso ordine | confronto diretto dei due file |
| chiavi del pickle | `model, names, horizon, timeframe, target` | `pickle.load` |
| alberi nel pickle | 277 (di 1000 richiesti, `best_iteration_=277`) | `booster_.num_trees()` |
| soglia di `gbm_fisso` | 0,0624 (riga 5%, netto @0,05% = +436, il migliore) | `filtro_gbm_15m_h2.json` |
| `soglia_del_bot` su un pickle grezzo | `KeyError: 'soglie'` (riga 167) | funzione vera, eseguita |
| `previsione` su un pickle | `KeyError: 'mu'` (riga 190) | idem |
| `torch.load` sul `.pkl` | `RuntimeError: Invalid magic number` → bot SALTATO | eseguito |
| `import lightgbm` sopra numpy+pandas+torch | +67 MiB (215,3 → 282,2 MiB RSS) | `ru_maxrss`, Mac arm64 |
| il pickle in RAM | +4,6 MiB (seconda copia +0,8) | idem |
| un `.pt` della famiglia ATR, 5 teste | +1,6 MiB | idem |
| tenere `last`+ultima riga dei 77 titoli | 2,9 MiB (i `df` interi: 26,4 MiB) | `tracemalloc` |
| GBM su 77 righe in blocco vs una alla volta | 2 ms vs 27 ms, numeri identici | misurato |
| indicatori+formule, 77 titoli | 9,8 s (127 ms/titolo) | misurato |
| un giro vero su 77 titoli | 83 s (12 titoli: 21 s) | `logs/virtuale_tornate.log`, 05/12 |
| messaggi orari, nomi fuori dal registro | 17 | `messaggi_orari` eseguita |
| messaggi orari, nomi nel registro | 14 (non 13) | idem |
| tabella della tornata con i nomi tecnici | 47 car (tetto 38) | `tabella()` eseguita |
| tabella con `GBM fisso (rif)` | 43 car; con `GBM (rif)` 37 | idem, numeri di produzione |
| legenda: tetto della descrizione | 31 car con le etichette della `dic26b` | misurato |
| regola trasversale: banco vs live | 50,1% vs 0,0%, e la verifica dice «identici» | regola finta in memoria |
| sezione trasversale ritardata di una candela | rango 0,995 · primi 10 al 96% · z-score 0,565 | 397 giri veri dal DB |
| voci nel quaderno | 184, nessuna con il campo `griglia` | conteggio |
