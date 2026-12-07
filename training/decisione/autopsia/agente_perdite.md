# Agente PERDITE — dove si concentrano le perdite di `formule_atr`

**Risposta in una riga: non c'è una regola di esclusione che regge.** Ho trovato *dove* sta
la perdita (è tutta nelle operazioni che vanno profonde in rosso durante la mezz'ora), ma
**niente di ciò che si vede al momento dell'entrata dice quali saranno**. Le condizioni che
sembrano spiegare le perdite in gennaio–giugno sono proprio quelle che, applicate a
luglio–ottobre, peggiorano il conto.

Base dati: `data/processed/autopsia/operazioni.pkl` (sola lettura).
Scoperta = `simulato` gen–giu (7.626 op, **−584,0 $**). Conferma = `simulato` lug–ott
(4.815 op, **+430,9 $**) e conto VERO Hetzner (3.863 op, **+470,8 $**).
Effetto di conto rigiocato col simulatore validato (`confronto.simula`, riprodotto esatto:
12.441 op / −153,10 $ identici al pkl), con il filtro applicato **al segnale**, così i posti
che si liberano vengono riempiti da altre operazioni.

---

## 1. Dove sta la perdita: nel massimo rosso, non in una fetta di mercato

I decili di guadagno sono quasi simmetrici (scoperta: decile peggiore −5.774 $, migliore
+5.408 $). L'unica cosa che separa i due lati è il **massimo rosso toccato durante la tenuta**:

| popolazione | op con rosso ≥ 6 $ | loro guadagno | tutte le altre |
|---|---|---|---|
| scoperta (sim gen–giu) | 577 (7,6 %) | **−3.567 $** (−6,18/op) | 7.049 → +2.983 $ (+0,42/op) |
| conferma (sim lug–ott) | 297 (6,2 %) | **−1.797 $** (−6,05/op) | 4.518 → +2.228 $ (+0,49/op) |
| conto VERO (live) | 238 (6,2 %) | **−1.404 $** (−5,90/op) | 3.625 → +1.875 $ (+0,52/op) |

Il conto è fatto così in tutti e tre i periodi: ~7 operazioni su 100 bruciano più di quanto
le altre 93 guadagnino. **Ma è una misura di cosa è successo, non di cosa si vedeva prima.**

## 2. Niente al momento dell'entrata prevede quelle operazioni

- **Un albero (LightGBM) allenato onestamente** (gen–apr → tara su mag–giu → esame lug–ott),
  su tutte le 35 formule + contesto mercato/settore/tendenze: dentro il suo periodo trova
  una fetta da **−3,8 $/op** (memoria pura), fuori fa **−0,02 $/op** (mag–giu) e cambia segno
  col seme (lug–ott: −33 $, +23 $, +152 $; live: −46 $, −35 $, +110 $). Nessuna condizione
  multi-variabile generalizza.
- **Banco di conto sistematico, scelta SOLO sulla scoperta** (170 regole: 85 variabili × 2
  lati, taglio all'8 % dei segnali, soglia presa su gen–giu):

| | |
|---|---|
| le 10 migliori in scoperta (da +300 a +515 $) | in conferma: **0/10 positive**, media **−104,6 $** |
| tutte le 170 | media in conferma **−94,5 $**; correlazione scoperta↔conferma **+0,185** |
| positive in entrambi i periodi | 22/170 = 13 % (quanto ci si aspetta dal caso) |

  Tabella completa: `data/processed/autopsia/agente_perdite_regole_provate.csv`.

## 3. Il controllo che smonta tutto: tagliare a caso guadagna già

Tagliando **l'8 % dei segnali a caso** (150 ripetizioni per ciascun nullo, conto rigiocato):

| nullo | Δ scoperta | Δ conferma |
|---|---|---|
| celle di segnale a caso | media **+81,8 $** (sd 106; p90 +229) | media −42,6 $ (sd 84; p90 +66) |
| titolo-giorno interi a caso | media **+72,2 $** (sd 99; p90 +203) | media −51,9 $ (sd 89; p90 +65) |
| una variabile a caso + un lato a caso | media +7,4 $ (sd 190) | media −97,6 $ (sd 109) |

Due conseguenze: (a) **in gennaio–giugno qualunque taglio dell'8 % migliora il conto di ~+75 $
senza sapere niente** — quindi ogni "scoperta" sotto ~+230 $ è indistinguibile dal caso;
(b) in luglio–ottobre tagliare a caso **costa** ~−50 $, quindi una regola deve battere quello.
Dati: `data/processed/autopsia/agente_perdite_nullo_tagli_casuali.csv`.

## 4. I tre candidati che sembravano reggere, e perché non reggono

| candidato | meccanismo proposto | perché cade |
|---|---|---|
| **segnale da candela vecchia** (candela di segnale fuori da 9:15–15:00 di oggi: pre-mercato o giorno prima; 5–6 % delle op) | il modello riceve una candela di ore/giorni prima, fuori distribuzione, ed entra al prezzo di adesso | è la regola **migliore in conferma simulata** (+192 $ di conto), ma sul **conto VERO quella fetta ha GUADAGNATO +75,9 $** (232 op, +0,33/op) contro −178,5 $ nel simulato di gen–giu. Il simulatore e la realtà **hanno segno opposto proprio qui**: la tenuta dei segnali stantii non è riprodotta fedelmente, quindi il numero non è utilizzabile |
| **rincorsa della tendenza a 20 giorni** (`dir × tendenza_20g / (atr×√520) ≥ 0,9`; 8 % delle op) | comprare ciò che è già salito di ≥1 sigma e tenere 30 min senza stop | l'unico negativo in tutti e tre i periodi e a tutte le soglie 0,8–1,4, conto +222 $ (scoperta) / +125 $ (conferma). Ma: **il rosso medio della fetta esclusa è identico al resto** (−1,96 $ vs −2,00 $; rosso ≥6 $ 7,2 % vs 6,8 %) → nessun meccanismo, togli solo un po' di verde; **perdono entrambe le code** (anche andare *contro* la tendenza perde), quindi la storia della "rincorsa" non tiene; sostituendo `atr_pct` con `rv20` il guadagno in conferma crolla da +125 a +19 $; nel banco pulito (scelta solo su scoperta) fa +41 $, non selezionabile |
| **ADX alto** (`f_adx ≥ 0,38`; 8–10 % delle op) | trend forte = il poco edge a 30 minuti (che è di ritorno alla media) si rovescia | è il solo con un **meccanismo che si replica**: probabilità di rosso ≥6 $ **8,6 % / 11,1 % / 11,9 %** (scoperta/conferma/live) contro 7,6 % / 6,2 % / 6,2 %. Ma i **dollari no**: Δconferma di conto salta −46, +16, −59, +29, +60, +50, +124 $ al variare della soglia 0,32→0,45 (non monotono = rumore); la fetta esclusa sul conto VERO fa −79 $ a 0,34, −33 $ a 0,38 e **+1,5 $ a 0,42**; 7 settori su 11 negativi, 2 mesi live negativi su 4; e Δscoperta (+70…+191 $) sta dentro il nullo dei tagli casuali |

---

## 5. Proposta finale (una sola)

**Non aggiungere nessun filtro di esclusione a `formule_atr`.** Il backtest onesto —
obbligatorio prima di qualunque nuovo conto o filtro — **non è superato** da nessuna delle
170 regole provate: il guadagno apparente in gennaio–giugno è spiegato dal fatto che
*qualunque* taglio dell'8 % migliora un periodo in perdita, e in luglio–ottobre quelle stesse
regole togliono soldi.

Se in futuro si vuole riprovare, il candidato da cui ripartire è **`f_adx`**, ed è il solo
perché il suo meccanismo (più probabilità di andare profondo in rosso) si misura uguale in
tutte e tre le popolazioni. Ma oggi va trattato come ipotesi, non come miglioramento.

## 6. Rischi e cosa resta da verificare

- **Il simulatore non è affidabile sui segnali stantii** (§4, prima riga): il 99,8 % di
  somiglianza col conto vero è una media, su quella fetta il segno è opposto. Chiunque
  studi filtri su orari/freschezza del dato deve misurare sul conto vero, non sul simulato.
- **Il vero punto non è l'entrata, è l'uscita.** La perdita è concentrata nelle 7 op su 100
  che vanno sotto −6 $ e non sono riconoscibili prima. Il recupero vale ~−1.400 $ sul live,
  cioè 3 volte il guadagno attuale del conto, ma si prende gestendo l'uscita, non
  selezionando l'entrata. Attenzione: il "rosso" qui è calcolato sui minimi/massimi delle
  candele 15 min, quindi uno stop a −6 $ **non è eseguibile a quel prezzo** (già noto); serve
  una verifica sui tick reali di `operativo/cattura/` prima di dire qualsiasi cosa.
- **Potenza statistica**: in conferma ci sono 4 mesi e ~4.800 op simulate / 3.863 vere. Un
  vantaggio di +0,14 $/op con sd ~2,8 $ ha un errore standard di ~0,045 $/op: differenze
  sotto ~±150 $ in quel periodo non sono misurabili. Quasi tutti gli effetti qui sopra
  stanno sotto quella soglia.
- **Non verificato**: filtri a due condizioni combinate (ho provato solo una variabile per
  volta al livello di conto, più l'albero per il multi-variabile); filtri che riducono la
  *dimensione* della posizione invece di escluderla; informazione fuori dal titolo
  (settori/notizie), che resta la leva indicata dal `brain/`.

## 7. File di appoggio (in `data/processed/autopsia/`)

`agente_perdite_decili.csv` (anatomia dei decili nelle 3 popolazioni) ·
`agente_perdite_regole_provate.csv` (le 170 regole al livello di conto) ·
`agente_perdite_nullo_tagli_casuali.csv` (450 tagli a caso, i tre nulli).
