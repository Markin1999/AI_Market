"""
Il modello compra e vende il RIENTRO: le sue cinque colonne più informative (`dist_vwap`,
`ret_12`, `roc`, `intrabar`, `ret_4`) hanno tutte IC **negativa** contro il rendimento a 30
minuti — misura del pezzo VISTE, 07/12. Un rientro è il pagamento che si incassa per aver
dato liquidità a chi ERA COSTRETTO a scambiare. Se nessuno è costretto, non c'è niente da
incassare: l'escursione che il modello legge è rumore del feed (su IEX si vede il 2-3% del
volume), e non torna indietro perché non era andata da nessuna parte.

La domanda «c'è pressione sul mercato in questo momento?» **non sta in nessuna delle 29
colonne** di `alpha_features` (righe 59-99): `atr_pct`, `rv20`, `hl_pct` dicono quanto si
muove QUESTO titolo, non se l'intero listino si sta muovendo. Questa regola la chiede ai
76 titoli che il modello non guarda: `|media dei 77 di roc|`, cioè di quanto si è spostato
il listino nelle ultime 10 candele, misurato in unità dell'ATR medio del listino stesso.

CONFINE NATURALE, NON PESCATO: il rapporto vale 1 quando il movimento del mercato in 10
candele è pari all'ampiezza tipica di UNA candela — cioè il listino non è andato da nessuna
parte. Non ho scelto 1 fra tanti: ho misurato anche 0,5× (tiene il 65%), 2× (7,5%) e 3×
(1,1%) e porto l'unica soglia che ha un significato nelle unità, non nei quantili. 1,0 è il
confine fra «il mercato è fermo» e «il mercato si è mosso».

IL NUMERO CHE REGGE TUTTO — IC per CANDELA (correlazione trasversale fra la previsione di
`gbm_fisso` e il rendimento 30 min dei 77 titoli, poi t fra le candele: così la
correlazione +0,133 dentro la candela non gonfia niente):

    |mkt|/ATRmkt      sco26 (2.829 candele)        2025 intero (5.956 candele)
    [0,0 0,5)      IC -0,00756   t -1,45        IC +0,00480   t +1,18
    [0,5 1,0)      IC -0,00149   t -0,22        IC +0,01497   t +3,29
    [1,0 2,0)      IC +0,00641   t +0,82        IC +0,01644   t +3,33
    [2,0  inf)     IC +0,00778   t +0,38        IC +0,02459   t +3,00

**Monotòno in entrambi i periodi**, e nel 2026 la previsione del modello ha IC NEGATIVA
dove il mercato è fermo. Differenza fermo→mosso: +0,01175 (t +1,40) in sco26, +0,00958
(t +1,84) sul 2025. Il 2025 non l'ho usato per scegliere.

Non è una ri-lettura della candela del titolo: dentro i tre terzili del movimento PROPRIO
del titolo (che il modello vede) il margine resta +0,211 / +0,167 / +0,255 $/segnale.
Il livello di volatilità del mercato (media di `atr`/`close` dei 77) invece NON condiziona
(−0,016/+0,114/+0,014 dentro gli stessi terzili): quello che conta è il movimento
realizzato, non la volatilità.

PRE-VAGLIO sui segnali, sco26, prezzi tradeable (entrata all'open della candela dopo,
uscita 30 min dopo): tiene 5.541 segnali su 14.465 (38,3%), tenuti **+$0,1311/segnale**
contro +$0,0118 di base e **−$0,0622** dei bloccati, t appaiata giornaliera **+2,26** su
111 giorni. Sul 2025, che non ho usato per scegliere: delta +0,3014 (1sem25) e +0,1928
(2sem25) — **stesso segno in entrambi**, che è esattamente ciò che `stoch_estremi` non
aveva (là le code rendevano MENO del centro sul 2025, e il banco l'ha bocciata al 6,7°
percentile di 1sem25).

LA MIA DEMOLIZIONE, SCRITTA PRIMA DEL VERDETTO:
1. **Stabilità trasversale debole.** Il margine è positivo in soli **37 titoli su 71**
   (mediana +$0,042) e **6 settori su 11**. `stoch_estremi` aveva 51/77 e 10/11 ed è stata
   bocciata comunque: qui la base è più fragile, non più solida.
2. **Un mese porta il conto.** Dentro sco26 il delta mensile è +0,03 / −0,39 / −0,18 /
   +0,48 / **+1,21** / +0,06: maggio da solo vale più della somma degli altri cinque. Se
   maggio fosse un caso, il t +2,26 scende.
3. **Tiene 111 giorni su 123.** In 12 giorni di sco26 la regola non lascia passare nessun
   segnale: la differenza appaiata di quei giorni è tutta a carico del base, e il banco li
   conta.
4. **Il feed.** La griglia è IEX. Il rumore del feed sottile è idiosincratico, quindi
   DILUISCE la media dei 77: `|mkt_roc|` su IEX è un limite inferiore di quello vero, e la
   soglia 1× ATR cadrebbe in un posto diverso su SIP. Non l'ho misurato.
5. Se cade, mi aspetto che cada su `con26` (il margine è concentrato in due mesi su sei) e
   non sui tagli casuali di `sco26`.

TRASVERSALE → MISURABILE AL BANCO, NON DEPLOYABILE OGGI. `tiene` legge gli altri 76 titoli
della stessa candela. Dal vivo `filtri_tornate.MatriceLive` è 1×1 e
`verifica_non_divergenza` (K=4 dal 07/12) la **rifiuta all'avvio del motore**, rumorosamente
e non in silenzio. Costo per renderla eseguibile: il motore deve passare a `MatriceLive` UN
SOLO FLOAT per giro (la media dei 77 di `roc` e la media dei 77 di `atr/close`). Non serve
la seconda passata del gruppo B: basta calcolarlo nella passata di oggi e usarlo al giro
DOPO (correlazione di rango della sezione ritardata di una candela: 0,995, misura del pezzo
CODICE). Costo dal vivo: due medie su 77 numeri = microsecondi, zero chiamate HTTP, zero
RAM. Scritta così, banco e live calcolano la stessa cosa per costruzione.

SCELTA: su `sco26` (2026-01-01 → 2026-06-30), pezzo CERCA della tornata `dic26b`, 07/12/2026.
Il 2025 è riscontro, non selezione. `con26` e `nuovo`: guardati solo come CONTEGGIO
(con26 39,6%, nuovo 46,3%), mai come P/L.

COM'È FINITA — 07/12/2026, griglia `gbm_fisso`, 150 tagli casuali, 2026 e 2025:
**BOCCIATA**, e la forma della morte è «**non si distingue dal caso**» — la peggiore delle
quattro, perché non emerge dai tagli casuali **nemmeno dentro la finestra in cui è stata
scelta**. Blocca il 51% dei segnali e porta il conto da 63,9 a **23,1 operazioni al giorno**.

    periodo   base $    regola $   caso mediana   percentile   appaiata $      t
    sco26    −723,53    +298,01      −167,33        90,0° ✗     +1.021,54   +2,10
    con26    +103,74    +181,18       −37,01        84,0° ✗        +77,44   +0,20
    nuovo    +285,01      +8,31      +113,03        33,3°         −276,70   −0,65
    live26   +275,73     −58,19       −43,22        48,0° ✗       −333,92   −0,64
    1sem25  +3.858,94  +2.342,17    +2.426,82       43,3°       −1.516,77   −1,97
    2sem25   +149,26    +587,90      +110,09        94,0°         +438,64   +1,08

LA LEZIONE, E NON È SULLA REGOLA — È SUL METRO CON CUI L'HO SCELTA.
Il mio pre-vaglio diceva «t appaiata +2,26 contro il base» e il banco ha misurato +2,10: la
misura era giusta. Ma il criterio del banco è **meglio dei tagli casuali della stessa
taglia**, non meglio del base — e in `sco26` la mediana dei tagli a sorte vale −167$ contro
un base di −723$, cioè **+556$ dei +1.022$ appaiati, il 54%, li incassa un taglio a caso**,
solo perché toglie operazioni in un periodo in cui il conto perde −$0,0920 per operazione.

Da cui la cosa da portarsi via, che vale per qualunque filtro futuro su questo conto:
**`sco26` è l'unica finestra del 2026 in cui un filtro non può distinguersi** (base
−$0,0920/op: tagliare vince gratis), e `1sem25` è inutile nel verso opposto (+$0,4603/op:
tagliare perde gratis). L'unica finestra insieme **discriminante e pulita** è **`2sem25`**
(+$0,0209/op, quasi identico a `con26`: +$0,0232), e là questa regola stava al 94,0°
percentile — sotto il cancello. Ho pre-vagliato nel posto sbagliato, ed è questo che ha
prodotto un candidato che sembrava forte.

Nota tecnica aperta, chiusa da una misura e non da questo file: `tagli_casuali`
(`banco.py:165-180`) blocca **celle** a sorte, mentre questa regola è di **candela** e butta
i 77 titoli insieme. A pari segnali bloccati le due togliono un numero diverso di
*operazioni* (misurato: questa tiene il 38,3% dei segnali e il **36,2%** delle operazioni —
proporzionale; una regola di cella come `mercato_concorde` tiene il 62% dei segnali e il
**72,6%** delle operazioni). Questo **non** spiega un `nuovo` al 33,3° percentile né una t
live negativa, e non salva la regola: serve a chi proporrà la prossima regola di candela.

Il file resta qui apposta. Dettagli in `tornate/dic26b/cerca.md`, verdetto nel quaderno.
"""
import numpy as np

