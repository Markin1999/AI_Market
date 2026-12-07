"""
La leva "cervello" delle tornate — il predittore ATR riallenato su TUTTE le candele IEX
disponibili fino a una data scelta, passata come parametro.

**Perché si riallena su IEX: per coerenza del percorso dati, non per un vantaggio.**
Il bot decide su candele IEX, quindi deve imparare su candele IEX. Il +$436 che il modello
IEX di settembre segnava sul 2026 NON era un vantaggio: riesteso al 04/12 fa +$361 contro
−$177 del modello SIP in produzione, differenza appaiata +$2,31/giorno con sd $71,25
(t = 0,49, p = 0,62), e sui 49 giorni freschi mai misurati il segno si rovescia (IEX −$75,
SIP +$107, t = −0,30). Qui non si promette un miglioramento: si rifà il modello sui dati
giusti e si misura quanto la differenza sia distinguibile dal rumore di riaddestramento.

Perché un file nuovo e non una modifica a `ricette_iex.py`: quello pesca solo da `DB_IEX`
(ago 2020 → dic 2025) e legge le date di taglio da `iex/config_iex.py`, che è letto anche
da `matrici.py` e dal banco. Spostare quelle costanti per riallenare invaliderebbe in
silenzio ogni confronto storico del progetto: la data di taglio deve essere un
**parametro locale**, mai una costante globale. Qui si riusa tutto quello che si può da
`ricette_iex.py`/`ricette.py` (`train`, `predict`, `extra_features`, `H`, `STRIDE`,
`SEMI`, `HIDDEN`, `EXTRA_COLS`, `soglie_orario_borsa`) senza toccarli.

Cosa cambia rispetto al modello IEX del 27/09, a parità di ricetta (V5 ATR, 5 semi):

  dati      i due DB IEX **uniti** per titolo prima di calcolare le formule (così le
            medie mobili non ripartono da zero il 2 gennaio 2026), tagliati a `--taglio`
  split     sempre per data, mai a caso: addestramento fino all'inizio della validazione,
            validazione nella coda, e la **data di taglio è la fine della validazione**
  soglie    quantili di |previsione| sulla validazione contando SOLO le candele in cui il
            motore può davvero aprire (9:15–15:00 di New York), come
            `filtro_confidenza_iex.py`: è il difetto noto del modello in produzione, la
            cui `soglia_5` è un quantile su tutte le ore e lo rende quasi muto a mercato
            aperto
  checkpoint porta `fine_addestramento` (data ISO del taglio) e `feed`. Senza il primo un
            modello allenato sul 2026 rende carta straccia ogni misura fatta sul 2026 e
            nessuno può accorgersene

Misura anche **quanto differiscono i cinque semi fra loro**: con il 2,3% di candele in più
rispetto a settembre, qualunque differenza va letta contro il rumore di riaddestramento,
non spacciata per "dati nuovi".

    python iex/training/riallena.py --taglio 2026-12-04 --salva
    python iex/training/riallena.py --taglio 2026-06-30 --salva
    python iex/training/riallena.py --taglio 2026-06-30 --tickers 5    # prova rapida
"""
import sys
import json
import time
import argparse
import datetime as dt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import pandas as pd
import duckdb
import torch

# ricette.py e ricette_iex.py configurano il logging al loro import (con force=True):
# vanno importati PRIMA, altrimenti ci portano via i log
from training.predittore.formule.laboratorio.ricette import (
    extra_features, train, predict, H, STRIDE, SEMI, HIDDEN, EXTRA_COLS)
from iex.training.ricette_iex import soglie_orario_borsa, SELETTIVITA
from iex.config_iex import (DB_IEX, DB_IEX_TEST, MODELS_IEX, FUSO,
                            PRIMA_CANDELA_SEGNALE, ULTIMA_CANDELA_SEGNALE, logger)

log = logger("iex_riallena", "iex_riallena.log")

from training.data.windows import load_clean_series
from training.predittore.formule.alpha_predittore import alpha_features, get_device

ROOT = Path(__file__).resolve().parents[2]
NOME_BASE = "predittore_formule_atr_iex_15m_h2"


