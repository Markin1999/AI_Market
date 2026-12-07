"""
Regola di collaudo 1: non blocca niente.

Serve a provare il banco, non il conto. Se il conto "con la regola" non combacia al
centesimo col conto base, il banco ha un difetto e nessun verdetto è credibile.
"""
import numpy as np

NOME = "nulla"
IPOTESI = "collaudo del banco: non blocca niente, deve dare il conto base identico"
PERCHE = "controllo di sanità: se questa non combacia, il banco è rotto"
AUTORE = "marco"


def tiene(d, m):
    return np.ones(m.forma(), dtype=bool)
