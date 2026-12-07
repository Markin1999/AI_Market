# `costruzione.md` — il quaderno di bordo del pezzo COSTRUTTORE, `dic26b`

Scritto il 07/12/2026. Un bot costruito, `gbmfisso_stop_dic26b`, con la data di nascita
**non** decisa da me. Nessun deploy, nessun SSH, nessun `--collaudo`, nessuno stato scritto
su disco — dimostrato, non supposto: 412 file sotto `operativo/stato/virtuali/` con md5 e
mtime identici a prima del lavoro.

Ordine di lettura: §1 cos'è il bot, §2 i pezzi di codice uno per uno, §3 come l'ho provato,
§4 cosa ho scelto di non fare, §5 cosa resta a mano prima di un deploy.

---

## 1. Il bot

```
gbmfisso_stop_dic26b   modello  predittore_gbm_15m_h2.pkl   (277 alberi LightGBM)
                       soglia   0,0624  dichiarata, incrociata con lo sweep
                       filtro   nessuno
                       stop     $6,00 VERO · il titolo fermato non si riapre oggi
                       rif.     gbm_fisso   (nelle tabelle: GBM)
                       vita     DA DECIDERE → vivo
```

È il conto-metro, e l'unico bot della tornata: il filtro è stato bocciato al banco (nessuna
delle 1.125 ipotesi esplorate ha passato la conferma), la vista non ha una candidata che sia
una vista, il doppio non ha niente da incrociare. Il perché di ognuna delle tre assenze è
scritto nel registro, sopra la riga del bot, con i numeri che l'hanno deciso: un registro
che dice solo cosa c'è non spiega perché il resto non c'è.

**Nella `nota` c'è una cosa che non sta in nessun altro posto**: il pickle non porta
`fine_addestramento` né `feed` (le sue chiavi sono `model, names, horizon, timeframe,
target` e basta), quindi la data 26/07/2026 e il feed SIP esistono solo lì. Senza quella
data ogni misura fatta sul 2026 su questo modello sarebbe carta straccia e nessuno potrebbe
accorgersene. `descrivi()` nel log scrive onestamente «non dichiarata / non dichiarato».

**`nato_il = "2099-01-01"` (`NASCITA_DA_DECIDERE`), `verdetto_il = None`,
`da_confermare = True`.** Una data nel futuro è il modo di dichiarare un bot deciso ma non
avviato: `vivi()` lo lascia fuori dal giro, quindi non esiste nessun file di stato, nessun
CSV, nessun messaggio, e il motore urla `⚠️ DA CONFERMARE` a ogni avvio. Le due date entrano
insieme, quando Marco le scrive.

---

## 2. I pezzi, uno per uno

### 2.1 `prova_telegram.py` — rimesso in piedi per primo

Era il pezzo da fare per primo e l'ho fatto per primo, perché è l'unico strumento che può
*dimostrare* la casella «i 12 conti di produzione e i quattro bot `dic26a` sono identici a
prima» invece di affermarla.

Si rompeva in quattro punti appena i nomi nuovi entravano nel registro:

| era | ora |
|---|---|
| `CONDIVISE[l]` → `KeyError: None`, poi `KeyError` sulla leva sconosciuta | `CONDIVISE.get(l, CONDIVISE_ALTRE)`, ripiego dichiarato |
| `rif = ContoVirtuale(nt.RIFERIMENTO_TORNATA)`, un riferimento finto per tutti | un riferimento finto **per famiglia**, letto dal registro bot per bot |
| `nomi_t = [...]` quattro nomi `dic26a` scritti a mano | i gruppi dal registro, con l'etichetta corta di ciascuna famiglia |
| `attesi = len(reali) + 1` | `len(reali) + len(gruppi famiglia+tornata vivi)`, contati dal **registro** |

Il conteggio resta ricavato dal registro e **non** da `separa_tornate`/`per_tornata`: se
usasse le stesse funzioni che sta provando, un raggruppamento sbagliato tornerebbe «atteso»
quanto il risultato. È la ragione per cui quella riga era scritta a mano, e l'ho rispettata
cambiando la fonte, non il principio.

