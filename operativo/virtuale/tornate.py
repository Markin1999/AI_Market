"""
IL REGISTRO dei bot delle TORNATE — l'unico posto in cui si dichiara un bot.

Ogni due settimane nascono tre bot che provano a battere `formule_atr` (più un
conto-metro), vivono un mese, poi si decide se tenerli. Il mandato e il senso di ciascuna
leva stanno in training/decisione/evoluzione/tornate/README.md: qui c'è solo la
DICHIARAZIONE, in forma di dati.

Perché un registro e non un motore per tornata: il server ha 1.909 MB di RAM, 379 liberi,
zero swap, e un OOM globale è già avvenuto il 09/10/2026. Girano già 4 motori del progetto
da 240-370 MB l'uno; una unit nuova per tornata porterebbe a sei processi a regime, cioè
all'OOM, e in un OOM la vittima la scegli il kernel — può essere il motore dei 9 conti in
produzione. Quindi: **un solo processo per tutte le tornate, per sempre**
(operativo/virtuale/motore_tornate.py), che carica torch una volta e ogni `.pt` distinto
una volta sola. Una tornata nuova = righe in più qui sotto + un riavvio di quel solo
processo. La RAM non cresce per tornata; i 4 servizi in produzione non si toccano mai.

Niente script di inizializzazione: `ContoVirtuale` crea lo stato al primo `salva()`, e
operativo/archivio_giornaliero.py scopre i conti scansionando la cartella. Un bot nuovo
nasce da solo appena compare qui e il motore riparte.

Come si chiude una tornata: si scrive `muore_il` (ultimo giorno in cui il bot opera,
incluso). Il motore ignora i bot non ancora nati e quelli già morti, ma **non cancella
nulla**: lo stato, i CSV e l'archivio restano leggibili per sempre.
"""
from dataclasses import dataclass
from datetime import date

# I 12 conti già vivi su Hetzner. Serve a una cosa sola: un nome di tornata non deve
# MAI collidere con uno di questi, altrimenti un bot nuovo si innesterebbe sullo stato
# di un conto in produzione (lo stesso file .json) e ne falserebbe la storia.
# verifica() lo controlla, e il motore chiama verifica() all'avvio.
CONTI_ESISTENTI = {
    "occhio_predittore", "formule_curate", "formule_scoperte", "formule_atr",
    "formule_res", "consenso_grafici_formule", "gbm_barriera", "gbm_fisso",
    "formule_atr_iex", "gbm_rank", "settori", "settori_iex",
}

# Il modello IN PRODUZIONE: quello su cui gira `formule_atr`, congelato, con la sua
# soglia al 5% di selettività presa dal checkpoint (ck["soglia_5"]). Dichiarata esplicita
# qui perché è il metro di tutto: carica_soglia() nel motore la ricontrolla contro il
# checkpoint e protesta se non combacia.
MODELLO_PRODUZIONE = "predittore_formule_atr_15m_h2.pt"
SOGLIA_PRODUZIONE = 0.2844589650630951

# Il modello RIALLENATO della tornata dic26a — lo sta allenando il pezzo 2 proprio ora
# (taglio al 04/12/2026, candele IEX). Il nome è quello ATTESO dal contratto scritto in
# tornate/LAVAGNA.md; la soglia NON è scritta qui a mano di proposito: si prende dal
# checkpoint. Due griglie si confrontano a pari SELETTIVITÀ, non a pari soglia: 0,2845 e
# 0,0254 sono in unità di ATR e non sono confrontabili fra modelli.
#
# PERCHÉ la selettività è il 10% e non il 5%: il conto `formule_atr_iex` è già vivo da mesi
# con lo stesso percorso IEX e la chiave "10.0" (`esperti.py`, riga 106). Prendendo la stessa
# selettività, `atr_cervello_dic26a` differisce da lui per UNA SOLA COSA — il cervello
# (modello di settembre → riallenato al 04/12) — ed è il solo confronto pulito che esista per
# un cambio di predittore: appaiato contro un conto vivo che condivide feed, soglia e motore.
# Al 5% il confronto avrebbe due differenze insieme e nessun gemello già in gara. In più il
# 10% fa ~85 operazioni al giorno: `atr_doppio`, che poi tiene solo il 17% dei segnali con
# stoch_alto, resta sopra la soglia di misurabilità in un mese (al 5% sarebbe al limite).
#
# PERCHÉ si prova un predittore allenato su IEX, e perché NON è per un vantaggio:
# il bot decide su candele IEX (sono quelle che il motore scarica dal vivo), quindi il
# percorso dati dev'essere coerente fra addestramento e produzione — un modello allenato
# su SIP legge dal vivo il 5% del volume vero. Questa è l'unica ragione. Un vantaggio
# misurato NON esiste: il pezzo 0 ha riesteso l'esame al 04/12/2026 e confrontato i due
# modelli appaiati giorno per giorno su 233 giorni → differenza +$2,31/giorno con
# deviazione standard $71,25, cioè t = +0,49, indistinguibile da zero; e sui 49 giorni
# freschi il segno si rovescia (IEX in perdita, produzione in guadagno). Il "+$436 contro
# -$284" di settembre era l'estrazione di un anno, non un edge. Qui non si scrivono
# guadagni attesi: un registro che mente è peggio di nessun registro.
#
# CONFERMATO il 05/12/2026 sul checkpoint vero consegnato dal pezzo 2: il file esiste con
# questo nome, porta `fine_addestramento = "2026-12-04"` e `feed = "iex"` (la regola delle
# tornate: un modello allenato sul 2026 renderebbe carta straccia ogni misura fatta sul
# 2026 se la data non fosse scritta nel checkpoint), e `soglie["10.0"]` = 0,0253712. La soglia
# NON si copia qui: il motore la legge dal checkpoint a ogni avvio, così un
# riaddestramento non lascia indietro un numero vecchio.
MODELLO_CERVELLO_DIC26A = "iex/predittore_formule_atr_iex_15m_h2_tr2026-12-04.pt"
CHIAVE_SOGLIA_CERVELLO = "10.0"

