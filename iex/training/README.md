# `iex/training/` — ricetta e filtro, sui dati IEX

## `ricette_iex.py` — la scala del laboratorio

Rifà la scala di `training/predittore/formule/laboratorio/ricette.py` (da cui importa
`train`, `predict`, `giudica`, `extra_features`: qui si riscrive solo la lettura dei dati)
leggendo `market_iex.duckdb`.

| Gradino | Cosa aggiunge |
|---|---|
| V0 | ricetta originale, nessun accorgimento |
| V1 | igiene: stop anticipato, weight decay, seme fisso |
| V2 | bersaglio in unità di ATR |
| V3 | bersaglio = residuo rispetto al mercato |
| V4 | àncore intraday |
| V5 | media di 5 semi sulla ricetta ATR → modello salvato |
| **V6** | **ricetta ATR senza le formule sul volume** (`rel_vol`, `dollar_vol_log`, `cmf`, `mfi`, `dist_vwap`) → secondo modello salvato |

V6 esiste per una ragione precisa: sui **prezzi** IEX e SIP coincidono, è il **volume** a
essere diverso. Se il modello regge senza guardare il volume, la scelta del feed smette di
essere un problema.

Come si legge la scala: siccome il 2026 è l'esame e sta in un altro DB, ogni gradino viene
giudicato sulla **seconda metà della validazione**, con la soglia presa sulla prima metà.

## `filtro_confidenza_iex.py` — quando fidarsi

Per ogni livello di selettività (10%, 5%, 2%, 1% — soglie salvate dentro il `.pt`, calcolate
sulle sole candele 9:15–15:00 di New York) rigioca il **conto virtuale** con le regole vere
di `motore_virtuale.py`, riusando il simulatore di `training/decisione/confronto_feed/`:
$1.000 fissi, max 10 posizioni, una per titolo, titoli in ordine alfabetico, uscita a 30 min.

- **Scelta** sulla validazione (lug–dic 2025), mai sull'esame.
- **Esame** sul 2026, riportando tutti i livelli ma senza usarli per scegliere.
- Guadagno lordo, con accanto la versione con lo stop informativo a −$6.

Uscite: `models/iex/decisione/filtro_formule_atr_iex.json` (soglia scelta e tabella
completa) e i CSV giornalieri in `data/processed/iex/`.

Il periodo d'esame è **aperto** (`PERIODI` contiene `("2026-01-01", None)`): rilanciarlo
mesi dopo estende l'esame fin dove arriva il DB, senza toccare niente. Ma **sovrascrive**
sempre gli stessi nomi: prima di rilanciarlo si mette da parte quello che c'è (vedi
`data/processed/iex/snapshot_2026-09-27/`, la copia della misura di settembre).

## `confronto_appaiato_iex.py` — chi dei due vince, e se la differenza esiste

Il filtro di confidenza dice quanto rende ogni modello; questo dice se la **differenza**
fra due modelli è reale. Gioca sulle stesse candele IEX il modello nato su IEX
(`soglie["10.0"]`) e il modello SIP in produzione (`soglia_5` — quella che `formule_atr`
usa davvero sui conti virtuali, non quella che il filtro sceglierebbe per lui), poi fa il
**confronto appaiato giorno per giorno** su tre finestre: il 2026 intero, il pezzo già
misurato il 27/09 (→25/09) e i **giorni freschi** dopo quella misura, isolati. Per
ciascuna: operazioni al giorno, $/operazione, % vinte, differenza media appaiata, t e p,
più la **sovrapposizione delle operazioni** (stesso titolo e stesso istante d'ingresso).

Le soglie non si confrontano fra modelli (sono in unità di ATR diverse): si confronta a
pari **selettività**, o meglio ciascuno con la soglia che porterebbe in produzione.

Uscita: `data/processed/iex/appaiato_iex_vs_sip.json` e i CSV `appaiato_trade_*.csv`.

Verdetto del 05/12/2026 (`quaderno.jsonl` → `cervello_iex_su_giorni_freschi`): sui 49
giorni freschi il segno si rovescia (IEX −$75, SIP +$107) e la differenza appaiata è
indistinguibile da zero in tutte le finestre — media +$2,31/giorno contro $71,25 di
deviazione standard, cioè ~15 anni di borsa per arrivare a |t| = 2.

```bash
python iex/training/ricette_iex.py --tickers 10       # prova rapida
python iex/training/ricette_iex.py --salva            # giro completo
python iex/training/filtro_confidenza_iex.py          # --modello novol | sip_attuale
python iex/training/confronto_appaiato_iex.py         # il confronto appaiato fra IEX e SIP
```
