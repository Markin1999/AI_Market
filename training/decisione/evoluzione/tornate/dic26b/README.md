# `dic26b` — i quaderni di bordo dei pezzi

Un file per pezzo di lavoro, scritto da chi quel pezzo lo fa. Serve a una cosa sola: chi
arriva dopo (o fra tre mesi) deve poter leggere **cosa è stato provato e cosa è stato
bocciato**, non solo cosa è finito in produzione. Una strada scartata senza il motivo
scritto viene ripercorsa.

La lista dei compiti e le decisioni comuni stanno un livello sopra, in
`../LAVAGNA_dic26b.md`: quella la tiene Claude, questi file li tengono i pezzi.

I verdetti veri — quelli con i numeri, che valgono come memoria del progetto — non stanno
qui: vanno in `training/decisione/evoluzione/quaderno.jsonl`, e da questa tornata ognuno
scrive **su quale griglia di previsioni** è stato misurato. Un verdetto senza quel campo
parla di `formule_atr` e nessuno può più saperlo.

| file | pezzo |
|---|---|
| `viste.md` | le candidate "modo nuovo di vedere i dati", con costo dal vivo |
| `banco.md` | la griglia GBM, la riproduzione del conto vero, le misure appaiate |
| `filtro.md` | le ipotesi di filtro per `gbm_fisso` e i loro verdetti |
| `cerca.md` | i candidati che portano informazione NUOVA (gli altri 76 titoli nella candela), e la lista di quelli misurati e morti |
| `giudica.md` | il pezzo che prova al banco i candidati di CERCA: impronte dei criteri, base di `gbm_fisso`, verdetti |
| `cerca2.md` | secondo giro di CERCA: `gbm_fisso` è un modello di rientro, gli strumenti FUORI dai 77 titoli (TLT/USO), la macro chiusa strutturalmente, e le due ipotesi misurate e sepolte |
| `giudica2.md` | secondo giro di GIUDICA: i tre candidati di `cerca2.md` al banco — la porta che mancava per misurarli, tre bocciature, e di quanto andrebbe spostata l'asta (non spostata) |
| `codice.md` | quali pezzi mancano davvero nel motore e nel banco |
| `posti.md` | la saturazione dei 10 posti sui bot `dic26a`, quanto decide l'alfabeto, e il cancello dei posti sui 12 conti di produzione |
| `correzione_posti.md` | la correzione della coda dei posti: cosa è stato scelto, cosa NON cambia per i 12 conti di produzione, cosa resta non rispondibile |
