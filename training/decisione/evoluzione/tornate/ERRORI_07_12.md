# I difetti visti il 07/12/2026 — lista per decidere

Scritto dal pezzo CENSORE. **Nessun difetto qui è stato corretto da me**: questo file serve
a Marco per scegliere stasera cos'altro vale la pena chiudere.

**L'ordine è la parte utile.** Gli aperti stanno in ordine di *quanto costa lasciarli
aperti*, non di scoperta. Il criterio: prima quello che **scrive un numero falso senza
farsi notare**, poi quello che distrugge un dato vero, poi quello che rompe in modo
visibile, poi il resto. Per ognuno: cos'è, dove, come è stato trovato, cosa costa chiudere.

Tre voci sono mie (non erano nella lista di partenza) e le ho messe in alto perché per il
criterio qui sopra stanno in alto: **A1**, **A2**, **A4**. Dico dove le ho spostate e perché.

---

## APERTI — in ordine di costo

### A1. La cache della griglia non controlla di essere fresca · **CHIUSO il 07/12/2026, 23:50**
`training/decisione/autopsia/posti.py:155-160` (`carica`), cache ~100 MB in `$TMPDIR`
(`posti.py:53`).

`carica()` apre il pickle se **esiste** e lo restituisce: nessun confronto con la data del
DB d'esame, nessuna riga di log sulla finestra che contiene. Il DB è stato riesteso al 04/12
il 05/12 e il pezzo BANCO ha ricostruito la cache **a mano** il 07/12 (`banco.md` §7).
Chi domani lancia `banco.py` senza saperlo giudica su una finestra più corta e **ogni numero
sembra giusto**: nessuna eccezione, nessun avviso. Tutti i verdetti di oggi dipendono da un
gesto manuale non verificabile a posteriori.

Trovato da me leggendo `posti.carica` dopo l'avvertenza in `banco.md` §7.
**Perché primo:** è l'unico difetto aperto della classe «numero falso silenzioso» che non
ha nessuna rete, nemmeno in prosa, e sta sotto *tutte* le misure della tornata.
**Costo per chiuderlo:** ~5 righe — salvare in `costruisci` l'ultima data del DB (o l'mtime)
e, in `carica`, rifare o alzare un errore se non combacia. File del pezzo BANCO.

**CHIUSO così**, su richiesta di Marco prima del push (`posti.py` md5
`675f12ff65a80f597fa2da4077000f3f` → `e3e48cc48d752ae473fa0d9671b95472`):

- `impronta_db(anno)` legge dal DB la finestra che contiene **adesso** (ultima candela e
  numero di righe). L'mtime è stato scartato di proposito: cambia anche per una scrittura
  che non aggiunge candele, e non dice fin dove si arriva.
- `costruisci` scrive quell'impronta dentro la griglia (`dato["impronta_db"]`), e la riga di
  log del salvataggio ora dice fino a che giorno arriva.
- `carica` non restituisce più il pickle a scatola chiusa: passa da `fresca(d, anno, cache)`,
  che **logga la finestra su cui si sta giudicando** e, se non combacia, rifà la griglia.
- Due livelli, perché una cache scritta prima di oggi non ha l'impronta e non deve costringere
  a rifare il lavoro per niente: impronta esatta se c'è, altrimenti l'ultimo giorno di borsa
  che la cache contiene davvero contro l'ultima candela del DB. Il secondo livello può chiedere
  un rifacimento di troppo, ma al massimo **una volta**: il rifacimento scrive l'impronta.
- Se il DB non è leggibile la cache si **tiene** e si dice a che finestra si giudica: alzare
  qui fermerebbe un banco per un motivo che non c'entra col verdetto.
- `finestra_db(anno)` è il posto unico da cui `costruisci`, `previsioni` e `impronta_db`
  prendono DB e filtro di date. Prima la stessa scelta era scritta in due punti (righe 76 e
  412): se divergevano, la cache si dichiarava fresca contro un DB che non era il suo.

Verificato: cache 2026 vera (233 giorni fino al 04/12) e cache 2025 (262 giorni fino al
31/12) **accettate in 0,1 s senza rifare niente**; finestra più corta → rifà; impronta con
una riga in meno → rifà; DB inesistente → tiene la cache e lo scrive. `collaudo.py`
**PASSATO** per intero, compresa la prova «la cache della griglia non è stata riscritta».

### A2. `--collaudo` scrive ancora sugli stati veri, e a prezzi SIP · **lo alzo di posizione**
`operativo/virtuale/motore_tornate.py:1057` (il flag), `1080-1083` (`giro(pronti, tickers,
"sip", live=False, archivia=False)` sugli stati reali). Il dirottamento in cartella
temporanea esiste **solo** in `--prove` (`motore_tornate.py:540-549`).

