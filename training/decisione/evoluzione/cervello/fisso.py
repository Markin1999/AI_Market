"""
L'opinione di `gbm_fisso` come COLONNA: `p_fisso`.

Perché, e perché non è un trucco. Il banco misura **differenze appaiate** fra due griglie,
e il pezzo BANCO ha misurato quanto quella differenza sia larga quando le due griglie sono
quasi disgiunte: operazioni in comune fra il 5% e il 19%, deviazione standard della
differenza giornaliera fra $73 e $89, e **231-302 giorni di borsa necessari per |t| = 2
contro i 233 disponibili**. Non è un difetto del banco: è aritmetica. Due conti quasi
indipendenti portano nella differenza la varianza di tutti e due.

La sola leva che rende il confronto avvicinabile è quella che il banco stesso nomina nelle
sue avvertenze: **alzare la sovrapposizione**. Un cervello che vede anche l'opinione di
`gbm_fisso` resta d'accordo con lui dove non ha ragioni per dissentire, e dissente dove
le ha: le operazioni in comune salgono, la varianza da dividere scende, e la differenza
diventa **misurabile** con i giorni che ci sono.

E non è un filtro: `p_fisso` è una colonna fra 30, il modello può **girare il segno** della
previsione, cosa che nessun cancello può fare, e la soglia al 5% viene ricalcolata sulla
distribuzione nuova. Il cervello può dire «short» dove `gbm_fisso` dice «long».

**Le due avvertenze, perché non si leggano i numeri in modo sbagliato.**

1. `gbm_fisso` è allenato fino al **2025-06-30** su candele **SIP**, cioè esattamente il
   nostro train. Le sue previsioni sulle righe di train sono quindi **dentro il
   campione**: il modello nuovo impara «fidati di `p_fisso`» su righe dove `p_fisso` è un
   po' sovradattato, e quella fiducia è ottimista. La validazione (`2sem25`) e l'esame
   (2026) sono fuori dal suo addestramento, quindi il verdetto resta onesto, ma
   l'importanza di `p_fisso` nel modello è gonfiata per costruzione e va letta così.
2. Le candele sono IEX e `gbm_fisso` le ha viste in SIP: le formule che leggono il volume
   sono diverse (IEX vede ~5% degli scambi). `p_fisso` su IEX non è `p_fisso` su SIP —
   è però **esattamente** la previsione che il banco e il motore virtuale gli fanno fare.
"""
import os
import sys
import pickle
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PICKLE = ROOT / "models" / "predittore_gbm_15m_h2.pkl"
COLONNA = "p_fisso"

_cache = None


def nomi_colonne():
    return [COLONNA]


def _modello():
    global _cache
    if _cache is None:
        with open(PICKLE, "rb") as fh:
            pacco = pickle.load(fh)
        _cache = (pacco["model"], list(pacco["names"]))
    return _cache


def previsione(X_base, cols_base, finite):
    """`p_fisso` per una matrice di formule già nell'ordine delle 29 colonne.

    Si stima **solo sulle righe finite**, come fa il motore vero: LightGBM un NaN lo
    digerisce e risponde un numero, e quel numero sarebbe un segnale che dal vivo non
    esiste.
    """
    modello, nomi = _modello()
    if list(cols_base) != nomi:
        ordine = [list(cols_base).index(n) for n in nomi]
        X_base = X_base[:, ordine]
    out = np.full(len(X_base), np.nan, dtype=np.float32)
    if finite.any():
        out[finite] = np.asarray(modello.predict(X_base[finite]), dtype=np.float32)
    return out
