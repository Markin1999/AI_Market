# Le decisioni del 07/12/2026 — da riprendere stasera

Marco ha rinviato tutte e quattro a stasera, chiedendo **i limiti** accanto a ogni
scelta. **Rivisto il 07/12 alle 20:40**, dopo le due tornate della sera: due voci sono
cambiate per effetto di misure nuove (la 1 ha perso la lettura del suo numero, la 2 ha
ora una forma precisa) e una delle due «cose che aspettano un via» si è chiusa da sé.
I blocchi aggiornati lo dicono in riquadro. Qui ci sono, con i numeri e con la cosa che non si recupera. Nessuna di queste
decisioni è stata presa, e nessuna modifica è partita: HEAD è `6bd5412`, unico ramo
`main`, niente su Hetzner.

Il criterio che vale per tutte e quattro, perché è il più caro di tutti:
**la storia di un conto è l'unica cosa che non si ricompra.** Un mese di misura
perso si rifà in un mese; una serie di operazioni interrotta a metà non si ricostruisce
mai, perché il confronto appaiato ha bisogno delle stesse candele sui due lati.

---

## 1. I due conti VIVI che saturano all'apertura

| conto | giri d'apertura pieni (10/10) | acquisti | selettività |
|---|---|---|---|
| `formule_atr_iex` | **85,4%** | 99,7% | 10% |
| `settori_iex` | **69,0%** | 100,0% | 10% |

Cosa vuol dire: il motore apre dentro il ciclo per titolo, in ordine alfabetico. Quando
i candidati sono più dei posti, **il posto va a chi viene prima nell'alfabeto**, non al
segnale migliore. Su quei due conti, al giro d'apertura, è l'alfabeto che decide quasi
sempre.

| scelta | cosa compra | cosa costa, e cosa non torna |
|---|---|---|
| **niente, solo misurare** | zero rischio sui 12 conti; la storia resta continua | quei due conti continuano a misurare l'alfabeto invece del modello, e il tempo che passa non diventa misura utile |
| **prima misurare cosa cambierebbe** | il numero prima della modifica, a costo zero sulla produzione | qualche ora di lavoro, nessun rischio; è l'unica che non chiude nessuna porta |
| **applicare la rotazione ai vivi** | accesso al listino riparato (dal 95,7% di aperture nei primi 13 titoli al 16,2% sulla griglia del cervello) | **spezza la continuità di 9 conti su 12**; la storia prima/dopo non è più confrontabile, e questo non si disfa |

Da sapere: la stessa riga esiste in `motore_virtuale.py` e riguarda tutti e 12 i conti.
È la voce **A17** di `ERRORI_07_12.md`, scritta e non toccata.

> **Aggiornamento del 07/12 sera — il numero di questa tabella ha perso la sua lettura, e
> va rimisurato prima di decidere.** Su `gbm_fisso` era stato riportato «68,2% di giri
> d'apertura a 10/10» come prova che i segnali sono più dei posti. Misurato bene: è
> **occupazione ereditata** dalla seduta prima, non pressione della coda. Alle 09:15 quel
> conto ha **7 candidati per 10 posti liberi** e la coda decide solo nel 10,7% dei giri;
> dove decide davvero è alle **09:30 (26 candidati per 3 posti, 80,7%)**.
> L'85,4% e il 69,0% qui sopra sono **la stessa misura** su due conti diversi, e nessuno ha
> ancora contato posti liberi contro candidati giro per giro su di loro. Quindi la terza
> scelta — quella che spezza la continuità di 9 conti su 12 — oggi poggia su un numero che
> potrebbe non dire quello che sembra. La seconda scelta («prima misurare cosa
> cambierebbe») non era prudenza: era la scelta giusta, e ora ha un conto preciso da fare.

## 2. I due bot `dic26a` col cervello riallenato

`atr_cervello_dic26a` gira al 10% di selettività: 9,63 candidati per giro contro ~5
posti che si liberano, quindi satura nel 43,8% dei giri. La coda `"rotazione"` ripara
l'accesso, **ma non rende leggibile la leva FILTRO**: la sovrapposizione fra i due bot
passa dal 37,8% al 39,9%, perché il filtro cambia *quanti* segnali passano, non solo
quali.

