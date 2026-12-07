# `evoluzione/` — l'automiglioramento di `formule_atr`: il giudice e il quaderno

> `formule_atr` guadagna **+0,0114% per operazione** su 5.528 operazioni: un vantaggio
> quasi nullo spalmato su troppe operazioni. Questa cartella serve a far meno operazioni,
> e solo quelle che valgono la pena.

Il pezzo scarso non è l'inventore di ipotesi — di idee se ne generano cinquanta a sera.
È il **giudice**. L'autopsia del 16/10 ha provato 170 regole: le 10 migliori nel periodo
di scoperta erano **0 su 10** positive in conferma. Un sistema che propone senza saper
bocciare fabbrica scoperte false in serie, e non ce ne accorgiamo coi backtest: ce ne
accorgiamo coi soldi.

Quindi qui il giudice è codice **fisso**, l'agente non lo tocca, e i criteri di promozione
sono scritti prima di vedere i numeri.

## Come funziona

```
corsa.sh  →  claude -p (legge agente.md)
                 ↓  legge il quaderno: tutto ciò che è già stato provato e com'è finito
                 ↓  propone UNA ipotesi, la scrive in regole/<nome>.py
                 ↓  lancia banco.py su se stesso
             banco.py  →  verdetto  →  quaderno.jsonl (per sempre)
```

