"""ORDINAMENTO — il posto al SOLITARIO: chi non ha compagni di settore nel suo stesso giro
entra prima di chi fa parte di un branco.

Si giudica con:

    OMP_NUM_THREADS=1 python training/decisione/evoluzione/banco.py \
        --ordine posto_al_solitario --sopra models/predittore_gbm_15m_h2.pkl

Metro: **permutazioni casuali della coda**, base `alfabetico`. Diario:
[`tornate/dic26b/doppio.md`](../tornate/dic26b/doppio.md).

## L'IPOTESI, e perché non è «una previsione migliore»

Dentro un giro il modello spara su più titoli. Quando cinque di quei candidati sono dello
**stesso settore e nello stesso verso**, non sono cinque scommesse: sono **una scommessa
ripetuta cinque volte** — ed è il vincolo che il progetto ha già misurato altrove («4-5
titoli su 77 scorrelati», la ridondanza trasversale). Il candidato **solitario**, quello che
nel suo giro non ha compagni di settore e verso, è l'unico che porta informazione che il
branco non ha già.

Questa priorità non chiede a nessun cervello di prevedere meglio. Chiede **chi occupa i
dieci posti**: a pari numero di operazioni, i posti vanno ai solitari invece che al primo
titolo in ordine alfabetico. È l'unica delle famiglie provate che non sia qualità della
previsione — ed è l'unica che abbia superato il pavimento.

`posti.py` ha già la coda opposta (`ordine="branco"`, i più accompagnati prima) e il taglio
(`branco_solo`, i solitari non entrano affatto), ma **il quaderno non ha nessuna voce su
nessuna delle due**: non era mai stata giudicata, in nessun verso.

## I NUMERI DELLO SCREEN, e l'onestà che vanno con loro

`2sem25`, 150 permutazioni, base `alfabetico` al 63,3° e pavimento `|P|` al 94,7°:

| | $ | op | $/op | perc. | riord. |
|---|---|---|---|---|---|
| **i solitari prima** (questo) | 490,20 | 7.290 | 0,0672 | **96,0°** | 17,9% |
| i più accompagnati prima (il verso opposto) | 0,84 | 7.284 | 0,0001 | **16,7°** | 17,0% |

e **alle 09:30**, dove la coda decide nell'80,7% dei giri: **98,7°** (+348,00$ su 1.115
operazioni) contro il 92,0° del pavimento e il 43,3° del verso opposto. I due versi stanno
ai due estremi, che è il minimo che si deve chiedere a un criterio con un senso.

**Ma questo 96,0° è il massimo di un campione, non una prova, e lo scrivo prima del
verdetto:** ho vagliato **18 criteri** su `2sem25` (9 famiglie × 2 versi). A p ≈ 0,04 per
criterio, da 18 tentativi ci si aspetta **0,7 superamenti del 95° per puro caso**. Averne
trovato uno è esattamente quello che il caso promette. La prova, se c'è, sta in `sco26` e
`con26`, che non ho guardato per scegliere.

## LO SCREEN DI MECCANISMO NON LO PASSA, e cosa prevedo per questo

`meccanismo.py` misura la correlazione di rango dentro il giro fra priorità e guadagno vero
del candidato. Per i solitari:

    1sem25  +0,0154  t +1,18     2sem25  -0,0007  t -0,04     sco26  +0,0148  t +1,00

Il mio criterio di spesa chiede **stesso segno** e **|t| ≥ 2**: non lo passa (il segno di
`2sem25` è un `-0,0007`, cioè zero, non un ribaltamento — ma la regola è la regola).

**Lo porto comunque al banco, e non è un'eccezione arbitraria: è una previsione
falsificabile.** Se un criterio di **composizione** funziona, non deve far salire quella
correlazione: non sceglie operazioni migliori, sceglie un portafoglio meno ripetuto. Quindi:

- se il meccanismo è la **composizione**, la correlazione dentro il giro resta ~0 (è quello
  che si vede) e deve scendere la **concentrazione del libro** — il numero medio di
  posizioni aperte in contemporanea che condividono settore e verso;
- se il meccanismo fosse **scegliere meglio**, la correlazione dovrebbe essere positiva e
  significativa, e non lo è.

Il secondo è già escluso dai numeri sopra. Il primo lo misuro **dopo** il banco e lo scrivo
nel diario: se la concentrazione del libro **non** scende, allora questo candidato non ha il
meccanismo che dichiara, e il 96,0° resta il massimo di 18 tentativi.

## Come si demolisce — i controlli, scritti prima

1. **a pari operazioni**: il conteggio dentro la banda delle permutazioni, o sta tagliando;
2. **riordina qualcosa**: 17,9% nello screen, quindi non è `non_misurabile`;
3. **batte il pavimento** `|P|` (94,7° / 92,0°): nello screen sì (96,0° / 98,7°);
4. **≥ 95° in `sco26` E `con26`** contro le permutazioni — il cancello che non si muove;
5. **alle 09:30**: vincere sulla finestra intera e non lì è vincere dove non si gioca;
6. **la condanna**, sul percentile e non sul delta: se in `con26` sta **≤ 50°** (la mediana
   del sorteggio), allora la composizione non è una leva per questo conto, e la forma
   «priorità statica» ha finito le idee — il terreno dopo è l'**uscita**, non un
   diciannovesimo criterio.

**SCELTA SU**: `2sem25`, 07/12/2026, come massimo di 18 criteri. `con26` decide.
"""
import numpy as np

