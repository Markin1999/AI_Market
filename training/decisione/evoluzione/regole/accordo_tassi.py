"""
La scommessa di `gbm_fisso` e la propensione al rischio del mercato obbligazionario
devono andare nello stesso verso.

RICHIEDE `m.esterno("TLT", "roc")` — il metodo nuovo di `matrici.py` (serie giri × 1,
riportata in avanti). Finché non c'è, questa regola non si carica: è voluto, non è un
bug da aggirare con un ripiego che misurerebbe un'altra cosa.

--------------------------------------------------------------------------------
IL NUMERO DA CUI PARTE TUTTO, E CHE NON ERA MAI STATO MISURATO IN QUESTA TORNATA

`gbm_fisso` è un modello di **RIENTRO**, e non per modo di dire: su 27.167 segnali del
2026 il segno della previsione va **CONTRO** il movimento proprio recente del titolo nel
**91,5%** dei casi sull'ultima candela (correlazione di segno **−0,830**) e nell'**82,9%**
sulle ultime quattro (−0,658). Sul 2025: 92,6% e 83,5%. Non è un modello di tendenza con
qualche rientro dentro: è un modello di rientro, e basta.

Questo numero **non è un P/L**, quindi scegliere il verso dell'ipotesi a partire da lui
non è pesca: è il meccanismo del conto, letto prima di guardare quanto rende qualunque
cosa.

IL MECCANISMO, scritto da quel numero

Scommettere sul rientro vuol dire scommettere che lo spostamento del titolo **non ha una
causa che persiste**. Un rimbalzo al rialzo si completa nei 30 minuti successivi se la
propensione al rischio è presente; se la propensione sta evaporando, il rimbalzo viene
rivenduto e il rientro muore. Simmetricamente per lo short.

**Le 29 colonne del modello non possono sapere niente di questo, e nemmeno i 77 titoli
messi insieme.** Un listino azionario che scende può essere un ri-prezzamento macro o un
flusso di vendite forzate: dal lato azionario i due casi sono identici. Il mercato dei
titoli di Stato li distingue, perché non è azionario.

QUANTO È NUOVA, MISURATA (e non data per buona)

    corr( |mov TLT| / sua ATR , |mov listino| / sua ATR )   = +0,029 (2025) · +0,030 (2026)
    corr( mov TLT con segno , mov listino con segno )       = +0,016 (2025) · +0,231 (2026)

Lo 0,03 è la riga che apre la porta: il movimento di TLT condivide con il movimento del
listino lo **0,1%** della varianza. Qualunque cosa questa regola misuri, **non può essere
`mercato_mosso` travestita** — quella è morta, e non è questa. Riscontro diretto sulle
celle in segnale del 2026:

    Jaccard con `mercato_mosso`        0,320   corr +0,056
    Jaccard con `mercato_giu_e_mosso`  0,187   corr +0,072
    Jaccard con `mercato_concorde`     0,451   corr +0,140

--------------------------------------------------------------------------------
LA FORMA: DI CELLA, NON DI CANDELA — e non è un dettaglio estetico

`mercato_mosso` e `mercato_giu_e_mosso` erano regole di **candela**: buttavano i 77 titoli
insieme e toglievano operazioni in blocco, mentre i tagli casuali del banco bloccano
**celle**. Il pezzo GIUDICA ha dimostrato che quello squilibrio non cambiava i verdetti,
ma restava una crepa dichiarata nel quaderno
(`nota:stessa_taglia_in_segnali_non_e_in_operazioni`).

Questa regola decide **cella per cella**, perché il suo ingrediente è il segno della
previsione di *quel* titolo. A pari segnali bloccati blocca operazioni come un taglio di
celle: il metro del banco le è appaiato di struttura, non per fortuna.

E la conseguenza che conta per il cancello che ha ucciso tutti e tre i candidati di oggi
— `t ≥ 2` sulla differenza appaiata in `live26`:

    giorni con almeno un segnale tenuto    2sem25 128/128 · sco26 122/122 · live26 93/93

`mercato_giu_e_mosso` ne copriva **71 su 123** e il pezzo CERCA aveva previsto che sarebbe
caduta lì. Questa copre **tutto**. Se la t resta bassa non sarà perché i giorni non
bastano — e lo scrivo prima, perché «non misurabile» e «sgonfio» chiedono cose opposte.

--------------------------------------------------------------------------------
I NUMERI, E DOVE LI HO GUARDATI

Finestra di **scoperta: `2sem25`** (base +$0,0209/op: togliere operazioni non regala
niente, e non brucia nessun periodo d'esame — memoria `finestra-di-scoperta-2sem25`).
Misure per **segnale**, prezzi tradeable (`O[u+1]` → `O[u+3]`), griglia `gbm_fisso`
soglia 0,0624, 27.203 segnali nel 2026 (lo stesso numero del banco, cella per cella).

    finestra           tiene      tenuti      base      delta     t giornaliera
    2sem25 (scoperta)  50,2%     +0,1673   +0,0562   +0,1111        +1,29  (128 gg)
    1sem25 (gratis)    49,3%     +1,2898   +1,1809   +0,1089        +0,27  (121 gg)
    sco26  (vista)     52,0%     +0,1526   +0,0206   +0,1320        +1,94  (122 gg)

**Tre finestre, tre delta fra +0,109 e +0,132.** È la proprietà che nessuno dei candidati
morti aveva: `mercato_concorde` faceva 99,3° percentile nella finestra in cui era stata
scelta e 42,7° in `2sem25`; `concordi_roc` si capovolgeva nei terzili firmati.

Conteggi per i cancelli (mai il P/L di questi periodi):
`con26` 3.963 segnali → ~2.155 operazioni · `nuovo` 2.167 → ~1.178 · `live26` 5.190 →
~2.823. Il cancello è 500 nel 2026 e 200 in `nuovo`: **larghi**, non al bordo.

I DUE CONTROLLI CHE HANNO UCCISO I CANDIDATI PRECEDENTI, APPLICATI A QUESTO

(a) terzili **FIRMATI** del `roc` proprio del titolo — la colonna che il modello vede. È
    il controllo che ha ucciso `concordi_roc` (+0,874 / +0,077 / −0,448: aiutava solo dove
    il titolo era sceso):

        2sem25   +0,024 / +0,026 / +0,275      (nessuno negativo)
        sco26    +0,207 / +0,139 / +0,040      (tutti e tre positivi)
        1sem25   +0,961 / +0,002 / −0,779      (T3 negativo: la crepa, vedi sotto)

(b) quartili del movimento **firmato del listino** — cioè: resta qualcosa oltre la
    sezione trasversale dei 77, che è documentata vuota?

        sco26    +0,222 / +0,109 / +0,090 / +0,046    (tutti e quattro positivi)
        2sem25   −0,105 / +0,017 / +0,387 / +0,137    (tre su quattro)

(c) ora del giorno (`tod` **è** una delle 29 colonne, quindi va controllata):

        2sem25   −0,051 / +0,275 / +0,154 / +0,088
        sco26    +0,201 / −0,001 / +0,175 / +0,204

(d) mensile su `2sem25` — il controllo che ha smontato `concordi_roc`, dove settembre da
    solo portava tutto:

        +0,317 / −0,147 / +0,323 / +0,075 / +0,188 / −0,125   → 4 mesi su 6, nessuno domina

--------------------------------------------------------------------------------
LA MIA DEMOLIZIONE, SCRITTA PRIMA DEL VERDETTO

1. **Il verso l'ho scelto su dati che avevo già guardato, e lo dichiaro.** La mappa che
   me l'ha suggerito (i quattro quadranti segno-listino × segno-TLT) l'ho letta su
   `2sem25` **e su `sco26`**. La direzione «TLT su = fuga dal rischio» è un fatto da
   manuale e non è stata adattata, ma la tesi «l'accordo paga» l'ho confermata avendo
   `sco26` sotto gli occhi. Quindi **`sco26` per me non è una conferma pulita**: le
   finestre pulite di questo candidato sono `con26`, `nuovo` e `live26`. Il banco applicherà
   il suo criterio (95° in `sco26` **e** `con26`) come è scritto, e va bene così: ma il
   numero a cui credo è quello di `con26`.
2. **Le mie prime due ipotesi su questi strumenti erano sbagliate**, e sono misurate e
   morte in `cerca2.md` §3: «tieni quando lo strumento è fermo» (non unanime: TLT e USO
   dicevano una cosa, GLD e VIXY l'opposta) e «fuga verso la qualità: dentro il ribasso del
   listino, TLT in su paga più di TLT in giù» (**falsa**: +0,788 contro +0,686 su `2sem25`
   e l'ordine si **capovolge** in `sco26`, +0,477 contro +0,541). Chi legge questo file
   sappia che la terza forma viene dopo due errori miei, non da un colpo di genio.
3. **La doppia conferma non compone, e questo indebolisce il meccanismo.** Se la tesi fosse
   «la propensione al rischio esterna condiziona il rientro», pretendere che TLT **e** USO
   siano d'accordo dovrebbe rafforzare il margine. Misurato: `2sem25` +0,2391, `sco26`
   +0,1310, ma **`1sem25` −0,4612**. Non compone. Il meccanismo come l'ho scritto prevedeva
   che componesse: **questo è il punto debole della tesi**, e non l'ho nascosto.
4. **T3 negativo in `1sem25`** (−0,779): dove il titolo è salito di più, in quella
   finestra, la regola danneggia. `1sem25` è la finestra in cui togliere operazioni perde
   gratis (base +$0,4603/op), quindi un negativo là conta meno — ma è la stessa forma che
   ha condannato `concordi_roc`, e se ricompare in `con26` la tesi è finita.

**IL NUMERO CHE LA UCCIDE, dichiarato ora:** se in `con26` il delta per segnale è **≤ 0**,
o se il percentile contro i 150 tagli casuali della stessa taglia è **sotto il 95°**, non
chiedo un'altra soglia e non chiedo più dati: la famiglia «propensione al rischio esterna»
è morta per `gbm_fisso` e va scritta così nel quaderno. E **se la t appaiata in `live26`
è sotto 1,0 con 93 giorni su 93 coperti, il verdetto è «sgonfia», non «non misurabile»**:
con copertura piena non esiste la scusa dei giorni.

--------------------------------------------------------------------------------
COSTO DAL VIVO SU 77 TITOLI (dichiarato prima del collaudo)

**Gruppo 0 più un preambolo.** La regola non guarda gli altri titoli: le serve il segno
della previsione di *quel* titolo (già calcolata) e **un numero per giro**, identico per
tutti i 77.

- **Niente giro a due passate.** Il valore è uno scalare per candela: `MatriceLive` resta
  1×1 e `verifica_non_divergenza` confronta i due percorsi su un dato che è lo stesso in
  ogni cella. Non è il «gruppo B» di `viste.md`: nessun cancello del ciclo si tocca.
- **Rete: una chiamata multi-simbolo per giro.** `bars?symbols=TLT&timeframe=15Min` con
  ~3 giorni di storico (serve `roc`, 10 candele) sta in **una pagina**: **0,33 s**
  misurati dal pezzo VISTE, su un giro che oggi dura 73-86 s. **+0,4%.** Se si prendono
  tutti e quattro gli strumenti in un colpo, è la stessa pagina (312 candele < 1.000).
  Se invece si scaricasse per simbolo come oggi fa il motore: +0,92 s, ancora irrilevante.
- **CPU e RAM:** `add_indicators` su ~80 candele di un simbolo = **~18 ms**, un buffer in
  più. Nessun modello nuovo, **zero MiB di lightgbm**.
- **Il lavoro vero da fare, e non è il tempo:** `MatriceLive.esterno` e
  `_MatriceFinta.esterno` vanno scritti, e il motore deve scaricare TLT prima del ciclo dei
  77 e passarlo. È **codice sul percorso live**, piccolo ma reale, e lo dichiaro qui perché
  non lo scopra il collaudo.
- **Qualità del dato su IEX, misurata** (è così che UUP è stato scartato, 60,8% di candele
  degeneri): TLT su IEX dal 2023-12 al 2026-12 ha **4,7%** di candele degeneri
  (high == low oppure volume ≤ 0) su 22.916. Il titolo più liquido dei quattro.

MISURATO SU: griglia `gbm_fisso` (`models/predittore_gbm_15m_h2.pkl`, soglia 0,0624),
             candele IEX, prezzi `O[u+1]` → `O[u+3]`.
SCELTA IL:    2026-12-07, sulla finestra `2sem25` (con `sco26` e `1sem25` già guardate —
             vedi la demolizione 1).
"""
import numpy as np

