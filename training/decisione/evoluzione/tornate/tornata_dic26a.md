# Tornata `dic26a`

Aperta il **2026-12-05**. I bot nascono quando il deploy è fatto e muoiono un mese dopo.

## I conti

| conto | predittore | filtro | stop | nasce | muore |
|---|---|---|---|---|---|
| `atr_filtro_dic26a` | congelato, SIP in produzione (soglia 0,2844589185) | `stoch_alto` | −$6 vero | — | — |
| `atr_cervello_dic26a` | riallenato su IEX, taglio 04/12/2026 | nessuno | −$6 vero | — | — |
| `atr_doppio_dic26a` | riallenato su IEX, taglio 04/12/2026 | `stoch_alto` | −$6 vero | — | — |
| `atr_stop_dic26a` | congelato, SIP in produzione | nessuno | −$6 vero | — | — |

Il metro resta `formule_atr`: +$601,54 (+6,02%) su 5.923 operazioni in 93 giorni di borsa,
senza stop e senza filtro.

`atr_stop_dic26a` non era nella richiesta: l'ho aggiunto perché tutti e tre i bot portano
lo stop mentre `formule_atr` non ce l'ha, e senza un conto che cambi **solo** lo stop ogni
confronto misura filtro e stop insieme senza poterli separare.

## Quello che si può sapere, e in quanto tempo

Il risultato più importante di questa tornata è arrivato prima dei bot, e riguarda il
metodo. Misurato il 05/12 sull'esame esteso al 4 dicembre (233 giorni di borsa, simulatore
validato al 99,8% contro il conto vero):

| cosa cambia un bot | operazioni in comune col metro | giorni per un verdetto |
|---|---|---|
| l'uscita (lo stop) | tutte: cambia solo come finiscono | settimane |
| un filtro | quasi tutte, ne toglie un sottoinsieme | ~77 |
| il predittore | **~9%** (Jaccard 5%) | **~3.800, cioè ~15 anni** |

Due predittori diversi non si contendono le stesse operazioni, quindi la loro differenza
porta dentro quasi tutta la varianza dei due conti sommata: differenza appaiata +$2,31 al
giorno contro una dispersione di **$71,25**. Non è un limite della statistica, è una
proprietà dei dati.

Conseguenza pratica: **il bot `cervello` è una scommessa non verificabile per confronto.**
Si fa comunque, ma per una ragione diversa dal guadagno — vedi sotto. I bot `filtro` e
`stop` sono le due leve su cui il lavoro rende in modo misurabile.

## I verdetti

### `cervello_iex_su_giorni_freschi` — BOCCIATA (05/12)

Il modello nato su candele IEX a settembre (`models/iex/predittore_formule_atr_iex_15m_h2.pt`,
addestramento fino al 31/12/2025) sembrava valere +$436 contro i −$284 del modello in
produzione, sull'esame 2026 fino al 25 settembre. Esteso l'esame ai 49 giorni successivi,
mai usati da nessuno per scegliere niente:

| | 2026 intero (233 gg) | 28/09 → 04/12 (49 gg) |
|---|---|---|
| IEX @10% | +$361 (80,3 op/g) | **−$75** (78,8 op/g) |
| SIP in produzione @5% | −$177 (62,2 op/g) | **+$107** (60,6 op/g) |

Il segno si rovescia. E la differenza appaiata non è mai stata distinguibile da zero:
**t = +0,49** su tutto il 2026, +0,79 sul pezzo di settembre, −0,30 sul fresco. Il
+$436 era l'estrazione di un anno, e non era significativo nemmeno quando fu misurato.

**Perché allora si riallena su IEX.** Non per un vantaggio: per coerenza del percorso dati.
`formule_atr` ha imparato su candele SIP e opera su candele IEX, dove solo l'1% dei segnali
coincide (misurato in `training/decisione/confronto_feed/`). È un difetto strutturale da
sanare a prescindere dal fatto che si veda nel conto — e a questa scala di dati non si
vedrà.

### Lo stop a −$6 vero — in corso

### `stoch_alto` come filtro del bot — quello che si sa

Unico filtro su 182 ipotesi del quaderno che batte i tagli casuali in entrambi i semestri
2026 (100° e 99° percentile su 150 tagli della stessa dimensione, +$0,64 per operazione
invece di +$0,12, 57,7% di vinte invece del 52%). Tiene il 17% dei segnali.

Ma: sul 2025 perde contro il caso (19° percentile), la t appaiata sulla finestra live resta
sotto 2 (0,10-0,21 su 58-93 giorni) e sui 35 giorni dal 16/10 sta al **55° percentile,
p = 0,447** — indistinguibile dal tagliare a caso. Verdetto del banco: **bocciata**.

Va in produzione comunque, ed è una scelta consapevole: il banco non riesce a decidere
(prove contraddittorie), e l'unica cosa che può deciderlo sono giorni appaiati in avanti —
cioè esattamente quello che un conto dal vivo produce. Il verdetto negativo resta scritto
nel quaderno.