Tre cose in più che la prova ora misura e prima no:

- **la legenda ha un tetto suo**: la prima colonna è l'etichetta della leva (`CERVELLO`, 8
  caratteri), quindi la descrizione sta in 29. Non era mai stata misurata.
- **i bottoni di confronto**: devono essere tanti quante le famiglie, e ognuno col suo
  riferimento nel `callback_data`. Con un bottone solo due famiglie si contenderebbero lo
  stesso tocco.
- **il bottone VECCHIO** (`tornata:confronto` senza coda), perché «la tastiera di un
  messaggio vecchio resta toccabile per sempre».

E `_bot_tutti_vivi()`: per la durata della finzione i bot con `nato_il` nel futuro vengono
portati al primo giorno finto. Senza questo, il gruppo `dic26b` resterebbe fuori da
`tornate_vive` e il conteggio dei messaggi non verrebbe **mai** provato per quel gruppo —
la prova direbbe «quanti messaggi arrivano mentre il bot aspetta una data», che non è la
domanda.

### 2.2 Il ramo `.pkl` nel motore

`ModelliCondivisi.carica` smista sul suffisso e mette nel dizionario una **`stima` già
pronta**; `previsione` è diventata una riga sola, `modello["stima"](feat_row)`. Il ramo non
entra nel ciclo caldo e il resto del motore non sa da che file viene il modello — la stessa
scelta già fatta nel banco (`posti.stimatore`).

Scritta così e non con un `if` dentro `previsione` per una ragione precisa: quella funzione
la chiamano tutti e quattro i bot della `dic26a` a ogni candela, e un ramo in più sul loro
percorso è una riga cambiata sotto conti che stanno già misurando. **Verificato che il
percorso `.pt` è bit-esatto**: su righe casuali, `previsione(modello_pt, r)` dà esattamente
lo stesso `float` della funzione di prima (uguaglianza `==`, non «circa»).

Il pickle: `pickle.load(f)["model"]`, `["names"]` = 29 colonne, **nessuna normalizzazione**.
Non è una dimenticanza e l'ho scritto nel codice: un albero taglia su soglie dei valori
grezzi, quindi è invariante alla scala, e il pickle non porta nessun mu/sd da applicare. È
quello che fa il motore vero di `gbm_fisso` (`esperti.py`: `predict(last[None])`) — e
infatti la previsione del nuovo ramo è **identica** a quella del percorso di produzione,
verificata su righe casuali.

**La soglia.** Non ho toccato `soglia_del_bot`, come da istruzioni. Le basta trovare
`soglie` e `soglia_5` nel dizionario, e il ramo `.pkl` glieli mette, letti dallo sweep:

```
soglie   = {"20.0": 0.0191, "10.0": 0.0376, "5.0": 0.0624, "2.0": 0.1136, "1.0": 0.169}
soglia_5 = 0.0624
```

Diff su `soglia_del_bot`: **zero righe**. L'incrocio con la soglia dichiarata nel registro
funziona da sé e torna `0,0624`.

**Il JSON che non è in git.** `_soglie_dallo_sweep` alza un `FileNotFoundError` che nomina il
file, dice che un modello ad alberi non porta nessuna soglia dentro di sé, dice da quale
script nasce lo sweep e **avvisa che quel file non è in git**. `prepara()` lo prende nel suo
`except`, il bot finisce fra i SALTATI col motivo nel log, e gli altri quattro girano. È
provato: vedi §3.

### 2.3 Il riferimento, da sette posti a uno

Questa è la parte che poteva scrivere un numero falso senza farsi notare, ed è quella su cui
ho speso più attenzione. Il riferimento ora **si dichiara nel registro**, accanto al bot:

```python
FAMIGLIE = {
    "atr":      {"riferimento": "formule_atr", "corta": "ATR"},
    "gbmfisso": {"riferimento": "gbm_fisso",   "corta": "GBM"},
}
```

