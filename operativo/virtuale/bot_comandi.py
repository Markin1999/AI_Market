"""
Bot Telegram A COMANDO — unico processo di questo progetto che ASCOLTA (gli altri, come
notifiche_telegram.py, parlano soltanto: fire-and-forget). Long-polling su getUpdates:
quando arriva /<nome_conto> risponde mandando il CSV delle transazioni di quel conto
(operativo/stato/virtuali/csv/<nome>.csv) e il riepilogo mese per mese.

All'avvio registra i comandi con setMyCommands: digitando "/" in chat Telegram mostra da
solo l'elenco guidato, senza bisogno di ricordarli.

**Il menù della tornata.** `setMyCommands` è una lista PIATTA: Telegram non ha sottomenù. I
bot delle tornate quindi non si registrano lì (sarebbero 4 voci in più ogni due settimane,
in mezzo ai conti di sempre): si arriva a loro da `/tornate`, che risponde con il blocco
della tornata e una riga di BOTTONI IN LINEA, uno per bot più il confronto appaiato. I
comandi diretti (`/atr_stop_dic26a`) continuano a funzionare scritti a mano — semplicemente
non ingombrano l'elenco.

Per i bottoni questo processo deve saper rispondere anche ai TOCCHI (`callback_query`), non
solo ai messaggi: un bottone a cui non si risponde con answerCallbackQuery continua a girare
sul telefono come se l'app fosse bloccata.

Sicurezza minima: risponde SOLO al TELEGRAM_CHAT_ID configurato in shared/config/.env —
ignora ogni messaggio e ogni tocco da altre chat, anche se qualcuno trova il bot per conto
suo.

Gira come servizio systemd A PARTE (non nello stesso loop di motore_virtuale.py): un
long-poll che aspetta risposte da Telegram non deve mai rallentare il giro dei conti sui
prezzi veri.
"""
import json
import logging
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from operativo import telegram_formato as tf
from operativo.notifiche_telegram import RIFERIMENTO_TORNATA
from shared.io_atomico import scrivi_json_atomico

STATO = ROOT / "operativo" / "stato" / "virtuali"
CSV_DIR = STATO / "csv"
ENV_PATH = ROOT / "shared" / "config" / ".env"
OFFSET_PATH = STATO / "bot_offset.json"

log = logging.getLogger("bot_comandi")

MODELLI_PRINCIPALI = ["occhio_predittore", "formule_curate", "formule_scoperte",
                       "formule_atr", "formule_res", "consenso_grafici_formule",
                       "gbm_barriera", "gbm_fisso", "formule_atr_iex"]
MODELLI_EXTRA = ["gbm_rank", "settori", "settori_iex"]

# I bot delle tornate: il registro è l'unico posto in cui si dichiarano, quindi i nomi si
# leggono da là e non si riscrivono qui (una tornata nuova non deve far toccare questo file).
NOMI_TORNATE = tf.nomi_di_tornata()

# Quello a cui il bot RISPONDE: i conti di sempre più i bot di tornata, scritti a mano.
TUTTI_I_MODELLI = MODELLI_PRINCIPALI + MODELLI_EXTRA + list(NOMI_TORNATE)
# Quello che COMPARE nell'elenco del "/": i conti di sempre più la porta della tornata.
COMANDI_REGISTRATI = MODELLI_PRINCIPALI + MODELLI_EXTRA + ["tornate"]

DESCRIZIONI = {
    "occhio_predittore": "Occhio predittore (VQ-VAE addestrato a prevedere)",
    "formule_curate": "Formule curate (feature scelte a mano)",
    "formule_scoperte": "Formule scoperte (feature trovate da gplearn)",
    "formule_atr": "Formule ATR (target su volatilita)",
    "formule_res": "Formule RES (target su resistenze/livelli)",
    "consenso_grafici_formule": "Consenso grafici+formule (pattern e formule d'accordo)",
    "gbm_barriera": "GBM barriera (LightGBM, etichetta triple-barrier)",
    "gbm_fisso": "GBM fisso (LightGBM, target rendimento fisso)",
    "gbm_rank": "GBM rank (ranking cross-sectional tra i 77 titoli)",
    "settori": "Settori (allocazione per forza settoriale, formule ATR)",
    "formule_atr_iex": "Formule ATR IEX (stessa ricetta allenata sulle candele IEX del live)",
    "settori_iex": "Settori IEX (forza settoriale sopra formule ATR IEX)",
    "tornate": "I bot in prova (stop vero in dollari) e il confronto con formule_atr",
}


