#!/usr/bin/env bash
# Una corsa dell'agente: Claude Code senza interfaccia, sull'abbonamento (nessuna API).
#
# Fase 1: si lancia a mano, quando vuoi. Nessun cron, nessuna chiave, nessun costo oltre
# l'abbonamento. Scrive solo dentro training/decisione/evoluzione/.
#
#   bash training/decisione/evoluzione/corsa.sh
#
# Nota sui limiti: Marco è su Claude Pro. Una corsa consuma una fetta dei limiti
# settimanali e quindi compete con le sue sessioni. Se diventa un problema, la Fase 2
# sposta il cervello su una chiave API (~€26/mese) e i limiti tornano suoi.
set -euo pipefail

QUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$QUI/../../.." && pwd)"
cd "$ROOT"

if ! command -v claude > /dev/null; then
  echo "claude non trovato nel PATH. Installa Claude Code o lancia l'agente a mano." >&2
  exit 1
fi

# Il modello va SEMPRE fissato qui. Senza --model, `claude -p` erede il modello della
# sessione che lo lancia: il 05/12/2026 la corsa e' morta subito con "There's an issue with
# the selected model (fable[1m])" perche' aveva ereditato un modello non disponibile
# headless. Usare un alias ("opus", "sonnet"), non un id pieno: `claude-opus-5-5` richiede
# Claude Code >= 2.1.280 e qui c'e' la 2.1.168 (`claude update` per cambiarlo).
MODELLO="${MODELLO:-opus}"

REGISTRO="$ROOT/logs/evoluzione_corse"
mkdir -p "$REGISTRO"
QUANDO="$(date +%Y-%m-%d_%H%M)"

echo "corsa dell'agente · $QUANDO · modello $MODELLO · registro in $REGISTRO/$QUANDO.md"

claude -p "$(cat "$QUI/agente.md")

Sei nella cartella $ROOT. Usa ./.venv/bin/python per ogni comando Python.
Comincia leggendo il quaderno. Poi una sola ipotesi, il file in regole/, il banco, e il
resoconto in dieci righe." \
  --model "$MODELLO" \
  --add-dir "$QUI" \
  --allowed-tools "Read" "Grep" "Glob" "Write" "Edit" \
                  "Bash(./.venv/bin/python training/decisione/evoluzione/*)" \
                  "Bash(./.venv/bin/python -c *)" \
  --disallowed-tools "WebSearch" "WebFetch" \
  2>&1 | tee "$REGISTRO/$QUANDO.md"

echo
echo "fatto. Il verdetto è nel quaderno:"
./.venv/bin/python "$QUI/quaderno.py" | tail -5
