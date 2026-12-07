"""
Il quaderno: ogni ipotesi mai provata, con il suo verdetto, **per sempre**.

È il pezzo che fa funzionare tutto il resto. Un modello di linguaggio non impara dai dati
nuovi: i pesi sono congelati. Quello che sembra apprendimento è memoria esterna — il modo
in cui Claude "conosce" questo progetto non sono i suoi pesi, è `brain/`. Qui si dà la
stessa cosa all'agente: un registro di ciò che è già stato tentato e com'è finito, così
non ripropone quello che è già morto e ogni corsa parte più informata della precedente.

**Append-only**: un verdetto scritto non si cancella e non si riscrive. Si scrive una riga
per volta con `fsync`, non si riscrive il file intero — un crash non può troncarlo.
Correggere un verdetto significa aggiungerne uno nuovo che cita il precedente
(`sostituisce`), mai modificare la riga vecchia.
"""
import os
import json
from pathlib import Path
from datetime import datetime

QUI = Path(__file__).resolve().parent
QUADERNO = QUI / "quaderno.jsonl"


def leggi():
    """Tutte le voci, in ordine di scrittura. Le righe illeggibili si saltano con nota."""
    if not QUADERNO.exists():
        return []
    voci = []
    for n, riga in enumerate(QUADERNO.read_text().splitlines(), 1):
        riga = riga.strip()
        if not riga:
            continue
        try:
            voci.append(json.loads(riga))
        except json.JSONDecodeError:
            print(f"  ⚠️ quaderno riga {n} illeggibile, saltata")
    return voci


def scrivi(voce):
    """Aggiunge una voce. `nome` ed `esito` sono obbligatori."""
    for k in ("nome", "esito"):
        if not voce.get(k):
            raise ValueError(f"la voce ha bisogno di '{k}'")
    voce.setdefault("data", datetime.now().isoformat(timespec="seconds"))
    QUADERNO.parent.mkdir(parents=True, exist_ok=True)
    with open(QUADERNO, "a") as fh:
        fh.write(json.dumps(voce, ensure_ascii=False, default=str) + "\n")
        fh.flush()
        os.fsync(fh.fileno())
    return voce


def nomi_provati():
    """I nomi già usati: l'agente non deve riproporre un'ipotesi già nel quaderno."""
    return {v.get("nome") for v in leggi() if v.get("nome")}


# ---------------------------------------------------------------------------
# le annotazioni: aggiungere un campo alle voci vecchie senza riscriverle
# ---------------------------------------------------------------------------
# Dalla tornata dic26b ogni verdetto porta `misurato_su`, cioè su quale griglia di
# previsioni è stato misurato. Le 184 voci scritte prima non ce l'hanno, e il quaderno è
# append-only: non si riscrive una riga per aggiungerci un campo.
#
# Si aggiunge invece UNA voce di tipo `annotazione`, che dice "le voci fino alla riga N
# valgono per la griglia X". `leggi_annotato()` la applica in lettura. Il file resta la
# storia vera di quello che è stato scritto quando è stato scritto; il campo arriva a chi
# legge senza che nessuno abbia toccato il passato.

TIPO_ANNOTAZIONE = "annotazione"


def annota(campo, valore, motivo, fino_a_riga=None, nomi=None, autore="?"):
    """Aggiunge un'annotazione: `campo = valore` per le voci che indica.

    Si sceglie il bersaglio in uno dei due modi (almeno uno è obbligatorio):
      `fino_a_riga`  tutte le voci fino a quella riga del file (per un'epoca intera)
      `nomi`         solo le voci con quei nomi (per una voce singola, o poche)

    Non modifica nessuna riga esistente: scrive una riga in più, come ogni altra voce.
    """
    if fino_a_riga is None and not nomi:
        raise ValueError("un'annotazione ha bisogno di 'fino_a_riga' o di 'nomi'")
    voce = {"nome": f"{TIPO_ANNOTAZIONE}:{campo}",
            "esito": TIPO_ANNOTAZIONE,
            "tipo": TIPO_ANNOTAZIONE,
            "campo": campo,
            "valore": valore,
            "motivo": motivo,
            "autore": autore}
    if fino_a_riga is not None:
        voce["fino_a_riga"] = int(fino_a_riga)
    if nomi:
        voce["nomi"] = list(nomi)
    return scrivi(voce)


def leggi_annotato():
    """Le voci con le annotazioni applicate: il campo c'è anche dove non era stato scritto.

    Una voce che porta già il campo per conto suo non viene toccata — l'annotazione
    riempie solo i buchi, mai sovrascrive quello che il banco ha misurato.
    """
    voci = leggi()
    for v in voci:
        if v.get("tipo") != TIPO_ANNOTAZIONE:
            continue
        campo, valore = v.get("campo"), v.get("valore")
        if not campo:
            continue
        nomi = set(v.get("nomi") or ())
        fino = v.get("fino_a_riga")
        bersagli = voci[:min(int(fino), len(voci))] if fino is not None else voci
        for w in bersagli:
            if w.get("tipo") == TIPO_ANNOTAZIONE:
                continue
            if nomi and w.get("nome") not in nomi:
                continue
            w.setdefault(campo, valore)
    return voci


def senza(campo):
    """Le voci a cui, annotazioni comprese, quel campo manca ancora.

    Serve a non accorgersi per caso che un verdetto è stato scritto senza dire su quale
    griglia era misurato: lo si chiede, invece di sperarlo.
    """
    return [v for v in leggi_annotato()
            if v.get("tipo") != TIPO_ANNOTAZIONE and campo not in v]


def riassunto(limite=None):
    """Il quaderno in forma leggibile, da mettere nel contesto dell'agente."""
    voci = leggi()
    if not voci:
        return "Il quaderno è vuoto."
    per_esito = {}
    for v in voci:
        per_esito.setdefault(v.get("esito", "?"), []).append(v)
    righe = [f"QUADERNO: {len(voci)} ipotesi registrate "
             + " · ".join(f"{k}: {len(x)}" for k, x in sorted(per_esito.items())), ""]
    mostrate = voci if limite is None else voci[-limite:]
    for v in mostrate:
        testo = v.get("ipotesi") or v.get("motivo") or ""
        righe.append(f"[{v.get('esito','?'):14}] {v.get('nome','?'):28} {testo[:110]}")
        if v.get("motivo") and v.get("ipotesi"):
            righe.append(f"{'':17}└─ {v['motivo'][:110]}")
    if limite is not None and len(voci) > limite:
        righe.insert(2, f"(mostrate le ultime {limite} di {len(voci)}; "
                        f"usa quaderno.leggi() per tutte)")
    return "\n".join(righe)


def main():
    print(riassunto())


if __name__ == "__main__":
    main()
