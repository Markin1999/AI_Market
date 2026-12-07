"""
`rsi` e `stoch_k` sono due delle 29 colonne del modello, e sono la cosa che `gbm_fisso` usa
di più: il pezzo FILTRO ha misurato che il conto vive sulle due CODE dell'escursione
(`stoch_estremi`). Ma `rsi = 70` vuol dire due cose diverse, e il modello non può
distinguerle, perché non vede gli altri 76 titoli:

  (a) il titolo è in alto perché **tutto il listino** è in alto. È un'oscillazione di
      flusso che il titolo ha solo cavalcato, e le oscillazioni di flusso rientrano;
  (b) il titolo è in alto **mentre il listino è in basso**. Quello è un movimento che porta
      informazione sul titolo (notizia, rotazione, risultati), e l'informazione non
      rientra: continua.

La regola: tieni il segnale solo quando il titolo e il listino stanno **dalla stessa parte**
del centro dell'escursione. Il centro è **50** — il punto fisso dell'RSI, non un quantile
pescato su questi dati.

PRE-VAGLIO sui segnali, sco26, prezzi tradeable, 14.465 segnali:
    tenuti   8.973 (62,0%)   +$0,1311/segnale   49,93% vinte (+/-0,53)
    bloccati 5.492 (38,0%)   −$0,1830/segnale   47,63% vinte (+/-0,67)
    base    14.465           +$0,0118/segnale
    t appaiata giornaliera +2,68 su **122 giorni su 122** (nessun giorno vuoto)

NON È UNA RI-LETTURA DELLA COLONNA CHE IL MODELLO GIÀ VEDE. Dentro i tre terzili dell'`rsi`
del titolo — la colonna che il modello legge — il margine tenuti−bloccati resta
**+0,501 / +0,190 / +0,294** $/segnale: tutti e tre positivi, quindi non è l'rsi del titolo
travestito. Dentro le cinque fasce dell'ora del giro (`tod` è nel modello, e `fine_giornata`
è già bocciata al banco) è positivo in 4 su 5 (+0,52 / +0,23 / +0,08 / −0,13 / +0,15).

Stabilità dentro sco26: positivo in **47 titoli su 69** (mediana +$0,386) e in **7 settori
su 11**; per mese +0,56 / −0,02 / +0,81 / +0,07 / +0,53 / −0,09 (4 su 6, e i due negativi
sono piccoli). Per confronto, `stoch_estremi` — bocciata — aveva 51/77 e 10/11: qui la
stabilità per titolo è simile, quella mensile migliore.

LA MIA DEMOLIZIONE, SCRITTA PRIMA DEL VERDETTO:
1. **IL SEGNO NON L'HO PREVISTO, L'HO TROVATO.** Avevo scritto il meccanismo opposto (il
   rientro vive sulla parte idiosincratica, quindi «tieni chi si muove CONTRO il mercato»)
   e i dati hanno detto il contrario: tenere i discordi rende −$0,183/segnale. Il
   meccanismo scritto sopra — informato continua, flusso rientra — spiega il segno
   osservato ma è stato trovato DOPO di esso. Questo è il punto debole dell'ipotesi, ed è
   peggio di una soglia pescata: è un verso pescato. Lo scrivo qui perché chi legge il
   verdetto lo sappia senza doverlo dedurre.
2. **Sul 2025 il delta c'è, la t appaiata no.** 1sem25: tiene 71,3%, delta +$0,168 per
   segnale ma **t appaiata −0,16**; 2sem25: tiene 65,6%, delta +$0,044, t +1,48. Il segno
   del delta tiene in entrambi i semestri (al contrario di `stoch_estremi`, dove sul 2025
   si capovolgeva), ma il giorno-per-giorno del 1sem25 non lo sostiene. Il 1sem25 è
   l'addestramento del GBM (+$0,46/op: lì il metro ricorda) e quindi è un controllo debole
   nei due versi — non è una difesa.
3. **Il gemello su un'altra colonna NON conferma.** La stessa tesi letta su `dist_vwap`
   (segno del titolo uguale al segno della media dei 77) dà lo stesso verso in sco26
   (tenuti +$0,086 contro +$0,012 di base, t +1,54 su 70% tenuto) ma si **capovolge** su
   2sem25 (delta −$0,103, t appaiata **−2,10**). Due colonne che dicono la stessa cosa
   dentro la finestra di scelta e cose opposte fuori: è il profilo di un effetto di
   finestra, non di un meccanismo. Non porto quella variante, e cito questa come la ragione
   per cui `mercato_concorde` non è più forte di quello che sembra.
4. Se cade, mi aspetto che cada su `nuovo` o sulla finestra live, non sui tagli casuali di
   `sco26`: il taglio è grande (38%) e i bloccati sono chiaramente negativi, quindi contro
   il caso in `sco26` dovrebbe passare.

TRASVERSALE → MISURABILE AL BANCO, NON DEPLOYABILE OGGI, esattamente come
`mercato_mosso`: dal vivo serve **un solo float per giro** (la media dei 77 di `rsi`),
passato a `filtri_tornate.MatriceLive`. Niente seconda passata, niente chiamate HTTP in
più, microsecondi di calcolo. Finché quel float non c'è,
`filtri_tornate.verifica_non_divergenza` la rifiuta all'avvio del motore — rumorosamente.

QUANTO È INDIPENDENTE DA `mercato_mosso`: sono due colonne diverse (livello dell'escursione
contro movimento realizzato) e due tagli di taglia diversa (62% contro 38%). Non sono la
stessa scommessa, ma non sono nemmeno ortogonali: entrambe dicono «guarda il listino».
Provarle entrambe sono due morsi, e il pezzo FILTRO ha scritto perché due ipotesi nella
stessa tornata raddoppiano la probabilità che una passi per caso. Se se ne prova una sola,
la scelta sta nel giudizio di chi misura; io ho messo prima `mercato_mosso` perché il suo
verso l'ho previsto e questo no.

SCELTA: su `sco26` (2026-01-01 → 2026-06-30), pezzo CERCA della tornata `dic26b`,
07/12/2026. `con26` e `nuovo` guardati solo come CONTEGGIO (60,7% e 63,8%), mai come P/L.

COM'È FINITA — 07/12/2026, griglia `gbm_fisso`, 150 tagli casuali, 2026 e 2025:
**BOCCIATA**, forma della morte «**degrada piano: era selezione**». Tiene il 62% dei segnali
e il 72,6% delle operazioni (op/g 63,9 → 46,4).

    periodo   base $    regola $   caso mediana   percentile   appaiata $      t
    sco26    −723,53    +517,09      −363,34       99,3° ✓     +1.240,62   +3,08
    con26    +103,74    +301,52       +15,94       87,3° ✗       +197,78   +0,54
    nuovo    +285,01    +360,81      +180,61       85,3°          +75,80   +0,25
    live26   +275,73    +347,84       +45,59       86,0°          +72,11   +0,17
    1sem25  +3.858,94  +2.823,75    +2.903,78      40,0°       −1.035,19   −2,31
    2sem25   +149,26     +56,60      +110,09       42,7°          −92,66   −0,27

**L'unico numero che grida sta dentro la finestra su cui l'ho scelta.** 99,3° percentile,
p = 0,007, t +3,08 su 123 giorni — e non è una prova, è il pre-vaglio allo specchio. Fuori
da lì il verso resta giusto in tutte e tre le finestre pulite del 2026 ma **non si stacca mai
dal caso**: 87,3° / 85,3° / 86,0°, differenze appaiate +198$ / +76$ / +72$ con t +0,54 /
+0,25 / +0,17.

Senza il campo della data di scelta, fra tre mesi questa riga si rileggerebbe come «regola
con t +3,08 bocciata per un pelo su con26» e qualcuno la riproverebbe. **È la riga per cui
quel cancello esiste.**

LA MIA DEMOLIZIONE AVEVA INDOVINATO IL PUNTO DI ROTTURA, ed era scritta sopra prima del
verdetto: «mi aspetto che cada su `nuovo` o sulla finestra live, non sui tagli casuali di
`sco26`». E il numero che l'ha predetta meglio di tutti è quello di **`2sem25`** — l'unica
finestra insieme pulita e discriminante (base +$0,0209/op, quasi identico a `con26`): là il
mio pre-vaglio dava t **+1,48**, sotto il cancello, e il banco ha confermato **42,7°
percentile** con −93$ appaiati. Cioè: `2sem25` ha dato la risposta giusta dove `sco26` dava
un +3,08 falso. Per il prossimo filtro su questo conto, **la scoperta va fatta là**.

E la leva «di cella» che avevo ipotizzato **esiste, misurata**: una regola di cella blocca un
segnale e **libera un posto** (62% dei segnali → 72,6% delle operazioni), mentre una di
candela toglie operazioni in blocco (`mercato_mosso`: 51% → 36,2%). Non è bastata, e il
perché è aritmetico: con un edge di **1,04 punti base per operazione**, riempire il posto
liberato col titolo successivo in alfabeto non è un miglioramento, è un altro sorteggio.

Il file resta qui apposta. Dettagli in `tornate/dic26b/cerca.md`, verdetto nel quaderno.
"""
import numpy as np

