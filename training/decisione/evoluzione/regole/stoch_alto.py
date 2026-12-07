"""
Regola di collaudo 2 (e prima ipotesi vera): apri solo se il titolo è in cima alla sua
escursione recente.

L'unica cosa che ha superato tutte le prove sul 2026 nell'autopsia del 16/10. Delle cinque
fasce di `stoch_k`, solo l'ultima è positiva:

    0,0–0,2   3.066 op   −$264   −$0,09/op   50,6% vinte
    0,2–0,4   3.547 op     −$5    0,00       49,5%
    0,4–0,6   3.698 op   −$311   −$0,08      49,4%
    0,6–0,8   3.134 op   −$160   −$0,05      49,7%
    0,8–1,0   2.843 op  +$1.074  +$0,38      54,4%   ← qui

In quella fascia il modello emette il 92,6% di vendite allo scoperto: l'unica cosa che ha
imparato è il rientro dopo una corsa.

Numeri da riprodurre (da `data/processed/autopsia/prova_stoch.json`, 100 ripetizioni):
base gen–giu −583,43 e lug–ott +430,91; regola +344,71 e +352,94; percentili 100° e 99°.
"""
NOME = "stoch_alto"
IPOTESI = "il conto guadagna solo in cima all'escursione recente: tieni stoch_k >= 80"
PERCHE = "delle 5 fasce di stoch_k solo 0,8-1,0 e' positiva (+$0,38/op contro ~0 altrove)"
AUTORE = "autopsia/agente_vittorie"


def tiene(d, m):
    return m("stoch_k") >= 80.0
