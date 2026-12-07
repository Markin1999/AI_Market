"""
La metà di `mercato_mosso` che porta tutto il carico, e il meccanismo che la prevedeva.

`mercato_mosso` tiene i segnali quando il listino si è spostato più di una candela, **in un
verso qualunque**. Tagliata nei due versi, su sco26, non è simmetrica:

    mercato GIÙ più di 1 ATR   tiene 18,4%   tenuti +$0,4833/segnale   t appaiata +2,44
    mercato SU  più di 1 ATR   tiene 19,9%   tenuti −$0,1954/segnale   t appaiata −0,83
    base                                     +$0,0118/segnale

Il meccanismo prevede questa asimmetria e non la scopre: il rientro che `gbm_fisso` incassa
è il compenso per aver dato liquidità a chi era costretto a scambiare, e la liquidità
diventa scarsa **quando i prezzi scendono** — vendite forzate, margini, limiti di rischio.
Quando il listino sale di altrettanto nessuno è costretto a niente, e il compenso non c'è.
È la cosa che la letteratura chiama evaporazione della liquidità (Nagel 2012: i rendimenti
da inversione a breve esplodono con il VIX alto e i mercati in discesa).

QUANTO È CONSISTENTE FUORI DALLA FINESTRA DI SCELTA — il delta (tenuti − base) per segnale:

    sco26 (scelta)   +$0,4715      t appaiata +2,44   su 71 giorni di 123
    1sem25           +$0,4146      t appaiata +0,95   su 90 giorni
    2sem25           +$0,6625      t appaiata +0,62   su 63 giorni

**Tutti e tre grandi e nello stesso verso.** È la migliore consistenza fra finestre di tutto
quello che ho misurato, e il contrario esatto della firma che ha ucciso `stoch_estremi` (là
il 2025 si capovolgeva, 6,7° percentile in 1sem25). Il verso SU, per confronto, è
incoerente: +$0,1645 in 1sem25 e −$0,1505 in 2sem25.

Non è una ri-lettura del titolo: dentro i tre terzili di |`roc`| del titolo — il movimento
che il modello vede — il margine tenuti−bloccati resta **+0,612 / +0,416 / +0,592**
$/segnale. Per settore è positivo in **9 su 11**, il meglio dei tre candidati.

LA MIA DEMOLIZIONE, SCRITTA PRIMA DEL VERDETTO:
1. **71 giorni su 123.** In 52 giorni di sco26 la regola non lascia passare un solo segnale,
   perché il listino non è mai scivolato di più di una candela. Il banco pretende t ≥ 2 sulla
   finestra live (93 giorni): qui la finestra utile si riduce a ~50-60 giorni, e la
   differenza appaiata dei giorni vuoti è tutta a carico del base. **Questo è il punto in
   cui mi aspetto che cada**, e non è un difetto della tesi: è che la tesi parla di un
   evento raro e il metro misura giorni.
2. **Tre mesi su sei portano il conto.** Delta mensile +1,07 / +0,10 / −0,36 / +2,04 /
   +1,65 / +0,01: aprile e maggio da soli valgono più di tutto il resto, e marzo è negativo
   (ed è anche il mese con più segnali tenuti, 1.048). Se aprile e maggio fossero due
   episodi, non resta niente.
3. **28 titoli su 46**: una monetina. L'effetto è di MERCATO, non di titolo, quindi non mi
   aspetterei stabilità per titolo — ma non potendo distinguere «effetto di mercato» da
   «pochi episodi fortunati» con 46 titoli, questo non è una difesa.
4. **Un verso scelto fra due.** Ho misurato GIÙ e SU nella stessa batteria e porto quello
   che vince. Il meccanismo prevedeva questo verso, ma il meccanismo l'ho scritto sapendo
   che il modello è una macchina da rientro — non l'ho registrato prima di guardare.
   Correzione onesta: su 2 ipotesi, il p di una t = 2,44 va raddoppiato.
5. **È ANNIDATA in `mercato_mosso`.** 5.030 celle su 10.892 (Jaccard 0,46): non è un
   candidato indipendente, è la sua metà buona. Provarle entrambe è un morso e mezzo, non
   due. Se se ne prova una sola, `mercato_mosso` ha una scelta in meno e una copertura di
   giorni molto migliore (111 contro 71), e per questo l'ho messa prima.

OPERAZIONI (cancello 500 nei due periodi 2026): con26 1.384 segnali tenuti su 8.087
(17,1%) → ~750 operazioni; `nuovo` 980 su 4.651 (21,1%) → ~530. Misurabile, ma è il
candidato più vicino al bordo dei tre.

TRASVERSALE → MISURABILE AL BANCO, NON DEPLOYABILE OGGI. Come `mercato_mosso`: dal vivo
servono due float per giro (media dei 77 di `roc`, media dei 77 di `atr/close`), nessuna
seconda passata, nessuna chiamata HTTP in più. `filtri_tornate.verifica_non_divergenza`
(K=4 dal 07/12) la rifiuta all'avvio finché quei float non esistono.

SCELTA: su `sco26` (2026-01-01 → 2026-06-30), pezzo CERCA della tornata `dic26b`,
07/12/2026. `con26` e `nuovo`: solo conteggi, mai P/L.

COM'È FINITA — 07/12/2026, griglia `gbm_fisso`, 150 tagli casuali, 2026 e 2025:
**BOCCIATA**. Porta il conto da 63,9 a **11,1 operazioni al giorno** (~2.100 nel 2026: il
cancello delle 500 non c'entra, era misurabile).

    periodo   base $    regola $   caso mediana   percentile   appaiata $      t
    sco26    −723,53    +530,62       −39,28       98,0° ✓     +1.254,15   +2,53
    con26    +103,74    +110,69        +5,34       69,3° ✗         +6,95   +0,02
    nuovo    +285,01    +222,54       +41,77       77,3°          −62,47   −0,15
    live26   +275,73    +298,74       +11,87       88,0°          +23,01   +0,04
    1sem25  +3.858,94  +1.069,51    +2.074,47     **0,0°**     −2.789,43   −2,29
    2sem25   +149,26    +379,97       +85,08       84,0°         +230,71   +0,52

`1sem25` allo **0,0° percentile**: su 150 tagli casuali della stessa dimensione *nessuno*
fa peggio della regola. È la stessa firma di `stoch_estremi` (6,7°) — la struttura esiste
solo dove il modello non sa niente.

**LA MIA PREVISIONE ERA SBAGLIATA, E LO SCRIVO PERCHÉ LA DISTINZIONE CONTA.** Avevo scritto
«mi aspetto bocciata, forma *i giorni non bastano*: delta grande e giorni pochi è la firma
di pochi episodi». È l'unica delle tre previsioni che non ha colto il punto. Non è un
effetto piccolo da misurare meglio: **è zero**. Con `banco.potenza` sulle finestre pulite:

    regola                  periodo   $/giorno   sd      giorni per |t| = 2
    mercato_giu_e_mosso     con26      +0,09     40,13   750.000  (~2.976 anni)
                            live26     +0,25     59,65   232.500  (~923 anni)
    mercato_mosso           con26      +1,03     44,71     7.500  (~30 anni)
    mercato_concorde        con26      +2,64     42,29     1.029  (~4,1 anni)

Nove centesimi al giorno in `con26` non sono «non lo so»: sono «si sgonfia». Avevo letto la
copertura di giorni (71 su 123) come la causa, e invece era un sintomo: la regola apre poco
perché l'evento è raro, ma dove apre non guadagna. **Confondere «non misurabile» con
«sgonfio» è il modo in cui una famiglia morta resta aperta per mesi**: la prima chiede di
aspettare dati, la seconda chiede di smettere. Questa chiede di smettere.

Il file resta qui apposta. Dettagli in `tornate/dic26b/cerca.md`, verdetto nel quaderno.
"""
import numpy as np