NOME = "mercato_mosso"
IPOTESI = ("il rientro si paga solo quando qualcuno e' costretto a scambiare: tieni il "
           "segnale solo se il LISTINO si e' mosso piu' di una candela (|media dei 77 di "
           "roc| > media dei 77 di atr/close)")
PERCHE = ("l'IC per candela della previsione di gbm_fisso cresce in modo monotono col "
          "movimento del mercato in sco26 (-0,0076 / -0,0015 / +0,0064 / +0,0078) e sul "
          "2025 (+0,0048 / +0,0150 / +0,0164 / +0,0246); dentro i terzili del movimento "
          "PROPRIO del titolo il margine resta +0,211/+0,167/+0,255 $/segnale")
AUTORE = "agente/cerca_dic26b"


def _media_di_riga(A):
    """La media dei titoli presenti nella candela. Righe tutte-NaN -> NaN, senza avvisi.

    `np.nanmean` su una riga tutta NaN alza un RuntimeWarning e torna NaN: le righe prima
    della prima candela di ogni titolo sono esattamente così. Qui si contano i presenti a
    mano, e NaN finisce in "non so" = non apro, come vuole il contratto.
    """
    buono = np.isfinite(A)
    quanti = buono.sum(axis=1, keepdims=True)
    somma = np.where(buono, A, 0.0).sum(axis=1, keepdims=True)
    return np.where(quanti > 0, somma / np.maximum(quanti, 1), np.nan)


def tiene(d, m):
    roc = m("roc") / 100.0                      # rendimento a 10 candele, in frazione
    atr_pct = m("atr") / (m("close") + 1e-9)    # ampiezza tipica di UNA candela
    # il mercato = i 77 titoli della stessa candela (ultima candela chiusa di ciascuno)
    mkt = _media_di_riga(roc)
    atr_mkt = _media_di_riga(atr_pct)
    tenuto = np.abs(mkt) > atr_mkt              # NaN in un confronto -> False -> non apro
    return np.broadcast_to(tenuto, m.forma())
