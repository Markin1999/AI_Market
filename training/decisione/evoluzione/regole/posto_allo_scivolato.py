"""ORDINAMENTO: il posto al candidato il cui rientro è ancora INTATTO.

Si giudica con `banco.py --ordine posto_allo_scivolato --sopra models/predittore_gbm_15m_h2.pkl`
— il metro sono le **permutazioni casuali della coda**, non i tagli casuali: questa regola
non toglie nessun segnale, cambia solo QUALI segnali vincono i 10 posti quando i candidati
sono più dei posti. Diario: `tornate/dic26b/filtro2.md`.

IL MECCANISMO, dedotto prima di guardare i numeri di P/L.

`gbm_fisso` è un modello di rientro: il 91,3% delle sue previsioni va contro il movimento
proprio dell'ultima candela chiusa (`tornate/dic26b/cerca2.md` §1, riprodotto in
`giudica2.md` §7). La scommessa è che quello spostamento si riassorba nei 30 minuti
successivi.

Ma fra il close della candela su cui la previsione è stata calcolata e il prezzo a cui
l'operazione entra c'è un salto — ed è il salto su cui questo progetto ha imparato la sua
lezione più costosa: il +103% del filtro di confidenza spariva entrando al prezzo vero del
prossimo open (memoria `edge-testa-illusione-entrata`). Quel salto non è rumore neutro: è
una parte del rientro che è già stata pagata, o non ancora.

    scivolamento = segno(previsione) · (prezzo di entrata − close del segnale) / close

  · scivolamento > 0 → il prezzo si è già mosso NEL VERSO della scommessa: una parte del
    rientro è già avvenuta prima che tu entri, e ne resta meno;
  · scivolamento < 0 → il prezzo è andato ANCORA CONTRO: entri più in basso su un long, il
    bersaglio del rientro è più lontano, e il rientro è intatto.

IL VERSO È PRE-REGISTRATO: **il posto va allo scivolamento più BASSO.** Se quello che paga
è il verso opposto, l'ipotesi è falsa anche se il numero è grande — un meccanismo che
funziona al contrario di come è stato dedotto è pesca, non misura.

PERCHÉ NON È NESSUNA DELLE QUINDICI FAMIGLIE MORTE. Non usa la sezione trasversale dei 77
titoli (misurata piatta, `cerca.md:223`), non usa il settore (piatto), non usa la macro
(non promovibile: `con26` ha 0 righe), non usa uno strumento esterno (tre bocciature), non
usa `|previsione|` (il posto al più convinto è morto: correla −0,015 col guadagno). Usa lo
scarto fra il prezzo del segnale e il prezzo che si paga, che è una proprietà
dell'esecuzione e non del mercato, e che nessuna delle sei regole bocciate tocca.

IL COSTO DAL VIVO, dichiarato prima del collaudo. Gruppo 0, nessun dato nuovo: il motore ha
già `prezzo_ora` e la candela del segnale in mano al momento della decisione
(`motore_tornate.py:752` e `790`), e la coda dichiarata per bot esiste già
(`tornate.ORDINI`, `tornate.CODE`). Il deploy è **una funzione d'ordine** in
`tornate.ORDINI` più un campo in più nel dizionario del candidato (il close del segnale),
e un bot nuovo che la dichiara. Nessun download in più, nessun modello in più, zero righe
sul percorso dei bot che esistono.

E L'IDEALIZZAZIONE, dichiarata perché non la scopra il banco: nel simulatore il prezzo di
entrata è `O[u+1]`, cioè il riempimento; dal vivo è `prezzo_ora`, che è lo stesso prezzo
visto un istante prima. I due differiscono in media di **0,397 bp** con mediana 0 e
t = 1,05 (`tornate/dic26b/banco.md`). Non è il prezzo d'USCITA: quello resta futuro e
nessuna riga di questa regola lo guarda — ordinare sull'uscita è l'ORACOLO, che il banco
stampa a parte e marca BARA.

COME SI DEMOLISCE, scritto prima dei numeri:
  1. a pari operazioni? il conteggio deve cadere dentro la banda delle permutazioni;
  2. ≥ 95° percentile contro le permutazioni casuali in `sco26` E `con26`;
  3. t ≥ 2 sulla differenza appaiata in `live26`;
  4. **la condanna**: se in `con26` il delta è ≤ 0, la famiglia «priorità per scivolamento»
     è morta per `gbm_fisso` e va scritta così nel quaderno. Non chiedo un'altra soglia,
     non chiedo un'altra finestra, non chiedo più dati.

SCELTA SU: `2sem25`, il 07/12/2026 — che è la finestra di VALIDAZIONE di `gbm_fisso`
(`training/config.py:21-22`, `training/data/windows.py:76-81`): là l'early stopping ha
fissato i suoi 277 alberi. Non è una finestra vergine, e va chiamata col suo nome.
`sco26`, `con26`, `nuovo`, `live26`: mai guardato il loro P/L prima del banco.

IL PRE-VAGLIO L'HA GIÀ BOCCIATA, e lo scrivo qui invece di lasciarlo fuori dal file:
`simula_posti` + 30 permutazioni su `2sem25` la mette al **73,3° percentile** — sotto il 95°
nella finestra stessa in cui è stata scelta, e sotto il 93,3° della priorità per convinzione
che il progetto ha già dichiarato morta. La porto al banco **non** perché lo meriti, ma
perché il percorso `--ordine` deve fare la sua prima corsa intera e perché la famiglia
merita un verdetto su `con26`, che è l'unica finestra pulita. **Mi aspetto `bocciata`.**
"""
import numpy as np