STOP_TORNATE = 6.0      # lo stop VERO di tutti i bot delle tornate, in dollari

# Il modello di `gbm_fisso`: alberi LightGBM in un PICKLE, non una rete torch. Il file non
# porta dentro né la soglia né la data di addestramento né il feed (le sue chiavi sono
# `model, names, horizon, timeframe, target` e nient'altro), quindi:
#   • la soglia si dichiara qui esplicita e il motore la incrocia con lo sweep del filtro
#     di confidenza (models/decisione/filtro_gbm_15m_h2.json, riga al 5% di selettività);
#   • la data e il feed stanno nella `nota` del bot, che è la loro UNICA copia.
# Attenzione: quel JSON non è in git. Se manca, il motore alza un errore che lo nomina e il
# bot finisce fra i SALTATI con il motivo nel log — non un KeyError oscuro.
MODELLO_GBM_FISSO = "predittore_gbm_15m_h2.pkl"
SOGLIA_GBM_FISSO = 0.0624

# Quando una data di nascita non è ancora stata decisa. Una data nel futuro significa che
# `vivi()` lascia il bot fuori dal giro: nessuno stato su disco, nessun messaggio, niente —
# finché non si scrive la data vera. Più sicuro di un `None` da gestire in dieci posti.
NASCITA_DA_DECIDERE = "2099-01-01"


# ---------------------------------------------------------------------------
# Le FAMIGLIE: su quale conto di produzione sperimenta una tornata
# ---------------------------------------------------------------------------
# Un bot si chiama `<famiglia>_<leva>_<tornata>`, e la famiglia dice contro QUALE conto di
# produzione i suoi bot vanno appaiati. Prima era scritto a mano come "formule_atr" in
# sette posti (notifiche_telegram.py, resoconti_periodici.py, bot_comandi.py,
# confronto_tornate.py): con una seconda famiglia quei sette posti avrebbero appaiato i bot
# GBM con `formule_atr` — il confronto sbagliato, presentato come IL numero — e
# `telegram_formato._riga_appaiata`, che cerca la leva "stop", avrebbe restituito None in
# silenzio, facendo sparire la riga per cui la tornata esiste. Qui, accanto al bot, è
# l'unico posto in cui si dichiara.
#
# `corta` è l'etichetta della SOLA riga del riferimento nelle tabelle Telegram, e ha un
# tetto misurato: la larghezza della tabella della tornata la decide la prima colonna, e
# `<corta> (rif)` oltre i 10 caratteri sfonda i 38 del telefono ("GBM fisso (rif)" fa 43,
# "GBM (rif)" ne fa 37). Quindi al massimo 4 caratteri — lo controlla verifica().
FAMIGLIE = {
    "atr":      {"riferimento": "formule_atr", "corta": "ATR"},
    "gbmfisso": {"riferimento": "gbm_fisso",   "corta": "GBM"},
}

CORTA_MAX = 4           # caratteri dell'etichetta del riferimento: vedi sopra
LEGENDA_MAX = 31        # caratteri della `legenda` di un bot: oltre, la tabella della
                        # legenda sfonda i 38 del telefono (misurato con le etichette
                        # della dic26b: 29 car → 36, 35 car → 42)
