"""
`stoch_alto` è l'unica cosa che nel quaderno è arrivata a `candidata` (autopsia 16/10):
sulla griglia di `formule_atr`, delle cinque fasce di `stoch_k` solo l'ultima (0,8–1,0)
era positiva, +$0,38/op contro ~0 altrove, e il modello lì vendeva allo scoperto nel
92,6% dei casi — l'unica cosa che aveva imparato era il rientro dopo una corsa.

Perché la riscrivo invece di citarla. `stoch_alto` è misurata sulla griglia di
`formule_atr`, un modello diverso che apre in candele diverse: i due conti condividono
solo il **31% delle operazioni** (misurato dal pezzo BANCO il 07/12), quindi due
operazioni su tre di `gbm_fisso` non esistono nel conto su cui quel verdetto è stato
scritto. E la forma dell'effetto NON è la stessa: sui segnali di `gbm_fisso` nel 2026
anche la fascia BASSA rende, mentre nell'autopsia dell'ATR la fascia 0,0–0,2 perdeva
(−$0,09/op). Le dieci fasce di `stoch_k`, $/segnale — tavolo esplorativo di 26.007
segnali ricostruiti a parte (la griglia del banco ne conta 27.203: ±4%, stessa cosa):

     0–10   2.566 seg  +0,323   ·  sco26 +0,502  con26 +0,155  nuovo +0,021
    10–20   3.176      +0,043   ·        −0,093         +0,174        +0,231
    20–30   2.866      −0,255   ·        −0,337         −0,021        −0,385
    30–40   2.962      −0,064   ·        −0,093         −0,031        −0,030
    40–50   2.803      −0,072   ·        −0,110         −0,136        +0,181
    50–60   2.551      +0,118   ·        +0,012         +0,052        +0,588
    60–70   2.467      −0,005   ·        −0,137         +0,148        +0,159
    70–80   2.382      −0,065   ·        −0,063         −0,328        +0,399
    80–90   2.281      +0,107   ·        +0,113         +0,027        +0,233
   90–100   1.946      +0,368   ·        +0,538         +0,332        −0,056

Tenendo le due code (<20 oppure >=80) restano il 38,4% dei segnali, e al livello dei
segnali: sco26 +$1.240 contro +$161 di base, con26 +$482 contro +$239, nuovo +$214
contro +$548 (per segnale +0,122 contro +0,125: pari). Mese per mese le code battono il
centro in 9 mesi su 12 del 2026.

Le soglie NON sono cercate: 80 è esattamente quella di `stoch_alto`, 20 è il suo
specchio, e sono i bordi delle cinque fasce dell'autopsia. Non ho provato 15/85, 25/75 o
altro per scegliere la migliore — sarebbe il modo più rapido di rifare l'errore delle 170
regole del 16/10 (83 positive in scoperta, 22 in conferma).

Una conferma indipendente, sulla stessa idea e con un altro indicatore di escursione:
fra 1.125 tagli provati sui segnali, il solo che blocca ≥10% e perde in sco26 **e** con26
con t appaiata live ≥ 1 è «blocca rsi fra il 30° e il 70° percentile» (bloccati −$185 in
sco26 e −$880 in con26, t live +1,05). È la stessa tesi letta da un'altra colonna, non
una seconda ipotesi: le sue soglie però sono quantili pescati su questi dati, quelle di
`stoch_k` no, e per questo porto al banco `stoch_k`.

DUE COSE CHE DICONO DI NON CREDERCI, e le scrivo prima del verdetto.

1. Sul 2025 la struttura NON ESISTE. Rifatti gli stessi conti sul DB IEX di
   addestramento (30.270 segnali del 2025): il modello ricorda la lezione e guadagna
   +$0,678 per segnale — 18 volte il 2026 — ma le code rendono MENO del centro
   (+$0,555 contro +$0,754), e le dieci fasce sono tutte positive fra +$0,21 e +$0,98.
   Cioè: dove il modello ha davvero un vantaggio la fascia di `stoch_k` non dice niente;
   la struttura compare solo dove il vantaggio è ~0. È lo stesso difetto che l'autopsia
   trovò su `stoch_alto` (sul 2025 perdeva contro il caso, 4° e 19° percentile). Il 2025
   è addestramento e non decide — ma in un periodo in cui tutto vince nessun filtro può
   mostrarsi, quindi questo controllo è debole in entrambi i versi, non una difesa.
2. Nella finestra live (27/07→04/12) l'insieme BLOCCATO guadagna, non perde: novembre è
   il mese in cui il centro della fascia rende di più (+$367 bloccati contro +$82
   tenuti), e la t appaiata giornaliera che mi esce al livello dei segnali è ≈ −0,2,
   lontanissima dal 2 che serve.

Perché la porto comunque al banco: il livello dei segnali non è il conto. `gbm_fisso`
emette ~112 segnali al giorno e ne esegue ~61 — i 10 posti sono saturi, quindi bloccare
il 62% dei segnali non toglie il 62% delle operazioni: libera posti che oggi vanno al
titolo che viene prima nell'alfabeto. Quanto valga quella riassegnazione lo sa solo il
simulatore dei posti, e questa è l'unica domanda a cui la mia esplorazione non può
rispondere.

COM'È FINITA — 07/12/2026, griglia `gbm_fisso`, 150 tagli casuali, 2026 e 2025:
**BOCCIATA**. Porta il conto da 63,9 a 35,4 operazioni al giorno e il $/op da −0,0920 a
+0,1431 in sco26, dove passa (95,3° percentile, p=0,047, differenza appaiata +$1.347 con
t +3,16 su 123 giorni). Cade su tutto il resto: con26 al 92° percentile (serve ≥95°),
finestra live con t appaiata **−0,25** su 93 giorni, `nuovo` dal 16/10 al 65° percentile e
**peggio del base** (+$143 contro +$285), 1° semestre 2025 al **6,7° percentile**, cioè
perde contro i tagli casuali. La demolizione scritta qui sopra, prima del verdetto, aveva
previsto esattamente il punto di rottura. Dettagli in `tornate/dic26b/filtro.md`,
verdetto nel quaderno.

Il file resta qui apposta: una regola bocciata con i numeri scritti vale più di dieci
ipotesi non provate, e la prossima persona che pensa «e se filtrassi su stoch_k?» deve
trovarla già misurata.
"""
NOME = "stoch_estremi"
IPOTESI = ("il GBM sa solo il rientro dopo una corsa, in entrambi i versi: tieni i segnali "
           "alle due code dell'escursione recente (stoch_k < 20 oppure >= 80)")
PERCHE = ("sui 26.007 segnali di gbm_fisso nel 2026 le due code rendono +0,21$/segnale e il "
          "centro -0,06$: sco26 +1.240$ contro +161$ di base, con26 +482$ contro +239$; "
          "soglie non cercate (80 e' quella di stoch_alto, 20 il suo specchio)")
AUTORE = "agente/filtro_dic26b"


def tiene(d, m):
    s = m("stoch_k")
    return (s < 20.0) | (s >= 80.0)          # NaN = non so = non apro
