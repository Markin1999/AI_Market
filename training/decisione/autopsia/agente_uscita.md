# Agente uscita — conviene cambiare l'uscita di `formule_atr`?

**No. I 30 minuti fissi, uscita a tempo, nessuno stop, vanno bene così.**
E la cosa più importante: il «come se ci fosse uno stop a −$6» che oggi sembra aggiungere
+$161 al conto vero **non va trasformato in una regola**. È un'illusione di esecuzione,
cugina dell'illusione d'entrata già pagata a caro prezzo.

Tutto rigiocato col simulatore in `uscita.py` (copia adattata di
`confronto_feed/confronto.py`, che non è stato toccato): riproduce la base al 100%
— 12.441 operazioni, −$153,10, stessi trade e stesso pnl. I 10 posti sono dentro il conto,
quindi un'uscita più corta fa davvero entrare più operazioni. Scoperta = gen–giu 2026
(simulato), conferma = lug–ott (simulato + conto vero).

    python training/decisione/autopsia/uscita.py      # tutte le tabelle, 62 s

---

## 1. La fotografia: dove stanno i soldi

MAE (massimo rosso toccato) e MFE (massimo verde lasciato sul tavolo) sono **identici e
opposti a ogni durata**: 15 min +1,57/−1,61 $ · **30 min +2,24/−2,29 $** · 45 min
+2,78/−2,81 $ · 60 min +3,36/−3,41 $ · 180 min +6,25/−6,37 $. Il percorso del prezzo
durante la tenuta non contiene informazione: è una moneta.

Ci portiamo a casa il 44–47% (mediana) del nostro massimo verde e il 52% delle operazioni
chiude sotto metà del proprio massimo. Sembra "usciamo troppo tardi", ma è solo ciò che fa
un prezzo senza tendenza: il massimo di un percorso casuale sta sempre sopra il punto
d'arrivo — e, specchiato, vale identico per il rosso. Il conto invece è tutto in una
minoranza di operazioni che affondano:

| massimo rosso toccato | n | pnl | medio | chiudono in verde |
|---|---|---|---|---|
| sotto −10 $ | 344 | −3.278 $ | −9,53 $ | 5% |
| −10 / −6 $ | 768 | −3.491 $ | −4,55 $ | 10% |
| −6 / −3 $ | 2.377 | −4.724 $ | −1,99 $ | 15% |
| −3 / −1,5 $ | 3.528 | −1.301 $ | −0,37 $ | 29% |
| −1,5 / 0 $ | 9.287 | **+13.111 $** | +1,41 $ | 73% |

Il 7% che tocca −$6 perde $5.365 e recupera sopra zero solo nell'8% dei casi. Qui lo stop
sembra la mossa ovvia. Non lo è.

## 2. Lo scarto di esecuzione — il numero che decide tutto

**Sul conto vero** (3.518 operazioni col contatore attivo, dal 06/08):

| conteggio | risultato |
|---|---|
| senza stop | +532,87 $ |
| «come se stop −$6», rilevato col controllo ogni 60 s, riempito esatto a −$6 | +694,31 $ (**+161,44 $**) |
| stesso stop rilevato sui **minimi delle candele** (quello che un ordine stop vede) | +446,98 $ contro +470,79 $ → **−23,81 $** |

Le 223 operazioni fermate danno **0,72 $ di vantaggio a testa**. Questo è tutto il margine:
se il riempimento è peggiore del livello di più di 72 centesimi, il vantaggio è zero.
**Un minuto di corsa su quelle posizioni vale 1,74 $** (mediana; 2,07 $ di media), misurato
come escursione della posizione in 30 min diviso radice di 30. Il margine è meno della
metà di un singolo controllo a 60 secondi.

E c'è di più: il vantaggio esiste *perché* il controllo a 60 s **salta** gli affondi brevi.
61 operazioni vere toccano −$6 secondo le candele ma non secondo il controllo a 60 s — e
recuperano nel 23% dei casi, mentre quelle viste da entrambi recuperano nel 4%. Il
campionamento grossolano fa da filtro gratuito. Un ordine stop vero le vedrebbe tutte.

Sul simulatore, stop e riempimento messi alla prova (totali 2026, base −153 $):

| stop | esatto | −1¢ | −2¢ | −5¢ | un minuto di corsa | estremo candela |
|---|---|---|---|---|---|---|
| −3 $ | +1.166 $ | +908 $ | +650 $ | −124 $ | **−3.217 $** | −7.283 $ |
| −6 $ | +134 $ | +44 $ | −46 $ | −317 $ | **−2.104 $** | −3.636 $ |
| −10 $ | −256 $ | −289 $ | −322 $ | −420 $ | **−1.242 $** | −1.709 $ |

Cinque centesimi per azione bastano a cancellare tutto — e la quantità mediana è 6 azioni,
quindi 5¢ sono solo 0,30 $ di P/L.

Il «+1.000 $ con t 2,0» di cui si parlava nasce dal riconteggio per singola operazione coi
minimi di candela. Rifatto qui vale **+121 $ con t = 0,67**; con l'effetto posti dentro
+287 $; con riempimento realistico **−1.951 $**; con lo stop al giro **−174 $**.

## 3. Cosa ho provato