più `famiglie()`, `famiglia(nome)`, `riferimento_di(nome)`, `riferimenti()`. I posti che
prima avevano `formule_atr` scritto dentro ora lo leggono da lì, **dentro** il ciclo per
gruppo invece di una volta per tutti:

| posto | cos'è cambiato |
|---|---|
| `notifiche_telegram.py:40` | `RIFERIMENTO_TORNATA` resta, come **ripiego** della famiglia `atr`, con scritto perché |
| `notifiche_telegram.py:121-128` | nuova `riferimento_per(nomi, conti)`, chiamata dentro il ciclo |
| `resoconti_periodici.py:79-84` | il `rif` è passato dentro il ciclo `per_tornata` |
| `bot_comandi.py:239-245` | `_riferimento_di(nomi)`, un riferimento per gruppo |
| `bot_comandi.py:255-256` | un bottone di confronto **per famiglia**, con il riferimento nel `callback_data` |
| `bot_comandi.py:300` | `gestisci_tocco` legge il riferimento dal `callback_data` |
| `confronto_tornate.py:111,160` | il default è `None` = «chiedi al registro»; con più famiglie, **un blocco per riferimento** |
| `telegram_formato.py:1124` | **l'ottavo posto, che non era nell'elenco**: il riepilogo di un bot diceva «METRO = ATR con lo stop vero» a chiunque |

Quell'ottavo l'ho trovato guardando l'output della prova, non leggendo il codice: è il
motivo per cui `prova_telegram.py` andava rimesso in piedi *prima*.

Due cose sulla compatibilità, entrambe provate:

- il bottone vecchio `tornata:confronto` **senza** coda continua a rispondere, e risponde
  meglio di prima (un blocco per riferimento invece di tutti appaiati col primo);
- il nome del riferimento arriva da fuori e finisce in un percorso di file, quindi si accetta
  **solo** se il registro lo dichiara. `tornata:confronto:../../etc/passwd` e
  `tornata:confronto:inventato` cadono nel ripiego, non aprono niente.

### 2.4 Telegram

`leva()` passa da `pezzi[0] == "atr"` a `pezzi[0] in _famiglie()`, con ripiego su `{"atr"}`
se il registro non risponde — lo stesso trattamento di `_data` e `_registro`, e per lo
stesso motivo: `leva()` sta in quasi ogni riga di quel modulo, e un'eccezione lì spegne
**tutti** i messaggi dell'ora, comprese le 12 schede che del registro non sanno nulla.

**Un blocco per famiglia.** `per_tornata` raggruppa per `(famiglia, tornata)` e non per
tornata sola. Due motivi, non uno: due famiglie hanno due riferimenti e la riga `(rif)` ne
può portare uno solo; e le etichette dei bot sono le leve, quindi due famiglie nella stessa
tabella darebbero due righe `FILTRO`. In due messaggi `FILTRO` non è ambiguo, ed è per
questo che **non ho allungato le etichette dei bot**.

**La famiglia in prosa, non in tabella.** `🧪 TORNATA dic26b · su GBM fisso — giorno 1`: la
testa del blocco è fuori dal `<pre>` e non ha tetto. Dentro, la riga del riferimento usa una
**nuova `etichetta_riferimento()`** che legge la sigla corta dal registro — `GBM (rif)`, 37
caratteri, non `GBM fisso (rif)`, che porterebbe la tabella a 43 contro i 38 leggibili. Il
tetto di 4 caratteri è controllato da `verifica()` nel registro, così una famiglia futura con
una sigla troppo lunga cade all'avvio del motore e non sul telefono.

