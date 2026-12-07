"""
IL GIUDICE. Prende una regola da `regole/` e decide se tiene, con criteri scritti PRIMA
di vedere i numeri.

Perché i criteri sono fissi e in codice: con l'edge di `formule_atr` vicino a zero,
**togliere operazioni a caso migliora già il conto** (meno operazioni = meno perdita).
Quindi il metro di una regola che butta via segnali non è lo zero: sono **tagli casuali
della stessa dimensione**, rigiocati col simulatore validato al 99,8%. L'autopsia del
16/10 ha provato 170 regole e le 10 migliori in scoperta erano 0 su 10 in conferma: senza
questo metro si fabbricano scoperte false in serie.

Cosa fa, per ogni regola:
  1. conto base, senza filtro
  2. conto con la regola
  3. N tagli casuali della stessa dimensione  → percentile e p della regola
  4. differenza appaiata giorno per giorno contro il base, con la sua t
  5. verdetto nel quaderno (per sempre)

Con `--modello` giudica invece un PREDITTORE diverso: non una maschera che toglie
operazioni, ma un'altra `d["P"]`. Il metro cambia (griglie finte invece di tagli casuali),
il confronto si fa due volte (a pari selettività e a pari numero di operazioni) e il banco
dichiara la propria potenza — quanti giorni servirebbero per distinguere le due griglie.
Vedi la sezione DUE GRIGLIE in fondo.

    python training/decisione/evoluzione/banco.py --regola stoch_alto
    python training/decisione/evoluzione/banco.py --regola X --veloce   # 30 tagli, solo 2026
    python training/decisione/evoluzione/banco.py --modello models/iex/predittore_formule_atr_iex_15m_h2.pt
"""
import os
import sys
import time
import logging
import argparse
import importlib.util
from pathlib import Path

os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

QUI = Path(__file__).resolve().parent
ROOT = QUI.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "training" / "decisione" / "autopsia"))
sys.path.insert(0, str(ROOT / "training" / "decisione" / "settori_schema"))
sys.path.insert(0, str(ROOT / "training" / "decisione" / "confronto_feed"))

LOG = ROOT / "logs" / "evoluzione.log"
LOG.parent.mkdir(exist_ok=True)
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S",
                    handlers=[logging.StreamHandler(), logging.FileHandler(LOG)], force=True)
log = logging.getLogger("banco")

import numpy as np
import pandas as pd

import posti                      # il simulatore validato: NON si modifica
import quaderno
from matrici import Matrici

# --- i periodi --------------------------------------------------------------
# sco26/con26 sono gli stessi dell'autopsia (SCOPERTA/CONFERMA in posti.py), così i
# risultati sono confrontabili riga per riga con prova_stoch.json.
NUOVO_DA = pd.Timestamp("2026-10-16").date()      # dopo la fine dell'autopsia: mai usato
LIVE_DA = pd.Timestamp("2026-07-27").date()       # il conto vero è partito qui
PERIODI = {
    2025: [("1sem25", pd.Timestamp("2025-01-01").date(), pd.Timestamp("2025-06-30").date()),
           ("2sem25", pd.Timestamp("2025-07-01").date(), pd.Timestamp("2025-12-31").date())],
    2026: [("sco26", pd.Timestamp("2026-01-01").date(), pd.Timestamp("2026-06-30").date()),
           ("con26", pd.Timestamp("2026-07-01").date(), pd.Timestamp("2026-10-15").date()),
           ("nuovo", NUOVO_DA, pd.Timestamp("2099-12-31").date()),
           ("live26", LIVE_DA, pd.Timestamp("2099-12-31").date())]}
DECIDONO = ("sco26", "con26")      # l'unico anno onesto: il 2026 mai visto dal modello

# --- i criteri, scritti prima di guardare i numeri --------------------------
MIN_OP_2026 = 500        # sotto, qualunque numero sembra spettacolare → non misurabile
PERC_MIN = 95.0          # percentile minimo contro i tagli casuali, in sco26 E con26
T_MIN = 2.0              # t della differenza appaiata nella finestra live
MIN_OP_NUOVO = 200       # sotto, `nuovo` è troppo corto per dire qualcosa
RIPETIZIONI = 150


# ---------------------------------------------------------------------------
# la regola
# ---------------------------------------------------------------------------