NOME = "accordo_tassi"
IPOTESI = ("gbm_fisso scommette sul rientro (91,5% dei segnali va contro il movimento "
           "proprio): il rientro si completa solo se la propensione al rischio non lo "
           "combatte, e il mercato obbligazionario la dice mentre i 77 titoli no — quindi "
           "tieni il segnale solo quando la scommessa e il verso di TLT vanno d'accordo")
PERCHE = ("misurato: il segno della previsione va CONTRO il movimento proprio nel 91,5% "
          "dei 27.167 segnali del 2026 (corr di segno -0,830) → e' un modello di rientro; "
          "e |mov TLT| condivide col |mov listino| una corr di +0,029/+0,030, cioe' lo 0,1% "
          "della varianza, quindi non e' mercato_mosso travestita (Jaccard 0,320). "
          "Delta per segnale: 2sem25 +0,1111 · 1sem25 +0,1089 · sco26 +0,1320 — tre "
          "finestre, stesso ordine di grandezza. Terzili firmati del roc proprio: "
          "sco26 +0,207/+0,139/+0,040, tutti positivi. Copertura 93/93 giorni in live26")


def tiene(d, m):
    """Tieni il segnale quando il verso della scommessa e la propensione al rischio
    letta su TLT vanno d'accordo.

    TLT in SU = fuga dal rischio, quindi la propensione al rischio è `-segno(roc TLT)`.
    Un segnale long (`previsione > 0`) si tiene quando TLT scende; uno short quando TLT
    sale. `np.sign` di un NaN resta NaN, il prodotto resta NaN, e `NaN > 0` è `False`:
    non sapere vuol dire non aprire, la convenzione del banco.
    """
    scommessa = np.sign(m.previsione)                       # (giri × titoli)
    rischio = -np.sign(m.esterno("TLT", "roc"))             # (giri × 1)
    return (scommessa * rischio) > 0
