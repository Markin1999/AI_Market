"""
Il collaudo dei messaggi Telegram: li stampa tutti, da stato vero, senza poter mandare
niente a nessuno.

Esiste perché prima l'unico modo di vedere come veniva un messaggio era mandarlo — e in
locale `TELEGRAM_ATTIVO` è spento di proposito (un run di sviluppo sul Mac non deve comparire
sul telefono in mezzo ai numeri veri di Hetzner). Qui non c'è nessuna chiamata di rete: si
importano solo le funzioni che IMPAGINANO, mai quelle che inviano.

    python operativo/prova_telegram.py            # stampa tutto e controlla
    python operativo/prova_telegram.py --stretto  # solo il verdetto

Quattro cose che controlla e che a occhio non si vedono:

1. **La larghezza delle tabelle.** Oltre `LARGHEZZA_MAX` caratteri Telegram manda a capo
   dentro un blocco <pre> sul telefono e le colonne si sfalsano. La prosa fuori dai <pre>
   non conta: quella va a capo fra le parole e si legge.
2. **Quanti messaggi arrivano in un'ora.** Devono essere un conto di produzione a testa più
   UNO per gruppo famiglia+tornata vivo — il motivo per cui il digest è stato rifatto. Con
   due famiglie vive sono 14, non 13: 13 si otterrebbe solo mettendo due esperimenti nello
   stesso messaggio, e 17 è il caso in cui i bot sono rimasti fuori dal registro.
3. **I bot di tornata.** Non hanno ancora storia su disco, quindi menù, blocco e confronto
   si provano su conti FINTI costruiti col vero `ContoVirtuale` in una cartella temporanea.
   I numeri lì sono inventati **per la prova**; nei messaggi veri vengono tutti da file.
   La finzione prende i nomi dal registro e dà a ogni bot il riferimento che il registro
   gli dichiara: così una famiglia nuova entra nella prova da sola, e un bot appaiato col
   riferimento sbagliato si vede qui invece che sul telefono fra un mese.
4. **Il confronto appaiato.** La finzione è costruita in modo da riprodurre il caso che
   conta: operazioni condivise col riferimento in gran parte, tranne qualcuna che lo stop
   chiude in perdita e il riferimento invece recupera. Se l'appaiamento si rompesse, qui si
   vedrebbe come "comuni 0".
"""
import argparse
import dataclasses
import hashlib
import shutil
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from operativo import telegram_formato as tf
from operativo import notifiche_telegram as nt
from operativo import resoconti_periodici as rp
from operativo.virtuale import conti as mod_conti
from operativo.virtuale import confronto_tornate
from operativo.virtuale import tornate
from operativo.virtuale.conti import ContoVirtuale

PRODUZIONE = ["occhio_predittore", "formule_curate", "formule_scoperte", "formule_atr",
              "formule_res", "consenso_grafici_formule", "gbm_barriera", "gbm_fisso",
              "gbm_rank", "settori", "formule_atr_iex", "settori_iex"]

# Quante operazioni condivide col riferimento ogni leva: il METRO quasi tutte (cambia solo
# l'uscita), il FILTRO una parte (ne toglie), il CERVELLO quasi nessuna (decide altro).
# Sono numeri INVENTATI, non misurati: nessuno di questi finisce in un messaggio vero. Il
# loro unico scopo è far uscire ogni riga del messaggio nella forma che avrà davvero, con la
# gerarchia giusta fra le leve.
# Letti con `.get`: una leva nuova nel registro (o un bot senza leva riconosciuta) non deve
# far morire l'unico collaudo che guarda i messaggi senza mandarli — era un `KeyError: None`
# secco, e con lui spariva anche il controllo delle larghezze e il conteggio dei messaggi.
CONDIVISE = {"stop": 20, "filtro": 6, "cervello": 2, "doppio": 2}
STOPPATE = {"stop": 3, "filtro": 1, "cervello": 1, "doppio": 0}
CONDIVISE_ALTRE, STOPPATE_ALTRE = 4, 1      # ripiego per una leva che non è qui sopra


def _conti_reali():
    """Solo i conti che hanno davvero uno stato qui: il resto gira su Hetzner."""
    return {n: ContoVirtuale(n) for n in PRODUZIONE if (tf.STATO / f"{n}.json").exists()}