| regola | scoperta gen–giu | conferma lug–ott | verdetto |
|---|---|---|---|
| **oggi: 30 min a tempo** | −584 $ (t −1,62) | **+431 $** (t +1,57) | riferimento |
| tenuta 15 min | −402 $ | +65 $ | peggio |
| tenuta 45 min | +289 $ | +369 $ | tentatore → bocciato, §4 |
| tenuta 60 / 90 / 120 / 180 min | +203 / −45 / −39 / +104 $ | +71 / +143 / −58 / +494 $ | segni a caso |
| tenuta legata all'ATR (6 varianti) | da −687 a +153 $ | da −133 a +585 $ | si contraddicono |
| stop al giro, −$1…−$20 (11 livelli) | 9 su 11 peggio | **10 su 11 peggio** (fino a −133 $) | bocciato |
| stop al giro, 0,5–2,0 × ATR | 2 su 4 peggio | **4 su 4 peggio** (−44…−93 $) | bocciato |
| obiettivo al giro, +$1…+$15 (9 livelli) | 8 su 9 peggio | **9 su 9 peggio** (−38…−245 $) | bocciato |
| stop coi minimi di candela, fill esatto | fino a **+1.515 $** | fino a **+1.270 $** | illusione, §2 |

Lo **«stop al giro»** è la versione onesta dello stop: controllato solo al giro, al prezzo
che il motore usa già per le uscite a tempo. Nessuna ipotesi di riempimento, perché è un
prezzo che si ottiene davvero. Con la tenuta di 30 min c'è un solo controllo possibile, a
metà strada: *"se a 15 minuti sei sotto −X$, chiudi"*.

Peggiora la conferma a **14 livelli su 15**. Gli stop stretti (−$1…−$8) peggiorano entrambi
i periodi, fino a −133 $. Quelli molto larghi (−$10…−$20) migliorano la scoperta di 10–29 $,
ma scattano sullo 0,2–1,7% delle operazioni: muovono il conto di meno di 30 $ in sei mesi,
non sono un effetto, sono arrotondamento. L'unico caso migliore in entrambi (−$20: +10 $ e
+5 $) tocca 25 operazioni in tutto il 2026. La curva è liscia e torna verso la base man
mano che lo stop si allarga: nessun livello fortunato, nessun abbaglio — e nessun guadagno.
Stessa storia per l'obiettivo di guadagno, peggio in conferma a tutti e 9 i livelli.

## 4. Controllo anti-abbaglio sul candidato migliore (45 min)

Era l'unico con segno positivo nei due periodi. Confronto conto-contro-conto giorno per
giorno (l'unità giusta: i posti cambiano chi entra):

| | giorni | differenza 45 − 30 | t | giorni in cui 45 vince |
|---|---|---|---|---|
| scoperta gen–giu | 122 | **+872 $** | **+2,75** | 60% |
| conferma lug–ott | 75 | **−61 $** | **−0,23** | 47% |

Tutti e 6 i mesi di scoperta positivi, poi 1 su 4 in conferma (lug +177, ago −133, set −69,
ott −36). E la differenza è concentrata: su +811 $ totali i 3 titoli migliori (APD, CCI, GS)
ne fanno +447 $. È il ritratto esatto di un t ≈ 2 che svanisce fuori campione.

**Quanto rumore c'è:** una sigma sul totale di periodo è ±362 $ (gen–giu) e ±274 $ (lug–ott).
Il conto base non è distinguibile da zero in nessuno dei due periodi, e con **segno opposto**
(t −1,62 e +1,57). Qualunque variante che muova il totale di meno di ~400 $ è
indistinguibile dal caso — e nessuna variante onesta lo muove di più.

## 5. La proposta

**Nessuna modifica: uscita a tempo a 30 minuti, senza stop e senza obiettivo.**

Operazioni che cambierebbero esito: **zero**. Il periodo di conferma resta quello già a
libro: **+431 $ simulato, +471 $ sul conto vero** (lug–ott, 3.863 operazioni). È la regola
più semplice che regge, ed è l'unica che non chiede di credere a un prezzo di riempimento
che non si ottiene. Per confronto, le due alternative più tentatrici: lo stop al giro −$6
cambierebbe il 5,8% delle operazioni (≈720 su 12.441) e porterebbe la conferma da +431 $ a
+307 $; la tenuta a 45 min cambierebbe tutte, con 2.010 operazioni in meno nel 2026, e
porterebbe la conferma da +431 $ a +369 $.

Due cose da portarsi via:

1. **Il contatore «come se stop −$6» va letto come illusorio.** Oggi mostra +161 $ su
   `formule_atr` e +289 $ su `settori` e invita a una regola che perde. La sua riga in
   `conti.py` (`STOP_LOSS_DOLLARI`) è già marcata "solo informativa": va trattata così,
   non come un guadagno mancato.
2. **L'uscita non è la leva.** Il problema di `formule_atr` non è quando esce, è che il
   vantaggio per operazione (+0,09 $ in lug–ott, −0,08 $ in gen–giu) è troppo piccolo per
   sopravvivere a qualunque costo di esecuzione. La leva sta a monte: quali operazioni
   aprire, non quando chiuderle.

**Rischi se si mettesse comunque uno stop:** 1,74 $ di costo reale per operazione fermata
contro 0,72 $ di margine teorico (≈ −220 $ a trimestre); le uscite anticipate liberano
posti e fanno entrare operazioni in più mai validate; e un conto con stop non è più
confrontabile con gli altri conti virtuali in gara.

## Tabelle di appoggio

In `data/processed/autopsia/`, prefisso `uscita_`: `durata.csv`, `tenuta_atr.csv`,
`stop_fill_esatto.csv`, `stop_fill_realistico.csv`, `stop_larghi.csv`,
`scarto_esecuzione.csv`, `stop_al_giro.csv`, `giro_stop_x_tenuta.csv`,
`obiettivo_al_giro.csv`, `giornaliero_30_vs_45.csv`, `mensile_30_vs_45.csv`.
Registro completo in `logs/autopsia_uscita.log`.