def serie_unita(conn_tr, conn_te, ticker, taglio):
    """Le candele di un titolo dai DUE DB IEX, in una sola serie continua fino al taglio.

    Si uniscono PRIMA di calcolare le formule: `alpha_features` ha finestre mobili di 20
    candele e usa indicatori già nel DB, ma `rel_vol`, `rv20` e `atr_chg` si calcolano qui.
    Leggere i due DB separatamente farebbe ripartire quelle finestre il 2 gennaio 2026 e
    butterebbe le prime candele del 2026 (o, peggio, le terrebbe sbagliate).
    """
    parti = [load_clean_series(conn_tr, ticker)]
    if conn_te is not None:
        parti.append(load_clean_series(conn_te, ticker))
    df = pd.concat(parti, ignore_index=True)
    df = df[df["ts"] <= pd.Timestamp(taglio) + pd.Timedelta(days=1)]
    df = df.drop_duplicates(subset="ts").sort_values("ts").reset_index(drop=True)
    return df


def costruisci(taglio, limite=None):
    """Tutte le candele IEX fino al taglio → formule, bersaglio, timestamp.

    Identica a `ricette_iex.costruisci` nella selezione dei campioni (stesso `STRIDE`,
    stessa maschera `finite` calcolata sul set COMPLETO di formule, àncore intraday
    incluse, così il dataset è confrontabile con quello del modello di settembre).
    Non calcola la media di mercato: serve solo al bersaglio "residuo", che qui non si usa.
    """
    conn_tr = duckdb.connect(str(DB_IEX), read_only=True)
    conn_te = duckdb.connect(str(DB_IEX_TEST), read_only=True) if str(taglio) >= "2026-01-01" else None
    tickers = [r[0] for r in conn_tr.execute(
        "SELECT DISTINCT ticker FROM candles ORDER BY ticker").fetchall()]
    if limite:
        tickers = tickers[:limite]
    Xl, Yl, Al, Tl = [], [], [], []
    for i, t in enumerate(tickers, 1):
        df = serie_unita(conn_tr, conn_te, t, taglio)
        n = len(df)
        if n < 60 + H:
            continue
        fe = pd.concat([alpha_features(df), extra_features(df)], axis=1)
        F = fe.to_numpy(np.float32)
        finite = np.isfinite(F).all(axis=1)
        close = df["close"].to_numpy(np.float64)
        ts = pd.to_datetime(df["ts"]).values.astype("datetime64[ns]")
        fwd = np.full(n, np.nan)
        fwd[:n - H] = close[H:] / close[:n - H] - 1.0
        ancore = np.arange(0, n, STRIDE)
        tieni = finite[ancore] & np.isfinite(fwd[ancore])
        a = ancore[tieni]
        Xl.append(F[a]); Yl.append(fwd[a] * 100.0)
        Al.append(F[a, fe.columns.get_loc("atr_pct")])
        Tl.append(ts[a])
        if i % 20 == 0 or i == len(tickers):
            log.info(f"  ...{t} ({i}/{len(tickers)})")
    conn_tr.close()
    if conn_te is not None:
        conn_te.close()
    X = np.concatenate(Xl)
    y = np.concatenate(Yl).astype(np.float32)
    atrp = np.concatenate(Al).astype(np.float32)
    T = np.concatenate(Tl)
    return X, y, atrp, T, fe.columns.tolist()