def carica_regola(nome):
    f = QUI / "regole" / f"{nome}.py"
    if not f.exists():
        disponibili = sorted(p.stem for p in (QUI / "regole").glob("*.py")
                             if not p.stem.startswith("__"))
        raise SystemExit(f"regola '{nome}' inesistente. Disponibili: {', '.join(disponibili)}")
    spec = importlib.util.spec_from_file_location(f"regola_{nome}", f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for attr in ("NOME", "IPOTESI", "tiene"):
        if not hasattr(mod, attr):
            raise SystemExit(f"regole/{nome}.py: manca '{attr}' (vedi il contratto nel README)")
    return mod


def maschere(d, m, regola):
    """Le celle che sono un segnale, e quelle che la regola tiene."""
    pred = m.previsione
    segnale = np.isfinite(pred) & (np.abs(pred) >= d["soglia"])
    tiene = regola.tiene(d, m)
    tiene = np.asarray(tiene)
    atteso = (len(m.idx), len(d["tickers"]))
    if tiene.shape != atteso:
        raise SystemExit(f"tiene() ha restituito {tiene.shape}, serve {atteso} (giri × titoli)")
    if tiene.dtype != bool:                                # NaN = non so = non apro
        tiene = np.nan_to_num(tiene.astype(float), nan=0.0) > 0.5
    return segnale, tiene


# ---------------------------------------------------------------------------
# i conti
# ---------------------------------------------------------------------------

def per_periodo(t, d, anno):
    """Per ogni periodo dell'anno: guadagno, operazioni, al giorno, medio, % vinte.

    Si taglia su `giorno` (quando l'operazione si CHIUDE), come prova_stoch.py: così i
    numeri sono confrontabili con prova_stoch.json al centesimo.
    """
    out = {}
    g = pd.to_datetime(t["giorno"]).dt.date if not t.empty else pd.Series([], dtype=object)
    for nome, da, al in PERIODI[anno]:
        gg = len([x for x in d["giorni_borsa"] if da <= x <= al]) or 1
        s = t[(g >= da) & (g <= al)] if not t.empty else t
        out[nome] = {
            "pnl": round(float(s["pnl"].sum()), 2) if len(s) else 0.0,
            "op": int(len(s)),
            "al_giorno": round(len(s) / gg, 1),
            "medio": round(float(s["pnl"].mean()), 4) if len(s) else 0.0,
            "vinte_pct": round(float((s["pnl"] > 0).mean() * 100), 1) if len(s) else 0.0,
            "giorni": gg,
        }
    return out


def appaiato(base, regola, d, da, al):
    """La differenza giorno per giorno e la sua t: il confronto appaiato.

    Perché appaiato e non due conti separati: base e regola condividono quasi tutte le
    operazioni, quindi la differenza porta solo il rumore delle operazioni bloccate. Due
    conti indipendenti avrebbero una deviazione standard √2 volte quella di uno solo, e
    servirebbero ANNI per vedere lo stesso vantaggio che qui si vede in mesi.
    """
    giorni = [x for x in d["giorni_borsa"] if da <= x <= al]
    if not giorni:
        return {"diff": 0.0, "t": 0.0, "giorni": 0, "giorni_meglio_pct": 0.0}
    def serie(t):
        if t.empty:
            return pd.Series(0.0, index=giorni)
        g = pd.to_datetime(t["giorno"]).dt.date
        return t.assign(g=g).groupby("g")["pnl"].sum().reindex(giorni).fillna(0.0)
    diff = (serie(regola) - serie(base)).astype(float)
    se = diff.std(ddof=1) / np.sqrt(len(diff)) if len(diff) > 1 else 0.0
    return {"diff": round(float(diff.sum()), 2),
            "t": round(float(diff.mean() / se), 2) if se else 0.0,
            "giorni": len(diff),
            "giorni_meglio_pct": round(float((diff > 0).mean() * 100), 1)}


def tagli_casuali(d, segnale, k, ripetizioni, anno, seme=12):
    """Blocca ALTRETTANTI segnali, scelti a sorte, `ripetizioni` volte. Il metro vero."""
    righe_s, col_s = np.nonzero(segnale)
    rng = np.random.default_rng(seme)
    forma = segnale.shape
    fuori = []
    t0 = time.time()
    for i in range(ripetizioni):
        scelte = rng.choice(len(righe_s), size=k, replace=False)
        sc = np.ones(forma, dtype=np.float32)
        sc[righe_s[scelte], col_s[scelte]] = 0.0
        t = posti.simula_posti(d, scala=sc, taglia_min=1.0)
        fuori.append({nome: v["pnl"] for nome, v in per_periodo(t, d, anno).items()})
        if (i + 1) % 25 == 0:
            log.info(f"    ...{i + 1}/{ripetizioni} tagli casuali ({time.time() - t0:.0f}s)")
    return pd.DataFrame(fuori)


# ---------------------------------------------------------------------------
# il giudizio
# ---------------------------------------------------------------------------

GRIGLIA_PRODUZIONE = "formule_atr"      # il modello che costruisce `d["P"]` in posti.costruisci
NOMI_GRIGLIA = {"predittore_formule_atr_15m_h2": "formule_atr",
                "predittore_gbm_15m_h2": "gbm_fisso",
                "predittore_gbm_barriera_15m_h2": "gbm_barriera"}


def nome_griglia(sopra=None):
    """L'etichetta della griglia su cui una misura è stata fatta, per il quaderno.

    Serve perché un verdetto senza questa riga non si può rileggere: le 184 voci scritte
    prima della tornata dic26b sono TUTTE misurate sui segnali di `formule_atr`, e un
    filtro che lì è stato bocciato non è detto che lo sia sulla griglia del GBM — i due
    cervelli condividono solo il 31% delle operazioni (misurato il 07/12/2026).
    """
    if sopra is None:
        return GRIGLIA_PRODUZIONE
    if str(sopra).startswith(posti.PREFISSO_FORMULA):      # una vista senza modello
        nome = str(sopra)[len(posti.PREFISSO_FORMULA):]
        return posti.FORMULE_VISTA.get(nome, {}).get("etichetta", f"vista_{nome}")
    stem = Path(sopra).stem
    return NOMI_GRIGLIA.get(stem, stem)


def griglia_di_base(d, anno, sopra=None, soglia=None):
    """La griglia su cui il filtro viene giudicato.

    Senza `sopra` ritorna **lo stesso oggetto** `d`, non una copia: così il percorso che
    c'era prima non cambia di un bit, e `--regola X` dà lo stesso risultato di sempre.

    Con `sopra` si ricalcola solo `P` (come fa il banco a due griglie) e si sostituisce la
    soglia: serve perché un filtro per `gbm_fisso` va giudicato sui **segnali del GBM**, e
    `m.previsione` dentro le regole deve essere quella del GBM — altrimenti la regola
    vedrebbe la convinzione di un modello e taglierebbe le operazioni di un altro.
    Prezzi, `ultima`, `apre`, `righe_giro` e `giorni_borsa` restano gli stessi oggetti:
    l'appaiamento coi numeri già nel quaderno è garantito per costruzione.
    """
    if sopra is None:
        return d
    P, ck = posti.previsioni(d, sopra, anno)
    s = float(ck["soglia_5"]) if soglia is None else float(soglia)
    log.info(f"  griglia di base: {nome_griglia(sopra)} · soglia {s:.4f}"
             + ("" if soglia is None else " (passata a mano)"))
    return {**d, "P": P, "soglia": s}


def giudica(regola, anni, ripetizioni, sopra=None, soglia_sopra=None):
    esiti, tenuta = {}, {}
    for anno in anni:
        log.info(f"  --- {anno} ---")
        d = griglia_di_base(posti.carica(anno), anno, sopra, soglia_sopra)
        m = Matrici(d, anno)
        segnale, tiene = maschere(d, m, regola)
        k = int((segnale & ~tiene).sum())
        n_seg = int(segnale.sum())
        tenuta[anno] = {"segnali": n_seg, "bloccati": k,
                        "tenuti_pct": round((n_seg - k) / n_seg * 100, 1) if n_seg else 0.0}
        log.info(f"  segnali {n_seg:,} · la regola ne blocca {k:,} "
                 f"({k / n_seg * 100:.1f}%) · ne tiene {n_seg - k:,}")
        if k == 0:
            log.info("  la regola non blocca niente: il conto è identico al base")

        base = posti.simula_posti(d)
        con = (posti.simula_posti(d, scala=np.where(tiene, 1.0, 0.0).astype(np.float32),
                                  taglia_min=1.0) if k else base.copy())
        p_base, p_reg = per_periodo(base, d, anno), per_periodo(con, d, anno)
        caso = (tagli_casuali(d, segnale, k, ripetizioni, anno) if k
                else pd.DataFrame({n: [p_base[n]["pnl"]] for n in p_base}))

        for nome, da, al in PERIODI[anno]:
            c = caso[nome]
            val = p_reg[nome]["pnl"]
            esiti[nome] = {
                "base_pnl": p_base[nome]["pnl"], "regola_pnl": val,
                "base_op": p_base[nome]["op"], "regola_op": p_reg[nome]["op"],
                "base_al_giorno": p_base[nome]["al_giorno"], "regola_al_giorno": p_reg[nome]["al_giorno"],
                "base_medio": p_base[nome]["medio"], "regola_medio": p_reg[nome]["medio"],
                "base_vinte_pct": p_base[nome]["vinte_pct"], "regola_vinte_pct": p_reg[nome]["vinte_pct"],
                "caso_mediana": round(float(c.median()), 2),
                "caso_5pct": round(float(c.quantile(.05)), 2),
                "caso_95pct": round(float(c.quantile(.95)), 2),
                "percentile": round(float((c < val).mean() * 100), 1),
                "p": round(float((c >= val).mean()), 3),
                "appaiato": appaiato(base, con, d, da, al),
            }
    return esiti, tenuta


def verdetto(esiti, tenuta):
    """I criteri, applicati meccanicamente. Nessun giudizio discrezionale qui."""
    op26 = esiti.get("sco26", {}).get("regola_op", 0) + esiti.get("con26", {}).get("regola_op", 0)
    motivi, passa = [], True

    if op26 < MIN_OP_2026:
        return "non_misurabile", [f"tiene solo {op26} operazioni nel 2026, sotto il minimo "
                                  f"di {MIN_OP_2026}: su così poche qualunque numero sembra buono"]
    for nome in DECIDONO:
        e = esiti.get(nome)
        if e is None:
            passa = False; motivi.append(f"{nome} non misurato"); continue
        if e["percentile"] < PERC_MIN:
            passa = False
            motivi.append(f"{nome}: {e['percentile']:.0f}° percentile contro i tagli casuali "
                          f"(serve ≥{PERC_MIN:.0f}°) — regola {e['regola_pnl']:+.0f}$ contro "
                          f"caso mediana {e['caso_mediana']:+.0f}$")
        else:
            motivi.append(f"{nome}: {e['percentile']:.0f}° percentile, p={e['p']:.3f} ✓")

    live = esiti.get("live26", {}).get("appaiato", {})
    if live.get("t", 0) < T_MIN:
        passa = False
        motivi.append(f"live26: t appaiata {live.get('t', 0):.2f} (serve ≥{T_MIN}) su "
                      f"{live.get('giorni', 0)} giorni")
    else:
        motivi.append(f"live26: t appaiata {live['t']:.2f} ✓")

    n = esiti.get("nuovo", {})
    if n.get("regola_op", 0) < MIN_OP_NUOVO:
        motivi.append(f"nuovo (dal 16/10): solo {n.get('regola_op', 0)} operazioni, "
                      f"troppo corto per dire qualcosa — non entra nel giudizio")
    else:
        motivi.append(f"nuovo (dal 16/10, mai usato per scegliere): {n['percentile']:.0f}° "
                      f"percentile, regola {n['regola_pnl']:+.0f}$ contro base {n['base_pnl']:+.0f}$")
    return ("promossa" if passa else "bocciata"), motivi


# ---------------------------------------------------------------------------
# il resoconto
# ---------------------------------------------------------------------------

def stampa(regola, esiti, tenuta, esito, motivi):
    log.info("")
    log.info("=" * 86)
    log.info(f"  REGOLA: {regola.NOME} — {regola.IPOTESI}")
    log.info("")
    log.info("  QUANTE OPERAZIONI, E QUANTO VALGONO (il bersaglio):")
    r = []
    for nome in ("sco26", "con26", "nuovo", "live26", "1sem25", "2sem25"):
        if nome not in esiti:
            continue
        e = esiti[nome]
        r.append({"periodo": nome,
                  "op/g oggi": e["base_al_giorno"], "op/g regola": e["regola_al_giorno"],
                  "$/op oggi": e["base_medio"], "$/op regola": e["regola_medio"],
                  "vinte% oggi": e["base_vinte_pct"], "vinte% regola": e["regola_vinte_pct"]})
    log.info("\n" + pd.DataFrame(r).to_string(index=False))
    log.info("")
    log.info("  CONTRO IL CASO (tagli casuali della stessa dimensione):")
    r = []
    for nome, e in esiti.items():
        r.append({"periodo": nome, "base $": e["base_pnl"], "regola $": e["regola_pnl"],
                  "caso mediana": e["caso_mediana"], "caso 5°": e["caso_5pct"],
                  "caso 95°": e["caso_95pct"], "percentile": e["percentile"], "p": e["p"],
                  "appaiata $": e["appaiato"]["diff"], "t": e["appaiato"]["t"]})
    log.info("\n" + pd.DataFrame(r).to_string(index=False))
    log.info("")
    log.info(f"  VERDETTO: {esito.upper()}")
    for mo in motivi:
        log.info(f"    · {mo}")
    log.info("=" * 86)


# ===========================================================================
# DUE GRIGLIE: un predittore diverso, non un filtro
# ===========================================================================
# Una regola è una maschera: toglie operazioni, e il suo metro sono i tagli casuali della
# stessa dimensione. Un predittore diverso non toglie niente: cambia `d["P"]`, cioè quali
# segnali esistono e quanto sono convinti. Serve un metro diverso, e due avvertenze che
# vanno ripetute ogni volta perché cambiano la lettura dei numeri:
#
# 1. I 10 POSTI CONTENDONO. Quando `apri` ritorna False il posto non si consuma: con una
#    griglia diversa cambia anche CHI vince il posto, non solo quali segnali partono.
#    Parte della differenza misurata è riassegnazione di posti, non qualità di previsione.
# 2. DUE MODELLI SI CONFRONTANO A PARI SELETTIVITÀ, NON A PARI SOGLIA. `soglia_5` vale
#    0,2845 sul modello SIP e 0,0533 su quello IEX: sono unità di ATR della distribuzione
#    di QUEL modello e non sono confrontabili. Per questo ogni confronto si fa due volte:
#    a pari selettività (ciascuno la sua soglia_5) e a pari numero di operazioni (la
#    soglia del nuovo ricalibrata sul conteggio del vecchio), che separa "sceglie meglio"
#    da "sceglie meno".

AVVERTENZE_GRIGLIA = (
    "i 10 posti CONTENDONO: quando apri() ritorna False il posto non si consuma, quindi "
    "una griglia diversa cambia anche CHI vince il posto — parte della differenza è "
    "riassegnazione di posti, non qualità di previsione",
    "due modelli si confrontano A PARI SELETTIVITÀ, NON A PARI SOGLIA: soglia_5 è in unità "
    "di ATR della distribuzione di quel modello (0,2845 SIP contro 0,0533 IEX) e non è "
    "confrontabile — per questo c'è anche il confronto a pari numero di operazioni",
)
INIZIO_ESAME = min(da for _, da, _ in PERIODI[2026])      # 2026-01-01: da qui il 2026 decide


def segnali_griglia(d, P, soglia, anno):
    """Le celle (giro × titolo) che sono un segnale per la griglia `P` con quella soglia.

    Passa dalla `Matrici` validata — con `d["P"]` sostituita — invece di rifare il conto a
    mano: così la semantica resta quella inchiodata dal collaudo (previsione letta
    attraverso `ultima`, solo nei giri in cui il motore può aprire).
    """
    pred = Matrici({**d, "P": P}, anno).previsione
    return np.isfinite(pred) & (np.abs(pred) >= soglia), pred


def conto_griglia(d, P, soglia):
    """Il conto rigiocato con un'altra griglia di previsioni.

    `simula_posti` è già indifferente alla griglia: legge `d` come dizionario e non scrive
    mai dentro, quindi basta passargliene una copia superficiale con `P` e `soglia`
    sostituite — prezzi, `ultima`, `apre` e `giorni_borsa` restano gli STESSI oggetti.
    """
    return posti.simula_posti({**d, "P": P, "soglia": float(soglia)})


def sovrapposizione(t_vecchio, t_nuovo):
    """Quante operazioni hanno in comune le due griglie, e se vanno nello stesso verso.

    Senza questo numero il confronto si legge male: una differenza di $100 fra due griglie
    che condividono il 95% delle operazioni e fra due che non ne condividono nessuna sono
    due cose diverse, e la seconda non è un confronto appaiato in nessun senso utile.
    """
    chiave = ["ticker", "ts_entrata"]
    if t_vecchio.empty or t_nuovo.empty:
        return {"comuni": 0, "pct_vecchio": 0.0, "pct_nuovo": 0.0, "concordi_pct": 0.0}
    com = t_vecchio[chiave + ["dir"]].merge(t_nuovo[chiave + ["dir"]], on=chiave,
                                            suffixes=("_v", "_n"))
    return {"comuni": int(len(com)),
            "pct_vecchio": round(len(com) / len(t_vecchio) * 100, 1),
            "pct_nuovo": round(len(com) / len(t_nuovo) * 100, 1),
            "concordi_pct": round(float((com["dir_v"] == com["dir_n"]).mean() * 100), 1) if len(com) else 0.0}


def potenza(a):
    """Quanti giorni servirebbero perché la differenza MISURATA arrivi a |t| = 2.

    È il numero che rende leggibile tutto il resto, e va stampato sempre. Un filtro
    condivide col conto base quasi tutte le operazioni, quindi la differenza appaiata porta
    solo il rumore di quelle bloccate: 77 giorni bastano. Due griglie diverse no — le loro
    operazioni sono quasi disgiunte (~9% in comune fra il modello IEX e quello SIP) e la
    differenza si porta dentro quasi tutta la varianza dei DUE conti. Misurato dal pezzo 0
    sull'esame esteso al 04/12: +$2,31 al giorno con sd $71,25 su 233 giorni → t = +0,49,
    e per arrivare a |t| = 2 servirebbero ~3.800 giorni di borsa, ~15 anni.

    Senza questa riga si legge "+$361 contro −$177" e si conclude l'opposto di quello che i
    dati dicono.

    Non serve rifare i conti: la media giornaliera e la sua dispersione sono già dentro
    `appaiato`, e `n(|t|=2) = 4·n/t²` — si tengono media e dispersione misurate e si cambia
    solo quanti giorni gliene si danno.
    """
    n, t = int(a.get("giorni", 0)), float(a.get("t", 0.0))
    media = a["diff"] / n if n else 0.0
    sd = abs(media) * np.sqrt(n) / abs(t) if (t and n) else float("nan")
    servono = int(np.ceil(4 * n / t ** 2)) if t else None
    return {"media_giorno": round(media, 2), "sd_giorno": round(float(sd), 2) if sd == sd else None,
            "t": t, "giorni": n, "giorni_servono": servono,
            "anni_servono": round(servono / 252, 1) if servono else None}


def giorni_disponibili(info):
    """I giorni di borsa su cui il banco può misurare: quelli della griglia del 2026, che è
    la sola che decide (il 2025 è il periodo che il modello ha studiato)."""
    anni = info.get("anni", {})
    a = anni.get(2026, anni.get("2026")) or next(iter(anni.values()), {})
    return int(a.get("giorni_griglia", 0))


def calibra_soglia(d, P, op_obiettivo, anno, passi=14, tolleranza=0.005):
    """La soglia che fa fare al modello nuovo lo STESSO numero di operazioni del vecchio.

    Serve a separare due cose che a pari `soglia_5` restano mescolate: "sceglie meglio" e
    "sceglie meno". Con l'edge vicino a zero fare meno operazioni migliora il conto da
    solo — è la ragione per cui una regola si misura contro tagli casuali della stessa
    dimensione, e vale identica qui.

    Si cerca per bisezione sul quantile di |previsione| (monotòno: più alta la soglia, meno
    operazioni) e si conta sul conto rigiocato, non sui segnali: fra segnali e operazioni
    ci sono i 10 posti, e il rapporto fra i due non è costante.
    """
    _, pred = segnali_griglia(d, P, 0.0, anno)
    cand = np.abs(pred[np.isfinite(pred)])
    lo, hi = 0.0, 0.9999                      # quantile basso = soglia bassa = più operazioni
    migliore = (None, None, None)
    for _ in range(passi):
        q = (lo + hi) / 2
        s = float(np.quantile(cand, q))
        t = conto_griglia(d, P, s)
        op = len(t)
        if migliore[0] is None or abs(op - op_obiettivo) < abs(migliore[1] - op_obiettivo):
            migliore = (s, op, t)
        if abs(op - op_obiettivo) <= max(1, tolleranza * op_obiettivo):
            break
        if op > op_obiettivo:
            lo = q
        else:
            hi = q
    s, op, t = migliore
    log.info(f"  soglia a pari operazioni: {s:.4f} → {op:,} operazioni "
             f"(obiettivo {op_obiettivo:,}, scarto {op - op_obiettivo:+,})")
    return s, t


def blocchi_giorno(d):
    """Le righe della griglia raggruppate per giornata di New York, e le giornate di borsa.

    Le righe di una stessa data di New York sono contigue nella griglia (l'indice è
    cronologico), quindi un blocco è una fetta.
    """
    date, inizio = np.unique(d["data_ny"], return_index=True)
    fine = np.append(inizio[1:], len(d["data_ny"]))
    blocchi = {dt: (int(i), int(f)) for dt, i, f in zip(date, inizio, fine)}
    borsa = [dt for dt in date if dt in set(d["giorni_borsa"])]
    return blocchi, borsa


def ruota_griglia(P, k, blocchi, borsa):
    """La griglia finta: ogni giornata di borsa riceve le previsioni di quella `k` giorni
    di borsa più avanti (in cerchio). Blocco intero, ora del giorno conservata."""
    Pf = P.copy()
    n = len(borsa)
    for i, dt in enumerate(borsa):
        i0, i1 = blocchi[dt]
        s0, s1 = blocchi[borsa[(i + k) % n]]
        L = min(i1 - i0, s1 - s0)             # cambio d'ora legale: 92 o 100 righe, non 96
        Pf[i0:i0 + L] = P[s0:s0 + L]
    return Pf


def griglie_finte(d, P, soglia, ripetizioni, anno, seme=12):
    """L'analogo dei tagli casuali, per una griglia: N griglie FINTE, e il loro percentile.

    Il metro di una regola sono i tagli casuali della stessa dimensione. Per una griglia
    quel metro non esiste e va inventato: qui è la stessa `P`, con le giornate di borsa
    ruotate in blocco di un numero casuale di giorni. Conserva l'ora del giorno, la
    struttura trasversale della giornata (chi compete con chi per i 10 posti) e la
    distribuzione di |previsione| — cioè la selettività e quasi esattamente il numero di
    segnali; distrugge solo il legame col futuro vero. Quello che resta, se resta, non è
    previsione.

    Perché i giorni di borsa e non le settimane di calendario. Ruotare di giorni interi di
    CALENDARIO manderebbe un lunedì su un sabato: in quelle righe la previsione non c'è, la
    griglia finta farebbe ~2/7 di operazioni in meno — e con l'edge a zero fare meno
    operazioni migliora il conto da solo, cioè proprio il difetto che il metro deve
    togliere. Ruotare di settimane di calendario lo risolve ma lascia 47 rotazioni distinte
    in un anno (percentile a scatti del 2%), e con un numero non intero di settimane nella
    griglia il riavvolgimento sfasa comunque i giorni. Ruotare nella LISTA dei giorni di
    borsa dà ~230 rotazioni distinte e ogni giornata riceve una giornata piena.

    Cosa questo metro NON copre, e va detto:
      · il giorno della settimana si mescola (fra le formule c'è `dow`, e un martedì può
        ricevere le previsioni di un venerdì);
      · si perde il legame fra previsione e nervosismo del giorno: la griglia vera apre
        nelle giornate in cui il modello è convinto, la finta in giornate pescate altrove.
        Se il profilo di operazioni al giorno delle due è molto diverso, parte del
        vantaggio è "ha operato nei giorni giusti", non "ha scelto i titoli giusti": per
        questo si riportano anche le operazioni delle finte, non solo il loro P/L;
      · risponde a "l'allineamento col futuro di QUESTO modello vale qualcosa?", non a "è
        meglio di quello in produzione". Per questo il percentile si misura anche sul
        VECCHIO contro le stesse finte: se stanno entrambi al 95°, quello che vince è
        "essere un modello", non "essere il modello nuovo". La domanda nuovo-contro-vecchio
        la risponde la differenza appaiata, non il percentile.
      · le righe dell'ultimo giorno parziale della griglia restano vere nella finta
        (un giorno su ~230): la finta ne esce un filo più forte, mai più debole;
      · una rotazione di pochi giorni non è del tutto finta — prezzi e previsioni sono
        persistenti da un giorno all'altro, quindi `k` piccolo conserva un po' di segnale
        vero e alza la distribuzione delle finte. Si tengono comunque: rendono il metro più
        severo, non più generoso, e togliere i `k` piccoli sarebbe scegliere il proprio
        avversario.
    """
    blocchi, borsa = blocchi_giorno(d)
    rng = np.random.default_rng(seme)
    possibili = len(borsa) - 1
    n = min(ripetizioni, possibili)
    if n < ripetizioni:
        log.info(f"  solo {possibili} rotazioni distinte disponibili: si usano tutte "
                 f"(invece di {ripetizioni} con ripetizioni finte)")
    scelte = rng.choice(np.arange(1, len(borsa)), size=n, replace=False)
    fuori, t0 = [], time.time()
    for i, k in enumerate(scelte, 1):
        t = conto_griglia(d, ruota_griglia(P, int(k), blocchi, borsa), soglia)
        riga = {}
        for nome, v in per_periodo(t, d, anno).items():
            riga[nome] = v["pnl"]
            riga[f"op_{nome}"] = v["op"]
        fuori.append(riga)
        if i % 25 == 0:
            log.info(f"    ...{i}/{n} griglie finte ({time.time() - t0:.0f}s)")
    return pd.DataFrame(fuori)


def giudica_griglia(modello, anni, ripetizioni, fine_addestramento=None,
                    sopra=None, soglia_sopra=None):
    """Il confronto fra la griglia in produzione (`d["P"]`) e quella di un altro modello.

    Tre conti per anno: il vecchio, il nuovo a pari selettività, il nuovo a pari numero di
    operazioni. Le griglie finte si calcolano solo per il primo dei due nuovi: il confronto
    a pari operazioni ha già il suo controllo per costruzione (stessa dimensione del
    vecchio, quindi il vantaggio "meno operazioni" non c'è), mentre quello a pari
    selettività no — e ogni mazzo di 150 griglie finte costa qualche minuto di replay.
    """
    esiti, info = {}, {"modello": str(modello), "fine_addestramento": fine_addestramento,
                       "base": nome_griglia(sopra),
                       "avvertenze": list(AVVERTENZE_GRIGLIA), "anni": {}}
    for anno in anni:
        log.info(f"  --- {anno} ---")
        # il lato VECCHIO del confronto: `d["P"]` (formule_atr) se non si dice altro,
        # altrimenti la griglia di `sopra` — serve perché una vista pensata per `gbm_fisso`
        # va confrontata con `gbm_fisso`, non col modello in produzione. I prezzi restano
        # gli stessi oggetti, quindi l'appaiamento è garantito per costruzione.
        d = griglia_di_base(posti.carica(anno), anno, sopra, soglia_sopra)
        P2, ck = posti.previsioni(d, modello, anno)
        if info["fine_addestramento"] is None and ck.get("fine_addestramento"):
            info["fine_addestramento"] = str(ck["fine_addestramento"])
        # `d["soglia"]` è la soglia_5 del modello in produzione (0,2845): la selettività con
        # cui `formule_atr` gira davvero, non il 2% che il filtro di confidenza sceglie
        # sulla validazione. L'avversario giusto del modello nuovo è quella.
        s1 = float(d["soglia"])
        s2 = float(ck["soglia_5"])
        seg1, _ = segnali_griglia(d, d["P"], s1, anno)
        seg2, _ = segnali_griglia(d, P2, s2, anno)
        log.info(f"  soglie: vecchio {s1:.4f} (soglia_5 = selettività di produzione) · nuovo "
                 f"{s2:.4f} (soglia_5 sua) — unità di ATR diverse, non confrontabili · "
                 f"segnali: vecchio {int(seg1.sum()):,} · nuovo {int(seg2.sum()):,}")

        vecchio = posti.simula_posti(d)
        nuovo = conto_griglia(d, P2, s2)
        s2_pari, pari = calibra_soglia(d, P2, len(vecchio), anno)
        finte = griglie_finte(d, P2, s2, ripetizioni, anno)

        p_v, p_n, p_p = (per_periodo(vecchio, d, anno), per_periodo(nuovo, d, anno),
                         per_periodo(pari, d, anno))
        info["anni"][anno] = {
            "soglia_vecchio": round(s1, 6), "soglia_nuovo": round(s2, 6),
            "soglia_pari_op": round(s2_pari, 6),
            "segnali_vecchio": int(seg1.sum()), "segnali_nuovo": int(seg2.sum()),
            "op_vecchio": int(len(vecchio)), "op_nuovo": int(len(nuovo)), "op_pari": int(len(pari)),
            "griglie_finte": int(len(finte)), "giorni_griglia": len(d["giorni_borsa"]),
            "sovrapposizione": sovrapposizione(vecchio, nuovo),
            "sovrapposizione_pari": sovrapposizione(vecchio, pari),
            "checkpoint": {k: (str(ck[k]) if k != "cols" else len(ck[k]))
                           for k in ("timeframe", "horizon", "hidden", "cols") if k in ck},
        }
        for k in ("feed", "fine_addestramento"):
            if k in ck:
                info["anni"][anno]["checkpoint"][k] = str(ck[k])

        for nome, da, al in PERIODI[anno]:
            c, cop = finte[nome], finte[f"op_{nome}"]
            val = p_n[nome]["pnl"]
            esiti[nome] = {
                "vecchio_pnl": p_v[nome]["pnl"], "nuovo_pnl": val, "pari_pnl": p_p[nome]["pnl"],
                "vecchio_op": p_v[nome]["op"], "nuovo_op": p_n[nome]["op"], "pari_op": p_p[nome]["op"],
                "vecchio_medio": p_v[nome]["medio"], "nuovo_medio": p_n[nome]["medio"],
                "pari_medio": p_p[nome]["medio"],
                "vecchio_vinte_pct": p_v[nome]["vinte_pct"], "nuovo_vinte_pct": p_n[nome]["vinte_pct"],
                "pari_vinte_pct": p_p[nome]["vinte_pct"],
                "finte_mediana": round(float(c.median()), 2),
                "finte_5pct": round(float(c.quantile(.05)), 2),
                "finte_95pct": round(float(c.quantile(.95)), 2),
                "finte_op_mediana": int(cop.median()) if len(cop) else 0,
                "percentile_nuovo": round(float((c < val).mean() * 100), 1),
                "percentile_vecchio": round(float((c < p_v[nome]["pnl"]).mean() * 100), 1),
                "p": round(float((c >= val).mean()), 3),
                "appaiato": appaiato(vecchio, nuovo, d, da, al),
                "appaiato_pari": appaiato(vecchio, pari, d, da, al),
            }
            esiti[nome]["potenza"] = potenza(esiti[nome]["appaiato"])
            esiti[nome]["potenza_pari"] = potenza(esiti[nome]["appaiato_pari"])
    return esiti, info


def verdetto_griglia(esiti, info):
    """I criteri per una griglia, scritti prima di guardare i numeri.

    Il criterio in più rispetto a una regola è la **data di fine addestramento**. Nessuno
    dei checkpoint esistenti la registra, e un modello allenato includendo il 2026 rende
    `sco26` e `con26` carta straccia senza che il banco possa accorgersene: se manca, o se
    cade dentro il periodo d'esame, qui non si scrive nessun verdetto positivo.
    """
    fine = info.get("fine_addestramento")
    if not fine:
        return "non_verificabile", [
            "manca la data di fine addestramento del modello: nessun checkpoint la registra, "
            "e un modello allenato includendo il 2026 renderebbe sco26 e con26 carta straccia. "
            "Si passa con --fine-addestramento AAAA-MM-GG o scrivendola nel checkpoint "
            "(`fine_addestramento`). Senza, nessun verdetto positivo."]
    try:
        fine_d = pd.Timestamp(str(fine)).date()
    except (ValueError, TypeError):
        return "non_verificabile", [f"fine addestramento '{fine}' non è una data ISO leggibile"]

    # un periodo è sporco se comincia prima della fine dell'addestramento: quelle candele il
    # modello le ha studiate. Non si butta tutto il verdetto — si buttano quei periodi. È la
    # ragione per cui la tornata riallena in due tagli: col taglio al 04/12 non resta niente
    # di pulito nel 2026, col taglio al 30/06 restano con26, nuovo e la finestra live.
    sporchi = [nome for nome, da, _ in PERIODI[2026] if da <= fine_d]
    puliti = [p for p in DECIDONO if p not in sporchi]
    if not puliti or "live26" in sporchi:
        return "non_verificabile", [
            f"il modello è allenato fino al {fine_d}: dei periodi del 2026 sono dentro "
            f"l'addestramento {', '.join(sporchi)} — non resta una finestra pulita su cui "
            f"decidere. I numeri qui sotto misurano quanto bene ricorda, non quanto prevede."]

    motivi = [f"modello allenato fino al {fine_d}: decide su {', '.join(puliti)}"
              + (f" (fuori dal giudizio, studiati: {', '.join(sporchi)})" if sporchi else
                 f", tutto l'esame 2026 è fuori dall'addestramento ✓")]
    passa = True
    op26 = esiti.get("sco26", {}).get("nuovo_op", 0) + esiti.get("con26", {}).get("nuovo_op", 0)
    if op26 < MIN_OP_2026:
        return "non_misurabile", motivi + [
            f"la griglia nuova fa solo {op26} operazioni nel 2026, sotto il minimo di "
            f"{MIN_OP_2026}: su così poche qualunque numero sembra buono"]

    # il contrappeso: il banco dichiara la propria potenza e si rifiuta di promuovere
    # quando i giorni che servirebbero superano quelli che ha. Due griglie diverse hanno
    # operazioni quasi disgiunte, quindi la differenza appaiata è larga: un anno intero
    # può non distinguere due predittori, e allora il verdetto non è "bocciata" — è "non
    # misurabile". Scritto qui, prima di guardare i numeri, come il minimo di operazioni.
    disp = giorni_disponibili(info)
    po = esiti.get("live26", {}).get("potenza", {})
    servono = po.get("giorni_servono")
    motivi.append(f"potenza su live26: {po.get('media_giorno', 0):+.2f}$ al giorno con sd "
                  f"{po.get('sd_giorno')}$ su {po.get('giorni', 0)} giorni → t {po.get('t', 0):.2f}; "
                  f"per |t|=2 servono "
                  + (f"{servono:,} giorni di borsa (~{po.get('anni_servono')} anni)"
                     if servono else "giorni infiniti (differenza media nulla)")
                  + f", disponibili {disp}")
    if servono is None or servono > disp:
        return "non_misurabile", motivi + [
            "i giorni che servirebbero superano quelli disponibili: con questa dispersione la "
            "differenza fra le due griglie non è distinguibile dal rumore, in nessun verso. "
            "Non è una bocciatura: è l'ammissione che il banco, su due griglie quasi "
            "disgiunte, non ha la potenza per decidere."]

    for nome in puliti:
        e = esiti.get(nome)
        if e is None:
            passa = False; motivi.append(f"{nome} non misurato"); continue
        if e["percentile_nuovo"] < PERC_MIN:
            passa = False
            motivi.append(f"{nome}: {e['percentile_nuovo']:.0f}° percentile contro le griglie "
                          f"finte (serve ≥{PERC_MIN:.0f}°) — nuovo {e['nuovo_pnl']:+.0f}$ contro "
                          f"finte mediana {e['finte_mediana']:+.0f}$; il vecchio sta al "
                          f"{e['percentile_vecchio']:.0f}°")
        else:
            motivi.append(f"{nome}: {e['percentile_nuovo']:.0f}° percentile contro le finte "
                          f"(il vecchio al {e['percentile_vecchio']:.0f}°), p={e['p']:.3f} ✓")
        if e["appaiato_pari"]["diff"] <= 0:
            passa = False
            motivi.append(f"{nome}: a PARI NUMERO DI OPERAZIONI la differenza appaiata è "
                          f"{e['appaiato_pari']['diff']:+.0f}$ — sceglie meno, non meglio")
        else:
            motivi.append(f"{nome}: a pari numero di operazioni {e['appaiato_pari']['diff']:+.0f}$ "
                          f"appaiati (t {e['appaiato_pari']['t']:.2f}) ✓")

    live = esiti.get("live26", {}).get("appaiato", {})
    if live.get("t", 0) < T_MIN:
        passa = False
        motivi.append(f"live26: t appaiata {live.get('t', 0):.2f} (serve ≥{T_MIN}) su "
                      f"{live.get('giorni', 0)} giorni")
    else:
        motivi.append(f"live26: t appaiata {live['t']:.2f} ✓")

    n = esiti.get("nuovo", {})
    if n.get("nuovo_op", 0) < MIN_OP_NUOVO:
        motivi.append(f"nuovo (dal 16/10): solo {n.get('nuovo_op', 0)} operazioni, troppo "
                      f"corto per dire qualcosa — non entra nel giudizio")
    else:
        motivi.append(f"nuovo (dal 16/10, mai usato per scegliere): {n['percentile_nuovo']:.0f}° "
                      f"percentile, nuovo {n['nuovo_pnl']:+.0f}$ contro vecchio {n['vecchio_pnl']:+.0f}$")
    return ("promossa" if passa else "bocciata"), motivi


def stampa_griglia(esiti, info, esito, motivi):
    log.info("")
    log.info("=" * 110)
    log.info(f"  GRIGLIA: {info['modello']} contro il modello in produzione, sulla STESSA griglia")
    fine = info.get("fine_addestramento") or "NON DICHIARATA"
    log.info(f"  fine addestramento dichiarata: {fine}")
    log.info("")
    for anno, a in info["anni"].items():
        log.info(f"  {anno}: soglie {a['soglia_vecchio']:.4f} (vecchio) contro "
                 f"{a['soglia_nuovo']:.4f} (nuovo) · a pari operazioni {a['soglia_pari_op']:.4f}")
        log.info(f"        segnali {a['segnali_vecchio']:,} contro {a['segnali_nuovo']:,} · "
                 f"operazioni {a['op_vecchio']:,} contro {a['op_nuovo']:,} "
                 f"(pari op: {a['op_pari']:,}) · {a['griglie_finte']} griglie finte")
        s, sp = a["sovrapposizione"], a["sovrapposizione_pari"]
        log.info(f"        SOVRAPPOSIZIONE: {s['comuni']:,} operazioni in comune = "
                 f"{s['pct_vecchio']:.1f}% del vecchio e {s['pct_nuovo']:.1f}% del nuovo, "
                 f"concordi di verso {s['concordi_pct']:.1f}% (a pari op: {sp['comuni']:,} = "
                 f"{sp['pct_vecchio']:.1f}% / {sp['pct_nuovo']:.1f}%)")
    log.info("")
    log.info("  QUANTE OPERAZIONI, E QUANTO VALGONO (le soglie sono diverse: guarda le op):")
    r = []
    for nome in ("sco26", "con26", "nuovo", "live26", "1sem25", "2sem25"):
        if nome not in esiti:
            continue
        e = esiti[nome]
        r.append({"periodo": nome, "op vecchio": e["vecchio_op"], "op nuovo": e["nuovo_op"],
                  "op pari": e["pari_op"], "$/op vecchio": e["vecchio_medio"],
                  "$/op nuovo": e["nuovo_medio"], "$/op pari": e["pari_medio"],
                  "vinte% vecchio": e["vecchio_vinte_pct"], "vinte% nuovo": e["nuovo_vinte_pct"],
                  "vinte% pari": e["pari_vinte_pct"]})
    log.info("\n" + pd.DataFrame(r).to_string(index=False))
    log.info("")
    log.info("  CONTRO LE GRIGLIE FINTE (la stessa P con i giorni di borsa ruotati in blocco):")
    r = []
    for nome, e in esiti.items():
        r.append({"periodo": nome, "vecchio $": e["vecchio_pnl"], "nuovo $": e["nuovo_pnl"],
                  "finte mediana": e["finte_mediana"], "finte 5°": e["finte_5pct"],
                  "finte 95°": e["finte_95pct"], "op finte": e["finte_op_mediana"],
                  "perc. nuovo": e["percentile_nuovo"], "perc. vecchio": e["percentile_vecchio"],
                  "p": e["p"]})
    log.info("\n" + pd.DataFrame(r).to_string(index=False))
    log.info("")
    log.info("  APPAIATO GIORNO PER GIORNO, NUOVO MENO VECCHIO (stessi giorni, stessa griglia):")
    r = []
    for nome, e in esiti.items():
        a, ap = e["appaiato"], e["appaiato_pari"]
        r.append({"periodo": nome, "giorni": a["giorni"],
                  "diff $ (pari selettività)": a["diff"], "t": a["t"],
                  "giorni meglio %": a["giorni_meglio_pct"],
                  "diff $ (pari operazioni)": ap["diff"], "t pari": ap["t"]})
    log.info("\n" + pd.DataFrame(r).to_string(index=False))
    log.info("")
    log.info("  QUANTI GIORNI SERVIREBBERO (|t| = 2 con la media e la dispersione misurate):")
    r = []
    for nome, e in esiti.items():
        p, pp = e["potenza"], e["potenza_pari"]
        r.append({"periodo": nome, "giorni": p["giorni"],
                  "media $/g": p["media_giorno"], "sd $/g": p["sd_giorno"], "t": p["t"],
                  "giorni per |t|=2": p["giorni_servono"] or "∞", "anni": p["anni_servono"] or "∞",
                  "sd $/g pari op": pp["sd_giorno"],
                  "giorni pari op": pp["giorni_servono"] or "∞"})
    log.info("\n" + pd.DataFrame(r).to_string(index=False))
    pl, pp = esiti.get("live26", {}).get("potenza", {}), esiti.get("live26", {}).get("potenza_pari", {})
    if pl.get("sd_giorno") and pp.get("sd_giorno"):
        giu = (1 - pp["sd_giorno"] / pl["sd_giorno"]) * 100
        a = next(iter(info["anni"].values()))
        log.info(f"  a pari numero di operazioni la dispersione giornaliera passa da "
                 f"${pl['sd_giorno']:.2f} a ${pp['sd_giorno']:.2f} ({giu:+.1f}%) e le operazioni in "
                 f"comune dal {a['sovrapposizione']['pct_vecchio']:.1f}% al "
                 f"{a['sovrapposizione_pari']['pct_vecchio']:.1f}% del vecchio: è l'unica leva che "
                 f"rende il confronto fra griglie avvicinabile — meno varianza da dividere")
    log.info("")
    log.info("  DUE AVVERTENZE, SEMPRE:")
    for a in AVVERTENZE_GRIGLIA:
        log.info(f"    ⚠️ {a}")
    log.info("")
    log.info(f"  VERDETTO: {esito.upper()}")
    for mo in motivi:
        log.info(f"    · {mo}")
    log.info("=" * 110)


def quaderno_griglia(voce):
    """Scrive la voce di una griglia. Due campi in più, e OBBLIGATORI:

    `fine_addestramento` — senza quella data il banco non sa se il modello ha studiato il
    periodo su cui lo sta esaminando, e un verdetto positivo non si scrive.
    `potenza` — i giorni che servirebbero perché la differenza misurata arrivi a |t| = 2.
    Chi rilegge il quaderno fra sei mesi deve poter vedere subito se quel verdetto era una
    misura o un'illusione di misura.
    """
    for k in ("fine_addestramento", "potenza"):
        if k not in voce:
            raise ValueError(f"la voce di una griglia ha bisogno di '{k}'")
    if voce["esito"] == "promossa" and not voce["fine_addestramento"]:
        raise ValueError("verdetto positivo senza data di fine addestramento: non si scrive")
    return quaderno.scrivi(voce)


# ===========================================================================
# ORDINAMENTO: chi vince il posto, non quali segnali si buttano
# ===========================================================================
# Aggiunto il 07/12/2026 dal pezzo FILTRO2. Perché serve un percorso nuovo invece di
# riusare quello del filtro, con i numeri che lo impongono:
#
# 1. I 10 POSTI SONO SATURI: il conto esegue il 64,8% dei segnali del 2026 e il 59,6% di
#    quelli del 2025 (misurato in tornate/dic26b/cerca2.md §9b). Quindi una regola che
#    BLOCCA un segnale non toglie un'operazione: libera un posto, che va al titolo dopo in
#    ordine alfabetico. Un taglio rimescola più di quanto tagli.
# 2. CON L'EDGE A ZERO (1,04 bp per operazione) togliere operazioni a caso migliora il
#    conto da solo: in `sco26` fra il 57% e il 69% del delta dei sei candidati bocciati
#    della tornata era «ho fatto meno operazioni». Per questo il metro di un taglio sono i
#    tagli casuali della stessa taglia.
# 3. UN ORDINAMENTO NON TOGLIE NIENTE: cambia QUALI segnali diventano operazioni, a pari
#    numero. Il confondimento del punto 2 non esiste per costruzione — e si verifica, non
#    si spera: il conteggio delle operazioni del candidato deve cadere DENTRO la banda
#    delle permutazioni (criterio `TOLLERANZA_OP` qui sotto, che è in più, non in meno).
#
# IL METRO. Per un taglio sono i tagli casuali, per una griglia le griglie finte, per un
# ordinamento è una PERMUTAZIONE CASUALE DELLA CODA: `simula_posti(ordine="casuale",
# seme=k)`, che rimescola i candidati di ogni giro e non toglie niente. Non è un metro
# generoso: `tornate/dic26b/posti.md` §6 ha misurato che fra pochi semi casuali uno arriva
# a **t = +2,41** contro l'ordine alfabetico. La banda è larga, e chi non la batte non ha
# misurato niente.
#
# IL BASE. `ordine="alfabetico"`, non `ordine="motore"`. Sono due rami diversi di
# `simula_posti`: "motore" intreccia chiusure e aperture dentro il ciclo per titolo (è il
# conto di oggi, bit per bit), "alfabetico" fa prima tutte le uscite a tempo e poi assegna
# i posti in due tempi — che è anche l'unico modo in cui una coda si può dichiarare dal
# vivo (`operativo/virtuale/motore_tornate.py`, il commento sopra `ordina_coda`).
# Confrontare il candidato con "motore" misurerebbe il RAMO, non la coda. "motore" si
# riporta sempre accanto, perché è il conto che un deploy cambierebbe.
#
# I CINQUE CRITERI NON SI MUOVONO. `MIN_OP_2026`, `PERC_MIN`, `T_MIN`, `MIN_OP_NUOVO` e
# `RIPETIZIONI` sono le stesse costanti lette dallo stesso posto: `verdetto_ordine` non ne
# copia nessuna e non ne abbassa nessuna. È un'asta per una famiglia che non ne aveva una,
# non un'asta abbassata per una famiglia che ne ha già una.

ORDINE_BASE = "alfabetico"        # il base di un ordinamento: lo stesso ramo del candidato
ORDINE_METRO = "casuale"          # la permutazione casuale della coda: il metro
TOLLERANZA_OP = 0.01              # il candidato non può fare più dell'1% di operazioni in
                                  # meno del base: sotto, sta tagliando e il suo metro
                                  # sarebbero i tagli casuali, non le permutazioni

AVVERTENZE_ORDINE = (
    "un ordinamento si misura contro PERMUTAZIONI CASUALI DELLA CODA, non contro i tagli "
    "casuali: non toglie operazioni, quindi il regalo «meno operazioni = meno perdita» non "
    "c'è — e il conteggio delle operazioni va letto accanto al P/L per provarlo",
    "il base è ordine=\"alfabetico\" (due tempi: prima le uscite, poi i posti), non "
    "ordine=\"motore\" (chiusure e aperture intrecciate, il conto di oggi): i due rami "
    "differiscono anche senza cambiare la coda, e il confronto con «motore» misurerebbe il "
    "ramo invece della coda",
    "l'ORACOLO nella tabella BARA (ordina sul guadagno vero dell'operazione): non è un "
    "candidato, è il tetto della leva — quanto potrebbe valere, al massimo, scegliere "
    "meglio chi entra fra i candidati che ci sono già",
)


def carica_ordine(nome):
    """Una regola di ORDINAMENTO da `regole/`. Il contratto, tre righe più una funzione:

        NOME     = "..."
        IPOTESI  = "..."
        PERCHE   = "..."
        def priorita(d, m):   # matrice (giri × titoli): più ALTO = il posto prima

    `priorita` non può togliere niente: qualunque matrice restituisca, il numero di
    operazioni resta quello del base a meno del rumore dei posti. Le celle non finite
    valgono «in fondo alla coda», non «non apro»: un ordinamento che non sa cosa dire di un
    candidato lo lascia entrare per ultimo, non lo blocca — altrimenti sarebbe un taglio
    travestito, e andrebbe giudicato col metro dei tagli.
    """
    f = QUI / "regole" / f"{nome}.py"
    if not f.exists():
        disponibili = sorted(p.stem for p in (QUI / "regole").glob("*.py")
                             if not p.stem.startswith("__"))
        raise SystemExit(f"regola '{nome}' inesistente. Disponibili: {', '.join(disponibili)}")
    spec = importlib.util.spec_from_file_location(f"ordine_{nome}", f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for attr in ("NOME", "IPOTESI", "priorita"):
        if not hasattr(mod, attr):
            raise SystemExit(f"regole/{nome}.py: manca '{attr}' — una regola di ordinamento "
                             f"dichiara NOME, IPOTESI e priorita(d, m) (vedi carica_ordine)")
    return mod


def con_priorita(d, w):
    """La griglia su cui `simula_posti(ordine="nervosi_no")` segue la priorità `w`.

    COME, e perché non si tocca `posti.py`. Il simulatore è validato al 99,8% e non si
    modifica, ma una delle code che ha già — `nervosi_no` — ordina i candidati del giro con
    la chiave `-abs(pred) / max(nervo[u, j], 1e-4)`, e `d["nervo"]` è solo una voce del
    dizionario: nessun'altra riga del percorso la legge (`posti.py:488` e `585`; l'altra
    lettura, in `taglie()`, è un esperimento di dimensione che qui non gira). Quindi,
    passando

        nervo[u, j] = |P[u, j]| / w[u, j]

    la chiave diventa **esattamente −w[u, j]**: il posto va al `w` più alto, e la coda
    segue una priorità qualunque senza che il simulatore sappia che esiste. I pareggi li
    risolve il `sort` stabile di Python, cioè l'alfabeto — il comportamento di oggi.

    LA SEMANTICA DELL'INDICE, che va detta perché cambia cosa si sta misurando: `nervo` è
    indicizzato per **candela del segnale** (`u`), non per giro (`r`). Quindi la priorità si
    legge sulla riga della candela su cui la previsione è stata calcolata. Per i candidati
    freschi `u == r` ed è la stessa cosa (96,8% delle celle in segnale nel 2025, 96,1% nel
    2026: misurato); per gli altri la priorità è una proprietà del SEGNALE invece che del
    giro, che è la lettura giusta per una coda — e l'unica esprimibile attraverso il
    simulatore validato.

    DUE CONTROLLI DI EQUIVALENZA, trade per trade, contro code che `posti.py` ha già:
    `w` costante deve riprodurre `ordine="alfabetico"` (sort stabile, nessun riordino) e
    `w` monotòna in `|P|` deve riprodurre `ordine="convinzione"`. Li fa `collaudo_ordine`,
    e se non passano non vale niente di quello che viene dopo.
    """
    absP = np.abs(np.asarray(d["P"], dtype=np.float64))
    w = np.asarray(w, dtype=np.float64)
    if w.shape != absP.shape:
        raise SystemExit(f"priorita() ha restituito {w.shape}, serve {absP.shape} (giri × titoli)")
    # non finito = in fondo alla coda, non «non apro»: un ordinamento non blocca.
    fin = np.isfinite(w)
    if fin.any():
        w = np.where(fin, w, np.nanmin(w[fin]) - 1.0)
    else:
        raise SystemExit("priorita() non ha restituito nemmeno un valore finito")

    # DAL VALORE DELLA PRIORITÀ AL PESO, e perché non basta normalizzare.
    # La chiave che `posti.py` calcola è `-|pred| / nervo`, e `nervo = |pred| / peso` è
    # esatta solo a meno dell'ultimo bit: con un peso COSTANTE la divisione restituisce
    # 1,4999999999999998 su una cella e 1,5000000000000002 su un'altra, e il `sort` riordina
    # per rumore di virgola mobile invece di lasciare l'alfabeto. Non è teoria: il collaudo
    # di equivalenza l'ha trovato alla prima corsa sul 2026 (9 operazioni diverse su 15.054).
    # Quindi il peso si costruisce in modo che i pareggi NON esistano: si mette ogni cella
    # in fila per (priorità decrescente, indice del titolo crescente) — cioè i pareggi
    # all'alfabeto, come fa il conto di oggi — e il peso è la sua posizione in quella fila.
    # Due pesi vicini differiscono di 1/N (~4e-7 su una base di 1,5), cioè 10^9 volte il
    # rumore dell'ultimo bit: l'ordine che esce è esattamente quello chiesto, e lo provano
    # i due controlli di `collaudo_ordine`, non questo commento.
    jj = np.broadcast_to(np.arange(w.shape[1]), w.shape)
    fila = np.lexsort((jj.ravel(), -w.ravel()))       # chiave primaria -w, secondaria il titolo
    pos = np.empty(w.size, dtype=np.float64)
    pos[fila] = np.arange(w.size, dtype=np.float64)
    peso = (2.0 - pos / w.size).reshape(w.shape)      # in (1, 2], tutti distinti
    nervo = absP / peso
    seg = np.isfinite(d["P"]) & (np.abs(d["P"]) >= d["soglia"])
    cattive = int((seg & ~(nervo > 1e-4)).sum())
    if cattive:
        raise SystemExit(f"{cattive} celle in segnale con nervo ≤ 1e-4: il cancello di "
                         f"posti.py le schiaccerebbe tutte sullo stesso valore e la coda "
                         f"non seguirebbe più la priorità")
    return {**d, "nervo": nervo}


def collaudo_ordine(d):
    """I due controlli di equivalenza della porta della priorità. Si lanciano a ogni corsa:
    costano due conti e sono l'unica cosa che prova che si sta misurando una coda e non un
    errore di algebra."""
    chiave = lambda t: set(zip(t["ticker"], t["ts_entrata"], t["riga"])) if len(t) else set()
    absP = np.abs(np.asarray(d["P"], dtype=np.float64))
    prove = [("w costante", np.ones_like(absP), "alfabetico"),
             ("w = |previsione|", np.where(np.isfinite(absP), absP, -1.0), "convinzione")]
    for nome, w, atteso in prove:
        a = posti.simula_posti(con_priorita(d, w), ordine="nervosi_no")
        b = posti.simula_posti(d, ordine=atteso)
        ok = (len(a) == len(b) and chiave(a) == chiave(b)
              and abs(float(a["pnl"].sum()) - float(b["pnl"].sum())) < 0.01)
        log.info(f"  collaudo porta · {nome} contro ordine={atteso}: {len(a):,} op contro "
                 f"{len(b):,} · {float(a['pnl'].sum()):+.2f}$ contro {float(b['pnl'].sum()):+.2f}$ "
                 f"· {'PASSA' if ok else 'FALLITA'}")
        if not ok:
            raise SystemExit("la porta della priorità non è equivalente alle code di posti.py: "
                             "nessun numero di questa corsa vale")


def permutazioni(d, ripetizioni, anno, seme=12):
    """Il metro: `ripetizioni` permutazioni casuali della coda, con i loro conteggi.

    `ordine="casuale"` rimescola i candidati di OGNI giro, quindi non è un criterio fisso
    ma un nuovo sorteggio a ogni contesa. La domanda a cui risponde è esattamente quella
    giusta: «questa priorità vale più di mettere i candidati in fila a caso?».

    Si tengono anche le operazioni di ogni permutazione, non solo il P/L: sono loro che
    provano che il confronto non è contaminato — se il candidato cade fuori dalla banda dei
    conteggi, non sta ordinando, sta tagliando, e il suo metro sarebbero i tagli casuali.
    """
    rng = np.random.default_rng(seme)
    semi = rng.choice(1_000_000, size=ripetizioni, replace=False)
    fuori, t0 = [], time.time()
    for i, s in enumerate(semi, 1):
        t = posti.simula_posti(d, ordine=ORDINE_METRO, seme=int(s))
        riga = {}
        for nome, v in per_periodo(t, d, anno).items():
            riga[nome] = v["pnl"]
            riga[f"op_{nome}"] = v["op"]
        fuori.append(riga)
        if i % 25 == 0:
            log.info(f"    ...{i}/{ripetizioni} permutazioni casuali ({time.time() - t0:.0f}s)")
    return pd.DataFrame(fuori)


def giudica_ordine(regola, anni, ripetizioni, sopra=None, soglia_sopra=None):
    """Il giudizio di un ORDINAMENTO: il candidato contro N permutazioni casuali della coda.

    Quattro conti per anno più il mazzo delle permutazioni: il base alfabetico (l'avversario
    appaiato), il candidato, `motore` (il conto di oggi, che un deploy cambierebbe) e
    l'ORACOLO — che bara ordinando sul guadagno vero dell'operazione e serve a una cosa
    sola: dire quanto vale, al massimo, questa leva. Senza quel numero una bocciatura non si
    sa leggere, perché non si sa se il pozzo è vuoto o solo profondo.
    """
    esiti, info = {}, {"base": nome_griglia(sopra), "ordine_base": ORDINE_BASE,
                       "metro": f"{ripetizioni} permutazioni casuali della coda "
                                f"(simula_posti ordine=\"{ORDINE_METRO}\")",
                       "avvertenze": list(AVVERTENZE_ORDINE), "anni": {}}
    for anno in anni:
        log.info(f"  --- {anno} ---")
        d = griglia_di_base(posti.carica(anno), anno, sopra, soglia_sopra)
        m = Matrici(d, anno)
        collaudo_ordine(d)
        w = np.asarray(regola.priorita(d, m), dtype=np.float64)
        dw = con_priorita(d, w)

        base = posti.simula_posti(d, ordine=ORDINE_BASE)
        cand = posti.simula_posti(dw, ordine="nervosi_no")
        oggi = posti.simula_posti(d)                                 # ordine="motore"
        tetto = posti.simula_posti(d, ordine="oracolo")
        perm = permutazioni(d, ripetizioni, anno)

        pred = m.previsione
        n_seg = int((np.isfinite(pred) & (np.abs(pred) >= d["soglia"])).sum())
        # quanto la priorità riordina davvero: la quota di operazioni del base che il
        # candidato NON fa. Zero = la regola è un no-op e il verdetto non è sulla regola.
        ch = lambda t: set(zip(t["ticker"], t["ts_entrata"]))
        comuni = len(ch(base) & ch(cand))
        info["anni"][anno] = {
            "segnali": n_seg, "op_base": int(len(base)), "op_candidato": int(len(cand)),
            "op_motore": int(len(oggi)), "op_oracolo": int(len(tetto)),
            "permutazioni": int(len(perm)), "giorni_griglia": len(d["giorni_borsa"]),
            "op_in_comune_col_base": comuni,
            "riordinate_pct": round((1 - comuni / max(len(base), 1)) * 100, 1),
            "celle_priorita_finite_pct": round(float(np.isfinite(w).mean() * 100), 1),
        }
        log.info(f"  segnali {n_seg:,} · operazioni base {len(base):,} · candidato "
                 f"{len(cand):,} · riordinate {info['anni'][anno]['riordinate_pct']:.1f}% "
                 f"delle operazioni del base")

        for nome, da, al in PERIODI[anno]:
            c, cop = perm[nome], perm[f"op_{nome}"]
            p_b, p_c = per_periodo(base, d, anno)[nome], per_periodo(cand, d, anno)[nome]
            p_o, p_t = per_periodo(oggi, d, anno)[nome], per_periodo(tetto, d, anno)[nome]
            val = p_c["pnl"]
            esiti[nome] = {
                "base_pnl": p_b["pnl"], "regola_pnl": val,
                "motore_pnl": p_o["pnl"], "oracolo_pnl": p_t["pnl"],
                "base_op": p_b["op"], "regola_op": p_c["op"],
                "motore_op": p_o["op"], "oracolo_op": p_t["op"],
                "base_al_giorno": p_b["al_giorno"], "regola_al_giorno": p_c["al_giorno"],
                "base_medio": p_b["medio"], "regola_medio": p_c["medio"],
                "motore_medio": p_o["medio"], "oracolo_medio": p_t["medio"],
                "base_vinte_pct": p_b["vinte_pct"], "regola_vinte_pct": p_c["vinte_pct"],
                "caso_mediana": round(float(c.median()), 2),
                "caso_5pct": round(float(c.quantile(.05)), 2),
                "caso_95pct": round(float(c.quantile(.95)), 2),
                "caso_op_mediana": int(cop.median()) if len(cop) else 0,
                "caso_op_min": int(cop.min()) if len(cop) else 0,
                "caso_op_max": int(cop.max()) if len(cop) else 0,
                "percentile": round(float((c < val).mean() * 100), 1),
                "percentile_motore": round(float((c < p_o["pnl"]).mean() * 100), 1),
                "p": round(float((c >= val).mean()), 3),
                "appaiato": appaiato(base, cand, d, da, al),
                "appaiato_motore": appaiato(oggi, cand, d, da, al),
            }
            esiti[nome]["potenza"] = potenza(esiti[nome]["appaiato"])
    return esiti, info


def verdetto_ordine(esiti, info):
    """I criteri per un ORDINAMENTO. Gli stessi cinque valori del filtro, letti dalle stesse
    costanti — `MIN_OP_2026`, `PERC_MIN`, `T_MIN`, `MIN_OP_NUOVO` — più DUE cancelli in più
    che un taglio non ha bisogno di avere, e che qui servono:

    · **a pari operazioni**: il conteggio del candidato deve cadere dentro la banda delle
      permutazioni (o entro `TOLLERANZA_OP` del base). Se fa meno operazioni sta tagliando,
      e un taglio si giudica contro i tagli casuali — con l'edge a 1,04 bp per operazione il
      solo fatto di operare meno vale più di qualunque candidato visto in questa tornata;
    · **riordina qualcosa**: se le operazioni del candidato coincidono con quelle del base,
      la priorità è un no-op e il verdetto non è sulla regola. Si dice `non_misurabile`,
      non `bocciata`: sono due cose diverse e confonderle fa morire due volte un'ipotesi
      che non è mai stata provata.

    Nessun valore è abbassato. Se per far passare qualcosa servisse muoverne uno, si scrive
    e si ferma: lo decide Marco.
    """
    motivi, passa = [], True
    anni = info.get("anni", {})
    a26 = anni.get(2026, anni.get("2026")) or {}

    riord = a26.get("riordinate_pct", 0.0)
    if riord <= 0.0:
        return "non_misurabile", [
            "la priorità non ha riordinato nemmeno un'operazione del base: è un no-op, e "
            "questo verdetto non dice niente sulla sua ipotesi. Serve una priorità che "
            "VARI fra i candidati che si contendono un posto"]
    motivi.append(f"riordina il {riord:.1f}% delle operazioni del base alfabetico")

    op26 = esiti.get("sco26", {}).get("regola_op", 0) + esiti.get("con26", {}).get("regola_op", 0)
    if op26 < MIN_OP_2026:
        return "non_misurabile", motivi + [
            f"tiene solo {op26} operazioni nel 2026, sotto il minimo di {MIN_OP_2026}: "
            f"su così poche qualunque numero sembra buono"]

    for nome in DECIDONO:
        e = esiti.get(nome)
        if e is None:
            passa = False; motivi.append(f"{nome} non misurato"); continue
        fuori = (e["regola_op"] < e["base_op"] * (1 - TOLLERANZA_OP)
                 or not (e["caso_op_min"] <= e["regola_op"] <= e["caso_op_max"]))
        if fuori:
            passa = False
            motivi.append(f"{nome}: {e['regola_op']:,} operazioni contro {e['base_op']:,} del "
                          f"base e la banda {e['caso_op_min']:,}-{e['caso_op_max']:,} delle "
                          f"permutazioni — non sta ordinando a pari operazioni, e allora il "
                          f"suo metro sono i tagli casuali, non le permutazioni")
        else:
            motivi.append(f"{nome}: {e['regola_op']:,} operazioni, dentro la banda "
                          f"{e['caso_op_min']:,}-{e['caso_op_max']:,} delle permutazioni ✓")
        if e["percentile"] < PERC_MIN:
            passa = False
            motivi.append(f"{nome}: {e['percentile']:.0f}° percentile contro le permutazioni "
                          f"casuali della coda (serve ≥{PERC_MIN:.0f}°) — regola "
                          f"{e['regola_pnl']:+.0f}$ contro caso mediana {e['caso_mediana']:+.0f}$; "
                          f"l'alfabeto di oggi sta al {e['percentile_motore']:.0f}°")
        else:
            motivi.append(f"{nome}: {e['percentile']:.0f}° percentile contro le permutazioni "
                          f"(l'alfabeto di oggi al {e['percentile_motore']:.0f}°), "
                          f"p={e['p']:.3f} ✓")

    live = esiti.get("live26", {}).get("appaiato", {})
    if live.get("t", 0) < T_MIN:
        passa = False
        motivi.append(f"live26: t appaiata {live.get('t', 0):.2f} (serve ≥{T_MIN}) su "
                      f"{live.get('giorni', 0)} giorni")
    else:
        motivi.append(f"live26: t appaiata {live['t']:.2f} ✓")

    n = esiti.get("nuovo", {})
    if n.get("regola_op", 0) < MIN_OP_NUOVO:
        motivi.append(f"nuovo (dal 16/10): solo {n.get('regola_op', 0)} operazioni, troppo "
                      f"corto per dire qualcosa — non entra nel giudizio")
    else:
        motivi.append(f"nuovo (dal 16/10, mai usato per scegliere): {n['percentile']:.0f}° "
                      f"percentile, regola {n['regola_pnl']:+.0f}$ contro base {n['base_pnl']:+.0f}$")
    return ("promossa" if passa else "bocciata"), motivi


def stampa_ordine(regola, esiti, info, esito, motivi):
    log.info("")
    log.info("=" * 110)
    log.info(f"  ORDINAMENTO: {regola.NOME} — {regola.IPOTESI}")
    log.info(f"  base {ORDINE_BASE} · metro: {info['metro']} · griglia {info['base']}")
    for anno, a in info["anni"].items():
        log.info(f"  {anno}: segnali {a['segnali']:,} · operazioni base {a['op_base']:,} · "
                 f"candidato {a['op_candidato']:,} · motore {a['op_motore']:,} · "
                 f"riordina il {a['riordinate_pct']:.1f}% delle operazioni del base "
                 f"({a['op_in_comune_col_base']:,} in comune) · priorità finita sul "
                 f"{a['celle_priorita_finite_pct']:.1f}% delle celle")
    log.info("")
    log.info("  A PARI OPERAZIONI? (il cancello che un taglio non ha: se no, è un taglio)")
    r = []
    for nome in ("sco26", "con26", "nuovo", "live26", "1sem25", "2sem25"):
        if nome not in esiti:
            continue
        e = esiti[nome]
        r.append({"periodo": nome, "op base": e["base_op"], "op regola": e["regola_op"],
                  "op motore": e["motore_op"],
                  "op permutazioni (min-max)": f"{e['caso_op_min']:,}-{e['caso_op_max']:,}",
                  "scarto % dal base": round((e["regola_op"] / max(e["base_op"], 1) - 1) * 100, 2)})
    log.info("\n" + pd.DataFrame(r).to_string(index=False))
    log.info("")
    log.info("  CONTRO LE PERMUTAZIONI CASUALI DELLA CODA:")
    r = []
    for nome, e in esiti.items():
        r.append({"periodo": nome, "base $": e["base_pnl"], "regola $": e["regola_pnl"],
                  "motore $": e["motore_pnl"], "caso mediana": e["caso_mediana"],
                  "caso 5°": e["caso_5pct"], "caso 95°": e["caso_95pct"],
                  "perc. regola": e["percentile"], "perc. motore": e["percentile_motore"],
                  "p": e["p"], "appaiata $": e["appaiato"]["diff"], "t": e["appaiato"]["t"]})
    log.info("\n" + pd.DataFrame(r).to_string(index=False))
    log.info("")
    log.info("  IL TETTO DELLA LEVA — l'ORACOLO BARA (ordina sul guadagno vero): non è un")
    log.info("  candidato, è quanto potrebbe valere al massimo scegliere meglio chi entra:")
    r = []
    for nome, e in esiti.items():
        r.append({"periodo": nome, "base $/op": e["base_medio"], "regola $/op": e["regola_medio"],
                  "ORACOLO $/op": e["oracolo_medio"], "ORACOLO $": e["oracolo_pnl"],
                  "op oracolo": e["oracolo_op"]})
    log.info("\n" + pd.DataFrame(r).to_string(index=False))
    log.info("")
    log.info("  QUANTI GIORNI SERVIREBBERO (|t| = 2 con la media e la dispersione misurate):")
    r = []
    for nome, e in esiti.items():
        p = e["potenza"]
        r.append({"periodo": nome, "giorni": p["giorni"], "media $/g": p["media_giorno"],
                  "sd $/g": p["sd_giorno"], "t": p["t"],
                  "giorni per |t|=2": p["giorni_servono"] or "∞",
                  "anni": p["anni_servono"] or "∞"})
    log.info("\n" + pd.DataFrame(r).to_string(index=False))
    log.info("")
    log.info("  TRE AVVERTENZE, SEMPRE:")
    for a in AVVERTENZE_ORDINE:
        log.info(f"    ⚠️ {a}")
    log.info("")
    log.info(f"  VERDETTO: {esito.upper()}")
    for mo in motivi:
        log.info(f"    · {mo}")
    log.info("=" * 110)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--regola", help="nome del file in regole/ senza .py (giudica un FILTRO)")
    ap.add_argument("--ordine", help="nome del file in regole/ senza .py che dichiara una "
                                     "priorita(d, m) invece di una tiene(d, m): giudica un "
                                     "ORDINAMENTO (chi vince i 10 posti) contro permutazioni "
                                     "casuali della coda, a pari numero di operazioni")
    ap.add_argument("--modello", help="checkpoint di un altro predittore: nome sotto models/ "
                                      "o percorso (giudica una GRIGLIA contro quella in produzione)")
    ap.add_argument("--fine-addestramento", dest="fine_addestramento",
                    help="data ISO di fine addestramento del modello: obbligatoria per un "
                         "verdetto positivo su una griglia (nessun checkpoint la registra)")
    ap.add_argument("--sopra", help="giudica il FILTRO sopra la griglia di questo modello "
                                    "invece di quella in produzione (es. "
                                    "models/predittore_gbm_15m_h2.pkl per un filtro di gbm_fisso)")
    ap.add_argument("--sopra-soglia", dest="sopra_soglia", type=float,
                    help="soglia della griglia di --sopra; senza, la soglia_5 di quel modello")
    ap.add_argument("--ripetizioni", type=int, default=RIPETIZIONI)
    ap.add_argument("--veloce", action="store_true", help="30 tagli e solo il 2026 (sviluppo)")
    ap.add_argument("--no-quaderno", action="store_true", help="non scrivere il verdetto")
    args = ap.parse_args()
    if not args.regola and not args.modello and not args.ordine:
        ap.error("serve --regola <nome> (un filtro), --ordine <nome> (un ordinamento) "
                 "oppure --modello <checkpoint> (una griglia)")

    ripetizioni = 30 if args.veloce else args.ripetizioni
    anni = [2026] if args.veloce else [2026, 2025]

    if args.regola:
        regola = carica_regola(args.regola)

        t0 = time.time()
        log.info("=" * 86)
        log.info(f"BANCO · regola '{regola.NOME}' · {ripetizioni} tagli casuali · anni {anni} "
                 f"· griglia {nome_griglia(args.sopra)}")
        esiti, tenuta = giudica(regola, anni, ripetizioni, args.sopra, args.sopra_soglia)
        esito, motivi = verdetto(esiti, tenuta)
        stampa(regola, esiti, tenuta, esito, motivi)

        if not args.no_quaderno:
            quaderno.scrivi({
                "nome": regola.NOME,
                "autore": getattr(regola, "AUTORE", "?"),
                "ipotesi": regola.IPOTESI,
                "perche": getattr(regola, "PERCHE", ""),
                "esito": esito,
                "motivo": " | ".join(motivi),
                "misurato_su": nome_griglia(args.sopra),
                "tenuta": tenuta,
                "periodi": esiti,
                "ripetizioni": ripetizioni,
                "fonte": "banco.py",
            })
            log.info(f"  verdetto scritto nel quaderno ({quaderno.QUADERNO.name})")
        log.info(f"  fatto in {time.time() - t0:.0f}s")

    if args.ordine:
        regola = carica_ordine(args.ordine)

        t0 = time.time()
        log.info("=" * 110)
        log.info(f"BANCO · ORDINAMENTO '{regola.NOME}' · {ripetizioni} permutazioni casuali "
                 f"della coda · anni {anni} · griglia {nome_griglia(args.sopra)}")
        esiti, info = giudica_ordine(regola, anni, ripetizioni, args.sopra, args.sopra_soglia)
        esito, motivi = verdetto_ordine(esiti, info)
        stampa_ordine(regola, esiti, info, esito, motivi)

        if not args.no_quaderno:
            quaderno.scrivi({
                "nome": regola.NOME,
                "autore": getattr(regola, "AUTORE", "?"),
                "ipotesi": regola.IPOTESI,
                "perche": getattr(regola, "PERCHE", ""),
                "esito": esito,
                "motivo": " | ".join(motivi),
                "misurato_su": nome_griglia(args.sopra),
                # la famiglia e il metro: un verdetto di ordinamento NON si può rileggere
                # accanto a uno di filtro, perché il metro è un altro (permutazioni della
                # coda invece di tagli casuali) e il base è un altro (alfabetico invece di
                # motore). Chi rilegge il quaderno deve vederlo dalla voce, non dedurlo.
                "leva": "ordinamento",
                "metro": info["metro"],
                "ordine_base": info["ordine_base"],
                "ordinamento": info["anni"],
                "avvertenze": list(AVVERTENZE_ORDINE),
                "periodi": esiti,
                "ripetizioni": ripetizioni,
                "fonte": "banco.py --ordine",
            })
            log.info(f"  verdetto scritto nel quaderno ({quaderno.QUADERNO.name})")
        log.info(f"  fatto in {time.time() - t0:.0f}s")

    if args.modello:
        t0 = time.time()
        nome = (nome_griglia(args.modello) if str(args.modello).startswith(posti.PREFISSO_FORMULA)
                else Path(args.modello).stem)
        base = nome_griglia(args.sopra)
        log.info("=" * 110)
        log.info(f"BANCO · griglia '{nome}' contro '{base}' · "
                 f"{ripetizioni} griglie finte · anni {anni}")
        esiti, info = giudica_griglia(args.modello, anni, ripetizioni, args.fine_addestramento,
                                      args.sopra, args.sopra_soglia)
        esito, motivi = verdetto_griglia(esiti, info)
        stampa_griglia(esiti, info, esito, motivi)

        if not args.no_quaderno:
            quaderno_griglia({
                "nome": f"griglia:{nome}",
                "autore": "banco.py --modello",
                "ipotesi": f"il predittore {nome} prevede meglio di {base}, "
                           f"sulla stessa griglia e sugli stessi giorni",
                "perche": "confronto appaiato fra due griglie di previsioni, a pari selettività "
                          "e a pari numero di operazioni",
                "esito": esito,
                "motivo": " | ".join(motivi),
                # la griglia di riferimento del confronto: il lato VECCHIO (`formule_atr` se
                # non si passa --sopra), il lato nuovo è in `modello`
                "misurato_su": base,
                "fine_addestramento": info["fine_addestramento"],
                "potenza": {
                    "giorni_disponibili": giorni_disponibili(info),
                    **{p: esiti[p]["potenza"] for p in esiti if "potenza" in esiti[p]},
                },
                "modello": info["modello"],
                "griglia": info["anni"],
                "avvertenze": list(AVVERTENZE_GRIGLIA),
                "periodi": esiti,
                "ripetizioni": ripetizioni,
                "fonte": "banco.py --modello",
            })
            log.info(f"  verdetto scritto nel quaderno ({quaderno.QUADERNO.name})")
        log.info(f"  fatto in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