NOME    = "posto_al_solitario"
AUTORE  = "FILTRO2"
IPOTESI = ("dentro un giro, cinque candidati dello stesso settore e verso sono una "
           "scommessa ripetuta cinque volte: il posto va al candidato SOLITARIO, quello "
           "che nel suo giro non ha compagni di settore e verso, invece che al primo in "
           "ordine alfabetico")
PERCHE  = ("e' l'unica delle nove famiglie provate che non sia qualita' della previsione, "
           "ed e' la sola che superi il pavimento: 96,0 percentile su 2sem25 e 98,7 alle "
           "09:30 (dove la coda decide nell'80,7% dei giri) contro 94,7/92,0 del pavimento, "
           "col verso opposto al 16,7/43,3. Dichiarato: e' il massimo di 18 criteri vagliati "
           "su una finestra vista, e da 18 tentativi il caso promette 0,7 superamenti")


def priorita(d, m):
    """Più alto = il posto prima. Qui: **meno compagni di branco**.

    Il branco di una cella `(r, j)` = quanti candidati **sopra soglia** del giro `r`
    condividono con `j` il settore **e** il verso della scommessa (lei compresa). La
    priorità è `−branco`, quindi il solitario (branco = 1) passa davanti al gregario
    (branco = 5).

    Due dettagli che cambiano cosa si misura, e vanno detti:

    - si contano solo i candidati **sopra soglia** (`|P| >= d["soglia"]`), non tutte le
      celle finite: il branco è la folla che si contende i posti in quel giro, non quanti
      titoli del settore esistono. È la stessa popolazione che `posti.py` mette in coda;
    - il conteggio è per **riga del giro** `r`, e la priorità che il simulatore legge è
      indicizzata per **candela del segnale** `u` (`con_priorita` lo documenta). Per i
      candidati freschi `u == r` — il 96,8% delle celle in segnale del 2025 e il 96,1% del
      2026 — ed è la stessa cosa; per gli altri la priorità resta la folla del giro in cui
      il segnale è nato, che per un criterio di composizione è la lettura giusta.

    Nessuna cella viene esclusa: un candidato senza settore o senza previsione finita non
    esiste come candidato, e per gli altri il branco è sempre >= 1.
    """
    P = np.asarray(d["P"], dtype=np.float64)
    sett = np.asarray(d["settore"])
    seg = np.isfinite(P) & (np.abs(P) >= d["soglia"])
    verso = np.where(seg, np.sign(P), 0.0)

    branco = np.zeros_like(P)
    for s in np.unique(sett):
        col = sett == s
        for v in (-1.0, 1.0):
            quanti = (verso[:, col] == v).sum(axis=1)[:, None]      # per riga del giro
            branco[:, col] += np.where(verso[:, col] == v, quanti, 0.0)
    return -branco