def rumore_fra_semi(PV, in_orario, selettivita=10.0):
    """Quanto differiscono i cinque semi fra loro — il metro naturale del rumore.

    Qualunque differenza fra il modello nuovo e quello di settembre va letta contro
    questo: cinque reti con la stessa ricetta e gli stessi dati, cambiato solo il seme,
    danno già previsioni diverse. Si guarda solo dove la soglia verrà usata (orario di
    borsa), e la sovrapposizione dei segnali con la soglia PROPRIA di ogni seme (a pari
    selettività, non a pari soglia: le soglie sono in unità di ATR e non si confrontano).
    """
    P = np.asarray([p[in_orario] for p in PV])
    soglie = [float(np.quantile(np.abs(p), 1 - selettivita / 100)) for p in P]
    seg = [np.abs(p) >= s for p, s in zip(P, soglie)]
    corr, direz, sovrap = [], [], []
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            corr.append(float(np.corrcoef(P[i], P[j])[0, 1]))
            direz.append(float((np.sign(P[i]) == np.sign(P[j])).mean() * 100))
            stesso = seg[i] & seg[j] & (np.sign(P[i]) == np.sign(P[j]))
            sovrap.append(float(stesso.sum() / max(seg[i].sum(), 1) * 100))
    ens = np.mean(P, 0)
    s_ens = float(np.quantile(np.abs(ens), 1 - selettivita / 100))
    seg_ens = np.abs(ens) >= s_ens
    sovrap_ens = [float((seg_ens & s & (np.sign(ens) == np.sign(p))).sum() / max(seg_ens.sum(), 1) * 100)
                  for p, s in zip(P, seg)]
    return {
        "selettivita_%": selettivita,
        "candele_in_orario": int(in_orario.sum()),
        "soglie_per_seme": [round(s, 4) for s in soglie],
        "soglia_media_su_dispersione": round(float(np.mean(soglie) / (np.std(soglie) + 1e-12)), 1),
        "correlazione_previsioni": {"min": round(min(corr), 3), "media": round(float(np.mean(corr)), 3),
                                    "max": round(max(corr), 3)},
        "stessa_direzione_%": {"min": round(min(direz), 1), "media": round(float(np.mean(direz)), 1),
                               "max": round(max(direz), 1)},
        "segnali_in_comune_fra_due_semi_%": {"min": round(min(sovrap), 1),
                                             "media": round(float(np.mean(sovrap)), 1),
                                             "max": round(max(sovrap), 1)},
        "segnali_ensemble_ritrovati_in_un_seme_%": {"min": round(min(sovrap_ens), 1),
                                                    "media": round(float(np.mean(sovrap_ens)), 1),
                                                    "max": round(max(sovrap_ens), 1)},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--taglio", required=True,
                    help="data ISO di fine addestramento = fine della validazione (es. 2026-12-04)")
    ap.add_argument("--mesi-validazione", type=int, default=6,
                    help="quanti mesi di coda fanno la validazione (default 6, come il progetto)")
    ap.add_argument("--tickers", type=int, default=None, help="limita a N titoli (prova rapida)")
    ap.add_argument("--semi", type=int, default=SEMI, help=f"quanti semi nella media (default {SEMI})")
    ap.add_argument("--salva", action="store_true", help="salva il modello in models/iex/")
    ap.add_argument("--sovrascrivi", action="store_true",
                    help="permette di sovrascrivere un .pt già esistente (per default rifiuta)")
    args = ap.parse_args()

    taglio = str(pd.Timestamp(args.taglio).date())
    inizio_val = str((pd.Timestamp(taglio) + pd.Timedelta(days=1)
                      - pd.DateOffset(months=args.mesi_validazione)).date())
    out = MODELS_IEX / f"{NOME_BASE}_tr{taglio}.pt"
    if args.salva and out.exists() and not args.sovrascrivi:
        raise SystemExit(f"{out} esiste già: i modelli non si sovrascrivono (usa --sovrascrivi)")

    dev = get_device()
    t0 = time.time()
    log.info("=" * 78)
    log.info(f"=== RIALLENAMENTO ATR su IEX — taglio {taglio} — device {dev} ===")
    log.info(f"  addestramento fino al {inizio_val} (escluso) · validazione {inizio_val} → {taglio}")

    X, y, atrp, T, cols = costruisci(taglio, args.tickers)
    base_cols = [c for c in cols if c not in EXTRA_COLS]      # la ricetta ATR: solo alpha_features
    i_base = [cols.index(c) for c in base_cols]

    giorno = pd.DatetimeIndex(T).strftime("%Y-%m-%d").to_numpy()
    tr = giorno < inizio_val
    va = (giorno >= inizio_val) & (giorno <= taglio)
    if tr.sum() == 0 or va.sum() == 0:
        raise SystemExit("split vuoto: controlla --taglio e --mesi-validazione")
    log.info(f"  {len(X):,} campioni · {len(cols)} formule ({len(base_cols)} nella ricetta ATR) · "
             f"train {tr.sum():,} ({giorno[tr].min()} → {giorno[tr].max()}) · "
             f"val {va.sum():,} ({giorno[va].min()} → {giorno[va].max()}) ({time.time() - t0:.0f}s)")

    ny = pd.DatetimeIndex(T).tz_localize("UTC").tz_convert(FUSO)
    minuti = np.asarray(ny.hour * 60 + ny.minute)
    in_orario = (minuti >= PRIMA_CANDELA_SEGNALE) & (minuti <= ULTIMA_CANDELA_SEGNALE)
    log.info(f"  candele nell'orario in cui il motore apre: {in_orario.mean() * 100:.1f}% "
             f"(in validazione {in_orario[va].mean() * 100:.1f}%)")

    y_atr = (y / (atrp * 100.0 + 1e-6)).astype(np.float32)
    mu = X[tr][:, i_base].mean(0)
    sd = X[tr][:, i_base].std(0) + 1e-8
    Xb = ((X[:, i_base] - mu) / sd).astype(np.float32)

    PV, heads = [], []
    for s in range(args.semi):
        h = train(Xb, y_atr, tr, va, y[va], dev, seed=s)
        p = predict(h, Xb, va, dev)
        acc = (np.sign(p) == np.sign(y[va])).mean() * 100
        log.info(f"  seme {s}: direzioni azzeccate su validazione {acc:.2f}% ({time.time() - t0:.0f}s)")
        heads.append(h); PV.append(p)

    pv = np.mean(PV, 0)
    soglie = soglie_orario_borsa(pv, T[va], in_orario[va])
    acc_ens = (np.sign(pv) == np.sign(y[va])).mean() * 100
    log.info(f"  ENSEMBLE ({args.semi} semi): direzioni azzeccate su validazione {acc_ens:.2f}%")
    log.info(f"  soglie (solo orario di borsa): { {k: round(v, 4) for k, v in soglie.items()} }")

    # precisione e edge alla selettività d'uso, sulla sola validazione (non è una prova:
    # la validazione ha guidato early-stop e soglia — è solo un controllo di sanità)
    y_va = y[va]
    for sel in SELETTIVITA:
        sub = in_orario[va] & (np.abs(pv) >= soglie[str(sel)])
        if sub.sum():
            prec = (np.sign(pv[sub]) == np.sign(y_va[sub])).mean() * 100
            edge = float((np.sign(pv[sub]) * y_va[sub]).mean())
            log.info(f"    @{sel:>4.1f}%: {int(sub.sum()):>6,} candele · {prec:5.2f}% precise · "
                     f"edge {edge:+.4f}%/operazione")

    rumore = rumore_fra_semi(PV, in_orario[va])
    log.info("  — rumore fra i semi (validazione, orario di borsa) —")
    log.info(f"    soglie @10%: {rumore['soglie_per_seme']}")
    log.info(f"    correlazione fra due semi: {rumore['correlazione_previsioni']}")
    log.info(f"    stessa direzione: {rumore['stessa_direzione_%']}%")
    log.info(f"    segnali @10% in comune fra due semi: {rumore['segnali_in_comune_fra_due_semi_%']}%")
    log.info(f"    segnali @10% dell'ensemble ritrovati in un seme: "
             f"{rumore['segnali_ensemble_ritrovati_in_un_seme_%']}%")

    if args.salva:
        MODELS_IEX.mkdir(parents=True, exist_ok=True)
        torch.save({
            "state_dicts": [h.state_dict() for h in heads], "hidden": HIDDEN,
            "mu": mu, "sd": sd, "cols": base_cols, "horizon": H, "timeframe": "15m",
            "soglie": soglie, "soglia_5": soglie["5.0"],
            # i due campi che nessun modello del progetto porta: senza il primo, un modello
            # allenato sul 2026 renderebbe carta straccia ogni misura fatta sul 2026
            "fine_addestramento": taglio, "feed": "iex",
            # contorno utile a chi rilegge il .pt fra sei mesi
            "inizio_validazione": inizio_val, "ricetta": "V5 ATR (y in unità di ATR, 5 semi)",
            "semi": args.semi, "campioni_train": int(tr.sum()), "campioni_val": int(va.sum()),
            "db": [DB_IEX.name, DB_IEX_TEST.name], "generato_il": dt.date.today().isoformat(),
            "rumore_fra_semi": rumore,
            "nota": ("riallenato per coerenza del percorso dati (il bot decide su candele IEX), "
                     "NON perché il riallenamento porti un vantaggio dimostrato: il +$436 del "
                     "modello IEX di settembre era rumore (esame esteso al 04/12: IEX +$361 "
                     "contro −$177 del SIP in produzione, differenza appaiata +$2,31/giorno con "
                     "sd $71,25, t = 0,49; sui 49 giorni freschi il segno si rovescia, IEX −$75 "
                     "contro SIP +$107). Ogni differenza va letta contro `rumore_fra_semi`."),
        }, out)
        log.info(f"  ✓ salvato {out.relative_to(ROOT)}")
        json.dump({"modello": out.name, "fine_addestramento": taglio, "feed": "iex",
                   "inizio_validazione": inizio_val, "soglie": soglie,
                   "acc_validazione_%": round(float(acc_ens), 2), "rumore_fra_semi": rumore},
                  open(out.with_suffix(".json"), "w"), indent=1)
    log.info(f"=== Fine ({time.time() - t0:.0f}s) ===")


if __name__ == "__main__":
    main()
