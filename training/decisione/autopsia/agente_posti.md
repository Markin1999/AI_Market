# Autopsia `formule_atr` — posti e coda

**La risposta in due righe.** L'ordine alfabetico e il tetto dei 10 posti **non ci costano
niente di recuperabile**: $0 ± $90 a semestre, su un conto che fa ±$400. Chi vince il posto
conterebbe eccome (una coda che bara farebbe +$4.122 dove noi facciamo −$583), ma nessuna
regola calcolabile dal vivo esce dalla banda del caso. La convinzione del modello, sopra la
soglia, **non dice nulla** su come andrà l'operazione.

**Metodo.** Copia di `simula` (confronto_feed) in `posti.py`, verificata **operazione per
operazione** contro l'originale (12.441 op, stesso P/L al centesimo). Quattro periodi
indipendenti: 1sem25 e 2sem25 (DB IEX di addestramento/validazione), **sco26** = gen–giu
2026 (scoperta) e **con26** = lug–ott 2026 (conferma, DB d'esame mai visto), più **live26**
= la finestra del conto vero (27/07–15/10, dentro con26). Lordo, candele IEX, soglia 0,2845,
$1.000, tenuta 30 min. Sulle operazioni VERE la coda si può studiare solo col simulatore
(una coda diversa fa operazioni diverse): nella finestra live il conto vero ha fatto +$471
in 3.863 operazioni, il simulatore +$386 in 3.879 — stessa storia, $85 di scarto sui prezzi.
Riproduzione: `python training/decisione/autopsia/posti.py [--costruisci]`; CSV in
`data/processed/autopsia/posti_*.csv`.

## 1. Quanti segnali butta via la coda, e quanto valevano

Ricostruiti coi posti illimitati e confrontati con le operazioni della coda a 10 posti
(`posti_segnali_scartati.csv`): 17 scartati al giorno nel 2026 (21% dei segnali), 45 nel 2025.

| periodo | eseguiti/g | scartati/g | $ eseguiti | $ scartati | medio eseguito | medio scartato |
|---|---|---|---|---|---|---|
| 1sem25 | 77,3 | 44,7 | +743 | **+1.718** | +0,079 | +0,318 |
| 2sem25 | 86,8 | 44,6 | +198 | +402 | +0,018 | +0,070 |
| **sco26** | 60,9 | 17,1 | −580 | +257 | −0,078 | +0,122 |
| **con26** | 63,1 | 16,7 | +451 | **−165** | +0,095 | −0,132 |
| live26 | 65,7 | 17,0 | +392 | **−230** | +0,103 | −0,233 |

Gli scartati sono i **più convinti** (|pred| medio 0,53 contro 0,47): quando arrivano molti
segnali insieme i posti finiscono e restano fuori anche i più gridati. Nel 2025 valevano
tanto (il modello aveva un vantaggio); nel 2026 valgono zero, e **nella finestra live il
tetto ci ha fatto un favore**: ha tenuto fuori −$230.

## 2. L'ordine alfabetico: il pregiudizio c'è, il costo no

Il pregiudizio è reale (`posti_titoli_quota.csv`): i primi 26 titoli dell'alfabeto si vedono
eseguire l'**85,0%** dei segnali, gli altri 51 il **73,1%** (correlazione con la posizione
−0,51; LLY ultimo, 54,5%). In dollari non si vede (`posti_ordine_coda.csv`; la banda del caso
= media ± scarto di 10 code sorteggiate):

| coda | 1sem25 | 2sem25 | **sco26** | **con26** | live26 |
|---|---|---|---|---|---|
| **oggi (alfabetico)** | **+720** | **+201** | **−583** | **+431** | **+386** |
| alfabetico in due tempi | +837 | +344 | −473 | +306 | +290 |
| alfabetico al contrario | +447 | +29 | −616 | +354 | +340 |
| rotazione (una riga) | +729 | +192 | −720 | +388 | +398 |
| convinzione alta prima | +707 | +350 | −651 | +282 | +296 |
| convinzione / nervosismo | +787 | +195 | −664 | +241 | +259 |
| branco prima | +564 | +426 | −367 | +451 | +343 |
| **banda del caso** | +560±137 | +279±208 | −514±87 | +301±91 | +282±80 |
| ORACOLO (bara) | +8.074 | +8.612 | +4.122 | +3.024 | +2.380 |
| DISGRAZIA (bara) | −6.692 | −7.763 | −5.075 | −2.361 | −1.709 |

Oggi sta **dentro** la banda del caso (30° percentile in sco26, 90° in con26, 80° in live26:
fortuna, non merito). Oracolo e disgrazia dicono che chi entra conta — da +$4.122 a −$5.075
nello stesso semestre — ma **l'informazione per scegliere non c'è**: |pred| sopra soglia è
correlata col guadagno **−0,015** (sco26) e **−0,013** (con26), e il quintile più convinto è
il peggiore in sco26 (−$290). Dare il posto al più convinto peggiora in 3 periodi su 4.

## 3. Quanti posti (anti-abbaglio: si muove regolare, ma a segni opposti)

`posti_numero_posti.csv`, capitale fermo a $10.000 ($10.000/n per posto):

