#!/bin/bash
# Queue helpers for the vault QUEUE.md.
#   queue.sh has-open "<item>"                         exit 0 if an open row for <item> exists
#   queue.sh add "<item>" "<needed>" "<why>" "<done so far>"   add a row at the top of Open (skips if already open)
#   queue.sh answered                                  print open rows containing "answered:"
#   queue.sh write-test                                exit 0 if the vault queue folder is writable
# Falls back to QUEUE-LOCAL.md when the vault can't be written.
set -u
source "$(cd "$(dirname "$0")/.." && pwd)/config.sh"

open_rows() { awk '/^## Open/{f=1;next} /^## /{f=0} f && /^\|/' "$QUEUE" 2>/dev/null; }
esc() { printf '%s' "$1" | sed 's/|/\\|/g'; }

case "${1:-}" in
  has-open)
    open_rows | awk -F'|' -v it="$2" '{g=$2; gsub(/^ +| +$/,"",g); s=$(NF-1); gsub(/^ +| +$/,"",s); if (g==it && s!="done") found=1} END{exit !found}'
    ;;
  add)
    item="$2"
    if "$0" has-open "$item"; then echo "queue: '$item' already open"; exit 0; fi
    row="| $(esc "$2") | $(esc "$3") | $(esc "$4") | $(esc "$5") | open |"
    if "$0" write-test; then
      tmp="$(mktemp)"
      awk -v row="$row" '{print} /^## Open/{o=1} o && /^\| --- /{print row; o=0}' "$QUEUE" > "$tmp" && cat "$tmp" > "$QUEUE" && rm -f "$tmp"
      grep -qF "$row" "$QUEUE" && echo "queue: added '$item'"
    else
      [ -f "$QUEUE_LOCAL" ] || printf '# QUEUE-LOCAL\n\nThe vault QUEUE.md could not be written. Move these rows there once access works.\n\n| Item | Needed | Why | Done so far | Status |\n| --- | --- | --- | --- | --- |\n' > "$QUEUE_LOCAL"
      grep -qF "| $(esc "$item") |" "$QUEUE_LOCAL" || echo "$row" >> "$QUEUE_LOCAL"
      osascript -e "display notification \"Vault queue not writable; see QUEUE-LOCAL.md\" with title \"Locals Only\"" 2>/dev/null
      echo "queue: vault not writable, wrote '$item' to QUEUE-LOCAL.md"
    fi
    ;;
  answered)
    open_rows | awk -F'|' '{s=$(NF-1); gsub(/^ +| +$/,"",s); if (s ~ /^answered:/ && s !~ /<your answer>/) print}'
    ;;
  write-test)
    f="$VAULT_PROJECT/.write-test-$$"
    ( printf 'ok' > "$f" && [ "$(cat "$f")" = ok ] && rm -f "$f" && [ -w "$QUEUE" ] ) 2>/dev/null
    ;;
  *) echo "usage: queue.sh has-open|add|answered|write-test"; exit 64;;
esac
