#!/bin/bash
# notify.sh "<message>"  Post to the ntfy topic; macOS notification if the post fails.
# The message must say only that entries are waiting: the public topic is readable by anyone with its name.
source "$(cd "$(dirname "$0")/.." && pwd)/config.sh"
msg="${1:-Locals Only: queue entries are waiting}"
topic="$(cat "$NTFY_TOPIC_FILE" 2>/dev/null)"
code=000
[ -n "$topic" ] && code=$(curl -s -m 20 -o /dev/null -w '%{http_code}' -H "Title: Locals Only" -d "$msg" "$NTFY_SERVER/$topic")
if [ "$code" = 200 ]; then echo "ntfy: 200"; exit 0; fi
osascript -e "display notification \"$msg\" with title \"Locals Only\"" 2>/dev/null
echo "ntfy: failed ($code), sent macOS notification"; exit 1