def _env():
    env = {}
    if ENV_PATH.exists():
        for line in open(ENV_PATH):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k] = v
    return env


def _leggi_offset():
    if not OFFSET_PATH.exists():
        return 0
    try:
        return json.load(open(OFFSET_PATH)).get("offset", 0)
    except Exception:
        return 0


def _scrivi_offset(offset):
    scrivi_json_atomico(OFFSET_PATH, {"offset": offset})


def _imposta_comandi(token):
    """Registra i comandi su Telegram: digitando "/" l'utente vede l'elenco guidato."""
    comandi = [{"command": m, "description": DESCRIZIONI.get(m, m)} for m in COMANDI_REGISTRATI]
    url = f"https://api.telegram.org/bot{token}/setMyCommands"
    data = json.dumps({"commands": comandi}).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        r.read()
    log.info(f"comandi registrati su Telegram ({len(comandi)}): {', '.join(COMANDI_REGISTRATI)}")
    log.info(f"  fuori elenco, ma funzionanti a mano: {', '.join(NOMI_TORNATE) or 'nessuno'}")


def _get_updates(token, offset, timeout=30):
    params = urllib.parse.urlencode({"timeout": timeout, "offset": offset})
    url = f"https://api.telegram.org/bot{token}/getUpdates?{params}"
    with urllib.request.urlopen(url, timeout=timeout + 10) as r:
        return json.load(r)


def _invia_testo(token, chat_id, testo, html=False, tastiera=None):
    """`html=True` solo per i messaggi che usano <pre>/<b> (riepiloghi e tabelle): gli altri
    restano testo semplice, così un '<' qualsiasi non fa fallire l'invio.
    `tastiera`: righe di bottoni in linea [[{"text":…, "callback_data":…}], …]."""
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    campi = {"chat_id": chat_id, "text": testo}
    if html:
        campi["parse_mode"] = "HTML"
    if tastiera:
        campi["reply_markup"] = json.dumps({"inline_keyboard": tastiera})
    data = urllib.parse.urlencode(campi).encode()
    req = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=10) as r:
        r.read()


def _conferma_tocco(token, callback_id, avviso=None):
    """Chiude il giro sul bottone. Senza questa chiamata Telegram lascia il bottone in
    attesa per qualche secondo e sembra che il bot sia morto."""
    try:
        campi = {"callback_query_id": callback_id}
        if avviso:
            campi["text"] = avviso
        urllib.request.urlopen(urllib.request.Request(
            f"https://api.telegram.org/bot{token}/answerCallbackQuery",
            data=urllib.parse.urlencode(campi).encode(), method="POST"), timeout=10).read()
    except Exception as e:                              # pragma: no cover
        log.info(f"⚠️ answerCallbackQuery fallita ({type(e).__name__}: {e})")


