"""
Il confronto APPAIATO fra i bot di una tornata e il loro riferimento — quello che il
registro dichiara alla loro famiglia (`formule_atr` per la famiglia `atr`, `gbm_fisso` per
`gbmfisso`), non uno scritto qui per tutti.

A cosa serve: dire quanto manca a un verdetto, non dare un verdetto. Due conti si
confrontano in fretta solo se fanno le STESSE operazioni; allora la differenza si misura
operazione per operazione e il rumore comune (il mercato di quel giorno) si cancella. Se le
operazioni in comune sono poche, nessun totale significa niente, per bello che sia: ed è il
caso che si aspetta dal bot col cervello riallenato, perché un predittore diverso sceglie
altre candele — quanto poche lo dirà questo confronto quando il bot avrà operato (al
05/12/2026 i quattro bot non hanno ancora fatto un'operazione: nascono il 07/12). Il METRO
invece condivide col riferimento quasi tutto, perché cambia solo l'uscita.

Perché appaiare sull'OPERAZIONE e non sul giorno: lo stop non cambia quali operazioni si
fanno, cambia come finiscono quelle che sfondano la soglia. Appaiando per giorno la
differenza si annega nelle decine di operazioni identiche di quel giorno; appaiando per
operazione si legge sulle sole che lo stop ha toccato.

Tutto da file già scritti (`<nome>.json`): nessuna simulazione, nessun controfattuale
inventato. "Quanto avrebbe reso questa posizione senza stop" non si stima — lo dice
l'operazione gemella del conto di riferimento, che quella posizione l'ha tenuta fino in fondo.

    python operativo/virtuale/confronto_tornate.py
"""
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from operativo import telegram_formato as tf


def _chiave(t):
    """L'identità di un'operazione: titolo + candela d'ingresso. Due conti che aprono sullo
    stesso titolo alla stessa candela hanno fatto la stessa scommessa."""
    return (t.get("ticker"), str(t.get("ts_entrata")))


def _trade(conto, dal=None):
    tutti = conto.stato["trade"]
    if dal is None:
        return tutti
    soglia = dal.isoformat()
    return [t for t in tutti if t.get("chiusa_il", "")[:10] >= soglia]


def _t_appaiata(differenze_per_giorno):
    """(t, motivo) della differenza media giornaliera.

    `t` è None quando non si può calcolare, e allora `motivo` dice **perché** in due parole.
    Serve perché "n/d" sotto una legenda che dice "serve |t| ≥ 2" si legge "di questo bot non
    sappiamo niente", mentre i due casi vogliono dire il contrario l'uno dell'altro: con un
    giorno solo non c'è ancora dispersione da cui stimare l'errore; con differenze identiche
    ogni giorno la regolarità è massima e la formula divide per zero.
    """
    valori = list(differenze_per_giorno.values())
    n = len(valori)
    if n < 2:
        return None, f"{n} giorno" if n else "mai"
    media = sum(valori) / n
    var = sum((v - media) ** 2 for v in valori) / (n - 1)
    dev = var ** 0.5
    # `var <= 0` non basta: i P/L sono arrotondati a due decimali, ma le somme per giorno no
    # (1.24 + 6.36 = 7.6000000000000005 contro 2.11 + 5.49 = 7.6). Due giorni "uguali al
    # centesimo" danno allora una varianza di 1e-31, positiva, e una t di 1,2e16 — ventun
    # caratteri che sfondano la tabella, e una pretesa di certezza assoluta proprio nel caso
    # in cui non c'è niente da distinguere. La soglia è relativa alla scala dei numeri: una
    # dispersione sotto il decimo di centesimo non è dispersione, è l'aritmetica binaria.
    scala = max(abs(media), max(abs(v) for v in valori), 1.0)
    if var <= 0 or dev <= 1e-6 * scala:
        return None, "uguali"
    return media / (dev / n ** 0.5), ""


def appaia(conto, conto_rif, dal=None):
    """Appaia le operazioni di due conti e misura la differenza."""
    a = {_chiave(t): t for t in _trade(conto, dal)}
    b = {_chiave(t): t for t in _trade(conto_rif, dal)}
    comuni = sorted(set(a) & set(b), key=lambda k: a[k].get("chiusa_il", ""))
    per_giorno = {}
    somma = 0.0
    fermate = 0
    for k in comuni:
        diff = a[k]["pnl"] - b[k]["pnl"]
        somma += diff
        giorno = a[k].get("chiusa_il", "")[:10]
        per_giorno[giorno] = per_giorno.get(giorno, 0.0) + diff
        if str(a[k].get("esito", "")).startswith("stop-"):
            fermate += 1
    t, motivo = _t_appaiata(per_giorno)
    return {"nome": conto.nome, "n_proprie": len(a), "n_riferimento": len(b),
            "comuni": len(comuni), "solo_proprie": len(set(a) - set(b)),
            "solo_riferimento": len(set(b) - set(a)),
            "sovrapposizione": len(comuni) / len(a) * 100.0 if a else 0.0,
            "somma": somma, "media": somma / len(comuni) if comuni else 0.0,
            "fermate_fra_comuni": fermate, "giorni": len(per_giorno),
            "t": t, "motivo_t": motivo}


