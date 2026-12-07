"""
La stessa tesi di `accordo_tassi`, sull'altro strumento che ha superato i controlli:
il petrolio. Da giudicare **dopo** `accordo_tassi`, e il perché dell'ordine è in fondo.

RICHIEDE `m.esterno("USO", "roc")` — il metodo nuovo di `matrici.py`.

--------------------------------------------------------------------------------
LA TESI (identica, e lo dico perché conta per come si legge il verdetto)

`gbm_fisso` è un modello di **rientro** (il segno della previsione va contro il movimento
proprio nel **91,5%** dei 27.167 segnali del 2026, corr di segno −0,830). Un rientro si
completa se la propensione al rischio non lo combatte. Il petrolio è un attivo
**prociclico** e non azionario: USO che sale mentre le azioni cadono dice che il ribasso
azionario **non** fa parte di una fuga dal rischio globale — quindi è flusso, quindi
rientra. USO che cade con le azioni dice che il ribasso è un ri-prezzamento, e un
ri-prezzamento persiste.

Non è una seconda formula sulla stessa riga: USO non è nei 77 titoli e non è ricostruibile
da loro.

    corr( |mov USO| / sua ATR , |mov listino| / sua ATR ) = −0,054 (2025) · +0,091 (2026)
    corr( mov USO con segno , mov listino con segno )     = +0,070 (2025) · −0,220 (2026)
    Jaccard con `mercato_mosso` 0,318 · `mercato_giu_e_mosso` 0,182 · `mercato_concorde` 0,432

--------------------------------------------------------------------------------
I NUMERI (scoperta su `2sem25`; per segnale, prezzi tradeable, griglia `gbm_fisso`)

    finestra           tiene      tenuti      base      delta     t giornaliera
    2sem25 (scoperta)  47,3%     +0,2889   +0,0562   +0,2327        (vedi nota)
    1sem25 (gratis)    44,8%     +1,2453   +1,1809   +0,0644        +1,19  (121 gg)
    sco26  (vista)     52,1%     +0,1395   +0,0206   +0,1189        +1,37  (122 gg)

**Il delta su `2sem25` è il più grande che abbia misurato in questa tornata** (+0,2327
contro +0,1111 di `accordo_tassi`), e la copertura è piena: 128/128 giorni in `2sem25`,
122/122 in `sco26`, **93/93 in `live26`**.

Conteggi (mai il P/L): `con26` 4.085 segnali → ~2.222 operazioni · `nuovo` 2.315 → ~1.259
· `live26` 5.389 → ~2.931. Cancelli larghi.

DOVE BATTE `accordo_tassi`

- **ora del giorno, 8 fasce su 8 positive** (`tod` è una delle 29 colonne del modello,
  quindi è un controllo vero):

      2sem25   +0,200 / +0,177 / +0,371 / +0,280
      sco26    +0,181 / +0,033 / +0,196 / +0,061

  `accordo_tassi` ha una fascia negativa per finestra. Qui nessuna.
- **dentro il ribasso del listino, diviso per grandezza**: la gamba petrolio discrimina
  nello stesso verso in **tutti e quattro i quartili di entrambe le finestre, 8 celle su
  8** (USO su batte USO giù di +0,303/+0,343/+0,233/+0,204 su `2sem25` e di
  +0,414/+0,033/+0,799/+0,242 su `sco26`). È il controllo che ha liquidato le gambe TLT e
  VIXY nella loro forma «dentro il ribasso» — vedi `cerca2.md` §3.
- delta più grande, e su un numero di segnali quasi identico.

DOVE PERDE, ED È PERCHÉ STA SECONDO

- **terzili FIRMATI del `roc` proprio** — il controllo che ha ucciso `concordi_roc`:

      2sem25   +0,246 / +0,047 / +0,424
      sco26    +0,486 / +0,079 / **−0,239**
      1sem25   **−0,239** / −0,031 / +0,627

  `accordo_tassi` in `sco26` li ha **tutti e tre positivi**; questo no. Un terzile negativo
  nella finestra più pulita che ho visto è esattamente la firma di `concordi_roc` («aiuta
  quando il titolo è sceso, danneggia quando è salito»).
- **quartili del movimento firmato del listino**: `sco26` +0,524 / +0,111 / **−0,163** /
  **−0,078** e `1sem25` **−0,774** / +0,292 / +0,427 / +0,351. `accordo_tassi` ha tutti e
  quattro positivi in `sco26`.
- **consistenza fra finestre**: +0,0644 / +0,2327 / +0,1189 è un fattore 3,6 fra la più
  piccola e la più grande; `accordo_tassi` sta fra +0,109 e +0,132, un fattore 1,2. La
  consistenza è la proprietà che tutti i candidati morti non avevano, e questo ne ha meno.
- **mensile su `2sem25`**: +0,444 / −0,159 / +0,261 / +0,050 / **+0,717** / +0,058 —
  5 mesi su 6 positivi, ma novembre è grosso. Non è «settembre da solo» come
  `concordi_roc`, ed è il motivo per cui non lo scarto; ma non è spalmato come vorrei.

--------------------------------------------------------------------------------
LA MIA DEMOLIZIONE, SCRITTA PRIMA DEL VERDETTO

1. **Il verso è confermato su dati già visti** (`2sem25` e `sco26`), come per
   `accordo_tassi`: le finestre pulite di questo candidato sono `con26`, `nuovo`, `live26`.
2. **Il terzile T3 negativo in `sco26` è il mio sospetto principale.** Se la tesi fosse
   giusta, la propensione al rischio dovrebbe condizionare il rientro sia quando il titolo
   è sceso sia quando è salito. Che aiuti solo nei titoli scesi vuol dire che sta leggendo
   «il mondo scende» — cioè il listino, che per questo conto è un pozzo vuoto misurato su
   12 famiglie. **Qui mi aspetto che cada.**
3. **Se cade mentre `accordo_tassi` passa**, la lettura corretta non è «il petrolio non
   serve»: è che la gamba che porta l'informazione è il **tasso**, e il petrolio era una
   sua ombra prociclica. Se cadono **entrambe**, la famiglia è morta e non va riprovata su
   un quinto strumento.
4. **La doppia conferma non compone** (TLT **e** USO d'accordo: `2sem25` +0,2391, `sco26`
   +0,1310, **`1sem25` −0,4612**). La tesi prevedeva che componesse. È la crepa condivisa
   coi due candidati.

**IL NUMERO CHE LA UCCIDE:** delta per segnale **≤ 0** in `con26`, oppure percentile sotto
il **95°** contro i 150 tagli casuali della stessa taglia in `con26`. E con 93/93 giorni
coperti in `live26`, una t sotto 1,0 si legge **«sgonfia»**, non «non misurabile».

--------------------------------------------------------------------------------
COSTO DAL VIVO SU 77 TITOLI

Identico a `accordo_tassi` e **condiviso con lui**: se entrambi andassero dal vivo, la
chiamata multi-simbolo è **la stessa pagina** (TLT, USO e gli altri due stanno in 312
candele, sotto il limite di 1.000 per pagina → **0,33 s** misurati, +0,4% su un giro di
73-86 s). Gruppo 0 più un preambolo: **nessun giro a due passate**, `MatriceLive` resta
1×1, nessun cancello del ciclo toccato, zero MiB di lightgbm. Da scrivere sul percorso
live: `MatriceLive.esterno` e `_MatriceFinta.esterno`.

**Qualità su IEX, misurata:** USO ha **7,1%** di candele degeneri su 19.696 (2023-12 →
2026-12). Il peggiore dei due proposti (TLT 4,7%) ma lontanissimo da UUP (60,8%, scartato).

MISURATO SU: griglia `gbm_fisso` (`models/predittore_gbm_15m_h2.pkl`, soglia 0,0624),
             candele IEX, prezzi `O[u+1]` → `O[u+3]`.
SCELTA IL:    2026-12-07, sulla finestra `2sem25` (con `sco26` e `1sem25` già guardate).
"""
import numpy as np

