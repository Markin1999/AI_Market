"""
I FILTRI dei bot delle tornate, calcolati DAL VIVO — senza poter divergere dal banco.

Il problema: una regola come `stoch_alto` esiste in due mondi. Nel banco
(training/decisione/evoluzione/regole/stoch_alto.py) decide su una matrice di anni di
candele; dal vivo deve decidere su una sola candela, adesso. Scriverla due volte
significa che un giorno qualcuno cambia `>= 80.0` in un posto e non nell'altro, il conto
live smette di essere il conto che il banco ha giudicato, e **nessuno se ne accorge**: i
numeri continuano a uscire, solo non misurano più la stessa cosa.

La soluzione qui: non si riscrive niente. Si carica lo STESSO file di regola del banco e
si chiama la sua `tiene(d, m)` su una matrice 1×1 — un giro, un titolo. La soglia vive in
un posto solo, perché è lo stesso codice. Se qualcuno cambia `stoch_alto.py`, il motore
cambia con lui nello stesso istante.

Il contratto di una regola (training/decisione/evoluzione/README.md) è minuscolo e tutto
elementwise: `NOME`, `IPOTESI`, e `tiene(d, m)` che restituisce una matrice booleana
(giri × titoli) usando `m("colonna")`, `m.minuti`, `m.settore`, `m.previsione`, `m.forma()`.
`MatriceLive` qui sotto implementa esattamente quella superficie per un solo giro, con
l'ULTIMA CANDELA CHIUSA — che è ciò che il ffill del banco riproduce (vedi
training/decisione/evoluzione/matrici.py).

`verifica_non_divergenza()` chiude il cerchio: scopre quali colonne la regola chiede,
genera dati finti su **N giri per K titoli**, esegue `tiene` UNA volta in blocco (come fa
il banco) e poi cella per cella attraverso il percorso live, e pretende lo stesso
risultato in ogni cella. Non confronta contro numeri scritti a mano — quindi non va
aggiornata se la regola cambia, e boccia solo una divergenza vera fra i due percorsi. La
chiama il motore all'avvio.

K > 1 dal 07/12/2026, e non è un dettaglio: con un titolo solo ogni confronto fra titoli
(`axis=1`) è l'identità, quindi una regola trasversale passava la verifica e dal vivo
decideva un'altra cosa — provato con una regola finta che al banco teneva il 50,1% delle
celle e dal vivo lo 0,0%, senza nessun avviso.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# L'unica fonte delle regole: la cartella del banco. Nessuna copia dentro operativo/.
REGOLE = ROOT / "training" / "decisione" / "evoluzione" / "regole"

# Il fuso in cui il banco misura il tempo del giro (matrici.minuti).
FUSO_BORSA = "America/New_York"

# Quanto dura una candela: serve a passare dalla candela chiusa all'ora del GIRO (vedi
# minuto_del_giro). Le stesse 15 min di TENUTA/15 di tutto il progetto.
MINUTI_CANDELA = 15


def carica_filtro(nome):
    """La regola `nome` dalla cartella del banco, importata tale e quale.

    Stesso caricamento di `banco.carica_regola` (training/decisione/evoluzione/banco.py):
    replicato qui in sei righe invece di importare `banco`, che si porta dietro duckdb,
    `posti` e ~100 MB di griglie in cache — in un motore che deve stare in 379 MB di RAM
    libera non si importa il giudice per leggere una regola.

    Se la regola non c'è è un errore DURO: un bot "filtro" che gira senza il suo filtro è
    un altro bot, e il motore preferisce non farlo girare affatto."""
    f = REGOLE / f"{nome}.py"
    if not f.exists():
        disponibili = sorted(p.stem for p in REGOLE.glob("*.py") if not p.stem.startswith("__"))
        raise FileNotFoundError(
            f"filtro '{nome}' inesistente in {REGOLE} (disponibili: {', '.join(disponibili)})")
    spec = importlib.util.spec_from_file_location(f"regola_live_{nome}", f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for attr in ("NOME", "IPOTESI", "tiene"):
        if not hasattr(mod, attr):
            raise AttributeError(f"regole/{nome}.py: manca '{attr}' (vedi il contratto nel README)")
    return mod


def minuto_del_giro(ts_candela):
    """Minuti dalla mezzanotte di New York dell'ORA DEL GIRO, non della candela.

    Non è pignoleria: nel banco `m.minuti` è l'orario del GIRO (il momento in cui il
    motore decide), e il motore decide ~30 s dopo la chiusura di una candela, cioè 15
    minuti dopo il timestamp che quella candela porta. Una regola sul tempo (es.
    `fine_giornata`, che blocca dal giro delle 14:45) sfaserebbe di una candela se qui si
    passasse l'ora della candela.

    `ts_candela` arriva naive in UTC da broker_alpaca.recent_bars."""
    ts = pd.Timestamp(ts_candela)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    giro = ts.tz_convert(FUSO_BORSA) + pd.Timedelta(minutes=MINUTI_CANDELA)
    return float(giro.hour * 60 + giro.minute)


class MatriceLive:
    """Il `m` del banco ridotto a un giro e un titolo.

    `m("stoch_k")` restituisce una matrice 1×1 col valore dell'ultima candela chiusa: è
    esattamente ciò che nel banco produce il ffill di matrici.py, dove al giro `r` la
    regola vede l'ultima candela che il motore ha davvero in mano.

    Manca solo `d`: `d["P"]`, `d["ultima"]`, `d["apre"]` sono proprietà di una griglia
    storica e non esistono dal vivo. Una regola che li usasse non è eseguibile in
    produzione — e si scopre al primo avvio del motore, con un KeyError, non dopo un mese
    di conto."""

    def __init__(self, riga, ts_candela, settore="Unknown", previsione=np.nan):
        self.riga = riga                      # l'ultima riga di add_indicators(bars)
        self._minuti = np.array([minuto_del_giro(ts_candela)], dtype=np.float64)
        self._settore = np.array([settore], dtype=object)
        self._previsione = np.array([[float(previsione)]], dtype=np.float64)

    def __call__(self, nome):
        if nome not in self.riga.index:
            raise KeyError(
                f"colonna '{nome}' non disponibile dal vivo: add_indicators() non la "
                f"calcola. Il banco la legge dal DB, qui ci sono solo le candele Alpaca")
        return np.array([[float(self.riga[nome])]], dtype=np.float64)

    @property
    def minuti(self):
        return self._minuti

    @property
    def settore(self):
        return self._settore

    @property
    def previsione(self):
        return self._previsione

    def forma(self):
        return (1, 1)


def applica(regola, m, d=None):
    """True = questa operazione si fa, False = si salta.

    Normalizzazione identica a `banco.maschere`: forma controllata, e un risultato non
    booleano passa da `nan_to_num(..., nan=0.0) > 0.5` — NaN significa "non so", e non
    sapere vuol dire non aprire. Se il banco cambiasse quella convenzione, qui va
    cambiata con lui (è l'unica riga duplicata fra i due file, ed è segnata in entrambi).
    """
    d = d if d is not None else {}
    tiene = np.asarray(regola.tiene(d, m))
    if tiene.shape != m.forma():
        raise ValueError(f"{regola.NOME}.tiene() ha restituito {tiene.shape}, "
                         f"serve {m.forma()} (giri × titoli)")
    if tiene.dtype != bool:
        tiene = np.nan_to_num(tiene.astype(float), nan=0.0) > 0.5
    return bool(tiene.reshape(-1)[0])


# ---------------------------------------------------------------------------
# La prova che i due percorsi non possono divergere
# ---------------------------------------------------------------------------

class _MatriceFinta:
    """Il `m` del banco su dati sintetici: N giri × K titoli. Serve solo alla verifica.

    K > 1 non è un dettaglio ma la ragione per cui questa classe esiste in questa forma:
    con un titolo solo QUALUNQUE aggregazione lungo la riga (`axis=1`, cioè il confronto
    fra un titolo e gli altri 76) diventa l'identità, e una regola trasversale passava la
    verifica per poi decidere dal vivo un'altra cosa.

    Le forme sono quelle vere del banco (`training/decisione/evoluzione/matrici.py`): una
    colonna è (giri × titoli), `minuti` è un vettore per GIRO, `settore` un vettore per
    TITOLO. Sbagliare quegli assi qui renderebbe la verifica cieca in un altro modo.
    """

    def __init__(self, colonne, minuti, settori, previsione):
        self.colonne_date = colonne          # {nome: array (N, K)}
        self._minuti = minuti                # (N,)   — per giro
        self._settore = settori              # (K,)   — per titolo
        self._previsione = previsione        # (N, K)
        self.chieste = []

    def __call__(self, nome):
        self.chieste.append(nome)
        if nome not in self.colonne_date:
            # fase di sondaggio: non sappiamo ancora quali colonne servono
            return np.full(self.forma(), 50.0)
        return self.colonne_date[nome]

    @property
    def minuti(self):
        return self._minuti

    @property
    def settore(self):
        return self._settore

    @property
    def previsione(self):
        return self._previsione

    def forma(self):
        return (len(self._minuti), len(self._settore))


# Valori "interessanti" messi dentro a mano in ogni colonna sintetica: i bordi sono il
# posto in cui una divergenza di `>=` contro `>` si vedrebbe, e il caso casuale non li
# tocca quasi mai.
_BORDI = [-1.0, 0.0, 0.5, 19.9, 20.0, 49.9, 50.0, 79.9, 80.0, 80.1, 99.9, 100.0, np.nan]

# I settori dei titoli finti, diversi fra loro: una regola che filtra per settore su
# titoli tutti dello stesso settore non sarebbe messa alla prova. "Unknown" è il valore
# che il motore passa quando non conosce il settore di un titolo.
_SETTORI_FINTI = ["Technology", "Energy", "Health Care", "Unknown"]


def verifica_non_divergenza(nome, n=200, titoli=4, seme=20261205):
    """Esegue la regola `nome` in blocco (come il banco, su N giri × K titoli) e cella per
    cella (come il motore dal vivo, su 1×1) sugli stessi dati finti, e pretende lo stesso
    risultato in ogni cella.

    Non confronta contro numeri scritti a mano: confronta i DUE PERCORSI fra loro. Quindi
    continua a valere se domani la soglia della regola cambia, e falsisce solo se il
    percorso live smette di essere la regola. Ritorna (quante celle, quante colonne usate)
    e solleva AssertionError alla prima differenza.

    `titoli` resta > 1 per forza. Con un titolo solo — com'era fino al 07/12 — ogni
    confronto fra titoli è l'identità: una regola trasversale passava la verifica senza
    una riga di avviso, e dal vivo decideva un'altra cosa. Dimostrato con una regola finta
    che al banco teneva il 50,1% delle celle e dal vivo lo 0,0%.
    """
    if int(titoli) < 2:
        raise ValueError("titoli deve essere >= 2: con un titolo solo la verifica è cieca "
                         "a qualunque regola che confronti i titoli fra loro")
    regola = carica_filtro(nome)
    rng = np.random.default_rng(seme)
    k = int(titoli)
    settori = np.array([_SETTORI_FINTI[j % len(_SETTORI_FINTI)] for j in range(k)],
                       dtype=object)

    # 1) quali colonne chiede la regola: si esegue una volta con la matrice finta che
    #    registra i nomi (il contratto è elementwise, quindi non ci sono rami nascosti).
    sonda = _MatriceFinta({}, np.full(3, 600.0), settori, np.zeros((3, k)))
    regola.tiene({}, sonda)
    usate = list(dict.fromkeys(sonda.chieste))

    # 2) dati finti: casuali su un intervallo largo, più i bordi messi a mano. I bordi
    #    sono sfasati di un posto a ogni titolo, così nella stessa riga i titoli portano
    #    valori diversi: una regola che guarda gli altri titoli non può passare per caso.
    def colonna():
        v = rng.uniform(-10.0, 110.0, size=(n, k))
        for j in range(k):
            b = np.roll(np.array(_BORDI, dtype=float), j)
            quante = min(len(b), n)
            v[:quante, j] = b[:quante]
        return v

    colonne = {c: colonna() for c in usate}
    minuti = rng.choice(np.arange(555.0, 975.0, 15.0), size=n)
    minuti[:4] = [555.0, 885.0, 900.0, 960.0]
    previsione = rng.uniform(-1.0, 1.0, size=(n, k))

    # 3) il percorso del BANCO: una chiamata su tutta la matrice
    m_blocco = _MatriceFinta(colonne, minuti, settori, previsione)
    atteso = np.asarray(regola.tiene({}, m_blocco))
    if atteso.dtype != bool:
        atteso = np.nan_to_num(atteso.astype(float), nan=0.0) > 0.5
    try:
        atteso = np.broadcast_to(atteso, (n, k))
    except ValueError:
        raise AssertionError(
            f"{nome}.tiene() ha restituito {atteso.shape} su una matrice {(n, k)}: il "
            f"contratto chiede una matrice (giri × titoli), o qualcosa che ci si allarghi")

    # 4) il percorso LIVE: una cella alla volta, attraverso MatriceLive e applica()
    #    (ts finto: ricostruito dal minuto NY del giro, togliendo i 15 min di candela)
    base = pd.Timestamp("2026-12-04", tz=FUSO_BORSA)
    for i in range(n):
        ts_giro = base + pd.Timedelta(minutes=float(minuti[i]))
        ts_candela = (ts_giro - pd.Timedelta(minutes=MINUTI_CANDELA)).tz_convert("UTC").tz_localize(None)
        for j in range(k):
            riga = pd.Series({c: colonne[c][i, j] for c in usate})
            m = MatriceLive(riga, ts_candela, settore=settori[j], previsione=previsione[i, j])
            ottenuto = applica(regola, m)
            if ottenuto != bool(atteso[i, j]):
                valori = ", ".join(f"{c}={colonne[c][i, j]:.4f}" for c in usate)
                altri = " | ".join(
                    f"titolo {jj} " + " ".join(f"{c}={colonne[c][i, jj]:.4f}" for c in usate)
                    for jj in range(k) if jj != j)
                raise AssertionError(
                    f"DIVERGENZA fra banco e live su '{nome}', giro {i} titolo {j} "
                    f"({settori[j]}): banco={bool(atteso[i, j])} live={ottenuto} · "
                    f"minuto_giro={minuti[i]:.0f} · {valori}\n"
                    f"  nello stesso giro c'erano {altri} — dal vivo quei titoli non "
                    f"esistono: se la regola li guarda non è eseguibile in produzione")
    return n * k, len(usate)



def colonne_usate(nome):
    """Quali colonne del DB chiede la regola `nome` (lista, nell'ordine in cui le chiede)."""
    regola = carica_filtro(nome)
    sonda = _MatriceFinta({}, np.full(3, 600.0), np.array(["Technology"] * 3, dtype=object),
                          np.zeros((3, 1)))
    regola.tiene({}, sonda)
    return list(dict.fromkeys(sonda.chieste))


def verifica_colonne(nome):
    """Le colonne che la regola chiede esistono davvero DAL VIVO?

    Il banco le legge dal DB (56 colonne); dal vivo ci sono solo quelle che
    shared/indicators/calculate.py:add_indicators calcola sulle candele Alpaca. Sono le
    stesse per costruzione — il DB è popolato con quella funzione — ma "per costruzione"
    è un'ipotesi, e se cade si scopre al primo giro su un titolo vero invece che
    all'avvio. Qui si verifica su candele sintetiche, senza rete.

    Ritorna le colonne usate; solleva KeyError se una non è calcolabile dal vivo."""
    from shared.indicators.calculate import add_indicators
    usate = colonne_usate(nome)
    if not usate:
        return usate
    n = 400                                  # abbastanza per il warmup degli indicatori
    rng = np.random.default_rng(7)
    chiusi = 100.0 + np.cumsum(rng.normal(0, 0.3, n))
    finte = pd.DataFrame({
        "ts": pd.date_range("2026-01-02 14:30", periods=n, freq="15min"),
        "open": chiusi, "high": chiusi + 0.2, "low": chiusi - 0.2, "close": chiusi,
        "volume": rng.integers(1_000, 50_000, n).astype(float), "vwap": chiusi,
    })
    disponibili = set(add_indicators(finte).columns)
    mancanti = [c for c in usate if c not in disponibili]
    if mancanti:
        raise KeyError(f"la regola '{nome}' chiede {mancanti}, che add_indicators() non "
                       f"calcola: non è eseguibile dal vivo")
    return usate


def main():
    """`python operativo/virtuale/filtri_tornate.py` — prova tutte le regole del banco
    sul percorso live, senza rete e senza torch."""
    for f in sorted(REGOLE.glob("*.py")):
        if f.stem.startswith("__"):
            continue
        try:
            celle, _ = verifica_non_divergenza(f.stem)
            usate = verifica_colonne(f.stem)
            print(f"  ✅ {f.stem:16} {celle} celle · colonne {usate or '(nessuna)'}: "
                  f"banco e live identici, tutte calcolabili dal vivo")
        except Exception as e:
            print(f"  ⛔ {f.stem:16} {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
