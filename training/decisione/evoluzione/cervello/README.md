# `cervello/` — i cervelli nuovi della tornata `dic26b`

> Il pezzo CERVELLO della tornata `dic26b`: **un cervello nuovo** su `gbm_fisso`, non un
> filtro e non un riaddestramento. Esce una **griglia di previsioni** giudicabile da
> `banco.verdetto_griglia`, più il file del modello e la sua `fine_addestramento`.
>
> Il quaderno del pezzo, con le ipotesi scritte **prima** dei numeri e come si demoliscono,
> è in [`../tornate/dic26b/cervello.md`](../tornate/dic26b/cervello.md). Qui c'è solo cosa
> fa ogni file e come si lancia.

## Perché questa cartella esiste invece di `banco.py --modello`

`banco.py --modello` carica il checkpoint passando da `posti.previsioni`, che costruisce la
riga di formule come `alpha_features(df) + extra_features(df)` ristretta a `ck["cols"]`,
dove `df` sono le candele di **quel** titolo. Una colonna che viene da TLT, o dalla sezione
trasversale dei 77, non è in quelle due funzioni: fa `KeyError`. E `posti.py` non si tocca
— è il simulatore validato al 99,8% e lo leggono gli altri pezzi della tornata.

Quindi: **il produttore di griglia è qui, i criteri restano nel banco.** `giudica.py` usa
`banco.py` come libreria (`griglia_di_base`, `conto_griglia`, `calibra_soglia`,
`griglie_finte`, `per_periodo`, `appaiato`, `potenza`, `sovrapposizione`,
`verdetto_griglia`, `quaderno_griglia`) e **non applica nessun criterio proprio**: il
verdetto lo scrive `banco.verdetto_griglia`.

**Il controllo che rende credibile tutto il resto.** `griglia.previsioni` applicata a
`gbm_fisso` stesso dà la **stessa `P` bit a bit** di `posti.previsioni` (470.797 celle,
maschere identiche, differenza massima 0,0, `soglia_5` 0,0624 contro 0,0624). Se cambi
qualcosa in `griglia.py`, **rifai quel controllo** — è in `tornate/dic26b/cervello.md` §3.

## I file

| File | Cosa fa |
|---|---|
| `esterni.py` | le colonne di TLT/GLD/USO/VIXY dalla tabella `esterni` dei DB IEX; indicatori calcolati **sulle loro candele**, con l'unica copia `shared/indicators/calculate.add_indicators`, e agganciati con `merge_asof` (mai «sposto di N passi») |
| `trasversali.py` | le colonne dalla sezione dei 77 titoli (`mkt_ret_1`, `rel_ret_1`, `set_ret_1`, …): un numero **per titolo**, che nessun cancello trasversale può esprimere |
| `dataset.py` | il dataset: candele IEX, i due DB uniti per titolo **prima** delle formule, `STRIDE = 4`, taglio `2025-06-30`, cache in `$TMPDIR` |
| `prevaglio.py` | il pre-vaglio delle colonne nuove: il rientro è condizionale? Solo sul **train**, errore standard **per giornata** |
| `allena.py` | gli addestramenti LightGBM, gli stessi iperparametri di `gbm_predittore`, `fine_addestramento` e `feed` nel pickle |
| `griglia.py` | la `P` di un cervello sulla griglia del banco, ricalcolando **solo `P`** |
| `giudica.py` | il banco come libreria, verdetto e voce nel quaderno |

## Comandi

```bash
cd /Users/marcofilannino/Desktop/ai_market_predictor && source .venv/bin/activate

python training/decisione/evoluzione/cervello/dataset.py                  # la cache (~16 s)
python training/decisione/evoluzione/cervello/prevaglio.py                # il pre-vaglio
python training/decisione/evoluzione/cervello/allena.py --ricetta tutte --salva
python training/decisione/evoluzione/cervello/giudica.py --cervello orariosez
python training/decisione/evoluzione/cervello/giudica.py --cervello tutti --veloce
```

`--veloce` = 30 griglie finte, per sviluppo. **Un verdetto vale solo a 150** (è
`banco.RIPETIZIONI`, uno dei criteri impronta-tati).

## Le ricette

Ognuna cambia **una cosa sola** rispetto a quella sopra, così per sottrazione siano
leggibili. `gbm_fisso` resta vivo e intatto: è il metro esterno.

| ricetta | colonne | bersaglio | ore | cosa isola |
|---|---|---|---|---|
| `iex` | 29 | rendimento % | tutte | **il feed** (`gbm_fisso` è allenato su SIP) |
| `iexatr` | 29 | % / ATR proprio | tutte | la forma del bersaglio, in regressione |
| `segno` | 29 | segno, peso \|%\| | tutte | **la forma del bersaglio** |
| `sezione` | 29+7 | segno | tutte | **le colonne trasversali** |
| `sezest` | 29+7+3 | segno | tutte | le colonne esterne |
| `orario` | 29 | segno | 9:15–15:00 | **le ore su cui si impara** |
| `orariosez` | 29+7 | segno | 9:15–15:00 | ore + colonne trasversali |
| `orariopct` | 29 | rendimento % | 9:15–15:00 | le ore, in regressione |

## Regole rispettate

- **`fine_addestramento` nel checkpoint**, non solo sulla riga di comando: `2025-06-30`
  (= `training/config.TRAIN_END`). Con quel taglio `sco26`, `con26`, `nuovo` e la finestra
  live restano **tutti** fuori dall'addestramento, e `verdetto_griglia` lo dichiara.
- **Nomi con timeframe e orizzonte**, in una cartella nuova (`models/dic26b/`): nessun
  file di `models/` viene sovrascritto, `models/predittore_gbm_15m_h2.pkl` meno che mai
  (è la maschera di finitezza di tutti i confronti, `posti._colonne_del_gbm`).
- **Split per data, mai a caso.** Train ≤ 2025-06-30, validazione = `2sem25` (la stessa su
  cui `gbm_fisso` ha scelto i suoi 277 alberi e la sua soglia), esame = 2026.
- **Confronto a pari selettività** (5%) **e** a pari numero di operazioni.
- **lordo = netto**: nessuna commissione ipotetica, mai. Nel `filtro_*.json` le due chiavi
  di `netti` sono lo stesso lordo, e c'è scritto perché.
- `OMP_NUM_THREADS=1` prima di qualunque import di torch, in ogni file: LightGBM e torch
  nello stesso processo danno un SIGSEGV secco, senza eccezione Python.
- **Niente toccato**: `banco.py`, `posti.py`, `matrici.py`, i motori di produzione, `META`,
  nessun ri-scarico di storico, nessun Hetzner, nessun deploy.