`giro` chiude con `salva()` + `snapshot()`: un `--collaudo` scrive uno stato per **ogni bot
vivo** nel registro. È così che sono nati gli stati fantasma del 05/12. Due dettagli che
peggiorano il conto: il feed è **`"sip"` scritto a mano** e ignora `--feed` (default `iex`),
quindi quello stato nasce da prezzi che i conti non vedono; e l'unica protezione oggi è
**prosa** in tre documenti (`codice.md` §3, `costruzione.md` §3, `LAVAGNA_dic26b`).

Trovato da me: i tre documenti vietano il comando, nessuno lo disarma.
**Perché così in alto:** non sbaglia un verdetto, danneggia la **misura in corso** di 12
conti di produzione e dei quattro bot `dic26a`, e il danno è già avvenuto una volta.
**Costo per chiuderlo:** ~6 righe — dirottare `conti.STATO` **e** `conti.CSV_DIR` come fa
`--prove` (sono due variabili: dirottarne una sola è il bug del 05/12), oppure rifiutare il
comando se esiste un bot vivo senza un `--forza` esplicito.

### A3. Il cancello sulla data di scelta esiste solo nel percorso a griglie
`training/decisione/evoluzione/banco.py:274-315` (`verdetto`, giudica **sempre** `sco26` e
`con26`) contro `655-756` (`verdetto_griglia`, che butta i periodi coperti da
`fine_addestramento`).

Un **filtro** scelto guardando `sco26` viene giudicato su `sco26`. È il difetto che
stamattina avrebbe ribaltato una bocciatura in un **t +4,25** (`-dist_vwap`, salvata solo
perché il percorso a griglie ha quel cancello e il collaudo 9 lo inchioda). Oggi è tenuto
**a mano**: protocollo in `giudica.md` §3 (la data di scelta è vincolante, il giudizio
scritto accanto a quello meccanico) più un'annotazione nel quaderno.

Trovato dal pezzo GIUDICA scrivendo il protocollo, confermato da me sulla firma di `verdetto`.
**Costo per chiuderlo:** poche righe, **ma** cambia `verdetto`, la cui impronta md5
(`be3f582d7bb577beb5b3b2bc83c74f7e`) è la prova che nessuno ha spostato l'asta durante il
giro. Quindi: **fra due giri, non dentro uno**. Rinviato di proposito, non per pigrizia.

### A4. `soglia_migliore` prende il netto migliore, non la riga al 5% · **NUOVO**
`operativo/virtuale/esperti.py:62-69`: `max(sweep, key=netti["0.05%"])`.

Oggi per `gbm_fisso` vince la riga al 5% e la soglia è 0,0624 — **per coincidenza**. Se
qualcuno rifà lo sweep e vince la riga al 10%, un **conto di produzione cambia soglia da
solo**, cioè cambia selettività e numero di operazioni, senza che niente lo dica.
`posti.soglia_al_5` (`posti.py:191-221`) ha già l'incrocio e oggi tace perché i due numeri
coincidono; il registro delle tornate ha già la cura giusta (soglia dichiarata esplicita,
`tornate.py:44`), i 12 conti no.

Trovato dal pezzo CODICE (§1.2), verificato da me nel file.
**Perché qui:** è l'unico difetto aperto che può cambiare il comportamento di un conto di
produzione **senza una riga di codice nuova**.
**Costo per chiuderlo:** una riga per conto — dichiarare la soglia (o la chiave) invece di
lasciarla dedurre; oppure far urlare `soglia_migliore` quando la riga vincente non è quella
attesa.

### A5. Una regola trasversale si misura al banco e dal vivo non si sa eseguire
`operativo/virtuale/filtri_tornate.py:98-137` (`MatriceLive`, `forma()` → `(1, 1)`) contro
`training/decisione/evoluzione/matrici.py:103` (`forma()` → giri × 77).

Il banco accetta e giudica una regola che confronta i 77 titoli nella stessa candela
(provato dal pezzo GIUDICA con una regola usa-e-getta, §2); dal vivo `filtri_tornate` la
valuta **una riga per volta**. Da oggi il guasto è **rumoroso** — `verifica_non_divergenza`
la rifiuta all'avvio del motore (vedi C1) — quindi non scrive numeri falsi. Ma **tutti e tre
i candidati in gara stasera sono trasversali** (`cerca.md` §4): se GIUDICA ne promuove uno,
il verdetto è «promossa al banco, non deployabile», e il giro si chiude senza bot.

Trovato dal pezzo CODICE (R1) e ridichiarato da CERCA (§0) e GIUDICA (§2).
**Costo per chiuderlo:** piccolo e additivo, **non** il giro a due passate: i tre candidati
chiedono **medie dei 77**, cioè *un float per giro*. Si calcola nella passata di oggi e si
usa al giro dopo (correlazione di rango della sezione ritardata **0,995**, misura del pezzo
CODICE). Serve che `MatriceLive` porti il float e che `_MatriceFinta` lo porti nella verifica.

