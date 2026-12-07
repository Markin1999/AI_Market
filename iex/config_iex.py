"""
Percorsi e date del mondo IEX.

Perché esiste: i motori dei conti virtuali girano col feed IEX (il default di Alpaca,
nessun `--feed` nei servizi su Hetzner), mentre i modelli sono allenati sul DB SIP.
Qui si ricostruisce lo stesso percorso dati — candele → indicatori → formule → modello —
ma sulle candele che il bot vede DAVVERO.

Il DB SIP (`data/raw/market.duckdb`) non viene mai toccato.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# --- dati ---------------------------------------------------------------
DB_IEX = ROOT / "data" / "raw" / "market_iex.duckdb"        # addestramento: ago 2020 → dic 2025
DB_IEX_TEST = ROOT / "data" / "raw" / "market_iex_2026.duckdb"   # esame: solo 2026, mai in training

INIZIO_STORIA = "2020-08-01"    # prima non c'è storico IEX su Alpaca (verificato)
FINE_ADDESTRAMENTO = "2025-12-31"
INIZIO_TEST = "2026-01-01"
GIORNI_RISCALDAMENTO = 120      # candele scaricate prima di `dal` per far partire ema_200 & co.

# --- divisione temporale (identica al progetto: training/config.py) ------
TRAIN_END = "2025-06-30"
VAL_END = "2025-12-31"

# --- artefatti ----------------------------------------------------------
MODELS_IEX = ROOT / "models" / "iex"
DECISIONE_IEX = MODELS_IEX / "decisione"
DATI_IEX = ROOT / "data" / "processed" / "iex"
LOG_DIR = ROOT / "logs"

# --- orario in cui il motore virtuale può aprire (ora di New York) ------
# il giro delle 9:30:30 vede chiusa la candela delle 9:15; l'ultimo giro che apre è
# quello delle 15:15:30 (oltre mancherebbero meno di 31 min alla chiusura)
FUSO = "America/New_York"
PRIMA_CANDELA_SEGNALE = 9 * 60 + 15
ULTIMA_CANDELA_SEGNALE = 15 * 60
APERTURA_REGOLARE = 9 * 60 + 30
CHIUSURA_REGOLARE = 16 * 60


def logger(nome, file_log):
    import logging
    LOG_DIR.mkdir(exist_ok=True)
    # force=True: ricette.py configura il logging al momento dell'import (anche lui con
    # force=True) e ci porterebbe via i log
    logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S",
                        handlers=[logging.StreamHandler(), logging.FileHandler(LOG_DIR / file_log)],
                        force=True)
    return logging.getLogger(nome)