| posti | 1sem25 | 2sem25 | **sco26** | **con26** | live26 |
|---|---|---|---|---|---|
| 6 | +1.060 | +639 | −1.016 | +483 | +439 |
| 8 | +842 | −19 | −798 | +433 | +347 |
| **10 (oggi)** | **+720** | **+201** | **−583** | **+431** | **+386** |
| 12 | +690 | +146 | −458 | +313 | +269 |
| 15 | +717 | +162 | −300 | +236 | +239 |
| 20 | +781 | +200 | −209 | +44 | +77 |

Più posti = meno perdita nella scoperta **e** meno guadagno nella conferma, in modo monotono:
è diversificazione che scala un vantaggio ~zero, non un miglioramento. Tenere $1.000 fissi e
alzare i posti è peggio: nasconde la leva (picco di capitale $19.113 con 20 posti contro
$9.717 oggi — non sono più $10.000 di conto).

## 4. Taglia e tetto per settore: bocciati

- **Taglia** (`posti_taglie.csv`): «più soldi ai convinti» (1,5×/0,75×) fa +449 in con26 ma
  −868 in sco26 e porta il picco a $14.339 (leva mascherata); 2×/0,5× → $19.559 e −1.057 in
  sco26. «Meno soldi ai nervosi» (∝ 1/ampiezza): −795 / +355, picco $16.135. Tutte peggiorano
  la scoperta, nessuna migliora la conferma oltre il rumore.
- **Tetto per settore** (`posti_tetto_settore.csv`): max 1 per settore fa meglio in 3 periodi
  su 4 (+398 in totale) ma col 31% di operazioni in meno, e **perde nella conferma** (+223
  contro +431) e nella finestra live (−109 appaiato). Tetto 2, 3, 4 sono peggio di oggi in
  sco26: non monotono → fortuna, non effetto.

## 5. L'unico appiglio vero (e perché non basta)

Sulla popolazione completa dei segnali, quelli **accompagnati** (≥2 segnali dello stesso
settore, stesso giro, stessa direzione) battono i **solitari** in **4 periodi su 4**: medio
+0,174 / +0,069 / +0,103 / +0,226 contro +0,109 / +0,030 / −0,119 / −0,001. È il mio «branco
prima». Ma mese per mese regge 14 volte su 23, e in coda rende poco: +$305 sui 4 periodi
contro oggi, che diventano **+$59** confrontandolo con la stessa meccanica a due tempi senza
la priorità (`posti_appaiato.csv`, `posti_branco_mensile.csv`). Usarlo come filtro («solo
accompagnati», −45% di operazioni) fa +$258 in sco26 (t=2,6) ma azzera la finestra live:
**+$9,6 contro +$386** (t=−1,8). Nel confronto appaiato giorno per giorno **nessuna variante
supera |t| = 1,3 in un periodo di conferma** e tutte vincono in 43–56% dei giorni: monetina.

## 6. La proposta: **non toccare la coda né i 10 posti**

La modifica che propongo è nessuna modifica — non per pigrizia, ma perché è l'unica cosa che
regge su quattro periodi. Ogni regola provata (convinzione, nervosismo, branco, tetti di
settore, taglie variabili, 6/8/12/15/20 posti) o resta dentro la banda del caso, o cambia
segno fra scoperta e conferma, o perde proprio nella finestra del conto vero.

Se si volesse comunque togliere il pregiudizio alfabetico, l'unica candidata è **gratis e di
una riga**: `for j in ((i + giro) % 77 for i in range(77))` — il giro parte ogni volta da un
titolo diverso, chiusure e aperture restano intrecciate come oggi. L'ho misurata:

| | 1sem25 | 2sem25 | **sco26** | **con26** | live26 | quota primi 26 / ultimi 51 |
|---|---|---|---|---|---|---|
| oggi | +720 | +201 | **−583** | **+431** | +386 | 85,0% / 73,1% (scarto 11,3) |
| rotazione | +729 | +192 | **−720** | **+388** | +398 | 77,5% / 76,6% (scarto 9,9) |
| differenza | +9 | −9 | **−137** | **−43** | +12 | accesso pari per tutti |

Scoperta −$137, conferma −$43, finestra live +$12, somma dei 4 periodi −$180: tutti i t fra
−0,81 e +0,13, giorni migliori fra 42% e 55% → rumore, non un peggioramento vero.
**Operazioni: le stesse** (7.616 contro 7.626 in scoperta, 4.825 contro 4.815 in conferma:
0,1%). Oscillazione giornaliera identica (39,1 → 38,6). Compra solo questo: accesso pari ai
posti per tutti i 77 titoli, così il conto non dipende più da quali nomi stanno in cima
all'alfabeto. **Ma il backtest non la promuove** (regola del progetto: niente deploy senza
backtest che lo giustifichi): costa zero e non rende niente. Io la lascerei dov'è.

**Rischi e cose non provate.** (1) Il «non ci costa niente» vale **oggi**: nel 2025, quando
il modello aveva un vantaggio, la coda lasciava sul tavolo +$1.718 a semestre. Se l'edge
torna, il tetto dei 10 posti torna a costare e questa analisi va rifatta. (2) La fortuna
dell'alfabeto nella finestra live (80°–90° percentile) non è un merito e non c'è motivo che
continui. (3) L'unica traccia con un meccanismo che regge in 4 periodi su 4 è il **branco di
settore concorde**: va provata come filtro, su più storia, dall'agente della confidenza.
(4) Non ho provato a scalzare una posizione aperta per far entrare un segnale più convinto:
violerebbe la tenuta 30 min approvata e, visto che |pred| non predice nulla, sarebbe rumore.