**La legenda.** `LEGENDA_LEVE["filtro"]` diceva `"solo con lo stocastico alto"`, cioè lo
`stoch_alto` della `dic26a`: appena un'altra tornata usa un altro filtro quella riga è una
bugia stampata nel modulo di impaginazione — esattamente ciò che il commento due righe sopra
vieta per le date. Ora la descrizione vera sta nel campo `legenda` del `Bot`, nel registro
dove il bot è dichiarato, e `LEGENDA_LEVE` è solo il ripiego generico per un bot che il
registro non conosce più (una tornata chiusa, una tastiera vecchia). Le quattro righe di
ripiego sono state riscritte per essere vere per **qualunque** tornata, e stanno nei 29
caratteri che la prima colonna lascia.

**`vista` NON è stata aggiunta a `LEVE`**, e ho scritto nel codice perché: una voce in più
non fa nascere niente (il test è `pezzi[1] in LEVE`) ma mette in `ORDINE_LEVE` una posizione
per un bot che non esiste e in `LEGENDA_LEVE` la descrizione di una leva mai provata. La riga
si aggiunge quando si aggiunge il bot.

**I messaggi orari.** La formula è «un conto di produzione a testa + un gruppo
famiglia+tornata vivo». Misurati, con il registro vero:

| quando | gruppi vivi | messaggi |
|---|---|---|
| oggi (`dic26b` con `nato_il` nel futuro) | 1 | **13** = 12 + 1 |
| il giorno in cui Marco scrive la data | 2 | **14** = 12 + 2 |

13 non è «sbagliato»: è il numero di oggi, perché il bot aspetta una data. 14 è il numero del
giorno dopo. 17 resta il caso «me li sono dimenticati nel registro» e non può più accadere
per questo bot, che nel registro c'è.

### 2.5 Il cruscotto

Una riga in `dati_virtuali.NOMI`. `archivio_giornaliero.py` scopre i conti con una `glob` e
non va toccato; `bot_comandi.TUTTI_I_MODELLI` legge i nomi dal registro, quindi
`/gbmfisso_stop_dic26b` risponde da sé.

---

## 3. Come l'ho provato

**Mai con `--collaudo`.** Quello scrive uno stato per ogni bot vivo (`salva()` +
`snapshot()` in fondo al giro), ed è così che il 05/12 sono nati gli stati fantasma. Gli
strumenti sono stati `--prove` e `prova_telegram.py`.

### Le prove del motore: da 45 a 78

```
45 → 78 prove, tutte passate
```

Tre blocchi nuovi:

**`_prove_giro` — il buco più grande chiuso.** `giro` è lo strumento di misura dei quattro
bot `dic26a` già vivi e non aveva **nessun** test: `prove()` provava registro, filtro, conto
e cache dei modelli, cioè tutto tranne il ciclo. Ora c'è una prova deterministica su candele
sintetiche (`_candele_finte`: 300 candele → 101 righe dopo il `dropna`, sopra le 64 del
cancello, 30 ms a titolo) e conti in cartella temporanea, con sei titoli costruiti uno per
caso:

| titolo | cosa prova |
|---|---|
| `NORM` | apre LONG (previsione sopra soglia, positiva) |
| `GIU` | apre SHORT (previsione sopra soglia, negativa) |
| `SOTTO` | previsione 0,1 contro soglia 0,5 → non apre |
| `CORTO` | 200 candele → 1 riga dopo il `dropna`: uscite sì, aperture no |
| `VUOTO` | `bars.empty` → salta tutto, **non** entra in `prezzi` |
| `ROTTO` | `recent_bars` alza → salta tutto, **non** entra in `prezzi` |

E quattro bot: due che condividono una rete finta (uno con un filtro che non tiene mai), uno
con alberi finti, e **uno a un solo slot** con una posizione vecchia su `NORM`. Quest'ultimo
è il pezzo che prova la cosa che conta davvero sul ciclo: l'uscita a tempo viene prima delle
aperture, quindi lo slot liberato è disponibile **nello stesso giro e sullo stesso titolo**.
Con 10 slot quella proprietà non si vede.

