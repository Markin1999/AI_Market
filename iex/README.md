# `iex/` — il mondo costruito sulle candele che il bot vede davvero

> I motori dei conti virtuali su Hetzner scaricano le candele col feed **IEX** (il default
> di Alpaca: nessun `--feed` nei servizi), mentre tutti i modelli sono allenati sul DB
> **SIP** (`data/raw/market.duckdb`). IEX vede circa il **5% degli scambi**: i prezzi sono
> gli stessi (1,9 punti base di differenza mediana), ma il volume no, e diverse formule del
> modello sono costruite sul volume. Misurato: solo l'**1% dei segnali** coincide tra i due
> feed, e il conto fa **63 operazioni al giorno su IEX contro 11 su SIP**
> (vedi `training/decisione/confronto_feed/`).
>
> Qui si rifà lo stesso percorso — candele → indicatori → formule → modello → filtro —
> **partendo dalle candele IEX**, così il bot deciderà sugli stessi dati su cui ha imparato.
> Il DB SIP non viene mai toccato.

## Struttura (rispecchia quella del progetto)

| Cartella / file | Cosa fa |
|---|---|
| `config_iex.py` | percorsi (DB IEX, `models/iex`), date di split, orario in cui il motore apre |
| `data_pipeline/scarica_iex.py` | scarica le candele 15 min IEX dei 77 titoli e calcola i 45 indicatori |
| `data_pipeline/verifica_qualita.py` | copertura per anno e titolo, giorni mancanti, controllo che il 2026 non sia nel DB di addestramento |
| `training/ricette_iex.py` | la scala del laboratorio V0→V5 sui dati IEX, più **V6: la stessa ricetta senza le formule sul volume** |
| `training/filtro_confidenza_iex.py` | soglie di selettività 10/5/2/1%, scelta sulla validazione e esame sul 2026 |

Artefatti in `models/iex/` (modelli e filtri) e `data/processed/iex/` (CSV dei conti simulati).

## Due database, di proposito

| File | Periodo | A cosa serve |
|---|---|---|
| `data/raw/market_iex.duckdb` | ago 2020 → 31/12/2025 | addestramento e validazione |
| `data/raw/market_iex_2026.duckdb` | dal 01/01/2026 | **solo esame**, non entra mai nell'addestramento |

Lo storico IEX su Alpaca parte da **agosto 2020** (verificato: luglio 2020 e prima non
esiste), quindi copre dieci mesi in più del DB SIP, che parte dal 9 giugno 2021.

## Comandi

```bash
python iex/data_pipeline/scarica_iex.py                 # storico di addestramento (~45 min)
python iex/data_pipeline/scarica_iex.py --esame         # il 2026, nel DB separato
python iex/data_pipeline/verifica_qualita.py            # controllo qualità (--esame per l'altro DB)
python iex/training/ricette_iex.py --salva              # la scala delle ricette, salva i modelli
python iex/training/filtro_confidenza_iex.py            # soglie: scelta su validazione, esame sul 2026
```

Prova rapida prima di un giro lungo: `--ticker AAPL` per lo scarico, `--tickers 10` per l'addestramento.

## Regole rispettate

- **Split per data, mai a caso**: addestramento fino al 30/06/2025, validazione fino al
  31/12/2025, esame sul 2026 — le stesse date di `training/config.py`.
- **Nomi dei modelli con timeframe e orizzonte**: `predittore_formule_atr_iex_15m_h2.pt`,
  niente sovrascritture del modello SIP.
- **Soglia calcolata dove serve**: solo sulle candele 9:15–15:00 di New York, cioè quando il
  motore può davvero aprire. Sul modello SIP attuale la soglia era presa su tutte le ore, ed
  è il motivo per cui a mercato aperto quel modello resta quasi muto.
- **Giudizio sui prezzi veri**: il conto simulato usa le regole di `motore_virtuale.py` ed è
  già stato validato contro il conto vero di Hetzner (99,8% delle operazioni ritrovate,
  correlazione giornaliera 0,95).
- **Guadagno lordo**: i conti virtuali non modellano commissioni, quindi nemmeno qui.

## Risultati (27/09/2026)

**Dati**: 2.703.848 candele di addestramento (ago 2020 → dic 2025) e 373.995 d'esame (2026),
77 titoli. Copertura 25,6–26,0 candele al giorno su 26 possibili, stabile in tutti gli anni;
solo lo 0,6–1,6% delle candele è fuori orario (su SIP è ~44%).

**La scala delle ricette su IEX** (giudizio sulla seconda metà della validazione, soglia presa
sulla prima): tutte le varianti stanno intorno al 50% di direzioni azzeccate, con vantaggi
minuscoli (V2 ATR: 52,9% preciso e +0,029%/operazione al 5% di selettività). Niente a che
vedere coi numeri della scala su SIP — che però erano misurati su un banco diverso.

**Il conto simulato** ($10.000, 10 posti, 30 min, regole di `motore_virtuale.py`):

| Modello | Selettività scelta su validazione | 2026 (esame) | Con stop −$6 | Operazioni/giorno | Vinte |
|---|---|---|---|---|---|
| **ATR nato su IEX** | 10% | **+$436 (+4,4%)** | +$1.452 | 80,7 | 50,5% |
| ATR IEX senza volume | 10% | +$70 (+0,7%) | +$1.174 | 74,8 | 50,2% |
| SIP attuale, sua soglia di produzione (5%) | — | −$284 | +$62 | 62,7 | 50,2% |
| SIP attuale, soglia scelta su validazione (2%) | 2% | −$513 | −$34 | 24,0 | 49,3% |

**Ma il vantaggio non è dimostrato:**
- t di Student sui risultati giornalieri del modello IEX: **0,52** (serve ~2). Media
  +$2,37 al giorno con oscillazione di $61.
- **Discesa massima −$897**, il doppio del guadagno finale.
- **Instabile al variare della soglia**: 10% → +$436, 5% → −$554, 2% → −$0,09, 1% → −$137.
- **Perde proprio nel periodo in cui il conto vero guadagna**: 27/07 → 25/09 fa −$578,
  mentre il conto live ha fatto +$273 (la simulazione del modello SIP alla sua soglia di
  produzione dà +$255 nello stesso periodo: il simulatore è fedele).

**Lo stop informativo a −$6** migliora tutti i modelli IEX di circa $1.000 sul 2026. È il
segnale più netto emerso, e vale la pena studiarlo a parte: qui è calcolato sui minimi e
massimi delle candele, quindi è una stima, non una promessa.

**Conclusione**: il modello nato su IEX batte quello attuale sul 2026 intero, ma il suo
guadagno non si distingue dal caso e svanisce negli ultimi due mesi. Non è materiale da
mettere in produzione così com'è.
