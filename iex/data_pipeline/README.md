# `iex/data_pipeline/` — le candele IEX

Stesso mestiere di `data_pipeline/` (che scarica SIP da Polygon e aggiorna da Alpaca), ma
col feed **IEX**, quello che i motori usano dal vivo. Riusa lo schema della tabella
`candles`, `save_to_db` e `init_db` dell'originale, e `shared/indicators/calculate.py` per
i 45 indicatori: una copia sola del calcolo, come da regola del progetto.

```bash
python iex/data_pipeline/scarica_iex.py                  # ago 2020 → dic 2025 → market_iex.duckdb
python iex/data_pipeline/scarica_iex.py --esame          # dal 2026 → market_iex_2026.duckdb
python iex/data_pipeline/scarica_iex.py --ticker AAPL    # un titolo solo (prova)
python iex/data_pipeline/scarica_iex.py --resume         # riprende un giro interrotto
python iex/data_pipeline/verifica_qualita.py             # qualità (aggiungi --esame per il 2026)
```

**Dettagli che contano**

- Prima della data di inizio scarica altri 120 giorni di candele (`GIORNI_RISCALDAMENTO`)
  solo per far partire gli indicatori lunghi (ema_200): quelle candele non finiscono nel DB.
- Candele complete di pre e dopo mercato, come le vede il motore live — ma su IEX sono
  pochissime (~1,6% del totale, contro ~44% su SIP).
- `INSERT OR IGNORE`: rilanciare lo script non duplica e non sovrascrive niente.
- Un titolo che dà errore viene saltato con un avviso, senza fermare il giro.
- Tempo: circa 35 secondi a titolo, quindi ~45 minuti per tutti e 77.