def _opera(conto, ticker, ts, prezzo, uscita, esito, giorno=None):
    """Apre e chiude subito. `giorno` riscrive `chiusa_il`: serve perché la t appaiata si
    calcola sulle differenze GIORNO per giorno, e una finzione tutta nello stesso istante
    darebbe sempre "t: n/d" — cioè nasconderebbe proprio il numero da controllare."""
    pos = conto.apri(ticker, "buy", prezzo, ts)
    if not pos:
        return
    conto.chiudi(pos, uscita, esito)
    if giorno:
        conto.stato["trade"][-1]["chiusa_il"] = f"{giorno}T15:30:00"


def _impronta_stato():
    """md5 di ogni file dei conti veri: la prova non deve toccarne nemmeno uno.

    Serve perché ci sono cascato: spostare `conti.STATO` sulla cartella temporanea non
    basta, `salva()` scrive ANCHE il CSV leggibile e quello va in `conti.CSV_DIR`, che è
    un'altra variabile. Otto CSV di operazioni inventate sono finiti nella cartella che il
    bot Telegram serve — cioè la prova fabbricava proprio il tipo di file finto che tutto
    questo lavoro serve a non avere.
    """
    out = {}
    for f in sorted((tf.ROOT / "operativo" / "stato" / "virtuali").rglob("*")):
        if f.is_file():
            out[str(f)] = hashlib.md5(f.read_bytes()).hexdigest()
    return out


GIORNI_FINTI = ["2026-12-07", "2026-12-08", "2026-12-09"]


def _bot_tutti_vivi():
    """Il registro con i bot non ancora nati portati a GIORNI_FINTI[0], per la durata della
    finzione. Ritorna la lista vera, da rimettere a posto.

    Perché serve: un bot in attesa della data di nascita (`nato_il` nel futuro) resta fuori
    da `tf.tornate_vive`, quindi il suo gruppo non produce nessun messaggio e il conteggio
    dell'ora non verrebbe mai provato per quel gruppo. La prova deve dire quanti messaggi
    arrivano QUANDO i bot girano, non quanti ne arrivano mentre aspettano una data."""
    vero = tornate.BOT
    tornate.BOT = [b if b.nato_il <= GIORNI_FINTI[0]
                   else dataclasses.replace(b, nato_il=GIORNI_FINTI[0])
                   for b in vero]
    return vero


def _finta_tornata(cartella):
    """I bot dichiarati nel registro e un riferimento finto PER FAMIGLIA, con operazioni
    appaiabili.

    I riferimenti sono finti e non copiati: perché il confronto si veda, le operazioni devono
    avere lo STESSO titolo e la STESSA candela nei due conti, e lo stato vero di
    `formule_atr` qui in locale si ferma ad agosto.

    Uno per famiglia e non uno per tutti: è esattamente il guasto che questa prova deve
    poter vedere. Con un riferimento solo i bot GBM uscirebbero appaiati con `formule_atr`,
    il numero sembrerebbe giusto, e la riga del confronto appaiato — quella per cui la
    tornata esiste — sparirebbe o direbbe un'altra cosa senza nessun avviso.
    """
    mod_conti.STATO = cartella
    mod_conti.CSV_DIR = cartella / "csv"      # senza questa riga i CSV finti finiscono
    mod_conti.CSV_DIR.mkdir(exist_ok=True)    # fra quelli veri, e Telegram li manda
    tf.STATO = cartella
    giorni = GIORNI_FINTI
    nomi = tf.nomi_di_tornata()
    rif_di, rifs = {}, {}
    for nome in nomi:
        r = tf.riferimento_di(nome)
        nome_rif = r[0] if r else nt.RIFERIMENTO_TORNATA
        rif_di[nome] = nome_rif
        rifs.setdefault(nome_rif, ContoVirtuale(nome_rif))
    bots = {nome: ContoVirtuale(nome, stop_dollari=6.0) for nome in nomi}
    for k in range(20):
        giorno = giorni[k % 3]
        ticker, ts = f"AZ{k:02d}", f"{giorno} 15:00:00"
        # i riferimenti tengono fino ai 30 minuti: le prime 3 affondano e risalgono
        for c in rifs.values():
            _opera(c, ticker, ts, 100.0, 100.05 if k >= 3 else 100.10, "30min", giorno)
        for nome, b in bots.items():
            l = tf.leva(nome)
            if k >= CONDIVISE.get(l, CONDIVISE_ALTRE):
                continue
            if k < STOPPATE.get(l, STOPPATE_ALTRE):   # lo stop l'ha chiusa in perdita vera
                # Prezzi di uscita DIVERSI fra le chiusure da stop (99.35 / 99.10 / 99.50):
                # con un prezzo solo le differenze giorno per giorno venivano identiche, la
                # deviazione zero e la t "n/d" — cioè la prova mostrava la riga del confronto
                # senza mai esercitare il numero che la riga deve far controllare.
                _opera(b, ticker, ts, 100.0, (99.35, 99.10, 99.50)[k % 3],
                       b.esito_stop(), giorno)
            else:
                _opera(b, ticker, ts, 100.0, 100.05, "30min", giorno)
    # qualche operazione che il riferimento non ha fatto: altrimenti la sovrapposizione
    # verrebbe 100% per tutti e il numero non direbbe niente
    for nome, b in bots.items():
        for k in range(2 if tf.leva(nome) == "stop" else 5):
            giorno = giorni[k % 3]
            _opera(b, f"SO{k}", f"{giorno} 16:00:00", 50.0, 50.10, "30min", giorno)
    for c in list(bots.values()) + list(rifs.values()):
        c.salva()
        c.snapshot({})
    return bots, rifs, rif_di