### A6. CERCA ordina i candidati con un numero che non è il criterio
`giudica.md` §4, contro `cerca.md` §4.

CERCA ha ordinato i tre candidati sulla **t appaiata contro il base**; l'asta chiede «meglio
dei **tagli casuali della stessa dimensione**». Con l'edge a ~0 e un base negativo le due
cose divergono di centinaia di dollari: su `mercato_mosso` il +2,26 esplorativo e il +2,10
del banco **combaciano** e il verdetto è comunque negativo, perché dei +1.022$ apparenti il
**54% è «ho fatto meno operazioni»** (mediana dei tagli casuali −167$ contro un base di
−723,53$). Gli altri due candidati sono ordinati con lo stesso numero.

Trovato dal pezzo GIUDICA misurando la calibrazione dei tagli casuali.
**Costo per chiuderlo: zero.** La mediana dei tagli casuali su questa griglia è già
misurata (`sco26`: −167$ al 51% dei segnali bloccati, −227$ al 52%, −64$ al 61,5%): chi
propone la sottrae prima di credere a un numero.

### A7. `verdetto_griglia` non distingue «non lo so» da «si sgonfia»
`training/decisione/evoluzione/banco.py:655-756`: il cancello della potenza scatta prima e
scrive `non_misurabile` in entrambi i casi (e lo scrive anche sotto le 500 operazioni).

Su `-dist_vwap` il verdetto meccanico è `non_misurabile` mentre la risposta vera è «non
regge»: il giudizio è stato scritto **a mano** accanto
(`giudizio:vista_dist_vwap_non_regge`, `bocciata`). Chi legge il solo quaderno fra tre mesi
vede un giudizio sospeso dove c'era un crollo.

Trovato dal pezzo BANCO (§5.2) e ridichiarato da GIUDICA (§3).
**Costo per chiuderlo:** un cancello in più; stessa trappola di A3 — cambia una funzione
impronta, quindi **fra due giri**.

### A8. Il quaderno non obbliga nessun campo di griglia
`training/decisione/evoluzione/banco.py:839` (`quaderno_griglia` obbliga
`fine_addestramento` e `potenza`, non `misurato_su` né `griglia`).

È il residuo del difetto 4 della lista di partenza: la riga 189 è sanata, il meccanismo
automatico c'è (`banco.main()` scrive `misurato_su`) e `quaderno.senza("misurato_su")`
torna vuoto — ma **niente vieta** a una voce scritta a mano di nascere senza il campo. È
già successo una volta oggi, alle 13:47.

**Costo per chiuderlo:** una riga nella lista dei campi obbligatori. Senza, «ogni verdetto
dice su quale griglia» resta una buona intenzione difesa dalla disciplina.

### A9. La soglia e la data di `gbm_fisso` vivono in un campo di prosa
`operativo/virtuale/tornate.py:84-92`: il pickle ha solo
`model, names, horizon, timeframe, target` — **niente `fine_addestramento`, niente `feed`**.
La data 26/07/2026 e il feed SIP esistono in **una sola copia**, la `nota` del bot nel
registro.

Se quella prosa si perde o viene riscritta, ogni misura fatta sul 2026 con questo modello
diventa non verificabile e **nessuno può accorgersene** — esattamente il buco che la regola
delle tornate esiste per evitare. `descrivi()` scrive onestamente «non dichiarata».

Trovato dal pezzo CODICE (§1.1) e ridichiarato dal COSTRUTTORE (§1).
**Costo per chiuderlo:** un JSON affiancato al pickle, oppure riscrivere il pickle con due
chiavi in più — ma è il modello di un conto di produzione, quindi la via del file a fianco
costa meno rischio.

### A10. `models/decisione/filtro_gbm_15m_h2.json` non è in git · **il più economico della lista**
Verificato: è `??` in `git status` e **non è coperto da `.gitignore`**
(`git check-ignore` non lo nomina; `models/decisione/` ha già 8 file tracciati, 7 dei quali
sono proprio soglie `filtro_*.json`). Non è una scelta: non è mai stato aggiunto.

Su un clone pulito cadono sia `esperti.soglia_migliore` sia `posti.soglia_al_5`. Su questo
Mac e su Hetzner il file c'è, quindi il rischio oggi è basso e tutto nel ripristino.
Contesto che ho verificato e che allarga il quadro: **anche tutto lo stack delle tornate è
fuori da git** (`operativo/virtuale/tornate.py`, `motore_tornate.py`, `filtri_tornate.py`,
`telegram_formato.py`, `notifiche_telegram.py`, `prova_telegram.py` e l'intera
`training/decisione/evoluzione/` sono `??`). Il posto dove si chiude è il commit di stasera.

