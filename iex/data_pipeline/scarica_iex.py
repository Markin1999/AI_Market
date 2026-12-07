"""
Passo 1 del mondo IEX — scarica lo storico delle candele 15 min col feed IEX e calcola
gli indicatori, esattamente come fa data_pipeline/download_history.py con Polygon/SIP.

Due database distinti, di proposito:
  data/raw/market_iex.duckdb        ago 2020 → 31/12/2025   (addestramento e validazione)
  data/raw/market_iex_2026.duckdb   dal 01/01/2026          (esame, mai usato per allenare)

Prima di `--dal` scarica comunque GIORNI_RISCALDAMENTO giorni di candele in più: servono a
far partire gli indicatori lunghi (ema_200 & co.), ma non vengono inserite nel DB.

    python iex/data_pipeline/scarica_iex.py                      # addestramento, tutti i 77
    python iex/data_pipeline/scarica_iex.py --esame              # solo il 2026, nell'altro DB
    python iex/data_pipeline/scarica_iex.py --ticker AAPL        # un titolo solo
    python iex/data_pipeline/scarica_iex.py --resume             # riprende un giro interrotto
"""
import sys
import time
import argparse
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from iex.config_iex import (DB_IEX, DB_IEX_TEST, INIZIO_STORIA, FINE_ADDESTRAMENTO, INIZIO_TEST,
                            GIORNI_RISCALDAMENTO, logger)

log = logger("iex_dati", "iex_dati.log")

import pandas as pd
import duckdb

from data_pipeline.download_history import (init_db, already_downloaded, save_to_db)
from operativo import broker_alpaca as br
from shared.config.settings import TICKER_TO_SECTOR
from shared.indicators.calculate import add_indicators

PAUSA = 0.3        # Alpaca free: 200 chiamate/min — con questa pausa si sta larghi


def scarica_barre(ticker, inizio, fine):
    """Tutte le candele 15 min IEX nel periodo (pre e dopo mercato inclusi, come le vede
    il motore live: stesso endpoint di broker_alpaca.recent_bars)."""
    barre, token = [], None
    while True:
        q = {"timeframe": "15Min", "start": f"{inizio}T00:00:00Z", "end": f"{fine}T23:59:59Z",
             "feed": "iex", "limit": 10000, "sort": "asc"}
        if token:
            q["page_token"] = token
        stato, d = br._req("GET", f"{br.DATA}/v2/stocks/{ticker}/bars?" + urllib.parse.urlencode(q))
        if stato != 200:
            raise RuntimeError(f"{ticker}: Alpaca ha risposto {stato} ({d})")
        barre.extend(d.get("bars") or [])
        token = d.get("next_page_token")
        if not token:
            break
        time.sleep(PAUSA)
    if not barre:
        return pd.DataFrame()
    df = pd.DataFrame(barre).rename(columns={
        "t": "ts", "o": "open", "h": "high", "l": "low", "c": "close", "v": "volume", "vw": "vwap"})
    df["ts"] = pd.to_datetime(df["ts"], utc=True).dt.tz_localize(None)
    return df[["ts", "open", "high", "low", "close", "volume", "vwap"]].sort_values("ts").drop_duplicates("ts")


def prepara(ticker, df, dal):
    """Indicatori sulla serie completa (riscaldamento incluso), poi tiene solo da `dal` in poi."""
    df = add_indicators(df.reset_index(drop=True))
    df = df[df["ts"] >= pd.Timestamp(dal)].reset_index(drop=True)
    df["ticker"] = ticker
    df["sector"] = TICKER_TO_SECTOR.get(ticker, "Unknown")
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--esame", action="store_true", help="scarica il 2026 nel DB d'esame separato")
    ap.add_argument("--ticker", help="un solo titolo")
    ap.add_argument("--resume", action="store_true", help="salta i titoli già nel download_log")
    ap.add_argument("--dal", default=None, help="YYYY-MM-DD (default: inizio storia o 2026-01-01)")
    ap.add_argument("--al", default=None, help="YYYY-MM-DD (default: fine addestramento o oggi)")
    args = ap.parse_args()

    db = DB_IEX_TEST if args.esame else DB_IEX
    dal = args.dal or (INIZIO_TEST if args.esame else INIZIO_STORIA)
    al = args.al or (str(pd.Timestamp.now(tz="UTC").date()) if args.esame else FINE_ADDESTRAMENTO)
    inizio_scarico = str((pd.Timestamp(dal) - pd.Timedelta(days=GIORNI_RISCALDAMENTO)).date())

    tickers = [args.ticker] if args.ticker else sorted(TICKER_TO_SECTOR)
    db.parent.mkdir(parents=True, exist_ok=True)
    conn = duckdb.connect(str(db))
    init_db(conn)
    log.info("=" * 70)
    log.info(f"SCARICO IEX → {db.name} · {len(tickers)} titoli · dal {dal} al {al} "
             f"(riscaldamento dal {inizio_scarico})")

    t0, totale = time.time(), 0
    for i, tk in enumerate(tickers, 1):
        if args.resume and already_downloaded(conn, tk):
            log.info(f"  {tk}: già presente, salto"); continue
        try:
            grezze = scarica_barre(tk, inizio_scarico, al)
            if grezze.empty:
                log.info(f"  {tk}: nessuna candela"); continue
            df = prepara(tk, grezze, dal)
            if df.empty:
                log.info(f"  {tk}: nessuna candela dopo {dal}"); continue
            save_to_db(conn, df, tk)
            totale += len(df)
            log.info(f"  {tk} ({i}/{len(tickers)}): {len(df):,} candele "
                     f"({df['ts'].min().date()} → {df['ts'].max().date()})")
        except Exception as e:
            log.info(f"  ⚠️ {tk}: saltato ({type(e).__name__}: {e})")
        time.sleep(PAUSA)

    n, da, a = conn.execute("SELECT COUNT(*), MIN(ts), MAX(ts) FROM candles").fetchone()
    conn.close()
    log.info(f"  ✓ inserite {totale:,} candele · nel DB ora {n:,} · dal {da} al {a} "
             f"· {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
