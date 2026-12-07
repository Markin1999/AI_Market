# `regole/` — i candidati che il banco giudica

Un file = un candidato. Il banco lo carica per nome e non sa niente di lui oltre al
contratto. **Due contratti diversi convivono qui**, e confonderli vuol dire giudicare col
metro sbagliato:

| | funzione | cosa fa al conto | metro del banco | comando |
|---|---|---|---|---|
| **TAGLIO** | `tiene(d, m)` → matrice di booleani | **toglie** segnali: un `False` non apre | **tagli casuali** della stessa taglia | `banco.py --regola X` |
| **ORDINAMENTO** | `priorita(d, m)` → matrice di numeri | non toglie niente: cambia **chi** dei candidati si prende uno dei dieci posti | **permutazioni casuali della coda** | `banco.py --ordine X --sopra <griglia>` |

Perché la distinzione non è formale: i dieci posti sono **saturi** (il conto esegue il 64,8%
dei segnali del 2026), quindi un taglio non toglie un'operazione — **libera un posto**, che
va al titolo dopo in ordine alfabetico. E con l'edge a 1,04 bp per operazione, togliere
operazioni a caso migliora il conto **da solo**: per questo un taglio si misura contro tagli
casuali della stessa taglia, e un ordinamento contro permutazioni della coda. Il dettaglio
sta nel [README di `evoluzione/`](../README.md), sezioni «Un ORDINAMENTO invece di un taglio»
e «Prima del banco: lo screen di MECCANISMO».

## Cosa deve contenere il file

```python
NOME    = "..."        # uguale al nome del file
IPOTESI = "..."        # cosa si sta dicendo del mercato, in una frase
PERCHE  = "..."        # perché val la pena provarlo, coi numeri che lo motivano
def tiene(d, m): ...   # un TAGLIO
def priorita(d, m): ...# un ORDINAMENTO (più alto = il posto prima)
```

Più una cosa che il banco non controlla e che è la metà del valore del file:
**nell'intestazione si scrive come si demolisce l'ipotesi, PRIMA di vedere i numeri** — quali
controlli deve passare, su quale finestra è stato scelto il candidato e con quale data, e la
**condanna**: la condizione, scritta prima, al verificarsi della quale la sorgente è chiusa e
non si chiede un'altra soglia. Con l'edge a zero la condanna si scrive sul **percentile
contro il metro**, non sul delta contro il base: il base è lui stesso una estrazione della
lotteria (in `con26` l'alfabeto di oggi sta al 57° percentile delle sue permutazioni).

## Quelli che ci sono

**Tagli** (`--regola`): `nulla` e `stoch_alto` sono i due collaudi del giudice, non ipotesi.
`stoch_estremi`, `mercato_mosso`, `mercato_concorde`, `mercato_giu_e_mosso`, `fine_giornata`,
`accordo_tassi`, `accordo_tassi_forte`, `accordo_petrolio` sono i candidati della tornata
`dic26b` — **sei bocciati, nessuno promosso**: con i posti pieni al 60-65% un filtro
rimescola invece di tagliare.

**Ordinamenti** (`--ordine`), tutti su `gbm_fisso` e tutti con il verdetto nel quaderno:

| file | esito |
|---|---|
| `posto_al_fresco` | **non_misurabile** — la priorità non varia (ritardo 0 sul 97,0% dei candidati): no-op, non ipotesi smentita |
| `posto_allo_scivolato` | **bocciata** — `con26` 45,3°, sotto la mediana del caso, pur facendo +169,14$ appaiati e `live26` t 2,41 |
| `posto_al_cervello` | **bocciata** — `sco26` 96° (p 0,040) e `con26` **20°**: la convinzione del cervello `boostsez` sui segnali di `gbm_fisso` non ordina |
| `posto_al_solitario` | il verdetto sta nel diario [`tornate/dic26b/doppio.md`](../tornate/dic26b/doppio.md) |

Il quaderno (`../quaderno.jsonl`) è **append-only**: un verdetto scritto non si riscrive, le
correzioni sono voci nuove che citano la vecchia.
