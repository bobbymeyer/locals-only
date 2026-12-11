#!/bin/bash
# Status line for runner sessions: saves the weekly usage fields to .state/usage.json.
# Prints a short line; never prints secrets.
dir="$(cd "$(dirname "$0")/.." && pwd)"
in="$(cat)"
mkdir -p "$dir/.state"
printf '%s' "$in" | /usr/bin/jq -c '{at: (now|floor), seven_day: .rate_limits.seven_day, five_hour: .rate_limits.five_hour}' > "$dir/.state/usage.json.tmp" 2>/dev/null \
  && mv "$dir/.state/usage.json.tmp" "$dir/.state/usage.json"
printf '%s' "$in" | /usr/bin/jq -r '"week " + ((.rate_limits.seven_day.used_percentage // "?")|tostring) + "%"' 2>/dev/null