NOME = "mercato_concorde"
IPOTESI = ("il rientro rientra solo se il movimento era di flusso, non di informazione: "
           "tieni il segnale solo se il titolo e il LISTINO stanno dalla stessa parte di "
           "50 nell'rsi")
PERCHE = ("sco26: tenuti +$0,1311/segnale contro +$0,0118 di base e -$0,1830 dei bloccati, "
          "t appaiata +2,68 su 122 giorni su 122; dentro i terzili dell'rsi del TITOLO "
          "(che il modello vede) il margine resta +0,501/+0,190/+0,294, quindi non e' "
          "quella colonna travestita; 47 titoli su 69 e 7 settori su 11")
AUTORE = "agente/cerca_dic26b"


def _media_di_riga(A):
    """La media dei titoli presenti nella candela. Righe tutte-NaN -> NaN, senza avvisi."""
    buono = np.isfinite(A)
    quanti = buono.sum(axis=1, keepdims=True)
    somma = np.where(buono, A, 0.0).sum(axis=1, keepdims=True)
    return np.where(quanti > 0, somma / np.maximum(quanti, 1), np.nan)


def tiene(d, m):
    rsi = m("rsi")
    mkt = _media_di_riga(rsi)                    # il listino nella stessa candela
    # stessa parte del centro: il prodotto degli scostamenti da 50 e' positivo.
    # NaN in un confronto -> False -> "non so" -> non apro.
    return (rsi - 50.0) * (mkt - 50.0) > 0.0
