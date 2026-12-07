# Autopsia `formule_atr` — AGENTE VITTORIE: dove il conto vince, e la regola da tenere

**In una frase.** Il conto guadagna quasi solo quando apre su un titolo che sta *in cima*
alla sua escursione recente (stocastico ≥ 0,80, la classica zona di ipercomprato): lì il
modello dice quasi sempre "vendi" e ha ragione; in tutte le altre fasce il conto perde o
galleggia. La regola proposta è una sola riga: **apri solo se `stoch_k ≥ 0,80`**.

Metodo: scoperta su gen–giu 2026 (`simulato`), conferma su lug–ott 2026 (`simulato` e,
separata, le operazioni VERE `live`), più un controllo extra su lug–dic 2025 (validazione
IEX, mai usata per allenare). Dollari lordi, nessuna commissione. L'effetto sul CONTO è
misurato rigiocando il simulatore validato (`confronto.simula`: riprodotte 12.441 op /
−153,10 $ sul 2026, identico alla base dati), quindi i posti che si liberano rientrano.

## 1. Dove vince — le fasce dello stocastico

Media per operazione, stesse regole del conto vero:

| fascia `stoch_k` | scoperta gen–giu | conferma lug–ott (sim) | conferma LIVE (vere) | quota vendite |
|---|---|---|---|---|
| 0,0–0,2 | −0,045 $ (n 1.482) | −0,070 $ (n 886) | −0,200 $ (n 709) | 14 % |
| 0,2–0,4 | **−0,198 $** (n 1.691) | +0,147 $ (n 1.028) | +0,216 $ (n 828) | 45 % |
| 0,4–0,6 | −0,156 $ (n 1.766) | −0,010 $ (n 1.076) | −0,028 $ (n 856) | 54 % |
| 0,6–0,8 | −0,136 $ (n 1.452) | +0,034 $ (n 938) | +0,007 $ (n 744) | 64 % |
| **0,8–1,0 (ipercomprato)** | **+0,235 $** (n 1.235) | **+0,362 $** (n 887) | **+0,642 $** (n 721) | **93 %** |

È l'unica fascia positiva in tutti e tre i periodi, ed è anche la più ricca: +0,24 → +0,64 $
per operazione contro i +0,14 $ del conto intero. Le formule parenti (`rsi`, `pos_bb`,
`aroon_osc`, `dist_ema20`) raccontano la stessa storia con numeri più deboli; le altre non
danno niente di stabile.

## 2. Perché — il meccanismo

- `stoch_k` = dove sta il prezzo dentro l'escursione recente (0 = sul minimo, 1 = sul massimo).
  Sopra 0,80 è la soglia di ipercomprato dell'oscillatore stocastico classico: il titolo è
  appena corso in alto.
- In quella condizione il modello emette quasi solo vendite (93 %, previsione media −0,38):
  la cosa che ha davvero imparato è **il rientro dopo una corsa**. Fuori da lì è rumore.
- **Non è il vento di un mercato che scende.** Tolta la media delle operazioni dello stesso
  giorno, le vendite "alte" battono le "basse" di +0,52 $/op in scoperta, +0,31 $ in conferma,
  +0,53 $ sulle operazioni vere. Il vento muove tutte le vendite insieme: questo no.

## 3. La regola proposta (una sola)

> **Apri la posizione solo se, sulla candela di segnale, `stoch_k ≥ 0,80`. Altrimenti salta
> il segnale.** Niente altro cambia: stessa soglia 0,2845, stessi 1.000 $, 10 posti, 30 minuti,
> nessuno stop. Costa niente: `stoch_k` è già una delle 35 formule in ingresso al modello.

## 4. I numeri a livello di CONTO

| | operazioni | guadagno | per op. | vinte | mesi positivi |
|---|---|---|---|---|---|
| **scoperta gen–giu** base | 7.626 | **−583,97 $** | −0,077 $ | 49,3 % | 1/6 |
| **scoperta gen–giu** con la regola | 1.565 | **+344,62 $** | +0,220 $ | 51,2 % | 4/6 |
| **conferma lug–ott (sim)** base | 4.815 | +430,87 $ | +0,090 $ | 51,4 % | 3/4 |
| **conferma lug–ott (sim)** con la regola | 1.095 | **+352,74 $** | +0,322 $ | 53,4 % | 2/4 |
| **conferma LIVE (vere)** base | 3.863 | +470,79 $ | +0,122 $ | 52,1 % | 2/4 |
| **conferma LIVE (vere)** con la regola | 721 | **+462,79 $** | +0,642 $ | 57,7 % | 3/4 |