**Costo per chiuderlo:** `git add`. Il codice ora degrada in modo chiaro se manca (il bot
finisce fra i SALTATI col nome del file nel motivo), quindi è un rischio di ripristino, non
di esercizio.

### A11. La memoria di progetto porta ancora lo sforamento a $0,60
Memoria `stop-6-illusione-misura`. Oggi è stato misurato su `gbm_fisso` che lo sforamento
**non si trasporta fra conti**: mediana **$2,91** (media 4,72, peggiore **47,56**), quasi
cinque volte. Il numero vecchio viene dai tick di `formule_atr`.

**Costo per chiuderlo:** una riga di memoria. Lasciato aperto, il prossimo che progetta uno
stop riusa 0,60$ su un conto dove vale 2,91$.

### A12. Il banco non può premiare la diversificazione (il «branco»)
`cerca.md` §6. I criteri sono una **t sulla differenza appaiata** e un **percentile contro
tagli casuali**: una regola che lascia la media dov'è e abbassa la varianza del conto ha
differenza appaiata ≈ 0, cioè `bocciata`. Quindi il candidato che la memoria del progetto
suggerisce per primo — non aprire il settimo/ottavo/nono segnale concordante, perché 10
posizioni concordi sono ~1,5 scommesse — **non è proponibile a questo banco**.

Non è un bug: è un limite dichiarato dello strumento. **Costo per chiuderlo:** un metro che
guardi il rischio, che oggi non esiste. Decisione di Marco, non di un pezzo.

### A13. `matrici.Matrici.__call__` serve solo colonne di `candles`
`training/decisione/evoluzione/matrici.py:43` (`DESCRIBE candles`), `49-64`.

Fuori dal contratto di una regola restano la tabella **`macro`** e gli **strumenti esterni**
(TLT, UUP, GLD, USO, VIXY) — cioè la direzione che il progetto chiama da giugno «la prossima
leva è informazione nuova». Porta chiusa da una riga di codice, non da un verdetto.

Trovato dal pezzo CERCA (§0). **Costo per chiuderlo:** una sorgente in più in `matrici.py`
(file del pezzo BANCO) — più lo stesso lavoro sul percorso live, vedi A5.

### A14. `motore_virtuale.py:152` chiama `latest_price(tk)` senza feed
Mentre `motore_tornate.py:335` passa `feed`. Il default è `iex` (`broker_alpaca.py:119`),
quindi su Hetzner coincidono e l'appaiamento regge; divergono solo in una corsa locale con
`--feed sip`. **Da non «sistemare» senza pensarci:** quella riga decide i prezzi dei 12
conti di produzione. Trovato dal pezzo CODICE (R10).

### A15. Residui dichiarati e non spiegati
- **85 operazioni non appaiate** nel cancello (48 solo griglia, 37 solo vere, +78,84$ = il
  31% dello scarto): ai bordi della finestra e dove i 10 posti contendono, non spiegate una
  per una (`banco.md` §8).
- **I 10 posti contendono**: parte di qualunque differenza fra due griglie è riassegnazione
  di posti, non qualità di previsione (`AVVERTENZE_GRIGLIA`, ristampata a ogni lancio).
- **`mercato_concorde` ha il verso pescato**, non previsto (`cerca.md` §4): il meccanismo è
  stato scritto *dopo* la misura, e il suo gemello su `dist_vwap` si capovolge fuori dalla
  finestra di scelta (2sem25, t appaiata −2,10). È un candidato ancora in gara: va ricordato
  quando arriva il suo verdetto.
- **`Matrici` fa `ffill`**: un titolo che non ha stampato entra nella media trasversale con
  una candela più vecchia. Proprietà della griglia (riproduce la cecità del motore), da
  dichiarare, non da correggere (`giudica.md` §2).

### A16. Saturazione alfabetica dei posti — **IN CORSO, non toccato**
Bot `atr_cervello_dic26a` e `atr_doppio_dic26a` (`operativo/virtuale/tornate.py:229-244`).
**Ci stanno lavorando altri due pezzi del banco: lo stanno misurando e correggendo loro.**
Io non ho toccato `motore_tornate.py` né `motore_virtuale.py`.

Quello che so, per non perderlo: i due bot girano a **10% di selettività**
(`CHIAVE_SOGLIA_CERVELLO = "10.0"`, soglia 0,0253712) ≈ **85 operazioni al giorno** contro
**10 posti**, mentre il metro `formule_atr` gira al 5% (~62/giorno). Con i posti saturi chi
entra lo decide la **coda alfabetica** del ciclo, e il pregiudizio alfabetico è già
misurato nel progetto (85% contro 73% di esecuzione, `brain/07`). Quindi parte della
differenza fra `cervello`/`doppio` e il metro è la coda, non il cervello — sull'unica leva
che la `dic26a` poteva misurare. Il parente di questo fatto misurato oggi: bloccare il
61,5% dei **segnali** fa scendere le **operazioni** solo del 45% (`giudica.md` §1).

