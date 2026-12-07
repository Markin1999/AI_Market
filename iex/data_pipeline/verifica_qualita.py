"""
Controllo qualità del DB IEX — prima di addestrarci sopra.

Risponde a: la copertura è stabile negli anni? Ci sono giorni di borsa mancanti? Quante
candele al giorno vede IEX rispetto alle 26 di una seduta piena? Quanta roba c'è fuori
orario (su SIP è ~44% delle candele, su IEX pochissimo: è il motivo per cui la soglia
calcolata "su tutte le ore" su IEX non fa il danno che fa su SIP)?
E soprattutto: nel DB di addestramento non deve esserci NULLA del 2026.

    python iex/data_pipeline/verifica_qualita.py
    python iex/data_pipeline/verifica_qualita.py --esame     # controlla il DB del 2026
"""
import sys
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from iex.config_iex import (DB_IEX, DB_IEX_TEST, FINE_ADDESTRAMENTO, FUSO,
                            APERTURA_REGOLARE, CHIUSURA_REGOLARE, logger)

log = logger("iex_dati", "iex_dati.log")

import numpy as np
import pandas as pd
import duckdb


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--esame", action="store_true", help="controlla market_iex_2026.duckdb")
    args = ap.parse_args()
    db = DB_IEX_TEST if args.esame else DB_IEX

    conn = duckdb.connect(str(db), read_only=True)
    df = conn.execute("SELECT ticker, ts, close, volume FROM candles").df()
    conn.close()
    log.info("=" * 70)
    log.info(f"QUALITÀ DB IEX — {db.name} · {len(df):,} candele · {df['ticker'].nunique()} titoli")

    ny = df["ts"].dt.tz_localize("UTC").dt.tz_convert(FUSO)
    minuti = ny.dt.hour * 60 + ny.dt.minute
    regolare = (minuti >= APERTURA_REGOLARE) & (minuti < CHIUSURA_REGOLARE)
    df = df.assign(giorno=ny.dt.date, anno=ny.dt.year, regolare=regolare)

    log.info(f"  fuori orario: {(~regolare).mean() * 100:.1f}% delle candele "
             f"(su SIP è ~44%: su IEX quasi tutto succede a mercato aperto)")

    per_anno = df[df.regolare].groupby("anno").agg(
        candele=("close", "size"), titoli=("ticker", "nunique"), giorni=("giorno", "nunique"))
    per_anno["candele_giorno_titolo"] = (per_anno.candele / per_anno.giorni / per_anno.titoli).round(1)
    log.info("  copertura a mercato aperto, per anno (una seduta piena = 26 candele):")
    log.info("\n" + per_anno.to_string())

    # giorni di borsa: quelli in cui almeno metà dei titoli ha candele regolari
    per_giorno = df[df.regolare].groupby("giorno")["ticker"].nunique()
    borsa = per_giorno[per_giorno >= df["ticker"].nunique() / 2]
    attesi = pd.bdate_range(min(borsa.index), max(borsa.index)).date
    mancanti = sorted(set(attesi) - set(borsa.index))
    log.info(f"  giorni di borsa: {len(borsa)} · giorni feriali senza dati: {len(mancanti)} "
             f"(comprese le festività USA) → {[str(g) for g in mancanti[:8]]}…")
    scarsi = per_giorno[(per_giorno > 0) & (per_giorno < df['ticker'].nunique() / 2)]
    if len(scarsi):
        log.info(f"  ⚠️ giorni con pochi titoli (< metà): {len(scarsi)} → {[str(g) for g in scarsi.index[:5]]}")

    copertura = df[df.regolare].groupby(["ticker", "giorno"]).size().groupby("ticker").mean()
    log.info(f"  candele al giorno per titolo: mediana {copertura.median():.1f} · "
             f"peggiori {copertura.nsmallest(3).round(1).to_dict()} · "
             f"migliori {copertura.nlargest(3).round(1).to_dict()}")

    if not args.esame:
        oltre = (df["ts"] > pd.Timestamp(FINE_ADDESTRAMENTO) + pd.Timedelta(days=1)).sum()
        log.info(f"  candele dopo il {FINE_ADDESTRAMENTO} nel DB di addestramento: {oltre} "
                 f"({'OK' if oltre == 0 else '⚠️ VANNO TOLTE: il 2026 è l esame'})")
    vuoti = df[df["close"].isna() | (df["volume"] < 0)]
    log.info(f"  righe con prezzo mancante o volume negativo: {len(vuoti)}")


if __name__ == "__main__":
    main()