SUFFISSI_MODELLO = (".pt", ".pkl")      # rete torch · alberi LightGBM in un pickle


# ---------------------------------------------------------------------------
# La CODA: chi vince i 10 posti quando i segnali sono più dei posti
# ---------------------------------------------------------------------------
# Il motore scorre i titoli in ordine di lista (alfabetico) e apre DENTRO il ciclo per
# titolo: quando i 10 posti sono pieni, il posto non va al segnale più convinto, va al
# titolo che viene prima nell'alfabeto. Per i bot col modello in produzione questo non è
# un problema — non saturano quasi mai — e per il METRO è anzi la condizione per cui il
# confronto con `formule_atr` è stretto. Per un bot che satura, invece, l'alfabeto diventa
# il vero selettore, e il conto non misura più il suo modello.
#
# Misurato il 07/12/2026 sulla griglia 2026 (233 giorni, 5.592 giri d'apertura, ciclo
# identico a quello del motore):
#
#   bot                   soglia    candidati/giro  giri saturi  posti uguali ai più
#                                                                convinti (apertura)
#   atr_stop_dic26a       0,284459       3,35           15,5%      92,3%   (98,8%)
#   atr_filtro_dic26a     0,284459       0,55            0,3%      99,7%  (100,0%)
#   atr_cervello_dic26a   0,025371       9,63           43,8%      75,0%   (16,2%)
#   atr_doppio_dic26a     0,025371       1,05            2,7%      97,2%   (84,7%)
#
# Letta sull'ultima colonna: sui due bot col modello in produzione l'alfabeto è cosmetico
# (92-100% dei posti sarebbero andati agli stessi titoli anche scegliendo i più convinti),
# sul cervello riallenato all'apertura decide 8 posti su 10. "Giri saturi" = giri in cui
# almeno un segnale ha trovato i posti pieni; al primo giro del giorno il cervello
# riallenato satura in 231 giri su 233 e si ferma in media all'indice 12,8 della lista di
# 77 (dal vivo il 07/12 si è fermato su CAT, posizione 13).
#
# Il motivo non è la soglia "più bassa" (0,0254 contro 0,2845 sono quantili di due
# distribuzioni diverse, non sono confrontabili) ma la SELETTIVITÀ: al 10% arrivano 9,6
# candidati per giro contro ~5 posti che si liberano, e al primo giro del giorno 64 su 77.
# Quindi la coda si dichiara PER BOT, e il valore di default è il comportamento di oggi:
#
#   "motore"      ordine di lista, apertura intrecciata alle chiusure dentro il ciclo per
#                 titolo — identico bit per bit a motore_virtuale.py e ai 12 conti in
#                 produzione. È il default, e nessun bot che non lo dichiara cambia.
#   "rotazione"   i candidati del giro si raccolgono tutti e i posti si assegnano dopo,
#                 partendo da un titolo diverso a ogni candela (offset = indice della
#                 candela). Nessun titolo è sempre davanti: accesso pari a tutti i 77.
#
# Perché "rotazione" e non "il posto al più convinto": sulla griglia SIP la coda per
# convinzione è peggio in 3 periodi su 4 e |previsione| sopra soglia correla −0,015 col
# guadagno dell'operazione (training/decisione/autopsia/agente_posti.md) — darebbe il
# posto con una regola misurata inutile, e cambierebbe la selettività del bot (prendere i
# 10 più convinti di 64 non è più "il modello al 10%"); sulla griglia del cervello
# riallenato peggiora anche la sovrapposizione fra i due bot della leva doppia (3,3%
# all'apertura contro 21,6%). La rotazione invece non pretende che |previsione| dica
# qualcosa: toglie solo il pregiudizio alfabetico, e lo toglie davvero — all'apertura la
# quota di aperture nei primi 13 titoli passa da 95,7% a 16,2% (parità: 16,9%), la
# correlazione fra posizione in lista e numero di operazioni da −0,639 a +0,038, e i 56
# titoli su 77 che il giro d'apertura non apriva MAI in un anno diventano zero. Il P/L non
# è un argomento né a favore né contro: i rimescolamenti stanno tutti dentro la banda
# delle code sorteggiate (un seme arriva a t = +2,41), quindi l'alfabeto è l'estremo
# sfortunato di una banda larga, non un costo misurato.
#
# Quello che la rotazione NON ripara, perché un registro non deve vendere più di quello che
# c'è: la sovrapposizione fra `atr_doppio` e `atr_cervello` resta 21% all'apertura e ~49%
# nel resto (il filtro cambia QUANTI segnali passano, non solo quali, quindi la leva filtro
# non si legge per sottrazione), le previsioni IEX restano sopra soglia sull'85% dei titoli
# al primo giro del giorno, e il cervello riallenato resta lungo nel 91,6% delle sue
# aperture (il modello in produzione: 47,1%). Diario con tutti i numeri e con quello che
# resta non rispondibile:
# training/decisione/evoluzione/tornate/dic26b/correzione_posti.md
#
# E perché la coda NON si tocca sui due bot col modello in produzione, anche se darla a
# tutti e quattro sembrerebbe più pulito: cambiando la coda al metro, il 7,3-10,1% delle
# sue operazioni smette di coincidere con quelle di `formule_atr` (misurato sulla griglia
# 2026). Non contraddice lo "0,1%" di agente_posti.md: la coda non cambia QUANTE
# operazioni fai (0,1% nel conteggio), cambia A CHI vanno i posti (7,3-10,1% di identità
# diversa) — e il confronto del metro si appaia per (titolo, candela), quindi per lui
# conta la seconda. Sul default quel costo è zero.
CODA_MOTORE = "motore"
CODA_ROTAZIONE = "rotazione"


