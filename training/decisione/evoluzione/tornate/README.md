# `tornate/` — il miglioramento continuo di `formule_atr`

Ogni due settimane nasce una **tornata**: tre bot che provano a battere `formule_atr`,
ciascuno con il suo conto virtuale su Hetzner. `formule_atr` resta vivo e intatto: è il
metro, non un concorrente da sostituire.

## I tre bot di ogni tornata

| leva | cosa cambia rispetto a `formule_atr` |
|---|---|
| **filtro** | stesso predittore congelato, un filtro che decide quali operazioni **non** fare |
| **cervello** | predittore riallenato su tutte le candele disponibili alla data della tornata |
| **doppio** | i due insieme — serve a vedere quale delle due leve ha fatto il lavoro |

Più un quarto conto, il **metro**: predittore congelato, nessun filtro, **solo** lo stop
vero. Senza di lui i tre bot sopra non sono leggibili, perché portano tutti lo stop
mentre `formule_atr` non ce l'ha: ogni confronto misurerebbe filtro + stop insieme.

## I nomi

`atr_<leva>_<tornata>` — es. `atr_filtro_dic26a`.

`atr_` dice da cosa discende, la parola in mezzo dice quale leva cambia, `dic26a` dice la
tornata (`a` = prima quindicina del mese, `b` = seconda). Si legge nel CSV, su Telegram e
nel cruscotto senza dover ricordare niente. I nomi vecchi (`gbm_fisso`, `settori_iex`,
`formule_res`) non dicono né da cosa discendono né quando sono nati: qui non si ripete.

## Le uscite

Due, su tutti i bot delle tornate:

- **30 minuti a tempo**, come `formule_atr` oggi;
- **stop a −$6 vero**: quando il controllo dei 60 secondi trova la posizione sotto −$6, la
  posizione si chiude **a quel prezzo**. Non è la colonna `guadagno_stop_-6$` dei conti
  esistenti, che segna −6,00 esatti anche quando il minimo osservato era in media −$10:
  quella sovrastima, e su questi conti il guadagno con stop **è** il guadagno.

Un titolo fermato dallo stop **non si riapre per quella giornata** su quel conto. Senza
questa regola lo stop alle 10:31 e il giro delle 10:45 riaprirebbe la stessa posizione
nella stessa direzione, e il numero di operazioni cambierebbe più dello stop stesso.

## La vita di un bot

Nasce, vive **un mese**, poi si decide: tenuto o buttato. Buttato se è rotto o chiaramente
dietro; tenuto significa che **resta vivo e continua ad accumulare giorni**.

Perché il mese non è il giudice: distinguere due bot con un confronto appaiato (stessi
giorni, stessi segnali, solo la differenza) chiede **77 giorni di borsa**; un mese ne dà
~21. A conti separati ne servirebbero ~2.800, cioè 11 anni — per questo si confronta
appaiato e non "chi ha guadagnato più". Il giudice è il banco, che rigioca anni in
secondi; il mese serve a scoprire le rotture che il banco non vede (prezzi, riempimenti,
feed) e a verificare che dal vivo si comporti come il banco ha detto.

Le tornate si sovrappongono: a regime vivono due generazioni insieme.

## Un solo processo, per sempre

Tutti i bot delle tornate girano dentro **un unico processo** (`motore_tornate.py`), che
carica torch una volta e **ogni modello distinto una volta sola**. Non è eleganza: il
server ha 1.909 MB di RAM, 379 liberi, **zero swap**, e un OOM globale è già avvenuto il
09/10/2026. Ogni motore costa 240-370 MB. Una unit nuova per tornata significherebbe sei
processi a regime: impossibile. Così una tornata nuova è tre righe nel registro e un
riavvio di quel solo processo — i quattro servizi in produzione non vengono toccati mai.

## Le regole che valgono qui

- Ogni bot passa dal **banco** prima del deploy, e **ogni verdetto va nel quaderno, anche
  le bocciature**. Il banco informa, non mette il veto: un bot con verdetto negativo può
  partire comunque — è il senso di metterlo in produzione — ma il verdetto resta scritto.
- Ogni filtro si confronta con **tagli casuali della stessa dimensione**: con l'edge vicino
  a zero, togliere operazioni migliora il conto da solo.
- **Lordo = netto**: nessuna commissione ipotetica.
- **Nessun ordine su soldi reali.** Conti virtuali, sempre.
- Ogni modello nuovo porta scritta nel checkpoint la **data di fine addestramento**:
  nessuno dei checkpoint esistenti la registra, e un modello allenato sul 2026 renderebbe
  carta straccia ogni misura fatta sul 2026 senza che il banco possa accorgersene.

## I file

| file | cosa contiene |
|---|---|
| `LAVAGNA.md` | i compiti della tornata in corso, da spuntare |
| `tornata_<nome>.md` | una tornata: i bot, cos'è cambiato, i verdetti, nascita e morte |