Tutto il 2026 simulato: **−153 $ → +697 $** su 10.000 $ (da −1,5 % a +7,0 %).
Da leggere con onestà: nel periodo di conferma la regola **non aggiunge dollari** (fa gli
stessi soldi con un quinto delle operazioni e un quinto del rischio); i dollari in più li
porta tutti dal semestre in cui il conto perdeva.

**Quante operazioni restano:** 20,5 % in scoperta (1.565 su 7.626), 22,7 % in conferma
simulata (1.095 su 4.815), 18,7 % sulle vere (721 su 3.863) — ~13 operazioni al giorno
contro ~63, quantità ancora abbondante. Il conto userebbe però in media **1,2 posizioni su
10** invece di 5,5.

## 5. Controlli anti-abbaglio

| controllo | esito |
|---|---|
| soglie vicine (conto, scoperta / conferma sim) | 0,70 +253/+98 · 0,725 +284/+265 · 0,75 +283/+323 · 0,775 +375/+317 · **0,80 +345/+353** · 0,825 +374/+311 · 0,85 +291/+305 · 0,90 +135/+277 — **tutte positive in entrambi**, nessun picco isolato |
| vive su 2–3 titoli? | no: 45/77 titoli positivi in scoperta, 52/77 in conferma; togliendo i 3 migliori resta +167 $ e +236 $ |
| vive su 2–3 giorni? | no: 68/122 e 45/75 giorni positivi; togliendo i 3 giorni migliori resta +152 $ e +204 $ |
| è solo "vendi sempre"? | no: *solo vendite* fa −540 $ in scoperta (+427 in conferma = vento puro); *vendite con stoch < 0,80* fa **−943 $** in scoperta. Il lavoro lo fa lo stocastico, non il lato |
| aggiungere "solo vendite" migliora? | quasi niente (+354/+359 contro +345/+353): regola più complicata, nessun guadagno → scartata |
| è un travestimento dell'ora o della volatilità? | no: la quota di segnali con stoch ≥ 0,80 è 12–23 % a ogni ora, ATR e volume relativo nella fetta sono uguali al resto |
| versione simmetrica classica (≥0,80 **o** ≤0,20) | peggiore: +330/+150, e il lato ipervenduto è negativo in tutti i periodi |
| "capitale doppio sulla fetta" invece del filtro | peggiore: lascia il semestre in perdita (−267 $ in scoperta) e raddoppia l'esposizione → scartata |
| rischio per operazione | invariato: rosso massimo medio −1,83 $ nella fetta contro −2,03 $ fuori |

## 6. Il controllo che fa male — lug–dic 2025

Rigiocato il conto sulla validazione IEX (lug–dic 2025, periodo mai usato per allenare):
base +201 $ su 11.624 op (+0,017 $/op), con la regola **+62 $ su 3.151 op (+0,020 $/op)**.
Cioè: nel 2025 la regola **non guadagna**, pareggia il conto base per operazione, e quel
+62 $ sparisce togliendo i 3 giorni migliori (−108 $). Il segno del meccanismo resta giusto
anche lì (vendite alte +0,10 $ di alpha di giornata contro −0,05 $ delle basse), ma la
grandezza è 4 volte più piccola.

Conclusione onesta: **la regola toglie la parte del conto che perde, e questo lo fa in tutti
i periodi provati; che renda +0,3 $ per operazione come nel 2026 non è garantito.**

## 7. Rischi

1. **Il 2025 dice che l'effetto si assottiglia.** Aspettarsi +850 $/anno sarebbe un abbaglio;
   l'attesa prudente è "stessi soldi del conto attuale, con un quinto delle operazioni".
2. **Conto quasi vuoto**: 1,2 posizioni su 10. Alzare la taglia per riempirlo è una decisione
   separata, da validare a parte (non è dentro questa proposta).
3. **Concentrazione sul lato vendite** (93 %): un mercato in salita forte resta il nemico
   naturale, come si è visto nel 2025.
4. **Conferma live breve** (58 giorni, 721 operazioni) e applicata a posteriori: sul conto vero
   il filtro non può ricreare i posti che si liberano, quindi quel numero è un minimo.
5. Da validare col backtest onesto prima di qualunque deploy (regola del progetto sui conti
   nuovi), e su candele IEX, che sono quelle che il motore vede davvero.

## File di appoggio (`data/processed/autopsia/`)

`agente_vittorie_fasce_stoch.csv` (tabella §1) · `agente_vittorie_soglie.csv` (tutte le soglie
per i 4 periodi) · `agente_vittorie_varianti.csv` (le 7 varianti confrontate) ·
`agente_vittorie_mensile.csv` (mese per mese, base contro regola) ·
`agente_vittorie_titoli.csv` (titolo per titolo).
