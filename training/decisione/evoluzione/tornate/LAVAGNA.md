# Lavagna — tornata `dic26a`

Aperta il 2026-12-05. Si spunta mentre si lavora. Chi non è spuntato non è fatto.

## Decisioni prese (non si ridiscutono senza un motivo nuovo)

- Un titolo fermato dallo stop non si riapre per quella giornata, su quel conto.
- Si aggiunge il conto-metro `atr_stop_dic26a` (solo stop, nessun filtro): senza di lui i
  tre bot non sono leggibili.
- Il riallenamento si fa in **due tagli**: fino al 04/12/2026 (quello che va in
  produzione, "tutte le candele disponibili oggi") e fino al 30/06/2026 (così resta un
  pezzo di 2026 su cui si può ancora misurare qualcosa, dato che il taglio a dicembre
  brucia l'ultimo esame).
- Niente deploy su Hetzner da parte degli agenti. Si costruisce e si prova in locale.

## Contratto fra i pezzi

- `previsioni(d, modello)` sta in `training/decisione/autopsia/posti.py`, restituisce una
  `P` allineata a `d` (indicizzata per candela, come `d["P"]`) e il checkpoint. Si verifica
  riproducendo `d["P"]` del pickle validato con il modello attuale.
- Due griglie si confrontano **a pari selettività, non a pari soglia** (0,2845 contro
  0,0533: le soglie sono in unità di ATR e non sono confrontabili fra modelli).
- Ogni checkpoint nuovo porta `fine_addestramento` (data ISO) e `feed`.
- Nome dei modelli nuovi: `predittore_formule_atr_iex_15m_h2_tr<AAAA-MM-GG>.pt` in
  `models/iex/`.
- Il registro dei conti delle tornate sta in `operativo/virtuale/tornate.py`.
- `ContoVirtuale(..., stop_dollari=None)`: `None` = comportamento di oggi, bit per bit.

## I compiti

### 0 — La misura che apre la tornata
- [x] mettere da parte gli artefatti IEX del 27/09 prima di sovrascriverli
- [x] rilanciare il filtro di confidenza IEX sull'esame esteso al 04/12 (modello IEX e
      modello in produzione)
- [x] confronto appaiato giorno per giorno fra i due, con i 49 giorni freschi isolati
- [x] verdetto nel quaderno

### 1 — Il banco a due griglie
- [x] `previsioni(d, modello)` in `posti.py`, senza toccare `costruisci`
- [x] le funzioni gemelle in `banco.py` (nessuna firma esistente cambia)
- [x] le griglie finte come analogo dei tagli casuali
- [x] `collaudo.py`: la prova 4 sulla riproduzione di `d["P"]`
- [x] collaudo passato + diff vuoto su `--regola stoch_alto` prima/dopo

### 2 — Il cervello riallenato
- [x] data di taglio come parametro, senza toccare `training/config.py`
- [x] candele 2026 nell'addestramento fino al taglio
- [x] i due modelli (taglio 04/12 e taglio 30/06) con `fine_addestramento` nel checkpoint
- [x] soglia presa solo sulle candele in cui il motore può aprire (9:15-15:00 New York)

### 3 — Il motore delle tornate
- [x] `stop_dollari` opt-in in `conti.py` + chiusura vera + `guadagno_stop_loss = pnl`
- [x] registrazione del P/L al primo controllo sotto soglia (vale anche per i 12 conti
      esistenti: è il numero che manca da ottobre)
- [x] `motore_tornate.py`: un processo, un modello caricato una volta, monitor a 60 s
- [x] `tornate.py`: il registro con nascita, morte, filtro, stop
- [x] il filtro `stoch_alto` calcolabile dal vivo
- [x] collaudo in locale, `motore_virtuale.py` intatto

### 4 — Lo stop vero, misurato
- [x] quanto vale lo stop a 60 s chiuso al prezzo osservato (mai misurato in questo
      progetto: i due vicini valgono +$161 con riempimento finto e −$1.951 con
      riempimento realistico al giro)
- [x] verdetto nel quaderno

### 5 — Deploy (lo fa Claude, non gli agenti)
- [x] swapfile sul server prima di accendere un quinto processo
- [x] rsync file per file, mai directory, mai `--delete`
- [x] la nuova unit, poi i riavvii dei servizi esistenti separatamente
- [x] `extra_nomi` per Telegram, comandi del bot, `NOMI` del cruscotto

---

## Stato al 05/12/2026, sera — tornata dic26a in piedi

Tutte le caselle sopra sono chiuse. Il quinto processo (`motore-tornate.service`) è
`active` su Hetzner con 4 bot e 2 modelli distinti in RAM, i quattro motori di produzione
e `bot-comandi` sono stati riavviati uno alla volta e sono `active`, Telegram risponde a
16 comandi. Gli stati dei quattro conti nuovi **non esistono ancora**, né sul server né in
locale: il collaudo a mercato chiuso ne aveva scritti (21 posizioni aperte ai prezzi di
venerdì, 0 trade) e sono stati rimossi — lasciarli avrebbe fatto chiudere lunedì 21
operazioni finte con il salto del fine settimana dentro.

### Cosa resta, e non è codice

- **Lunedì 07/12 all'apertura**: guardare il primo giro vero
  (`tail -f /var/log/motore-tornate.log`) — le aperture, il primo stop che scatta davvero,
  e che i 12 conti di produzione non abbiano battuto ciglio.
- **Una decisione di Marco, in sospeso**: Telegram passa da 12 a 16 messaggi all'ora.
  L'alternativa minima è tenere in `extra_nomi` solo `atr_stop_dic26a` (il metro) e
  guardare gli altri tre dai comandi. Quello che è deployato è la versione a 16.
- **Il 07/01/2027**: i quattro conti compiono un mese. Tenere o buttare — ricordando che
  un mese **non basta** a giudicare il cervello (servono ~15 anni) né il filtro (~77
  giorni di borsa); basta, e appena, per lo stop.
- **Fra due settimane (≈19/12)**: la tornata `dic26b`, che è una riga in
  `operativo/virtuale/tornate.py` e un riavvio, non un motore nuovo.

### Facoltativo, dal pezzo 2

`./.venv/bin/python iex/training/confronto_riallena.py --solo-sovrapposizione` — quanti
segnali il modello riallenato condivide con quello di settembre. È l'ultima prova diretta
che la differenza fra i due è rumore e non miglioramento.