NOME = "mercato_giu_e_mosso"
IPOTESI = ("la liquidita' si paga quando scappa: tieni il segnale solo se il LISTINO e' "
           "scivolato piu' di una candela (media dei 77 di roc < -media dei 77 di atr/close)")
PERCHE = ("delta tenuti-base per segnale +$0,4715 in sco26 (t +2,44), +$0,4146 in 1sem25 e "
          "+$0,6625 in 2sem25 — stesso verso in tutte e tre le finestre, 9 settori su 11; "
          "il verso SU e' incoerente (+0,16 / -0,15), e il meccanismo lo prevedeva")
AUTORE = "agente/cerca_dic26b"


def _media_di_riga(A):
    """La media dei titoli presenti nella candela. Righe tutte-NaN -> NaN, senza avvisi."""
    buono = np.isfinite(A)
    quanti = buono.sum(axis=1, keepdims=True)
    somma = np.where(buono, A, 0.0).sum(axis=1, keepdims=True)
    return np.where(quanti > 0, somma / np.maximum(quanti, 1), np.nan)


def tiene(d, m):
    roc = m("roc") / 100.0
    atr_pct = m("atr") / (m("close") + 1e-9)
    mkt = _media_di_riga(roc)
    atr_mkt = _media_di_riga(atr_pct)
    tenuto = mkt < -atr_mkt                      # NaN in un confronto -> False -> non apro
    return np.broadcast_to(tenuto, m.forma())