def _ordine_rotazione(candidati, n_titoli, offset):
    """I candidati di un giro nell'ordine in cui si contendono i posti, partendo dal
    titolo `offset % n_titoli` e girando in tondo: nessun titolo è sempre davanti.

    `candidati` sono dizionari con `i` = la posizione del titolo nella lista del giro.
    Niente numpy e niente torch: questo file lo importano anche i processi di produzione
    (per i nomi dei conti nei messaggi), e deve restare importabile a costo zero."""
    return sorted(candidati, key=lambda c: (c["i"] - offset) % n_titoli)


# UNA CODA ESISTE SE HA UN ORDINE. `CODE` nasce da qui e non è scritta a mano: prima erano
# due posti — la tupla qui e il ramo in `motore_tornate.ordina_coda` — che dovevano essere
# d'accordo senza che nessuno lo controllasse, e il modo in cui divergevano era il peggiore
# possibile. Aggiungendo un valore a `CODE` senza il suo ordine, `verifica()` diceva
# "nessun problema" all'avvio e poi il giro alzava a metà: DOPO le uscite a tempo fatte in
# memoria e PRIMA di `salva()`, quindi la chiusura non arrivava su disco, al giro dopo la
# posizione non era più in memoria e nessuno la richiudeva, ma su disco restava aperta. E
# `main()` cattura tutto e ritenta fra 60 s, quindi il processo non moriva: smetteva solo
# di salvare, portandosi dietro TUTTI i bot del processo, metro compreso.
# Ora una coda senza ordine non si può nemmeno dichiarare.
ORDINI = {CODA_ROTAZIONE: _ordine_rotazione}
CODE = (CODA_MOTORE,) + tuple(ORDINI)       # "motore" non ha un ordine: apre nel ciclo


def famiglie():
    """I prefissi di famiglia dichiarati. Li legge `telegram_formato.leva()` per capire
    quali nomi sono bot di tornata: prima era `pezzi[0] == "atr"` scritto a mano, e un bot
    di un'altra famiglia usciva nei messaggi col nome tecnico intero (tabella a 47
    caratteri) e senza leva né tornata riconosciute."""
    return set(FAMIGLIE)


def famiglia(nome):
    """'gbmfisso' da 'gbmfisso_stop_dic26b'; None se il prefisso non è una famiglia."""
    pezzi = str(nome).split("_")
    return pezzi[0] if len(pezzi) == 3 and pezzi[0] in FAMIGLIE else None


def riferimento_di(nome):
    """(conto di riferimento, etichetta corta) per questo bot; None se non si sa."""
    f = FAMIGLIE.get(famiglia(nome))
    return (f["riferimento"], f["corta"]) if f else None


def riferimenti():
    """I nomi dei conti di riferimento dichiarati. Serve a validare un `callback_data` che
    arriva da Telegram prima di usarlo come nome di file."""
    return {f["riferimento"] for f in FAMIGLIE.values()}