NOME = "accordo_petrolio"
IPOTESI = ("il petrolio e' un attivo prociclico e non azionario: se sale mentre le azioni "
           "cadono, il ribasso azionario non e' una fuga dal rischio globale ma flusso, e "
           "il rientro su cui gbm_fisso scommette si completa — quindi tieni il segnale "
           "solo quando la scommessa e il verso di USO vanno d'accordo")
PERCHE = ("delta per segnale +0,2327 su 2sem25 (il piu' grande della tornata), +0,1189 in "
          "sco26, +0,0644 in 1sem25; 8 fasce su 8 positive per ora del giorno e 8 celle su "
          "8 dentro i quartili del ribasso del listino; USO condivide col movimento del "
          "listino una corr di -0,054/+0,091 e un Jaccard di 0,318 con mercato_mosso, "
          "quindi non e' quella regola travestita. Sta secondo perche' il terzile firmato "
          "alto del roc proprio e' -0,239 in sco26, la firma che ha ucciso concordi_roc")


def tiene(d, m):
    """Tieni il segnale quando la scommessa e la propensione al rischio letta su USO
    vanno d'accordo.

    USO in SU = propensione al rischio presente, quindi la propensione è `+segno(roc USO)`
    (il contrario di TLT). NaN → NaN → `False`: non sapere vuol dire non aprire.
    """
    scommessa = np.sign(m.previsione)                      # (giri × titoli)
    rischio = np.sign(m.esterno("USO", "roc"))             # (giri × 1)
    return (scommessa * rischio) > 0
