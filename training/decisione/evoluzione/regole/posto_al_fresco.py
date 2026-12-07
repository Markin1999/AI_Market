"""MORTA AL CONTROLLO 1 — non portare al banco, e non riproporla senza un dato nuovo.

ORDINAMENTO (non un taglio): si giudica con `banco.py --ordine`, il cui metro sono le
permutazioni casuali della coda. Resta qui perché il numero che l'ha uccisa sia
rifacibile, non perché valga la pena misurarla: `tornate/dic26b/filtro2.md` §1.

L'IPOTESI, e il suo meccanismo. `gbm_fisso` è un modello di rientro (il 91,3% delle sue
previsioni va contro il movimento proprio dell'ultima candela). La previsione però non è
calcolata sulla candela «appena chiusa»: è calcolata sull'ULTIMA CANDELA DISPONIBILE per
quel titolo, e su IEX non tutti i 77 titoli hanno una candela a ogni quarto d'ora — al
giro d'apertura i titoli senza pre-market portano la candela di chiusura della seduta
precedente (`tornate/dic26b/posti.md` §0). Un rientro previsto su una candela di 17 ore
prima è già avvenuto, o già fallito, prima che l'operazione apra. Quindi il posto dovrebbe
andare al segnale più FRESCO.

PERCHÉ È MORTA, con il numero. La materia prima non c'è: il ritardo fra il giro e la
candela servita è **0 per il 97,0% dei candidati**, e lo SPREAD di ritardo fra i candidati
dello stesso giro è 0 nel **94,3% dei giri del 2026** (89,5% nel 2025). Dentro i giri
contesi — quelli con più di 10 candidati, gli unici in cui una coda decide qualcosa — lo
spread è > 0 solo nel **5,2%**. E il giro in cui il ritardo è grande (09:15, mediana 22,5
minuti) è l'unico giro in cui `gbm_fisso` NON è conteso: 7,1 candidati medi per 10 posti.

Cioè la regola è un **no-op**: ordinerebbe un giro su venti, e nessuno di quelli che
contano. Il verdetto giusto è `non_misurabile`, non `bocciata` — l'ipotesi non è stata
provata, non è stata smentita.

COSA DOVREBBE AVERE UN CANDIDATO PER NON RIPETERE QUESTO ERRORE. Prima di scrivere una
priorità: misurare che VARI fra i candidati di uno stesso giro conteso. Una priorità che è
costante dentro il giro non riordina niente, qualunque meccanismo abbia dietro, e se la si
porta al banco il verdetto parla della sua copertura, non della sua ipotesi.
"""
import numpy as np

NOME    = "posto_al_fresco"
AUTORE  = "FILTRO2"
IPOTESI = ("il rientro previsto su una candela vecchia e' gia' avvenuto o gia' fallito: "
           "a parita' di tutto il resto il posto va al segnale piu' FRESCO")
PERCHE  = ("MORTA AL CONTROLLO 1: il ritardo e' 0 sul 97,0% dei candidati e lo spread di "
           "ritardo dentro il giro e' 0 nel 94,3% dei giri (95% dei giri contesi). E' un "
           "no-op, non un'ipotesi sbagliata: non misurabile")


def priorita(d, m):
    """Più alto = il posto prima. Qui: la riga della candela stessa, cioè il tempo.

    La priorità si legge sulla riga della CANDELA del segnale (vedi `banco.con_priorita`),
    quindi «il più fresco» è semplicemente «la candela con la riga più alta»: dentro un
    giro i candidati freschi hanno `u == r` e gli altri una `u` più piccola.
    """
    righe = np.arange(len(d["idx_ns"]), dtype=np.float64).reshape(-1, 1)
    return np.broadcast_to(righe, (len(d["idx_ns"]), len(d["tickers"]))).copy()