@dataclass(frozen=True)
class Bot:
    """Un bot di tornata. Tutto quello che lo definisce sta qui: non c'è nessun altro
    posto da modificare per farlo nascere, cambiare o morire.

    nome              nome del conto virtuale = nome del file di stato, del CSV, della
                      riga su Telegram e nel cruscotto. Convenzione:
                      <famiglia>_<leva>_<tornata>, con la famiglia dichiarata in FAMIGLIE.
    modello           percorso del .pt (rete torch) o del .pkl (alberi LightGBM) relativo
                      a models/. Due bot con lo stesso valore condividono UN SOLO oggetto
                      in memoria (è il punto dell'architettura).
    soglia            soglia esplicita, nell'unità del modello. None = presa dal
                      checkpoint. Un .pkl non porta nessuna soglia dentro di sé: la sua
                      viene dallo sweep del filtro di confidenza, e dichiararla qui è
                      l'unico modo per accorgersi se quello sweep cambia riga.
    chiave_soglia     quale soglia prendere dal checkpoint: una chiave di ck["soglie"]
                      (es. "5.0" = 5% di selettività) oppure None per ck["soglia_5"].
    filtro            nome di una regola di training/decisione/evoluzione/regole/, usata
                      DAL VIVO tale e quale (vedi filtri_tornate.py). None = nessun filtro.
    stop_dollari      lo stop VERO in dollari. None = nessuno stop (comportamento dei 12).
    riapre_dopo_stop  False = un titolo fermato dallo stop non si riapre per quella
                      giornata su quel conto.
    coda              chi vince i 10 posti quando i segnali sono più dei posti (vedi CODE
                      sopra). "motore" (default) = l'ordine di lista intrecciato alle
                      chiusure, identico ai 12 conti in produzione. "rotazione" = i posti
                      si assegnano dopo il giro, partendo ogni candela da un titolo
                      diverso. Serve solo ai bot che SATURANO: su un bot che non satura
                      non cambia nulla e aggiungerebbe una differenza dal riferimento
                      senza motivo.
    nato_il           primo giorno in cui il bot opera (ISO, incluso).
    muore_il          ultimo giorno in cui opera (ISO, incluso). None = vivo.
    verdetto_il       quando si decide se tenerlo o buttarlo. Promemoria, non un cancello:
                      "tenuto" significa che resta vivo e continua ad accumulare giorni,
                      quindi muore_il resta None.
    da_confermare     True = qualcosa in questa riga è un'ipotesi in attesa di un altro
                      pezzo di lavoro. Il motore lo urla nel log a ogni avvio.
    legenda           cos'ha di diverso QUESTO bot, in <=31 caratteri (sta dentro un <pre>
                      di Telegram). Viene da qui e non dall'impaginazione: `LEGENDA_LEVE`
                      in telegram_formato.py descriveva lo `stoch_alto` della dic26a, e
                      appena un'altra tornata usa un altro filtro quella riga diventa una
                      bugia stampata nel modulo dei messaggi. Vuoto = ripiego generico.
    nota              a cosa serve questo bot, in una riga.
    """
    nome: str
    modello: str
    nato_il: str
    soglia: float | None = None
    chiave_soglia: str | None = None
    filtro: str | None = None
    stop_dollari: float | None = None
    riapre_dopo_stop: bool = False
    coda: str = CODA_MOTORE
    muore_il: str | None = None
    verdetto_il: str | None = None
    da_confermare: bool = False
    legenda: str = ""
    nota: str = ""