### A17. Un prezzo non usabile ferma il giro e perde le uscite già fatte — nei 12 conti vivi
`conti.apri:164` fa `int(self.notional / prezzo)`: con un prezzo NaN alza
`ValueError: cannot convert float NaN to integer`, **con zero `ZeroDivisionError`**. In `motore_virtuale.py:176` quella
chiamata sta **dentro** il ciclo per titolo e non è protetta, e il ciclo apre **dopo** aver
fatto le uscite a tempo **in memoria** e **prima** di `salva()`. Quindi un prezzo NaN su un
titolo qualsiasi: le chiusure di quel giro non arrivano su disco, la posizione sparisce
dalla memoria ma resta aperta nel file, e `main()` — che cattura tutto e ritenta fra 60 s —
non muore: **smette solo di salvare**. Nello stesso giro, con un prezzo NaN `chiudi()` non
alza affatto e scrive un `pnl` **NaN** nel trade, cioè nel CSV da cui si legge il verdetto.

**La causa di rete, che è la più probabile delle quattro.** `motore_virtuale.py:152`
chiama `br.latest_price(tk)` **fuori da qualunque `try`**, dentro lo stesso ciclo e con lo
stesso ordine (uscite in memoria, poi aperture, poi `salva()`). `broker_alpaca._req`
cattura `urllib.error.HTTPError` ma **non** `URLError`, né il DNS che non risolve, né la
connessione rifiutata, né il timeout di `urlopen(timeout=30)`: quelli escono da
`latest_price` e dal giro. Sono 77 titoli × 24 candele = **1.848 chiamate al giorno** su
quella riga, da un VPS. Il precedente contrario è nello stesso progetto:
`attendi_prossima_candela_monitorando` e `aggiorna_e_chiudi_stop` avvolgono quella stessa
funzione in un `try/except` e saltano il titolo — chi ha scritto i monitor sapeva che la
rete cade, nel ciclo no. Nel motore delle tornate è chiuso (il titolo salta, con il tipo
dell'eccezione nel log); **qui non si tocca senza Marco**.

**Preesistente, e vale per tutti e 12 i conti** (`motore_virtuale.py`, i due motori settori,
`gbm_rank`): non l'ho toccato e **non va toccato senza Marco** — è un motore di produzione.
Il giro del 07/12 l'ha solo reso **visibile su metà del motore**: nel motore delle tornate
il percorso è ora chiuso da un cancello sul prezzo (`math.isfinite` subito dopo
`prezzo_ora`, prima delle uscite e delle aperture, il titolo salta per tutti i bot con una
riga `log.error`), e lì il difetto non c'è più.

**Quanto è reale l'innesco, e su cosa è contato.** Contato su tutti e tre i DB
(7.150.323 candele): `market.duckdb` 3.973.676 righe, 0 NaN, 0 zeri; **`market_iex.duckdb`
2.703.848 righe, 0 NaN ma 8 `close` a zero** (T 17-20/05/2021, LOW 19/05, KO 07/06, volumi
25-750 azioni, barre di pre-mercato; più 6 `open`, 3 `high`, 10 `low` a zero);
`market_iex_2026.duckdb` 472.799 righe, 0 e 0. Quindi: il NaN è assicurazione, **la
chiusura a zero è un caso che il feed IEX ha già prodotto** — e IEX è il feed di Hetzner.
Attenzione a una trappola di ragionamento: `latest_price` ritorna `None` e non NaN quando
il trade manca, ma `(None or 0.0)` è `0.0`, quindi un cancello che controlla solo
`math.isfinite` **non** ferma lo zero. Serve `finito and > 0`.

Il costo di chiuderla nei 12 conti è una riga; il costo di non chiuderla è un giorno di
stati incoerenti che nessuno vede. Trovato dal pezzo PROVA (la forma del danno), misurato
dal pezzo che coordina (le 8 candele a zero, su un DB che io non avevo guardato), scritto
dal pezzo CORREGGE; il cancello sta in `motore_tornate.py` (`prezzo_usabile`), il diario in
`dic26b/correzione_posti.md` §7.

### A18. `Matrici.__call__` butta le candele a orari fuori dalla griglia — misurato, non tocca nessun verdetto

`training/decisione/evoluzione/matrici.py`, `__call__`, fa
`pivot(...).reindex(self.idx).reindex(columns=...).ffill()`. Il `reindex` sull'indice dei
giri tiene **solo** i timestamp che stanno anche nella griglia e **butta gli altri**,
quindi una candela a un orario che la griglia non ha non viene riportata in avanti da
nessuno: il valore resta quello di prima, o NaN. La forma giusta è
`reindex(idx, method="ffill")`, che riempie a partire dall'indice originale.

**Quanto è grande, misurato su tutte le celle di entrambe le griglie** (confronto cella
per cella contro l'ultima candela chiusa `<= idx[r]`, via `merge_asof` backward):

| griglia | celle diverse | su | % | **di cui con un segnale sopra soglia** |
|---|---|---|---|---|
| 2025 | **4.463** | 2.845.920 | 0,157% | **0** |
| 2026 | 0 | 2.491.104 | 0,000% | 0 |

Sul 2025 sono **58 giri identici per tutti e 77 i titoli** — cioè giri in cui nessun
titolo ha una candela a quell'orario, non un problema di un titolo.

**Perché resta aperto e non lo ho chiuso:** una regola conta solo dove c'è un segnale, e
lì le celle diverse sono **zero**, quindi il difetto non può avere spostato nessun
verdetto, né quelli di oggi né quelli delle 202 voci del quaderno. Correggerlo stasera
renderebbe **incomparabile** tutto ciò che è stato misurato oggi, in cambio di zero
celle che contano. Va chiuso quando si rifà la griglia per un altro motivo, insieme, e
non prima.

Trovato aprendo la porta degli strumenti esterni: la stessa riga, applicata a uno
strumento **fuori** dai 77, lasciava 52 giri su 32.352 a NaN pur avendo una candela
precedente (lì l'ho corretta, perché quel percorso nasceva stasera e non c'era niente da
rendere incomparabile). I 77 non lo mostravano perché la griglia è costruita sui loro
orari — ed è il motivo per cui il difetto è sopravvissuto a 202 voci di quaderno.

---

## CHIUSI OGGI — uno per riga

| # | difetto | dove | come trovato | cosa è costato chiuderlo |
|---|---|---|---|---|
| C1 | `verifica_non_divergenza` sondava **un titolo solo**: una regola trasversale passava in silenzio e dal vivo decideva un'altra cosa (banco 50,1% delle celle, live 0,0%, verifica «identici») | `operativo/virtuale/filtri_tornate.py:215-231` | pezzo CODICE, con una regola finta tenuta in memoria | ~10 righe additive: 200 giri × 4 titoli, settori diversi, bordi sfasati, `titoli < 2` è un `ValueError`, 800 celle in 83 ms. La docstring racconta il perché |
| C1b | seconda cecità sugli assi: `_MatriceFinta` passava `settore` lungo quanto i **giri** invece dei **titoli** | idem | emersa riscrivendo C1 | compresa in C1 |
| C2 | il riferimento di un bot scritto a mano in un **ottavo posto** che l'elenco dei sette non aveva: il riepilogo diceva «METRO = ATR con lo stop vero» a chiunque, GBM compreso | `operativo/telegram_formato.py:1121-1129` | **guardando l'output di `prova_telegram.py`, non il codice** | il riferimento ora sta solo nel registro (`tornate.FAMIGLIE`) e gli otto posti lo leggono da lì |
| C3 | il ciclo `giro` non aveva **nessun** test, ed è lo strumento di misura dei quattro bot `dic26a` già vivi | `operativo/virtuale/motore_tornate.py` | pezzo CODICE (R3) | `_prove_giro` deterministico (6 titoli, 4 bot, uno a un solo slot), prove da 45 a **78** |
| C4 | riga 189 del quaderno scritta a mano invece che da `banco.main()`: arrivata **senza `misurato_su`** | `quaderno.jsonl` righe 189/191/192/193 | `quaderno.senza("misurato_su")` | annotazione append-only + `nomi=[...]` per puntare una voce singola. **Residuo aperto → A8** |
| C5 | il costo in memoria di `import lightgbm` era dato a **+67 MiB** | archivio/`codice.md` §1.5 | rimisurato **sul server** nel collaudo | +131 MiB in un processo vuoto, **+98 MiB** dentro un processo con torch e numpy. Corretto anche «zero swap»: lo swap c'è, 1,4 GB liberi dei 2 aggiunti il 05/12 |
| C6 | lo sforamento dello stop di **$0,60** dato come trasportabile fra conti | memoria di progetto | misurato sullo stato vero di `gbm_fisso` | mediana **$2,91**, media 4,72, peggiore **47,56**. **Residuo aperto → A11** |
| C7 | due shell di sorveglianza scritte come `while pgrep -f "banco.py --modello"` **si autotrovano** (la stringa è nella loro stessa riga di comando) e non finiscono mai | shell usa-e-getta | non terminavano | fermate a mano. Non se ne scrivono più di quel tipo |
| C8 | un guardiano dell'apertura contava come «log fermo» la cadenza normale a mercato chiuso (una riga ogni 15 min) | `scratchpad/guardia_apertura.sh` | falso allarme | riscritto (`guardia_apertura2.sh`): il fermo si conta solo quando la riga **non** dice «mercato chiuso», e serve ~24 min |
| C9 | `prova_telegram.py` si rompeva appena i quattro nomi entravano nel registro (`KeyError: None`, poi `KeyError: 'vista'`), e aveva `attesi = len(reali) + 1` scritto a mano | `operativo/prova_telegram.py` | pezzo CODICE (R4) | rimesso in piedi **per primo**: è l'unico strumento che *dimostra* che i 12 conti e la `dic26a` sono identici a prima. Ed è lui che ha fatto trovare C2 |
| C10 | «mille alberi LightGBM» | lavagna e registro | `best_iteration_` / `booster_.num_trees()` | sono **277**: 1.000 è il numero chiesto, non quello nel file |
| C12 | `posti.carica` apriva la cache della griglia (~100 MB in `$TMPDIR`) senza confrontarla col DB e senza una riga di log: dopo la riestensione del DB al 04/12 chi la riusava giudicava su una finestra più corta, **senza nessun avviso** | `training/decisione/autopsia/posti.py` (`carica`, `costruisci`) | pezzo CENSORE, leggendo `posti.carica` dopo l'avvertenza in `banco.md` §7 | `impronta_db` + `fresca` + `finestra_db` (il posto unico per DB e finestra, prima scritto in due punti). Le due cache vere restano accettate in 0,1 s; `collaudo.py` passato. Dettaglio in A1 qui sopra |
| C11 | «13 messaggi orari» contro «14» letto come un errore | `codice.md` §1.3 / `costruzione.md` §2.4 | `messaggi_orari` eseguita col registro vero | riconciliato: **13 oggi** (il bot aspetta la data), **14** il giorno in cui Marco la scrive, **17** = «dimenticati nel registro» |

---

## I SEI ERRORI DI RAGIONAMENTO — chiusi, e valgono la riga quanto un bug

Sono i difetti del **metodo**: una conclusione sbagliata corretta da una misura. Li tengo
separati perché la parte riutilizzabile è il motivo, non il numero.

**R1 — un guadagno annunciato quando il segno non era stabilito.** Lo stop a −$6 su
`gbm_fisso` era dato a **+1.100$** (stima, colonna ottimista meno gli 0,60$ di C6), e la
lavagna portava la colonna ipotetica a **+1.625,20$**. Misurato dal solo stato vero: con
riempimento a −6,00 esatti fa **+1.086,93$**, con il minimo che il bot ha davvero visto
**−3.017,54$**. **Forchetta larga 4.104$, contiene lo zero: il segno non è stabilito**, e il
+1.087$ è il massimo teorico. Dentro c'era anche un **errore di denominatore**: «873 su
5.724 = 15,3%» calcolato come se la colonna fosse completa, mentre
`min_pnl_osservato`/`guadagno_stop_loss` esistono su **5.146** righe (le altre 578 sono
assenze, non zeri) → il numero vero è **870 su 5.146 = 16,9%**.

**R2 — una sovrapposizione data al 9% quando era al 31%.** Il piano diceva che `gbm_fisso` e
`formule_atr` condividono il 9% delle operazioni; sono **4.560 su ~14.500 = 31%** (concordi
di verso 99,5%, previsioni correlate +0,629). Il 9% era la sovrapposizione fra il modello ATR
**su SIP e su IEX**, cioè due versioni dello stesso cervello: un'altra cosa. Conseguenza
pratica: le 184 bocciature del quaderno sono **informazione utile** per il GBM, non carta
straccia — ma un verdetto non si trasferisce (`stoch_alto`: 93° percentile su `formule_atr`,
**77°** sul GBM; t live da +0,21 a **−0,52**).

**R3 — due fallimenti diversi appiattiti nella stessa spiegazione.** `stoch_estremi` e
`-dist_vwap` erano stati messi nella stessa tabella come la stessa curva. Non lo sono:
`stoch_estremi` **degrada piano** (95,3° → 92,0° → 64,7°) = selezione e basta;
`-dist_vwap` **crolla e risale** (100,0° → **12,7°** → 69,3°) = c'è qualcosa di vero che si
spegne nei 110 giorni puliti. La distinzione cambia cosa si fa dopo: alla prima serve una
ragione nuova, alla seconda un **dato** diverso (candele SIP, tick di `data/prezzi_live/`),
non altri giorni di IEX.

**R4 — una sintesi che il banco ha smontato.** Era stato scritto che il buco fra simulazione
e realtà e il decadimento di `-dist_vwap` fossero lo stesso fatto visto da due lati. **Non
lo sono:** il vantaggio di prezzo del conto vero ha mediana **0,000** e correla col ritardo
**+0,0068**. Le due misure restano valide separatamente; la sintesi era sbagliata.

**R5 — misurare sui segnali e credere al conto.** L'esplorazione sui segnali dava `sco26` a
**+$161**; il conto rigiocato fa **−$723,53**. I dieci posti e la coda alfabetica cambiano il
**segno**, non solo la scala. Nessuna misura fatta sui segnali vale come misura sul conto —
scritto ora in `filtro.md`, `cerca.md` e `giudica.md`, perché è l'errore che tutti e tre
rischiavano di rifare.

**R6 — `fine_addestramento` quasi scritto «nessuno».** `-dist_vwap` ha **zero parametri
stimati**, quindi era naturale scriverlo. Sarebbe stato il buco peggiore della tornata: il
banco esclude dal giudizio i periodi coperti da quel campo, e col campo vuoto `sco26`
rientrava e il verdetto diventava **t +4,25** invece che negativo. **Quello che sporca un
periodo non è l'addestramento: è la selezione.** Scritto `2026-06-30`, la data in cui la
formula è stata **scelta**, e inchiodato nel collaudo (prova 9), che fallisce se qualcuno lo
svuota.

**Due errori minori della stessa famiglia, chiusi:**
- indice d'uscita a `riga + 3` invece di `riga + 2` (la tenuta è 30 min = 2 giri da 15): dava
  **1.429** fermate invece di 1.150. Buttato e rifatto con `pnl_stop` di `simula_posti`, che è
  il codice validato (`banco.md` §5.3).
- la ricetta delle impronte md5 dell'asta non era scritta: col `.strip()` due impronte su tre
  non tornano e **sembra una manomissione quando non c'è**. Un giro perso, ricetta ora in
  `giudica.md` §0 (testo grezzo delle righe, md5 dei byte UTF-8, senza `\n` finale solo per il
  blocco dei criteri).

---

## Trappole dei dati, documentate oggi e da non riscoprire

`data/processed/dic26b/README.md`. Non sono difetti del codice: sono modi di sbagliare i
conti che restano disponibili a chiunque apra quei CSV.

- **Righe di piede:** `gbm_fisso_operazioni_vere.csv` ha `TOTALE` e `TOTALE_STOP_-6$`. Chi
  somma la colonna senza scartarle ottiene **esattamente il doppio**. Nessuno script in
  `operativo/` lo fa; gli script di tornata devono saperlo.
- **`ts_entrata` è la candela di SEGNALE** (apertura, UTC), `aperta_il` è l'orologio da
  parete: fra i due **973 secondi mediani**, cioè il motore entra **73 s dopo la chiusura**,
  non i 30 s che girano nei docstring.
- **`guadagno_stop_loss` c'è su 5.146 righe su 5.724** e **`min_pnl_osservato` è campionato a
  60 s** sull'intera vita della posizione, non al primo attraversamento. È la fonte di R1.
- **La griglia ferma il 20,1% delle operazioni, il conto vero il 16,9%**: la griglia vede il
  minimo dentro la candela, il bot campiona a 60 s. **I due numeri non sono confrontabili.**

---

## Due decisioni di metodo prese oggi, che chiudono una classe di errori

Le metto qui perché valgono come difetti chiusi: prima erano modi di sbagliare permessi.

1. **Il banco misura differenze, non livelli.** La griglia riproduce la *struttura* del conto
   vero (5.735 operazioni contro 5.724, 93 giorni contro 93, direzione concorde **100,00%**
   sulle 5.687 appaiate) ma non il *livello* (+275,73$ contro +533,14$). L'edge è **1,04
   punti base per operazione**, il rumore di dove cade il riempimento ha **sd 28,5 bp**: lo
   strumento ha un errore 25 volte più grande della cosa che misura. Quindi **257$ dei 533$
   di `gbm_fisso` sono dove sono caduti i riempimenti, e statisticamente sono zero**. Nessun
   totale del banco va messo a fianco di un totale di Hetzner — e il conto-metro esiste
   proprio per questo (quaderno: `decisione:il_banco_misura_differenze_non_livelli`).
2. **Ogni verdetto dichiara su quale griglia è misurato.** Le 184 righe precedenti sono tutte
   di `formule_atr` e sono state marcate con un'annotazione append-only, senza riscrivere
   niente. Il residuo (nessun campo è *obbligatorio*) è A8.

---

## Come leggerei questa lista stasera

- **A1 (freschezza della cache) è chiuso** il 07/12 alle 23:50, su richiesta di Marco prima
  del push. Resta **A2** (`--collaudo` che scrive sugli stati veri), della stessa classe
  silenziosa e dello stesso costo.
- **Una da fare col commit, costo ~zero:** A10 (`filtro_gbm_15m_h2.json` in git, e con lui
  lo stack delle tornate).
- **Una che decide se il secondo giro può partorire un bot:** A5 (un float per giro in
  `MatriceLive`), perché tutti e tre i candidati in gara sono trasversali.
- **Due da rinviare di proposito a giro chiuso:** A3 e A7 — toccano funzioni la cui impronta
  md5 è la prova che l'asta non si è mossa durante il giro.
- **Una da non dimenticare perché riguarda un conto vero:** A4 (`soglia_migliore`).