| scelta | cosa compra | cosa costa, e cosa non torna |
|---|---|---|
| **lasciarli e dichiarare il limite** | il mese di misura già avviato continua | la leva filtro di questa tornata resta senza risposta, per sempre: quel mese non la risponderà mai |
| **rifarli al 5%** | stessa selettività del modello in produzione, non saturano | il mese ricomincia da zero; `atr_doppio` tiene il 17% dei segnali e in un mese scenderebbe **sotto le 200 operazioni**, cioè sotto la soglia di misurabilità |
| **rifare il disegno della tornata** | la leva filtro confrontata a parità di numero di segnali, cioè rispondibile | costa un disegno nuovo prima di spendere un altro mese; è l'unica che affronta la causa invece del sintomo |

**Aggiornamento del 07/12 sera: la terza scelta ora ha una forma precisa, non è più «un
disegno nuovo» generico.** Il problema di `atr_cervello`/`atr_doppio` è che un filtro
cambia *quanti* segnali passano, quindi la sovrapposizione non scende e la leva resta
illeggibile. La leva che **non** ha quel difetto è l'**ordinamento**: cambia quali segnali
diventano operazioni **a pari numero**. Stasera è stato costruito il suo banco
(`banco.py --ordine`, metro = permutazioni casuali della coda, base `alfabetico`) e
misurato il suo tetto: l'oracolo fa **+1,4622 $/op in `con26`** a pari operazioni, 60-70
volte l'edge del conto. Se la `dic26a` si rifà, questa è la forma in cui è rispondibile.

## 3. `gbmfisso_stop_dic26b` — il metro della tornata gbm

Pronto nel registro con `nato_il = 2099-01-01`: finché la data è nel futuro **il bot non
gira**. È `gbm_fisso` con lo stop vero a −$6 e nient'altro, cioè il termine di paragone
di tutto quello che verrà dopo su quella famiglia.

| scelta | cosa compra | cosa costa |
|---|---|---|
| **da domani 08/12** | il mese di misura comincia subito, con le correzioni già sul server | il mese ha dentro un avvio di settimana a metà |
| **da lunedì 14/12** | date pulite da leggere, mese intero | una settimana di misura in meno |
| **quando è deciso il resto** | nessun impegno prima di sapere se la `dic26b` va rifatta | niente misura intanto, e il confronto col metro slitta di tutto il tempo che passa |

Nota: la soglia e la data di addestramento del pickle (26/07/2026, feed SIP) oggi vivono
in un campo di prosa del registro, non in un campo strutturato. È la voce **A9**.

## 4. `operativo/virtuale/README.md` nel commit

Tracciato, 151 righe di diff: **~27 parlano della coda**, le altre ~124 sono
documentazione di `gbm_rank`, settori e consenso, già nel working tree **prima** che il
lavoro di stasera cominciasse.

| scelta | cosa compra | cosa costa |
|---|---|---|
| **secondo commit separato** (la mia preferenza) | le 27 righe sulla coda restano col loro codice, e il resto è dichiarato per quello che è | due commit invece di uno |
| **fuori, lo committi tu** | il commit della coda resta pulitissimo | le 27 righe sulla coda viaggiano separate dal codice che descrivono, e chi legge il commit non trova la documentazione |
| **dentro il commit della coda** | un commit solo | attribuisce a questo lavoro 124 righe che non sono sue — e la storia di git è il posto dove quell'errore resta |

---

## Le due cose che aspettano solo un via, non una decisione

1. ~~**I quattro strumenti esterni** da unire ai DB IEX.~~ **Fatto, e la misura li ha
   bocciati: questo punto si chiude.** Gli strumenti stanno in una tabella `esterni`
   separata (non in `candles`, che avrebbe rotto la cache dei posti: `SELECT DISTINCT
   ticker FROM candles` sarebbe passato da 77 a 81 titoli e poi `KeyError` su
   `TICKER_TO_SECTOR`), e `matrici.py` ha la porta (`m.esterni()`, `m.esterno(simbolo)`).
   `candles` verificata invariata su entrambi i DB (2.703.848/77 e 472.799/77).
   Poi la sera del 07/12 sono stati provati **come colonne di un cervello**, che era la
   domanda vera: pre-vaglio sul solo train `tlt_ret_1` **t = +0,19**, e il cervello che li
   usa mette il 56,9% dei suoi tagli su di loro ed è **bocciato**. Quindi non c'è un via da
   dare: la porta è aperta, l'informazione dietro non c'è.
2. **Il commit**, comandi pronti in
   `/private/tmp/claude-501/s/567958992900/scratchpad/COMMIT_correzione_posti.txt`
   (passo 0 allineato a `d9618a3f…` e 122/122). Nel working tree ci sono **72 voci** di
   altri pezzi: i `git add` sono percorso per percorso e **mai** `git add -A`. Il push
   dopo le 22, quando lo dici tu.