# ---------------------------------------------------------------------------
# Tornata dic26a — aperta il 2026-12-05
# ---------------------------------------------------------------------------
# Tre leve più il metro. Il metro non è un doppione: gli altri tre portano lo stop vero
# mentre `formule_atr` non ce l'ha, e senza un conto che porti SOLO lo stop ogni confronto
# misurerebbe filtro e stop insieme, senza modo di separarli.
#
# E il metro è il bot MISURABILE della tornata, non il contorno. Il pezzo 0 ha stabilito
# che confrontare due PREDITTORI diversi ha dispersione enorme — le operazioni sono quasi
# disgiunte (~9% in comune), quindi i due conti vivono giornate diverse e la differenza
# appaiata è rumore per mesi. Confrontare due conti che fanno LE STESSE operazioni e
# cambiano solo l'uscita è invece stretto: la differenza è zero in tutti i trade che non
# sfondano la soglia e diversa da zero solo in quelli che la sfondano. Lo stop è
# esattamente quel tipo di cambiamento, e `atr_stop_dic26a` contro `formule_atr` è l'unico
# confronto di questa tornata che può chiudersi in poche settimane. Per questo
# motore_tornate.py si dà da fare per aprire le STESSE posizioni sugli STESSI titoli con
# la stessa contesa dei 10 posti — vedi lì "Perché il confronto appaiato sia stretto".
BOT = [
    Bot(nome="atr_filtro_dic26a",
        modello=MODELLO_PRODUZIONE, soglia=SOGLIA_PRODUZIONE,
        filtro="stoch_alto", stop_dollari=STOP_TORNATE,
        nato_il="2026-12-05", verdetto_il="2027-01-05",
        legenda="solo con lo stocastico alto",
        nota="leva FILTRO: modello in produzione + stoch_alto (tiene solo stoch_k >= 80)"),
    # I due bot col cervello riallenato portano la coda "rotazione" dal 07/12/2026, il
    # giorno del primo giro vero: sono i soli che SATURANO (vedi CODE sopra), e con
    # l'ordine di lista `atr_cervello_dic26a` ha riempito i 10 posti dentro i primi 13
    # titoli di 77 e non ha mai guardato gli altri 64 — misurava l'alfabeto, non il suo
    # modello. La coda è la STESSA sui due bot di proposito: se solo uno l'avesse, la
    # sottrazione `doppio − cervello` porterebbe dentro anche la coda e non sarebbe più
    # la leva del filtro. I due bot col modello in produzione NON la prendono: non
    # saturano, e sul metro l'ordine di lista è la condizione per cui le sue operazioni
    # coincidono con quelle di `formule_atr`.
    Bot(nome="atr_cervello_dic26a",
        modello=MODELLO_CERVELLO_DIC26A, chiave_soglia=CHIAVE_SOGLIA_CERVELLO,
        filtro=None, stop_dollari=STOP_TORNATE, coda=CODA_ROTAZIONE,
        nato_il="2026-12-05", verdetto_il="2027-01-05",
        legenda="riallenato · coda ruotata",
        nota="leva CERVELLO: predittore riallenato fino al 04/12/2026 su candele IEX, le "
             "stesse su cui il bot decide — si prova per COERENZA DEL PERCORSO DATI, non "
             "per un vantaggio misurato (non ce n'è: t=+0,49 su 233 giorni appaiati). Coda "
             "a ROTAZIONE dal 07/12: al 10% di selettività satura (43,8% dei giri, 99% al "
             "primo giro del giorno) e con l'ordine di lista i 10 posti finivano dentro i "
             "primi 13 titoli; le operazioni prima di quella data sono un'altra cosa"),
    Bot(nome="atr_doppio_dic26a",
        modello=MODELLO_CERVELLO_DIC26A, chiave_soglia=CHIAVE_SOGLIA_CERVELLO,
        filtro="stoch_alto", stop_dollari=STOP_TORNATE, coda=CODA_ROTAZIONE,
        nato_il="2026-12-05", verdetto_il="2027-01-05",
        legenda="riallenato+filtro · ruotata",
        nota="leva DOPPIA: cervello riallenato (coerenza del percorso dati IEX, nessun "
             "vantaggio misurato) + stoch_alto — dice quale delle due leve ha fatto il "
             "lavoro, ma solo se la coda è la stessa di atr_cervello_dic26a, e per questo "
             "porta anche lui la rotazione pur saturando poco (2,7% dei giri). Stesso .pt "
             "di atr_cervello_dic26a: un solo oggetto in RAM"),
    Bot(nome="atr_stop_dic26a",
        modello=MODELLO_PRODUZIONE, soglia=SOGLIA_PRODUZIONE,
        filtro=None, stop_dollari=STOP_TORNATE,
        nato_il="2026-12-05", verdetto_il="2027-01-05",
        legenda="nient'altro",
        nota="il METRO: modello in produzione, nessun filtro, solo lo stop vero. Senza di "
             "lui i tre bot sopra non sono leggibili (misurerebbero filtro + stop insieme), "
             "ed è anche il confronto più stretto della tornata: stesse operazioni di "
             "formule_atr, cambia solo l'uscita"),

    # -----------------------------------------------------------------------
    # Tornata dic26b — su `gbm_fisso`. UN BOT SOLO.
    # -----------------------------------------------------------------------
    # Era progettata con quattro bot (metro, filtro, vista, doppio). Tre non nascono, e il
    # motivo è misurato, non un rinvio:
    #   • FILTRO: bocciato al banco il 07/12/2026. L'unica ipotesi proposta (`stoch_estremi`)
    #     perde contro tagli casuali della stessa dimensione nella finestra live (t −0,25) e
    #     nel 1° semestre 2025 sta al 6,7° percentile; e su 1.125 tagli esplorati NESSUNO
    #     soddisfa insieme il percentile in scoperta e la t della finestra live.
    #   • VISTA: non ha una candidata. La migliore del pre-vaglio (`-dist_vwap`) non è un
    #     altro modo in cui gbm_fisso guarda i dati — non usa il GBM e non è un modello:
    #     è un ESPERTO nuovo, e va misurato come tale, non infilato qui.
    #   • DOPPIO: senza filtro non c'è niente da incrociare.
    # Resta il conto-metro, ed è l'unico che un mese può giudicare: stesso modello
    # congelato, stessa soglia, nessun filtro, e l'unica differenza è che quando il
    # controllo dei 60 secondi trova la posizione sotto −$6 vende a quel prezzo.
    #
    # La risposta è genuinamente ignota, e questo è il punto. Misurata il 07/12 sulle 5.146
    # operazioni vere di `gbm_fisso` che portano `min_pnl_osservato`: 870 (16,9%) hanno
    # toccato −$6, e lo stop vale fra +1.086,93$ (riempimento a −6,00 esatti) e −3.017,54$
    # (riempimento al minimo che il bot ha davvero visto). Forchetta larga 4.104$: nemmeno
    # il SEGNO è stabilito. Qui non si scrive nessun guadagno atteso.
    Bot(nome="gbmfisso_stop_dic26b",
        modello=MODELLO_GBM_FISSO, soglia=SOGLIA_GBM_FISSO,
        filtro=None, stop_dollari=STOP_TORNATE, riapre_dopo_stop=False,
        nato_il=NASCITA_DA_DECIDERE, verdetto_il=None,
        da_confermare=True,
        legenda="nient'altro",
        nota="il METRO della dic26b: gbm_fisso con lo stop VERO a -$6, nient'altro. Il "
             "modello (predittore_gbm_15m_h2.pkl, 277 alberi LightGBM sulle stesse 29 "
             "formule del modello ATR, nello stesso ordine) e' del 26/07/2026 e allenato "
             "su candele SIP: il pickle NON porta fine_addestramento ne' feed, e questa "
             "nota e' l'unica copia di quell'informazione — senza quella data una misura "
             "fatta sul 2026 sarebbe carta straccia e nessuno se ne accorgerebbe. "
             "DA CONFERMARE: nato_il e verdetto_il li scrive Marco dopo aver visto il "
             "primo giro vero della dic26a — finche' la data e' nel futuro il bot non gira "
             "e non scrive niente su disco"),
]