NOME    = "posto_allo_scivolato"
AUTORE  = "FILTRO2"
IPOTESI = ("il rientro si paga solo se non e' gia' cominciato: fra i candidati che si "
           "contendono i 10 posti, il posto va a quello il cui prezzo di entrata e' andato "
           "ANCORA CONTRO la scommessa (scivolamento piu' basso)")
PERCHE  = ("gbm_fisso scommette sul rientro nel 91,3% dei segnali; fra il close del segnale "
           "e il prezzo che si paga una parte di quel rientro e' gia' avvenuta (o no), ed e' "
           "lo stesso salto che ha fatto sparire il +103% del filtro di confidenza. "
           "Pre-vaglio su 2sem25: 73,3 percentile, sotto l'asta")


def priorita(d, m):
    """Più alto = il posto prima. Qui: −scivolamento, in punti base.

    Si legge da `d` e non da `m(...)` per una ragione che cambia i numeri: la priorità è
    indicizzata per **candela del segnale** (vedi `banco.con_priorita`), e `d["O"]`,
    `d["C"]`, `d["P"]` sono già in quell'indice — `d["P"][u, j]` è la previsione calcolata
    sulla candela `u`. `m.previsione` invece è indicizzata per GIRO (NaN dove non c'è
    segnale): usarla qui metterebbe la previsione del giro sulla riga della candela.

    `O[u+1]` è il prezzo di riempimento del simulatore (dal vivo: `prezzo_ora`), `C[u]` il
    close della candela del segnale. L'ultima riga della griglia non ha un `u+1` e resta
    NaN: `con_priorita` manda le celle non finite in fondo alla coda, non le blocca.
    """
    C = np.asarray(d["C"], dtype=np.float64)
    O = np.asarray(d["O"], dtype=np.float64)
    entrata = np.vstack([O[1:], np.full((1, O.shape[1]), np.nan)])      # O[u+1]
    segno = np.sign(np.asarray(d["P"], dtype=np.float64))
    with np.errstate(divide="ignore", invalid="ignore"):
        scivolamento = 1e4 * segno * (entrata - C) / C
    return np.where(C > 0, -scivolamento, np.nan)
