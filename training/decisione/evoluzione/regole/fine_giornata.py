"""
Ritrovata per un'altra strada il cluster `da_riprovare` sul tempo: `tod_alto 0.8229`
(+131 sco / +192 con), `tod_cos_alto 0.4423` (identico) e `min_apertura_alto_345`
(+71 / +192). Tutti dicono la stessa cosa: le ultime entrate del giorno non rendono,
toglierle aiuta in entrambi i periodi dell'autopsia.

Ma quei numeri vengono dalle 16.304 operazioni di operazioni.pkl, dove il tempo è letto
su `ts_entrata` (la candela d'ingresso). Lì il cluster tardivo (minuto_ny >= 945, cioè
15:45+) è per 282/368 operazioni `simulato` e 86/368 del conto `vero`: entrate che il
motore vero piazza oltre le 15:15 e che la griglia del banco NON genera — le aperture si
fermano a ULTIMA_CANDELA_SEGNALE (giro 15:00, ingresso 15:15).

Sul substrato onesto del banco (orario del giro, m.minuti), l'ultima fascia che si può
davvero bloccare è il giro 14:45 e 15:00. Lì il segno si CAPOVOLGE tra i due semestri:
    giro 885 (14:45):  sco -119.1$ (332 op)  ·  con +47.3$ (200 op)
    giro 900 (15:00):  sco -110.5$ (347 op)  ·  con +48.0$ (237 op)
Perde in scoperta, ma guadagna in conferma: l'opposto di un edge robusto. L'ipotesi la
scrivo per demolirla sul substrato giusto.
"""
import numpy as np

NOME = "fine_giornata"
IPOTESI = "le ultime entrate del giorno non rendono: salta i segnali dal giro delle 14:45 NY in poi"
PERCHE = "cluster da_riprovare sul tempo (tod_alto/min_apertura_alto, +131/+192 in conferma) misurato su ts_entrata; lo riprovo sul giro"
AUTORE = "agente"


def tiene(d, m):
    tardi = np.asarray(m.minuti) >= 885          # 14:45 NY e oltre, orario del giro
    forma = m.forma()
    return np.broadcast_to((~tardi)[:, None], forma)