| File | Cosa fa |
|---|---|
| `banco.py` | **il giudice**. Rigioca il conto con la regola, la confronta con N tagli casuali della stessa dimensione, misura la differenza appaiata giorno per giorno, applica i criteri e scrive il verdetto. Con `--modello` giudica una **griglia** (un altro predittore) invece di un filtro, con `--ordine` un **ordinamento** (chi vince i 10 posti, a pari numero di operazioni): vedi sotto. |
| `collaudo.py` | il collaudo del giudice: cinque prove contro numeri già noti (conteggi dell'autopsia, P/L al centesimo, `previsioni` che ridà la `P` del pickle validato, i cancelli del percorso a due griglie). Si lancia dopo ogni modifica al banco. |
| `matrici.py` | `m("stoch_k")` → matrice (giri × titoli) di una colonna del DB, riportata in avanti come fa il motore vero. |
| `quaderno.py` | lettura e scrittura **append-only** di `quaderno.jsonl`. Un verdetto scritto non si cancella. `annota`/`leggi_annotato` aggiungono un campo alle voci vecchie senza riscriverle; `senza("misurato_su")` dice a chi manca. |
| `semina.py` | una volta sola: porta nel quaderno i 170 verdetti dell'autopsia e le conclusioni dei 4 agenti, così l'agente parte con una memoria. |
| `agente.md` | il mandato: cosa può leggere, cosa deve produrre, cosa non può violare. |
| `regole/` | una ipotesi per file. `nulla.py` e `stoch_alto.py` sono i due test di collaudo del banco. Un file che dichiara `priorita(d, m)` invece di `tiene(d, m)` è un **ordinamento**, e si lancia con `--ordine`. |

## Il contratto di una regola

L'agente non scrive codice libero. Scrive **solo** questo:

```python
NOME    = "stoch_alto"
IPOTESI = "il conto guadagna solo in cima all'escursione recente: tieni stoch_k >= 80"
PERCHE  = "le 5 fasce di stoch_k: solo 0,8-1,0 e' positiva (+$0,38/op contro ~0)"

def tiene(d, m):
    return m("stoch_k") >= 80.0      # matrice booleana (giri x titoli)
```

Vero = questa operazione si fa. Falso = si salta. **Non esiste modo, in questo formato,
di proporre qualcosa che non sia una riduzione delle operazioni** — ed è voluto: rende
impossibile proporre qualcosa di non testabile o non implementabile in produzione.

Da quel vincolo, il 07/12/2026, è nato il secondo contratto: `priorita(d, m)` invece di
`tiene(d, m)`. Con i 10 posti saturi al 60-65% un taglio lavora quasi tutto in
riassegnazione, e la leva che restava inesprimibile era **quale** segnale vince il posto, non
quanti. Si giudica con `--ordine` e un metro diverso (→ [Un ORDINAMENTO invece di un
taglio](#un-ordinamento-invece-di-un-taglio---ordine)).

## I criteri di promozione (scritti prima, non dopo)

| Criterio | Perché |
|---|---|
| almeno **500 operazioni** tenute nel 2026 | sotto, qualunque numero sembra spettacolare: il verdetto è `non misurabile`, mai `promossa` |
| **≥ 95° percentile contro i tagli casuali** in `sco26` **e** `con26` | con l'edge a zero, togliere operazioni a caso migliora già il conto: il metro non è lo zero, sono i tagli casuali della stessa taglia |
| **t ≥ 2** sulla differenza appaiata nella finestra live | il vantaggio deve esistere giorno per giorno, non solo in totale |
| `nuovo` (dal 16/10/2026) riportato a parte | dati che nessuno ha usato per scegliere niente: diventa il cancello vero man mano che cresce |

Il **2025 si riporta ma non decide**: è il periodo di addestramento e validazione del
modello, dove il conto base guadagna +$716 ripetendo la lezione che ha studiato. Una
regola che butta l'83% di quelle operazioni butta anche quel guadagno finto.

Chi passa diventa **candidato a un conto ombra**. Mai una modifica automatica della
produzione: i motori su Hetzner non si toccano da qui.

## Due griglie: giudicare un PREDITTORE, non un filtro

```bash
python training/decisione/evoluzione/banco.py \
    --modello models/iex/predittore_formule_atr_iex_15m_h2.pt \
    --fine-addestramento 2025-12-31
```

Un filtro è una maschera: toglie operazioni, e il suo metro sono i tagli casuali della
stessa dimensione. Un predittore diverso non toglie niente — cambia `d["P"]`. Il banco
ricalcola **solo** la `P` sulla griglia già caricata (`posti.previsioni(d, modello)`), mai
la griglia intera: quella del 2026 è passata da 5.148 a 6.058 giri in un pomeriggio, e due
griglie costruite in momenti diversi non coprono gli stessi giorni — il confronto appaiato
diventerebbe muto senza che nessuno se ne accorga.

| cosa cambia | perché |
|---|---|
| **griglie finte** invece di tagli casuali | la stessa `P` con le giornate di borsa ruotate in blocco: conserva ora del giorno, struttura trasversale e selettività, distrugge solo il legame col futuro. Il percentile si misura anche sul modello **vecchio** contro le stesse finte: se stanno entrambi al 95°, quello che vince è "essere un modello", non "essere il modello nuovo" |
| **due confronti, non uno** | a pari selettività (ciascuno la sua `soglia_5`) e a **pari numero di operazioni** (soglia del nuovo ricalibrata sul conteggio del vecchio). `soglia_5` vale 0,2845 sul modello SIP e 0,0533 su quello IEX: sono unità di ATR di distribuzioni diverse. Il secondo confronto separa "sceglie meglio" da "sceglie meno" |
| **la potenza dichiarata** | per ogni periodo, i giorni che servirebbero perché la differenza misurata arrivi a \|t\| = 2. Due griglie diverse hanno operazioni quasi disgiunte (~9% in comune fra IEX e SIP), quindi la differenza appaiata è larga: un anno intero può non distinguere due predittori. Se i giorni necessari superano quelli disponibili il verdetto è `non_misurabile`, non `bocciata` |
| **`fine_addestramento` obbligatoria** | nessun checkpoint la registra. Un modello allenato includendo il 2026 rende `sco26` e `con26` carta straccia: senza quella data, o con una data dentro l'esame, il banco non scrive nessun verdetto positivo |

Due avvertenze che il banco ristampa ogni volta: i **10 posti contendono** (una griglia
diversa cambia anche *chi* vince il posto, quindi parte della differenza è riassegnazione
di posti, non qualità di previsione), e la **sovrapposizione** delle operazioni va letta
sempre insieme alla differenza.

## Un filtro sopra la griglia di un ALTRO modello (`--sopra`)

```bash
python training/decisione/evoluzione/banco.py --regola stoch_alto \
    --sopra models/predittore_gbm_15m_h2.pkl
```

Un filtro per `gbm_fisso` va giudicato sui **segnali del GBM**: senza questo, la regola
vedrebbe la convinzione di `formule_atr` (`m.previsione`) e taglierebbe le operazioni di un
altro modello. Senza `--sopra` niente cambia — `griglia_di_base` ritorna **lo stesso
oggetto** `d`, e `--regola stoch_alto` dà il risultato identico a prima (verificato byte per
byte: l'unica differenza nel log è l'etichetta `· griglia formule_atr` aggiunta in testa).

`posti.previsioni` legge sia i `.pt` (rete torch, normalizzata con mu/sd) sia i **`.pkl`**
(alberi LightGBM, **nessuna** normalizzazione: invarianti alla scala, come fa
`esperti.py`). Per un pickle la soglia non esiste nel file e si legge dalla riga
`target_% = 5` dello sweep di `models/decisione/filtro_<label>.json` — per `gbm_fisso`
**0,0624**, che è anche quella con cui il conto gira in produzione.

**Ogni verdetto dice su quale griglia è stato misurato** (`misurato_su`). Le 184 voci
scritte prima della tornata `dic26b` sono tutte di `formule_atr` e sono marcate da
un'annotazione, non da 184 riscritture. Chi scrive una voce a mano invece di passare da
`banco.main()` aggiunga il campo, e lo controlli con `quaderno.senza("misurato_su")`.

## Un ORDINAMENTO invece di un taglio (`--ordine`)

```bash
python training/decisione/evoluzione/banco.py --ordine posto_allo_scivolato \
    --sopra models/predittore_gbm_15m_h2.pkl
```

Aggiunto il 07/12/2026 (`tornate/dic26b/filtro2.md`), e il motivo è un numero: **i 10 posti
sono saturi**. Il conto esegue il **64,8%** dei segnali del 2026 e il **59,6%** di quelli
del 2025, quindi una `tiene(d, m)` che blocca un segnale **non toglie un'operazione: libera
un posto, che va al titolo dopo in ordine alfabetico**. Con l'edge a 1,04 punti base, fra
il 57% e il 69% del vantaggio che i sei candidati bocciati della tornata esibivano in
`sco26` era «ho fatto meno operazioni». Un ordinamento non toglie niente: cambia **quali**
segnali diventano operazioni, a pari numero — e quel confondimento non esiste.

**Il contratto**, tre righe più una funzione, e non si scrive altro:

```python
NOME    = "posto_allo_scivolato"
IPOTESI = "..."
PERCHE  = "..."

def priorita(d, m):
    return ...        # matrice (giri × titoli): più ALTO = il posto prima
```

Una cella non finita vale **«in fondo alla coda»**, non «non apro»: un ordinamento che non
sa cosa dire di un candidato lo lascia entrare per ultimo, altrimenti sarebbe un taglio
travestito e andrebbe giudicato col metro dei tagli. E la priorità si legge sulla riga della
**candela del segnale**, non del giro (per i candidati freschi è la stessa cosa: 96,8% delle
celle in segnale nel 2025, 96,1% nel 2026) — quindi si legge da `d["O"]`, `d["C"]`, `d["P"]`,
che sono già in quell'indice, non da `m.previsione`, che è indicizzata per giro.

| cosa cambia rispetto a un filtro | perché |
|---|---|
| **permutazioni casuali della coda** invece di tagli casuali | `simula_posti(ordine="casuale", seme=k)`: rimescola i candidati di ogni giro e non toglie niente. Non è un metro generoso — fra pochi semi casuali uno arriva a **t = +2,41** contro l'alfabeto (`tornate/dic26b/posti.md` §6) |
| il base è **`ordine="alfabetico"`**, non `"motore"` | sono due rami diversi di `simula_posti`: "motore" intreccia chiusure e aperture (il conto di oggi, bit per bit), "alfabetico" fa prima tutte le uscite e poi assegna i posti in due tempi — che è anche l'unico modo in cui una coda si può dichiarare dal vivo (`tornate.ORDINI`). Confrontarsi con "motore" misurerebbe il **ramo**, non la coda; "motore" si riporta sempre accanto |
| **due cancelli in più**, non uno in meno | *a pari operazioni*: il conteggio del candidato deve cadere dentro la banda delle permutazioni, altrimenti sta tagliando e il suo metro è un altro. *Riordina qualcosa*: se le sue operazioni coincidono col base la priorità è un no-op, e il verdetto è `non_misurabile`, non `bocciata` |
| l'**ORACOLO** stampato a parte, marcato BARA | ordina sul guadagno vero dell'operazione: non è un candidato, è il **tetto della leva**. Misurato su `gbm_fisso`: +1,44 $/op in `sco26` e +1,46 in `con26` contro un base di −0,044 e −0,024, **a pari numero di operazioni**. Senza quel numero una bocciatura non si sa leggere — non si sa se il pozzo è vuoto o solo profondo |

**I cinque criteri non si muovono.** `verdetto_ordine` legge `MIN_OP_2026`, `PERC_MIN`,
`T_MIN` e `MIN_OP_NUOVO` dalle stesse costanti di `verdetto`, non ne copia nessuna e non ne
abbassa nessuna: è un'asta per una famiglia che non ne aveva una, non un'asta abbassata per
una famiglia che ne ha già una. Impronte md5 verificate prima e dopo l'aggiunta
(`blocco_criteri` `4be64476…`, `verdetto` `be3f582d…`, `verdetto_griglia` `9e9a4f3d…`:
invariate).

**`posti.py` non è stato toccato.** La priorità passa dalla porta che il simulatore ha già:
`ordine="nervosi_no"` ordina con la chiave `-|pred| / nervo[u, j]`, quindi sostituendo
`d["nervo"] = |P| / peso` la chiave diventa esattamente `-peso`. Verificato **trade per
trade** contro le due code che `posti.py` ha già — peso costante riproduce
`ordine="alfabetico"`, peso monotòno in `|P|` riproduce `ordine="convinzione"` — e quel
collaudo gira a ogni corsa: alla prima ha trovato un difetto vero (con i pesi in pareggio il
`sort` riordinava per rumore di virgola mobile invece di lasciare l'alfabeto, 9 operazioni
su 15.054).

## Prima del banco: lo screen di MECCANISMO (`meccanismo.py`)

    python training/decisione/evoluzione/meccanismo.py --ordine <nome> --sopra models/predittore_gbm_15m_h2.pkl

Aggiunto nella tornata `dic26b` dal pezzo FILTRO2. **Non sostituisce il banco** e non è un
criterio di promozione: i cinque criteri restano quelli e non si muovono. È un criterio di
**spesa** — costa 40 s contro i 386 di una corsa del banco — e il motivo per cui esiste è un
numero, non un'opinione.

La priorità **per convinzione** ha fatto **94,7°** percentile contro 150 permutazioni della
coda su `2sem25`, il migliore di sette criteri; e la correlazione di rango dentro il giro fra
`|P|` e il guadagno vero del candidato **cambia segno** fra l'anno della taratura e l'anno
che decide: `1sem25` +0,0264 (t +2,13), `sco26` −0,0150, `con26` −0,0133 (−0,0291 alle
09:30). Quel 94,7° misurava la finestra su cui `gbm_fisso` ha scelto i suoi 277 alberi.

Cosa misura: per ogni giro, i candidati **sopra soglia**, la correlazione di **rango** fra la
priorità e il guadagno vero a prezzi tradeable — `segno(pred)·(O[r+3]−O[r+1])/O[r+1]`, la
stessa formula con cui l'oracolo di `posti.py` bara — media **sui giri**, t **sui giri**.
Finestre: `1sem25`, `2sem25`, `sco26`; **`con26` non si stampa senza `--decide`**, perché è
la finestra che decide e guardarla per scegliere la brucia.

Un meccanismo positivo e consistente **non** è una promozione: fra «ordina il guadagno dentro
il giro» e «il conto guadagna» ci sono l'assegnazione dei posti, la tenuta a tempo e il tetto
di settore. Quello lo misura il banco.

## Il banco misura DIFFERENZE, non livelli

Deciso nella tornata `dic26b` dopo averlo misurato
([`tornate/dic26b/banco.md`](tornate/dic26b/banco.md)). La griglia riproduce **quali**
operazioni un conto fa — per `gbm_fisso`: 5.735 contro 5.724, 93 giorni contro 93,
direzione concorde al **100,00%** sulle 5.687 appaiate — ma **non il livello**: +275,73$
contro +533,14$ veri. Lo scarto è tutto nel prezzo di riempimento, che sta in media
**0,397 punti base** a favore del bot con mediana 0 e **t = 1,05**: fortuna, non vantaggio.

L'edge del conto è **1,04 bp per operazione** e il rumore di dove cade il riempimento ha
**sd 28,5 bp**: lo strumento ha un errore 25 volte più grande della cosa che misura. Ma una
distorsione di 0,50 bp sposta il **livello** di 514$ e la **differenza appaiata** di soli
20,71$ — 25 volte meno, perché la distorsione è comune ai due lati di un confronto sulla
stessa griglia.

Quindi: **nessun totale del banco va messo a fianco di un totale di Hetzner.** I criteri
del banco (t appaiata giorno per giorno, percentile contro griglie finte o tagli casuali
della stessa dimensione) sono leggibili; «il banco dice che questo bot farà +X$» non lo è.

## Comandi

```bash
python training/decisione/evoluzione/semina.py                      # una volta sola
python training/decisione/evoluzione/banco.py --regola nulla        # collaudo 1
python training/decisione/evoluzione/banco.py --regola stoch_alto   # collaudo 2
python training/decisione/evoluzione/banco.py --regola X --veloce   # 30 tagli, solo 2026
python training/decisione/evoluzione/banco.py --ordine X \
       --sopra models/predittore_gbm_15m_h2.pkl                    # un ORDINAMENTO, non un taglio
python training/decisione/evoluzione/meccanismo.py --ordine X \
       --sopra models/predittore_gbm_15m_h2.pkl                    # 40s di vaglio prima dei 386 del banco
python training/decisione/evoluzione/collaudo.py                    # il collaudo del giudice
bash   training/decisione/evoluzione/corsa.sh                       # una corsa dell'agente
```

Il banco ha bisogno delle griglie in cache (~100 MB in `$TMPDIR`, non nel progetto):
`python training/decisione/autopsia/posti.py --costruisci`.

## Cosa NON sta qui

I conti ombra, il riaddestramento mensile a finestra mobile, il cron e la chiave API.
Si decidono dopo aver visto se l'agente produce qualcosa — e il riaddestramento ha senso
**mensile**, non giornaliero: in un giorno di borsa arriva **+0,057%** di dati nuovi.