# ---------------------------------------------------------------------------
# Lettura del registro
# ---------------------------------------------------------------------------

def tutti():
    return list(BOT)


def nomi():
    """I nomi di tutti i bot mai dichiarati, vivi o morti — per `extra_nomi` di Telegram
    e per il menù del cruscotto."""
    return [b.nome for b in BOT]


def trova(nome):
    for b in BOT:
        if b.nome == nome:
            return b
    return None


def _oggi():
    return date.today().isoformat()


def vivi(giorno=None):
    """I bot che devono girare in questo giorno (ISO "AAAA-MM-GG", default oggi).

    Confronto fra stringhe ISO: per le date in questo formato l'ordine lessicografico è
    l'ordine cronologico, quindi non serve convertire nulla. Chi non è ancora nato e chi è
    già morto resta fuori dal giro senza che nessuno tocchi il suo stato su disco."""
    g = giorno or _oggi()
    g = g.isoformat() if hasattr(g, "isoformat") else str(g)
    return [b for b in BOT if b.nato_il <= g and (b.muore_il is None or g <= b.muore_il)]


def modelli_distinti(bots=None):
    """I modelli distinti (.pt o .pkl) richiesti da questi bot. Quanti oggetti il motore
    terrà in RAM: la tornata dic26a ha 4 bot e 2 modelli, non 4."""
    bots = BOT if bots is None else bots
    return sorted({b.modello for b in bots})