In più: `giro` ora **ritorna** il dizionario `prezzi` (prima ritornava `None`, nessun
chiamante lo guardava). È additivo e serve alla prova per controllare che i titoli saltati
prima delle uscite non ci finiscano dentro — `prezzi` va in `snapshot()` ed `equity()`,
quindi un titolo di troppo o di meno sposta l'equity di ogni conto.

**`_prove_modello_pkl`** — 29 colonne, nessun mu/sd, le soglie dallo sweep, `soglia_5 =
0,0624`, `soglia_del_bot` che torna `0,0624`, `fine_addestramento`/`feed` a `None`, **277
alberi** (non mille), e `previsione` identica a `predict`. Più due prove che valgono quanto
le altre:
- col `nato_il` arrivato (si finge il 02/01/2099) il bot **si prepara per intero** — modello,
  soglia, conto — e non finisce fra i SALTATI;
- con lo sweep delle soglie assente (si finge l'assenza, non si sposta un file di
  produzione) il bot **è SALTATO con il nome del file nel motivo** e gli altri quattro
  girano comunque.

**L'impronta dello stato attorno a tutte le prove.** `prove()` fa l'md5 di ogni file sotto
`operativo/stato/virtuali/` prima del primo blocco e lo riconfronta dopo l'ultimo, e lo
riporta come una prova fra le altre: `✅ operativo/stato/virtuali/ identico a prima delle
prove (412 file)`. Non è gold-plating: `conti.STATO` e `conti.CSV_DIR` sono **due** variabili
e dirottare solo la prima lascia i CSV finti nella cartella vera — è già successo, e gli
stati fantasma del 05/12 sono nati così.

### Le prove dei messaggi: da 22 a 30 messaggi, tutti entro 38 caratteri

Il diff dell'output di `prova_telegram.py` prima e dopo, sulla `dic26a`, è **una riga sola**:

```
- 🧪 <b>TORNATA dic26a</b> — giorno 3 di 32
+ 🧪 <b>TORNATA dic26a</b> · su ATR — giorno 3 di 32
```

Tutto il resto dei messaggi `dic26a` — tabelle, saldi, legenda, riga appaiata, coda, bottoni
`METRO/FILTRO/CERVELLO/DOPPIO`, `ATR (rif)`, larghezze — è **carattere per carattere quello
di prima**. Il resto del diff è solo aggiunta: il blocco `dic26b`, il suo bottone, il suo
confronto, il suo riepilogo.

Le larghezze, coi numeri di produzione (saldo a cinque cifre, 10.480 operazioni, 120 stop):

```
dic26a (ATR): 34 / 37 / 36 car   ·  legenda 36 car
dic26b (GBM): 34 / 37 / 36 car   ·  legenda 24 car
```

### Lo stato su disco

```
412 file sotto operativo/stato/virtuali/ : md5 e mtime IDENTICI
nessun file nuovo che contenga "dic26"
```

Preso prima di scrivere una riga di codice e riconfrontato alla fine, fuori dagli script che
lo verificano da sé. Nessun `--collaudo` è mai stato lanciato.

### Cosa NON ho toccato

`filtri_tornate.py` (del pezzo BANCO, sistemato oggi alle 13:52), `posti.py` e `banco.py`
(del pezzo BANCO, in lavorazione: 14:00 e 14:01), `conti.py`, `motore_virtuale.py`,
`esperti.py`, `archivio_giornaliero.py`. Gli mtime lo confermano: tutti precedenti alla mia
prima scrittura.

---

## 4. Cosa ho scelto di non fare

**Non ho toccato `soglia_del_bot`.** Diff zero righe. Resta una cosa cosmetica che ho
*deliberatamente* lasciato: il messaggio d'allarme dice «il .pt è cambiato?» anche quando il
modello è un pickle. Cambiare quella stringa è rischio nullo ma è comunque una riga cambiata
sotto i quattro bot `dic26a`, e le istruzioni erano di non toccare quella funzione. Chi la
tocca per altro motivo la aggiusti allora.