def larghezze_di_produzione():
    """Le tabelle a numeri grossi: quelli che la finzione non raggiunge, e il telefono sì.

    Perché non basta misurare i messaggi veri: in locale i conti sono fermi da settembre e i
    bot di tornata non hanno ancora operato, quindi le tabelle escono strette e un `OK` non
    dice niente sul mese prossimo. Qui le colonne si riempiono a mano con le cifre che
    avranno davvero (saldo a quattro-cinque cifre, migliaia di operazioni, 120 stop), così
    la riga che andrà a capo fra sei mesi si vede oggi.

    I nomi e l'etichetta del riferimento vengono dal REGISTRO, non scritti qui: la cella più
    lunga della prima colonna è quella del riferimento, ed è lei a decidere la larghezza.
    Con `ATR (rif)` la tabella sta in 37 caratteri, con `GBM fisso (rif)` va a 43 — quindi
    una famiglia nuova con una sigla troppo lunga deve cadere QUI, non sul telefono.
    """
    def larg(t):
        return max(len(r) for r in t.split("\n"))
    gruppi = tf.per_tornata(tf.nomi_di_tornata())
    fuori = []
    for (fam, tor), nomi_t in gruppi.items():
        r = tf.riferimento_del_gruppo(nomi_t)
        corta = r[1] if r else "?"
        for quando, saldo, op, medio in (("3 mesi", 1234.56, 2550, -6.83),
                                         ("6 mesi, oltre 10.000 operazioni", -12345.67,
                                          10480, -10.25),
                                         ("un anno", 23456.78, 21000, -6.83)):
            scrivi = tf.soldi_colonna([saldo])
            corpo = [(tf.etichetta(x), scrivi(saldo), op, 120, tf.soldi(medio))
                     for x in nomi_t]
            finale = (f"{corta} (rif)", scrivi(saldo), op, "—", "—")
            t = tf.tabella(("bot", "saldo", "op", "stop", "medio"), corpo, finale)
            fuori.append((f"tornata {tor} ({corta}) a numeri di produzione · {quando}",
                          larg(t)))
        # la legenda ha un tetto suo: la prima colonna è l'etichetta della leva (CERVELLO,
        # 8 caratteri) e la seconda la descrizione che il registro dichiara al bot
        fuori.append((f"legenda della tornata {tor} ({corta})",
                      larg(tf.legenda(nomi_t, 6))))
    corpo = [(f"{i:>2}  {tf.etichetta(x)}", tf.soldi(-1234.56), 2550)
             for i, x in enumerate(tf.ETICHETTE, start=1)]
    totale = ("    totale", tf.soldi(-23456.78), 30600)
    fuori.append(("classifica · 12 conti a numeri di produzione",
                  larg(tf.tabella((" #  conto", "giorno", "op"), corpo, totale))))
    return fuori


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stretto", action="store_true", help="solo il verdetto")
    args = ap.parse_args()

    impronta_prima = _impronta_stato()      # prima di tutto: anche solo leggere i conti
    reali = _conti_reali()                  # veri passa da ContoVirtuale, che sa scrivere
    if not reali:
        print("nessun conto con stato locale: niente da provare")
        return 1
    esiti, problemi = [], []
    oggi = date.today()

    def mostra(titolo, testo):
        larg = tf.larghezza_tabelle(testo)
        ok = larg <= tf.LARGHEZZA_MAX
        esiti.append((titolo, larg, ok))
        if not args.stretto:
            print(f"\n{'─' * 62}\n{titolo}  (tabella {larg} car · "
                  f"prosa {tf.larghezza_prosa(testo)} car)\n{'─' * 62}")
            print(testo)

    for titolo, larghezza in larghezze_di_produzione():
        esiti.append((titolo, larghezza, larghezza <= tf.LARGHEZZA_MAX))

    print("=" * 62)
    print("MESSAGGI TELEGRAM — come arrivano sul telefono")
    print(f"tetto delle tabelle: {tf.LARGHEZZA_MAX} caratteri")
    print("=" * 62)

    for nome, conto in reali.items():
        mostra(f"orario · {nome}", tf.messaggio_conto(nome, conto))

    for unita, dal in (("giorno", oggi),
                       ("settimana", oggi - timedelta(days=oggi.weekday())),
                       ("mese", oggi.replace(day=1))):
        mostra(f"classifica · {unita}", rp.messaggio(unita, dal, oggi, reali))

    mostra("riepilogo di un conto (stop = ipotesi)", tf.riepilogo_conto(reali["formule_atr"]))

    stato_vero, csv_vero = tf.STATO, mod_conti.CSV_DIR
    cartella = Path(tempfile.mkdtemp(prefix="prova_telegram_"))
    bot_veri = _bot_tutti_vivi()
    try:
        bots, rifs, rif_di = _finta_tornata(cartella)
        tutti_finti = dict(bots)
        tutti_finti.update(rifs)
        from operativo.virtuale import bot_comandi

        menu, tastiera = bot_comandi.messaggio_tornate()
        mostra("MENÙ /tornate (numeri finti, forma vera)", menu)
        if not args.stretto:
            print("\nbottoni:")
            for riga in tastiera or []:
                print("  [ " + " ] [ ".join(b["text"] for b in riga) + " ]")
        if not tastiera:
            problemi.append("/tornate non ha prodotto bottoni")
        # Un bottone di confronto per famiglia, e ognuno col SUO riferimento nel
        # callback_data: con un bottone solo le famiglie si contenderebbero lo stesso tocco.
        confronti = [b["callback_data"] for riga in (tastiera or []) for b in riga
                     if b["callback_data"].startswith("tornata:confronto")]
        if len(confronti) != len(rifs):
            problemi.append(f"bottoni di confronto: {len(confronti)} per {len(rifs)} "
                            f"riferimenti ({confronti})")

        # Un confronto per riferimento, non uno per tutti: questa è la riga che risponde
        # alla domanda per cui una tornata esiste, e appaiare i bot di una famiglia col
        # riferimento di un'altra la farebbe sparire (`_riga_appaiata` → None, in silenzio).
        for nome_rif in sorted(rifs):
            miei = [n for n in bots if rif_di[n] == nome_rif]
            mostra(f"bottone · confronto appaiato con {nome_rif}",
                   confronto_tornate.testo(miei, nome_rif))
        # Il bottone VECCHIO, senza riferimento nel callback_data: la tastiera di un
        # messaggio di prima che ci fosse più di una famiglia resta toccabile per sempre, e
        # deve rispondere un blocco per riferimento invece di appaiare tutti col primo.
        mostra("bottone VECCHIO · confronto senza riferimento (un blocco per famiglia)",
               confronto_tornate.testo(list(bots)))
        metri = [n for n in bots if tf.leva(n) == "stop"]
        for n in metri:
            mostra(f"riepilogo di un bot di tornata (stop vero) · {n}",
                   tf.riepilogo_conto(bots[n]))
        mostra("classifica · giorno, con la coda della tornata",
               rp.messaggio("giorno", oggi, oggi, tutti_finti))

        # Quanti messaggi arrivano in un'ora: uno per conto di produzione + uno per GRUPPO
        # famiglia+tornata vivo. I conti VERI vanno nel conteggio, altrimenti si verificava
        # "1 + 1 = 2" e il numero che conta — che i 12 restano 12 e ogni tornata ne aggiunge
        # uno solo — non si misurava. `reali` è caricato prima del dirottamento di STATO,
        # quindi il suo stato è quello vero; `tutti_finti` sovrascrive i conti di
        # riferimento con le copie finte, le uniche con operazioni appaiabili ai bot.
        finti_piu_reali = dict(reali)
        finti_piu_reali.update(tutti_finti)
        messaggi = nt.messaggi_orari(finti_piu_reali, None)
        # Il numero atteso si conta dal REGISTRO (nomi e date), non da
        # `separa_tornate`/`per_tornata`: se il conteggio usasse le stesse funzioni che sta
        # provando, un raggruppamento sbagliato tornerebbe "atteso" quanto il risultato.
        # Con i 12 conti e due famiglie vive fa 14; 13 non è raggiungibile se non mettendo
        # due esperimenti nello stesso messaggio, e 17 è "me li sono dimenticati nel
        # registro".
        gruppi_vivi = {(b.nome.split("_")[0], b.nome.split("_")[-1])
                       for b in tornate.vivi()}
        attesi = len(reali) + len(gruppi_vivi)
        if len(messaggi) != attesi:
            problemi.append(f"digest orario: {len(messaggi)} messaggi invece di {attesi} "
                            f"({len(reali)} conti + {len(gruppi_vivi)} gruppi vivi)")
        if not args.stretto:
            print(f"\n{'─' * 62}\ndigest orario su {len(finti_piu_reali)} conti "
                  f"({len(bots)} di tornata, {len(gruppi_vivi)} gruppi vivi): "
                  f"{len(messaggi)} messaggi\n{'─' * 62}")
        for n in metri:
            confronto = confronto_tornate.appaia(bots[n], rifs[rif_di[n]])
            if confronto["comuni"] == 0:
                problemi.append(f"confronto appaiato {n}↔{rif_di[n]}: nessuna operazione "
                                f"in comune")
            if not args.stretto:
                t = confronto["t"]
                print(f"appaiamento {n} ↔ {rif_di[n]}: {confronto['comuni']} comuni, "
                      f"{confronto['sovrapposizione']:.0f}% delle sue, "
                      f"t={t if t is None else round(t, 2)}")
        if not metri:
            problemi.append("nessun bot con la leva `stop`: senza il METRO la riga del "
                            "confronto appaiato non esiste")
    finally:
        tornate.BOT = bot_veri
        tf.STATO = stato_vero
        mod_conti.STATO = stato_vero
        mod_conti.CSV_DIR = csv_vero
        shutil.rmtree(cartella, ignore_errors=True)

    cambiati = [f for f, h in _impronta_stato().items() if impronta_prima.get(f) != h]
    scomparsi = [f for f in impronta_prima if f not in _impronta_stato()]
    if cambiati or scomparsi:
        problemi.append(f"la prova ha toccato {len(cambiati) + len(scomparsi)} file dei "
                        f"conti veri: {', '.join((cambiati + scomparsi)[:4])}")

    print(f"\n{'=' * 62}")
    for n, l, ok in esiti:
        # "0 car" si leggeva come una tabella verificata: sono i messaggi che non hanno
        # nessun <pre> (la classifica quando nessuno ha operato), dove non c'è niente da
        # misurare. Dirlo, invece di dare un OK che non ha controllato niente.
        quanto = f"{l:>3} car" if l else "no tab."
        print(f"  {'OK ' if ok else 'NO '} {quanto} · {n}")
    larghi = [n for n, l, ok in esiti if not ok]
    for p in problemi:
        print(f"  NO  {p}")
    if larghi or problemi:
        print(f"\nPROVA FALLITA: {len(larghi)} tabelle troppo larghe, {len(problemi)} altri problemi")
        return 1
    print(f"\nPROVA PASSATA — {len(esiti)} messaggi, tutte le tabelle entro "
          f"{tf.LARGHEZZA_MAX} caratteri")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
