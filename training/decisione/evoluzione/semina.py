"""
Semina il quaderno, una volta sola: ci porta tutto quello che l'autopsia del 16/10 ha già
misurato, così l'agente parte con una memoria invece che da zero.

Senza questo passo l'agente riproporrebbe cose già morte — e le riproporrebbe convinto,
perché in scoperta funzionano: delle 170 regole provate, **83 erano positive nel periodo
di scoperta e solo 22 anche in conferma**. Quelle 83 sono esattamente le idee che a un
occhio fresco sembrano buone.

Le 22 positive in entrambi i periodi NON sono promosse: nessuna è mai stata messa contro
i **tagli casuali della stessa dimensione**, che è il solo metro valido quando l'edge è a
zero. Entrano nel quaderno come `da_riprovare`: sono il primo posto dove guardare.

    python training/decisione/evoluzione/semina.py
"""
import sys
from pathlib import Path

import pandas as pd

QUI = Path(__file__).resolve().parent
ROOT = QUI.parents[2]
sys.path.insert(0, str(QUI))

import quaderno

CSV = ROOT / "data" / "processed" / "autopsia" / "agente_perdite_regole_provate.csv"

# --- le porte già aperte, misurate e richiuse -------------------------------
# Tre agenti indipendenti dell'autopsia hanno concluso "non toccare niente" qui. Stanno
# nel quaderno perché l'agente sappia che sono state misurate, non dimenticate.
CHIUSE = [
    ("stop_6_dollari",
     "chiudere la posizione quando perde più di $6",
     "È un'illusione di misura. Come lo conta il motore (ogni 60 s) vale +$161 sul conto "
     "vero; contato sui minimi delle candele — quello che un ordine stop vede davvero — "
     "vale −$58, e con un riempimento realistico −$1.951. Dei 199 affondi veri, i 23 che "
     "il campionamento a 60 s si perde rientrano in positivo nel 43% dei casi contro il 4% "
     "di quelli visti: il vantaggio esiste perché siamo ciechi, non perché la regola è buona."),
    ("uscita_30_minuti",
     "cambiare la durata della tenuta (30 min a tempo, nessun obiettivo)",
     "Il massimo rosso e il massimo verde sono identici e opposti a ogni durata: dentro la "
     "tenuta è una moneta. Nessuna durata alternativa batte i 30 minuti."),
    ("dieci_posti",
     "cambiare il numero di posizioni contemporanee (oggi 10)",
     "Il tetto dei 10 posti costa $0 ± $90 a semestre. Scarta 17 segnali al giorno che "
     "valevano +$257 in scoperta ma −$165 in conferma e −$230 nella finestra live."),
    ("posto_al_convinto",
     "dare il posto al segnale con |previsione| più alta invece che al primo in alfabeto",
     "PEGGIORA: −$67 / −$149 / −$90 nei tre periodi. Oltre la soglia, |previsione| è "
     "correlata col guadagno −0,015: la convinzione del modello non è informazione."),
    ("taglia_posizione",
     "cambiare la dimensione della posizione (oggi $1.000 fissi)",
     "Provate le varianti per convinzione e per nervosismo del titolo: nessuna tiene in "
     "conferma. Il pregiudizio alfabetico esiste (i primi 26 titoli eseguono l'85% dei "
     "segnali contro il 73%) ma non costa."),
    ("regole_sulle_perdite",
     "trovare all'entrata quali operazioni finiranno sotto −$6",
     "Tutta la perdita sta nelle operazioni che affondano oltre −$6 durante la mezz'ora "
     "(7,6% delle operazioni, −$3.567 in scoperta), ma niente di visibile all'entrata dice "
     "quali saranno. Banco di 170 regole: le 10 migliori in scoperta sono 0 su 10 positive "
     "in conferma (media −$105)."),
]

# --- la sola cosa che ha superato tutte le prove sul 2026 -------------------
STOCH = {
    "nome": "stoch_alto",
    "autore": "autopsia/agente_vittorie",
    "esito": "candidata",
    "ipotesi": "il conto guadagna solo in cima all'escursione recente: tieni stoch_k >= 80",
    "perche": "delle 5 fasce di stoch_k solo 0,8-1,0 è positiva: +$0,38/op e 54,4% di vinte "
              "contro ~0 e ~49,5% altrove. In quella fascia il 92,6% dei segnali sono "
              "vendite allo scoperto: l'unica cosa imparata è il rientro dopo una corsa.",
    "motivo": "Tiene il 17% dei segnali. Contro 150 tagli casuali della stessa dimensione: "
              "gen–giu 2026 +$345 contro mediana −$75 (100° percentile, p=0,000); "
              "lug–ott 2026 +$353 contro +$53 (99°, p=0,007); finestra live +$413 contro "
              "+$39 (100°, p=0,000). Sulle operazioni VERE: +$0,64/op invece di +$0,12 e "
              "57,7% di vinte invece del 52%. CONTROLLO CHE LA BOCCIA: rigiocata sul 2025 "
              "perde contro il caso (19° e 26° percentile) — ma il 2025 è addestramento e "
              "validazione del modello, dove il conto base guadagna +$716 ripetendo la "
              "lezione studiata. Manca un terzo periodo onesto: è esattamente quello che "
              "il banco può ora misurare su novembre–dicembre.",
    "fonte": "autopsia 16/10/2026 — prova_stoch.json",
}


def main():
    if quaderno.QUADERNO.exists():
        print(f"⚠️ {quaderno.QUADERNO.name} esiste già con {len(quaderno.leggi())} voci.")
        print("   La semina si fa una volta sola: il quaderno è append-only, "
              "riseminarlo duplicherebbe le voci. Esco senza toccare niente.")
        return

    n = 0
    d = pd.read_csv(CSV)
    d.columns = ["variabile", "lato", "soglia", "op_tolte", "sco", "con"]
    for _, r in d.iterrows():
        doppia = r.sco > 0 and r["con"] > 0
        quaderno.scrivi({
            "nome": f"perdite_{r.variabile}_{r.lato}_{r.soglia:g}",
            "autore": "autopsia/agente_perdite",
            "esito": "da_riprovare" if doppia else "bocciata",
            "ipotesi": f"blocca i segnali con {r.variabile} {r.lato} di {r.soglia:g} "
                       f"({int(r.op_tolte)} operazioni tolte)",
            "motivo": (f"scoperta {r.sco:+.1f}$ · conferma {r['con']:+.1f}$. "
                       + ("Positiva in entrambi i periodi, ma MAI messa contro i tagli "
                          "casuali della stessa dimensione: non è una promozione, è il "
                          "primo posto dove guardare." if doppia else
                          "Non tiene in conferma.")),
            "fonte": "autopsia 16/10/2026 — agente_perdite_regole_provate.csv",
        })
        n += 1

    for nome, ipotesi, motivo in CHIUSE:
        quaderno.scrivi({"nome": nome, "autore": "autopsia", "esito": "chiusa",
                         "ipotesi": ipotesi, "motivo": motivo,
                         "fonte": "autopsia 16/10/2026"})
        n += 1

    quaderno.scrivi(STOCH)
    n += 1

    voci = quaderno.leggi()
    per_esito = {}
    for v in voci:
        per_esito[v["esito"]] = per_esito.get(v["esito"], 0) + 1
    print(f"✓ seminate {n} voci in {quaderno.QUADERNO.name}")
    for k, c in sorted(per_esito.items()):
        print(f"    {k:14} {c}")


if __name__ == "__main__":
    main()