def verifica():
    """Controlli di coerenza del registro, chiamati dal motore all'avvio. Meglio un
    errore chiaro in riga 1 del log che un bot che scrive nello stato di un altro.
    Ritorna la lista dei problemi (vuota = tutto bene)."""
    problemi = []
    for chiave, f in FAMIGLIE.items():
        if f["riferimento"] not in CONTI_ESISTENTI:
            problemi.append(f"famiglia {chiave}: il riferimento {f['riferimento']} non è "
                            "fra i conti in produzione — i bot si appaierebbero col vuoto")
        if len(f["corta"]) > CORTA_MAX:
            problemi.append(f"famiglia {chiave}: etichetta corta {f['corta']!r} oltre i "
                            f"{CORTA_MAX} caratteri — la tabella Telegram della tornata "
                            f"sfonda i 38 caratteri del telefono")
    visti = set()
    for b in BOT:
        if b.nome in visti:
            problemi.append(f"{b.nome}: nome dichiarato due volte")
        visti.add(b.nome)
        if b.nome in CONTI_ESISTENTI:
            problemi.append(f"{b.nome}: collide con un conto GIÀ IN PRODUZIONE — "
                            "scriverebbe nello stesso file di stato")
        if famiglia(b.nome) is None:
            # Senza famiglia riconosciuta il bot gira ma nei messaggi esce col nome tecnico
            # intero (tabella a 47 caratteri contro il tetto di 38), senza leva né tornata,
            # e si appaia col riferimento di ripiego invece che col suo. Meglio dirlo qui.
            problemi.append(f"{b.nome}: il nome non è <famiglia>_<leva>_<tornata> con una "
                            f"famiglia dichiarata ({', '.join(sorted(FAMIGLIE))})")
        if not str(b.modello).endswith(SUFFISSI_MODELLO):
            problemi.append(f"{b.nome}: modello {b.modello!r} non finisce in "
                            f"{' o '.join(SUFFISSI_MODELLO)} — il motore non saprebbe come "
                            f"caricarlo e lo salterebbe in silenzio")
        if len(b.legenda) > LEGENDA_MAX:
            problemi.append(f"{b.nome}: legenda di {len(b.legenda)} caratteri — oltre "
                            f"{LEGENDA_MAX} la tabella della legenda sfonda i 38 "
                            f"caratteri del telefono")
        if b.muore_il is not None and b.muore_il < b.nato_il:
            problemi.append(f"{b.nome}: muore_il ({b.muore_il}) prima di nato_il ({b.nato_il})")
        if b.soglia is not None and b.chiave_soglia is not None:
            problemi.append(f"{b.nome}: soglia e chiave_soglia insieme — dichiarane una sola")
        if b.soglia is not None and b.soglia <= 0:
            problemi.append(f"{b.nome}: soglia {b.soglia} non positiva")
        if b.stop_dollari is not None and b.stop_dollari <= 0:
            problemi.append(f"{b.nome}: stop_dollari {b.stop_dollari} non positivo")
        if b.coda not in CODE:
            # Un nome di coda sbagliato non deve diventare "allora uso il default": sarebbe
            # un bot che crede di avere la coda corretta e gira con l'alfabeto, e il log
            # non lo direbbe. Il motore si ferma qui, all'avvio.
            problemi.append(f"{b.nome}: coda {b.coda!r} sconosciuta — attese "
                            f"{', '.join(repr(c) for c in CODE)}")
    return problemi


def main():
    """`python operativo/virtuale/tornate.py` — il registro in chiaro, senza torch."""
    problemi = verifica()
    oggi = _oggi()
    attivi = {b.nome for b in vivi(oggi)}
    print(f"registro tornate — {len(BOT)} bot dichiarati, {len(attivi)} vivi oggi ({oggi}), "
          f"{len(modelli_distinti())} modelli distinti in RAM")
    for b in BOT:
        stato = "VIVO" if b.nome in attivi else ("non nato" if oggi < b.nato_il else "morto")
        avviso = "  ⚠️ DA CONFERMARE" if b.da_confermare else ""
        soglia = (f"{b.soglia}" if b.soglia is not None
                  else "dal checkpoint (" + (b.chiave_soglia or "soglia_5") + ")")
        stop = f"${b.stop_dollari:.2f} vero" if b.stop_dollari else "nessuno"
        if b.stop_dollari and not b.riapre_dopo_stop:
            stop += " · il titolo fermato non si riapre oggi"
        verdetto = f" · verdetto il {b.verdetto_il}" if b.verdetto_il else ""
        rif = riferimento_di(b.nome)
        nascita = ("DA DECIDERE" if b.nato_il == NASCITA_DA_DECIDERE else b.nato_il)
        print(f"\n  {b.nome}  [{stato}]{avviso}")
        print(f"     modello  {b.modello}")
        print(f"     soglia   {soglia}")
        print(f"     filtro   {b.filtro or 'nessuno'}")
        print(f"     stop     {stop}")
        print(f"     coda     {b.coda}"
              f"{' (ordine di lista, come i 12 conti)' if b.coda == CODA_MOTORE else ''}")
        print(f"     rif.     {rif[0] if rif else 'NESSUNO (famiglia non dichiarata)'}"
              f"{f'  (tabelle: {rif[1]})' if rif else ''}")
        print(f"     vita     {nascita} → {b.muore_il or 'vivo'}{verdetto}")
        print(f"     {b.nota}")
    if problemi:
        print("\n⛔ problemi nel registro:")
        for p in problemi:
            print(f"   - {p}")
    else:
        print("\n✅ registro coerente")


if __name__ == "__main__":
    main()