**Non ho riscritto `giro`, e non ho fatto il giro a due passate.** Non serve a nessun bot di
questa tornata: il metro guarda un titolo alla volta esattamente come i quattro `dic26a`, e
la seconda passata esiste solo per una vista trasversale che non nasce. Il pezzo viste ha
anche misurato che la candidata col pre-vaglio migliore non tocca il motore affatto. Pagare
il rischio più alto dell'elenco per una cosa che forse non servirà mai sarebbe stato il
contrario del lavoro.

**Non ho fatto il `predict` in blocco sui 77 titoli.** Costerebbe 2 ms invece di 27, ma
vorrebbe dire riscrivere il ciclo: 25 ms risparmiati su un giro da 83 secondi non pagano il
rischio di spostare un'uscita ai bot già vivi. Scritto nel codice, così nessuno lo «ottimizza»
senza sapere il conto.

**Non ho aggiunto `vista` (né altre leve) a `LEVE`/`ORDINE_LEVE`/`LEGENDA_LEVE`.** Vedi §2.4.

**Non ho allungato le etichette dei bot né `ETICHETTE["gbm_fisso"]`.** La famiglia va nella
prosa. Misurato: `GBM METRO` porta la tabella a 43 caratteri come `GBM fisso (rif)`.

**Non ho scritto `nato_il` né `verdetto_il`.** Non sono mie da decidere.

**Non ho toccato `motore_virtuale.py:152`** (`latest_price` senza feed): coincide con
`motore_tornate` su Hetzner, dove il default è `iex`, e cambiarlo sposterebbe i prezzi dei 12
conti in produzione.

**Non ho cambiato `RIFERIMENTO_TORNATA` in `notifiche_telegram.py`.** È rimasto
`formule_atr`, come **ripiego** della famiglia storica: se il registro non risponde, i
messaggi di quella famiglia restano esattamente quelli di prima. Cambiarlo in `gbm_fisso`
avrebbe spostato in silenzio il riferimento della `dic26a`.

**Non ho aggiunto `filtro_gbm_15m_h2.json` a git.** Non è mio da decidere (è un file di
modello in una cartella con un `.gitignore` che non ho letto come un mandato), ed è un
problema che `gbm_fisso` ha da mesi, non della `dic26b`. Il codice ora degrada in modo
chiaro se manca; resta in §5.

---

## 5. Cosa resta a mano prima di un deploy

1. **Scrivere `nato_il` e `verdetto_il`** in `tornate.py` (oggi `NASCITA_DA_DECIDERE` =
   `"2099-01-01"` e `None`) e togliere `da_confermare=True`. Finché la data è nel futuro il
   bot non gira e non scrive niente: è sicuro lasciarlo così quanto si vuole.
2. **Il collaudo lo fa chi non ha costruito**, a mercato chiuso. Gli strumenti sono
   `--prove` e `prova_telegram.py`; `--collaudo` scrive stati e va evitato anche a loro.
3. **Copiare `models/decisione/filtro_gbm_15m_h2.json` sul server** se non c'è già (su
   Hetzner c'è, perché `gbm_fisso` ci gira), oppure metterlo in git. Senza quel file il bot
   parte SALTATO — in modo chiaro, ma parte SALTATO.
4. **Riavviare il solo `motore_tornate`** su Hetzner. Il primo pickle caricato costa ~+67 MiB
   di `import lightgbm` (misurato sul Mac, arm64) oltre ai 4,6 MiB del modello: va
   **rimisurato sul server** prima del riavvio, perché `motore_virtuale.py` quella libreria
   la importa già in un altro processo e questo la pagherebbe una seconda volta, con ~900 MB
   liberi e zero swap.
5. **Il primo messaggio orario dopo il riavvio diventa 14** (12 conti + 2 gruppi). Se ne
   arrivano 17, i bot non sono nel registro; se 13, la data di nascita è ancora nel futuro.
6. Il quaderno dei verdetti (`quaderno.jsonl`) non l'ho toccato: non ho misurato nulla di
   nuovo, ho costruito. Il verdetto di questo bot lo scriverà il mese che passerà.