def _invia_csv(token, chat_id, nome, mese=None):
    """Manda il CSV delle transazioni come documento allegato (multipart, solo stdlib
    — niente nuova dipendenza tipo `requests`, stesso stile del resto del progetto).
    `mese` ('YYYY-MM'): manda il file di quel mese invece di quello completo, che cresce
    di ~1.300 righe al mese ed è illeggibile sul telefono (conti.scrivi_csv_mensili)."""
    nome_file = nome if mese is None else f"{nome}_{mese}"
    path = CSV_DIR / f"{nome_file}.csv"
    if not path.exists():
        manca = f"nessun CSV ancora per {nome}" if mese is None else f"nessuna operazione di {nome} nel mese {mese}"
        _invia_testo(token, chat_id, f"⚠️ {manca}")
        return
    url = f"https://api.telegram.org/bot{token}/sendDocument"
    boundary = uuid.uuid4().hex
    corpo = bytearray()

    def campo(nome_campo, valore):
        corpo.extend(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{nome_campo}"\r\n\r\n{valore}\r\n'.encode()
        )

    campo("chat_id", chat_id)
    campo("caption", f"📄 transazioni {nome}" + ("" if mese is None else f" — {mese}"))
    corpo.extend(
        f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{nome_file}.csv"\r\n'
        f'Content-Type: text/csv\r\n\r\n'.encode()
    )
    corpo.extend(path.read_bytes())
    corpo.extend(f"\r\n--{boundary}--\r\n".encode())
    req = urllib.request.Request(
        url, data=bytes(corpo), method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        r.read()


def _nome_comando(testo):
    """Estrae 'formule_atr' da '/formule_atr' o '/formule_atr@NomeBot arg extra'."""
    if not testo.startswith("/"):
        return ""
    return testo[1:].split()[0].split("@")[0] if testo[1:].strip() else ""


def _argomento(testo):
    """Quello che segue il comando: '' | 'tutto' | '09' | '2026-09'."""
    pezzi = testo.split()
    return pezzi[1].strip().lower() if len(pezzi) > 1 else ""


def _mese_chiesto(arg, mesi):
    """Traduce l'argomento in un mese 'YYYY-MM' presente nei dati. '09' = settembre
    dell'anno più recente in cui quel mese esiste; 'YYYY-MM' esatto."""
    if not mesi:
        return None
    if len(arg) == 2 and arg.isdigit():
        candidati = [m for m in mesi if m[5:7] == arg]
        return candidati[-1] if candidati else None
    return arg if arg in mesi else None


# ---------------------------------------------------------------------------
# Il menù della tornata
# ---------------------------------------------------------------------------

def conti_di_tornata():
    """{nome: conto} dei bot di tornata che hanno già uno stato su disco."""
    fuori = {}
    for nome in NOMI_TORNATE:
        c = tf.conto_in_lettura(nome)
        if c.path.exists():
            fuori[nome] = c
    return fuori


def _riferimento_di(nomi):
    """(nome, conto) del riferimento di QUESTI bot, letto dal registro; None se quel conto
    non ha uno stato su disco (una riga a $10.000 non è un riferimento).

    `RIFERIMENTO_TORNATA` è il ripiego, non la risposta: era scritto una volta per tutte
    fuori dal ciclo, e i bot GBM uscivano appaiati con `formule_atr`."""
    r = tf.riferimento_del_gruppo(nomi)
    nome = r[0] if r else RIFERIMENTO_TORNATA
    c = tf.conto_in_lettura(nome)
    return (nome, c) if c.path.exists() else None


def messaggio_tornate():
    """(testo, tastiera) del menù. Niente numeri inventati: se nessun bot ha ancora uno
    stato si dice quello, invece di mostrare quattro conti a $10.000 che sembrano fermi.

    Un blocco e un bottone di confronto PER GRUPPO (famiglia + tornata): con due famiglie
    vive un confronto solo appaierebbe tutti col riferimento della prima."""
    conti = conti_di_tornata()
    if not conti:
        vivi = ", ".join(f"/{n}" for n in NOMI_TORNATE) or "nessuno"
        return (f"🧪 <b>Tornate</b>\nNessun bot ha ancora operazioni: il motore scrive il "
                f"primo stato al primo giro di mercato.\nDichiarati: {vivi}", None)
    pezzi, bottoni = [], []
    for nomi in tf.per_tornata(conti).values():
        rif = _riferimento_di(nomi)
        blocco = tf.blocco_tornata({n: conti[n] for n in nomi}, riferimento=rif,
                                   con_legenda=True)   # la mette subito dopo la tabella
        if blocco:
            pezzi.append(blocco)
        riga = []
        for n in nomi:
            riga.append({"text": tf.etichetta(n), "callback_data": f"tornata:{n}"})
            if len(riga) == 2:
                bottoni.append(riga); riga = []
        if riga:
            bottoni.append(riga)
        if rif:
            # `callback_data` distinto per famiglia: il bottone deve dire anche CON CHI
            # confrontare, altrimenti due famiglie si contendono lo stesso tocco. Il
            # vecchio `tornata:confronto` resta valido in gestisci_tocco — la tastiera di un
            # messaggio vecchio resta toccabile per sempre.
            bottoni.append([{"text": f"confronto con {tf.etichetta(rif[0])}",
                             "callback_data": f"tornata:confronto:{rif[0]}"}])
    return "\n\n".join(pezzi), bottoni


def manda_conto(token, chat_id, nome, arg=""):
    """Il CSV del mese + il riepilogo: la risposta a un comando di conto e a un bottone."""
    conto = tf.conto_in_lettura(nome)
    mesi = list(conto.mesi())
    if arg in ("tutto", "completo", "all"):
        _invia_csv(token, chat_id, nome)                 # il registro intero, come prima
        return
    if arg:
        mese = _mese_chiesto(arg, mesi)
        if mese is None:
            _invia_testo(token, chat_id,
                         f"⚠️ mese non trovato per {nome}. Disponibili: {', '.join(mesi) or 'nessuno'}")
        else:
            _invia_csv(token, chat_id, nome, mese)
        return
    if mesi:
        _invia_csv(token, chat_id, nome, mesi[-1])
    # senza mesi il CSV è un file con la sola intestazione: un allegato da scaricare per
    # leggere "niente". Il riepilogo lo dice già in una riga, e basta quella.
    _invia_testo(token, chat_id, tf.riepilogo_conto(conto) +
                 f"\n/{nome} 09 = un mese · /{nome} tutto = registro completo", html=True)


def gestisci_messaggio(token, chat_id, testo):
    comando = _nome_comando(testo)
    if comando == "tornate":
        msg, tastiera = messaggio_tornate()
        _invia_testo(token, chat_id, msg, html=True, tastiera=tastiera)
    elif comando in TUTTI_I_MODELLI:
        manda_conto(token, chat_id, comando, _argomento(testo))
    elif comando:
        _invia_testo(token, chat_id,
                     f"comando non riconosciuto: /{comando}\nScrivi \"/\" per l'elenco dei "
                     f"conti, oppure /tornate per i bot in prova.")


def gestisci_tocco(token, chat_id, dati):
    """Un bottone del menù: `tornata:<nome>`, `tornata:confronto:<riferimento>`, o il
    vecchio `tornata:confronto` senza coda."""
    if dati.startswith("tornata:confronto"):
        from operativo.virtuale import confronto_tornate
        pezzi = dati.split(":")
        # Il nome del riferimento arriva da fuori e finisce in un percorso di file: si
        # accetta SOLO se il registro lo dichiara. Un `callback_data` inventato non deve
        # poter nominare un file qualsiasi.
        chiesto = pezzi[2] if len(pezzi) > 2 else ""
        if chiesto in tf.riferimenti_dichiarati():
            nomi = [n for n in NOMI_TORNATE
                    if (tf.riferimento_di(n) or ("",))[0] == chiesto]
            testo = confronto_tornate.testo(nomi, chiesto)
        else:
            # `tornata:confronto` nudo è il bottone di prima che ci fosse più di una
            # famiglia: risponde come allora, un blocco per riferimento su tutti i bot.
            testo = confronto_tornate.testo(NOMI_TORNATE)
        _invia_testo(token, chat_id, testo, html=True)
    elif dati.startswith("tornata:"):
        # Solo i nomi della tornata: i bottoni li scrive questo file e `tornata:<nome>` non
        # dovrebbe mai arrivare con un conto di produzione dentro. Accettarli comunque
        # significava rispondere a un `callback_data` che non abbiamo mandato noi, e la
        # tastiera di un messaggio vecchio resta toccabile per sempre.
        nome = dati.split(":", 1)[1]
        if nome in NOMI_TORNATE:
            manda_conto(token, chat_id, nome)
        elif tf.leva(nome):
            # Un bot che il registro non ha più: la tastiera di una tornata chiusa resta
            # toccabile per sempre, e un tocco che non risponde niente si legge come un bot
            # rotto. Il nome dice da sé che era un bot di tornata, quindi lo si può dire.
            _invia_testo(token, chat_id,
                         f"/{nome} non è più fra i bot in corso: la sua tornata è chiusa.\n"
                         f"/tornate mostra quelle di adesso.")


def loop():
    env = _env()
    token, chat_autorizzata = env.get("TELEGRAM_BOT_TOKEN"), env.get("TELEGRAM_CHAT_ID")
    if not token or not chat_autorizzata:
        raise RuntimeError("TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID non configurati in shared/config/.env")
    _imposta_comandi(token)
    offset = _leggi_offset()
    log.info("bot comandi avviato — in ascolto")
    while True:
        try:
            risposta = _get_updates(token, offset)
        except Exception as e:
            log.info(f"⚠️ getUpdates fallita ({type(e).__name__}: {e}), riprovo tra 5s")
            time.sleep(5)
            continue
        for update in risposta.get("result", []):
            offset = update["update_id"] + 1
            tocco = update.get("callback_query")
            msg = tocco.get("message", {}) if tocco else update.get("message", {})
            chat_id = str(msg.get("chat", {}).get("id", ""))
            if chat_id != str(chat_autorizzata):
                continue
            try:
                if tocco:
                    # prima si conferma il tocco, poi si lavora: se la risposta è lenta
                    # (un CSV da mandare) il bottone non deve restare a girare
                    _conferma_tocco(token, tocco["id"])
                    gestisci_tocco(token, chat_id, tocco.get("data", ""))
                else:
                    gestisci_messaggio(token, chat_id, msg.get("text", ""))
            except Exception as e:
                etichetta = tocco.get("data", "") if tocco else msg.get("text", "")
                log.info(f"⚠️ errore rispondendo a '{etichetta}': {type(e).__name__}: {e}")
        _scrivi_offset(offset)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    loop()