def riferimento_per(nomi):
    """Il conto di riferimento di questi bot, dal registro; `formule_atr` come ripiego.
    `formule_atr` è il riferimento della famiglia storica: così un registro irraggiungibile
    lascia i messaggi di quella famiglia esattamente come erano."""
    r = tf.riferimento_del_gruppo(nomi)
    return r[0] if r else "formule_atr"


def confronto(nomi, nome_rif=None, dal=None):
    nome_rif = nome_rif or riferimento_per(nomi)
    conto_rif = tf.conto_in_lettura(nome_rif)
    fuori = []
    for nome in tf.ordina_tornata(nomi):
        c = tf.conto_in_lettura(nome)
        if c.path.exists():
            fuori.append(appaia(c, conto_rif, dal))
    return fuori


def testo(nomi=None, nome_rif=None, dal=None):
    """Il messaggio Telegram del confronto: **un blocco per riferimento**.

    `nome_rif` esplicito = un blocco solo, com'era (lo passa il bottone di una famiglia).
    `nome_rif=None` = i bot si raggruppano per il riferimento che il registro dichiara
    loro: con due famiglie vive, un riferimento solo per tutti appaierebbe i bot GBM con
    `formule_atr` — un numero sbagliato che non sembra sbagliato."""
    nomi = list(nomi or tf.nomi_di_tornata())
    if nome_rif is None and nomi:
        gruppi = {}
        for n in nomi:
            gruppi.setdefault(riferimento_per([n]), []).append(n)
        if len(gruppi) > 1:
            return "\n\n".join(_testo_di(ns, r, dal) for r, ns in gruppi.items())
    return _testo_di(nomi, nome_rif or riferimento_per(nomi), dal)


def _testo_di(nomi, nome_rif, dal=None):
    righe = confronto(nomi, nome_rif, dal)
    if not righe:
        return (f"nessun bot di tornata con operazioni chiuse: il confronto con "
                f"/{nome_rif} comincia dalla prima operazione in comune.")
    corpo = [(tf.etichetta(r["nome"]), r["comuni"], tf.soldi(r["somma"]),
              f"{r['t']:+.2f}" if r["t"] is not None else "—") for r in righe]
    msg = (f"<b>CONFRONTO con /{nome_rif}</b> — appaiato per operazione\n"
           f"{tf.pre(tf.tabella(('bot', 'comuni', 'diff', 't'), corpo))}")
    giorni = max(x["giorni"] for x in righe)
    senza_t = {x["motivo_t"] for x in righe if x["t"] is None and x["motivo_t"]}
    msg += (f"\n<b>comuni</b> = fatte da entrambi, stesso titolo e stessa candela."
            # il verso va detto, non dedotto: "ha reso in più" accanto a un numero negativo
            # è una doppia negazione da sciogliere in testa, sulla riga che è la risposta
            f"\n<b>diff</b> = bot meno riferimento: negativo = il bot ha reso MENO."
            f"\n<b>t</b> = serve |t| ≥ 2 perché non sia caso, su {giorni} "
            f"giorn{'o' if giorni == 1 else 'i'} con operazioni in comune.")
    if senza_t:
        # "—" al posto della t, col motivo detto una volta sotto: dentro la colonna, una
        # parola come "uguali" si legge come un risultato ("ha reso uguale") invece che come
        # "non c'è ancora abbastanza per dirlo".
        perche = {"mai": "nessuna operazione in comune",
                  "1 giorno": "un giorno solo di operazioni in comune",
                  "uguali": "differenze tutte identiche: niente da distinguere"}
        msg += ("\n<b>—</b> = troppo poco per dire qualcosa ("
                + "; ".join(perche.get(x, x) for x in sorted(senza_t)) + ")")
    sovr = ", ".join(f"{tf.etichetta(x['nome'])} {x['sovrapposizione']:.0f}%" for x in righe)
    msg += f"\nquante delle sue operazioni sono comuni: {sovr}"
    # La frase sullo stop vale per il METRO e NON per cervello/doppio: quelli hanno un altro
    # predittore, quindi differiscono anche sulle operazioni che lo stop non ha toccato.
    # Dirla una volta per tutti attribuiva allo stop il risultato di tre bot su quattro.
    metri = [x for x in righe if tf.leva(x["nome"]) == "stop" and x["fermate_fra_comuni"]]
    altri = [x for x in righe if tf.leva(x["nome"]) in ("cervello", "doppio")]
    for x in metri:
        msg += (f"\n{tf.etichetta(x['nome'])}: {x['fermate_fra_comuni']} comuni chiuse "
                "dallo stop, il resto identico — qui la diff È lo stop.")
    if altri:
        msg += ("\n" + ", ".join(tf.etichetta(x["nome"]) for x in altri) +
                ": predittore diverso, differiscono anche dove lo stop non tocca — la loro "
                "diff non è colpa né merito dello stop.")
    return msg


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--dal", default=None, help="AAAA-MM-GG; vuoto = tutta la storia")
    ap.add_argument("--riferimento", default=None,
                    help="vuoto = quello che il registro dichiara a ogni famiglia")
    args = ap.parse_args()
    dal = date.fromisoformat(args.dal) if args.dal else None
    print(testo(nome_rif=args.riferimento, dal=dal))


if __name__ == "__main__":
    main()
