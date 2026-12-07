"""
`accordo_tassi` con una condizione in più: che TLT si sia **davvero mosso**.

RICHIEDE `m.esterno("TLT", "roc")`, `m.esterno("TLT", "atr")`, `m.esterno("TLT", "close")`.

--------------------------------------------------------------------------------
PERCHÉ ESISTE: NON È UNA SOGLIA IN PIÙ, È UNA DOMANDA DIVERSA

Questa regola è un **sottoinsieme stretto** di `accordo_tassi` (tiene il 39,7% dei segnali
di `2sem25` contro il 50,2%, quindi Jaccard **0,791** per costruzione). Il mio predecessore
ha giustamente criticato se stesso per aver portato al banco `mercato_giu_e_mosso`
annidata in `mercato_mosso`: «provarle entrambe è un morso e mezzo». Quindi dichiaro
subito perché qui l'annidamento è informativo e non un secondo morso:

**`accordo_tassi` e questa rispondono a due domande che danno verdetti opposti.** Se il
meccanismo è «la propensione al rischio condiziona il rientro», allora il **segno** di TLT
basta e aggiungere «e deve essersi mosso» taglia segnali buoni senza guadagnare niente. Se
invece conta l'**intensità** — il rientro muore solo quando il mondo esterno si muove
abbastanza da imporre un prezzo nuovo — allora il segno da solo è rumore per metà, e la
versione forte deve battere la versione piana sulla stessa finestra.

I numeri dicono la seconda cosa, e per questo la porto:

    finestra           tiene      tenuti      base      delta      (piana, per confronto)
    2sem25 (scoperta)  39,7%     +0,2551   +0,0562   +0,1988           +0,1111
    1sem25 (gratis)    37,8%     +1,3038   +1,1809   +0,1229           +0,1089
    sco26  (vista)     42,0%     +0,1471   +0,0206   +0,1265           +0,1320

Su `2sem25` il delta **quasi raddoppia** (+0,1988 contro +0,1111) togliendo solo un quinto
dei segnali in più. In `1sem25` e `sco26` sta dove sta la piana. Cioè: la finestra di
scoperta dice «conta l'intensità», le altre due dicono «è indifferente». **Questa
discordanza è il motivo per cui la porto al banco invece di deciderla io**: il banco
giudica differenze appaiate contro tagli casuali della stessa taglia, ed è l'unico
strumento che può separare le due letture.

Conteggi (mai il P/L): `con26` 3.360 segnali → ~1.827 operazioni · `nuovo` 1.732 → ~942.
Larghi rispetto ai cancelli (500 e 200).

LA SOGLIA NON È PESCATA

Il confine è a **1**: «TLT si è spostato in 10 candele quanto la sua candela tipica», cioè
`|roc| / (atr/close) ≥ 1`. È un confine **nelle unità**, non nei dati — lo stesso confine,
nella stessa forma, che `mercato_mosso` usava sul listino. Non ho cercato 0,5 o 2 per
vedere quale rendeva meglio: ho preso l'uno e ho misurato quello.

--------------------------------------------------------------------------------
LA MIA DEMOLIZIONE, SCRITTA PRIMA DEL VERDETTO

1. **Mi aspetto che questa cada e che passi la piana, oppure che cadano entrambe.** Il
   motivo è aritmetico: su `sco26` la forte fa **+0,1265** contro **+0,1320** della piana,
   cioè aggiungere la condizione di intensità là non serve a niente. Se l'intensità
   contasse davvero, il vantaggio dovrebbe esserci in tutte e tre le finestre, non solo in
   quella su cui ho scelto. **Un effetto che appare solo nella finestra di scoperta è la
   definizione di selezione**, e l'ho visto accadere oggi a `mercato_concorde` (99,3° dove
   era stata scelta, 85-87° fuori).
2. Se invece passa **questa** e non la piana, la lettura è «conta l'intensità, non il
   segno» — ed è una conclusione che vale per la prossima tornata più del conto.
3. Se passano **entrambe**, va presa la **piana**: tocca meno il conto, copre più giorni
   (128/128 contro una copertura che non ho misurato su questa) e non porta un parametro.

**IL NUMERO CHE LA UCCIDE:** se in `con26` il suo delta per segnale non è **superiore** a
quello di `accordo_tassi`, questa regola non ha ragione di esistere, qualunque percentile
raggiunga: la sua unica tesi è «l'intensità aggiunge qualcosa», e quel confronto è il suo
esame. E come le altre due: percentile sotto il 95° in `con26`, oppure t sotto 1,0 in
`live26`, significa **sgonfia**, non «non misurabile».

--------------------------------------------------------------------------------
COSTO DAL VIVO SU 77 TITOLI

Identico a `accordo_tassi` — **la stessa chiamata, lo stesso simbolo, zero righe in più**:
le tre colonne (`roc`, `atr`, `close`) escono tutte da `add_indicators` sulle candele di
TLT che il preambolo scarica comunque. Gruppo 0 più un preambolo: una pagina
multi-simbolo, **0,33 s** misurati su un giro di 73-86 s, `MatriceLive` resta 1×1, nessun
giro a due passate, nessun cancello del ciclo toccato, zero MiB di lightgbm.

Qualità su IEX: TLT **4,7%** di candele degeneri su 22.916 (2023-12 → 2026-12).

MISURATO SU: griglia `gbm_fisso` (`models/predittore_gbm_15m_h2.pkl`, soglia 0,0624),
             candele IEX, prezzi `O[u+1]` → `O[u+3]`.
SCELTA IL:    2026-12-07, sulla finestra `2sem25` (con `sco26` e `1sem25` già guardate).
"""
import numpy as np

NOME = "accordo_tassi_forte"
IPOTESI = ("come accordo_tassi, ma il rientro muore solo quando il mercato obbligazionario "
           "si e' mosso abbastanza da imporre un prezzo nuovo: tieni il segnale quando la "
           "scommessa e il verso di TLT vanno d'accordo E TLT si e' spostato almeno quanto "
           "la sua candela tipica")
PERCHE = ("sulla finestra di scoperta il delta per segnale quasi raddoppia rispetto alla "
          "versione piana (+0,1988 contro +0,1111 su 2sem25) togliendo un quinto di "
          "segnali in piu'; ma in sco26 fa +0,1265 contro +0,1320, cioe' la condizione di "
          "intensita' la' non serve. La discordanza fra le due finestre e' esattamente cio' "
          "che il banco sa separare e io no: sottoinsieme stretto della piana, Jaccard 0,791")


def tiene(d, m):
    """Accordo di verso **e** movimento di TLT pari ad almeno una sua candela tipica.

    `|roc| / (atr/close) ≥ 1`: un confine nelle unità, non un quantile dei dati.
    NaN → `False` in entrambi i fattori: non sapere vuol dire non aprire.
    """
    scommessa = np.sign(m.previsione)                            # (giri × titoli)
    roc = m.esterno("TLT", "roc")                                # (giri × 1)
    rischio = -np.sign(roc)
    scala = m.esterno("TLT", "atr") / (m.esterno("TLT", "close") + 1e-9)
    forte = np.abs(roc / 100.0) >= scala
    return ((scommessa * rischio) > 0) & forte
