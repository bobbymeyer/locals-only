#!/bin/bash
# run.sh: the Locals Only runner. Start it from Terminal inside tmux, never from launchd
# (LaunchAgents can't read the iCloud vault).
#
# Loop: health-check ComfyUI, check the usage cap, start one fresh `claude -p` session with
# standing-prompt.md in bypass mode (never --bare), log it to run.log, repeat.
# Stops when every v1 item passes, when AGENT_STOP exists, after 3 sessions in a row with no
# new commit and no WAITING file, or at the usage cap. A weekly reset re-baselines without stopping.
# While WAITING exists it checks QUEUE.md every 10 minutes for "answered:" rows, without the model.
# Sends at most one ntfy digest an hour, 7 am to 5 pm Pacific, when new queue entries appear.
set -u
cd "$(dirname "$0")"
source ./config.sh
mkdir -p "$STATE" logs

# Keep the Studio awake for the whole run.
if [ -z "${CAFFEINATED:-}" ]; then CAFFEINATED=1 exec caffeinate -i "$0" "$@"; fi

LOG=run.log
USAGE="$STATE/usage.json"            # last seven_day reading: {pct, resets_at, at}
BASE="$STATE/usage_baseline.json"    # S, cap, resets_at for this run
SESSIONS="$STATE/session_count"      # sessions in this run (fallback cap)
FALLBACK_CAP=60
MODEL="${LOCALS_MODEL:-sonnet}"      # mid-tier default (roadmap rule 13)

log() { printf '%s %s\n' "$(date '+%F %T')" "$*" | tee -a "$LOG"; }

# --- helpers ---------------------------------------------------------------
comfy_ok() { curl -s -m 10 -o /dev/null -w '%{http_code}' "$COMFY_URL/system_stats" | grep -q 200; }

comfy_check() {
  comfy_ok && return 0
  log "ComfyUI down; launchctl kickstart"
  launchctl kickstart -k "gui/$(id -u)/$COMFY_JOB" 2>/dev/null; sleep 30
  comfy_ok && { log "ComfyUI back"; return 0; }
  scripts/queue.sh add "ComfyUI down" "Check the com.bobbymeyer.comfyui job on the Studio (runbook step 8)" "Image work (phases 4b, 5, 6) needs it" "run.sh health check and one launchctl kickstart failed" >/dev/null
  log "ComfyUI still down; sessions continue on non-image work"
}

v1_done() { jq -e '[.[]|select(.scope=="v1")]|all(.passes)' feature_list.json >/dev/null; }

open_count() { awk '/^## Open/{f=1;next} /^## /{f=0} f && /^\| /' "$QUEUE" 2>/dev/null | grep -v -e '^| Item |' -e '^| --- ' | wc -l | tr -d ' '; }

# Digest: at most once an hour, 7:00-16:59 Pacific, only when the open count went up.
digest() {
  local h n last_n last_t now
  h=$(TZ=America/Los_Angeles date +%H); h=$((10#$h))
  [ "$h" -ge 7 ] && [ "$h" -lt 17 ] || return 0
  n=$(open_count); now=$(date +%s)
  last_n=$(cat "$STATE/digest_count" 2>/dev/null || echo 0)
  last_t=$(cat "$STATE/digest_time" 2>/dev/null || echo 0)
  [ "$n" -gt "$last_n" ] && [ $((now - last_t)) -ge 3600 ] || { [ "$n" -lt "$last_n" ] && echo "$n" > "$STATE/digest_count"; return 0; }
  scripts/notify.sh "Locals Only: $n queue entries are waiting" >/dev/null && log "digest sent ($n open)"
  echo "$n" > "$STATE/digest_count"; echo "$now" > "$STATE/digest_time"
}

# Usage reading comes from the rate_limit_event in each session's stream-json output.
read_usage_from() {  # $1 = session jsonl
  local ev
  ev=$(grep '"type":"rate_limit_event"' "$1" | grep '"seven_day"' | tail -1)
  [ -n "$ev" ] || return 1
  echo "$ev" | jq -c '{pct: (.rate_limit_info.unifiedWindows.seven_day.utilization * 100 | round), resets_at: .rate_limit_info.unifiedWindows.seven_day.resetsAt, at: now|floor}' > "$USAGE"
}

# Probe usage with a tiny haiku call when there's no reading yet.
probe_usage() {
  local f="$STATE/probe.jsonl"
  claude -p "Reply with the single word ok." --dangerously-skip-permissions --model haiku \
    --output-format stream-json --verbose < /dev/null > "$f" 2>&1
  read_usage_from "$f"
}

# Returns 0 if a session may start; 1 to stop the runner.
usage_gate() {
  local pct resets base_resets cap n
  if [ ! -s "$BASE" ]; then
    probe_usage || true
    if [ -s "$USAGE" ]; then
      pct=$(jq .pct "$USAGE"); resets=$(jq .resets_at "$USAGE")
      cap=$(( pct + (100 - pct) / 2 ))
      jq -n --argjson s "$pct" --argjson c "$cap" --argjson r "$resets" '{S:$s, cap:$c, resets_at:$r, mode:"percent"}' > "$BASE"
      log "usage baseline S=$pct% cap=$cap% (weekly resets $(date -r "$resets" '+%a %F %H:%M'))"
      printf '%s usage baseline S=%s%% cap=%s%% (rate_limit_event)\n' "$(date '+%F %T')" "$pct" "$cap" >> progress.txt
    else
      jq -n --argjson c $FALLBACK_CAP '{cap_sessions:$c, mode:"sessions"}' > "$BASE"
      log "no usage reading; fallback cap $FALLBACK_CAP sessions"
    fi
  fi
  if [ "$(jq -r .mode "$BASE")" = sessions ]; then
    n=$(cat "$SESSIONS" 2>/dev/null || echo 0)
    if [ "$n" -ge "$(jq .cap_sessions "$BASE")" ]; then
      scripts/queue.sh add "Usage cap" "Answer yes to continue (the runner then sets a new cap), or no" "Fallback cap of $(jq .cap_sessions "$BASE") sessions reached (no usage reading available)" "State saved in progress.txt" >/dev/null
      log "fallback session cap reached; stopping"; return 1
    fi
    return 0
  fi
  [ -s "$USAGE" ] || return 0
  pct=$(jq .pct "$USAGE"); resets=$(jq .resets_at "$USAGE"); base_resets=$(jq .resets_at "$BASE"); cap=$(jq .cap "$BASE")
  if [ "$resets" != "$base_resets" ]; then
    # Bobby, 2026-12-11: don't stop or ask at a weekly reset; re-baseline and keep going.
    # Only the cap (budget expended) stops the run.
    printf '%s weekly window reset; re-baselining without asking (Bobby, 2026-12-11). Previous S=%s%% cap=%s%%\n' \
      "$(date '+%F %T')" "$(jq .S "$BASE")" "$cap" >> progress.txt
    log "weekly window reset; re-baselining without asking"
    rm -f "$BASE"; echo 0 > "$SESSIONS"; usage_gate; return $?
  fi
  if [ "$pct" -ge "$cap" ]; then
    scripts/queue.sh add "Usage cap" "Answer yes to continue (the runner then sets a new cap), or no" "Weekly usage reached the cap: $pct% of a $cap% cap (S=$(jq .S "$BASE")%)" "State saved in progress.txt" >/dev/null
    printf '%s usage cap reached: %s%% >= %s%%\n' "$(date '+%F %T')" "$pct" "$cap" >> progress.txt
    log "usage cap reached ($pct% >= $cap%); stopping"; return 1
  fi
  return 0
}

# A "Usage cap" or "Weekly usage reset" row answered yes clears the baseline so the next gate re-baselines.
handle_cap_answers() {
  local rows
  rows=$(scripts/queue.sh answered | grep -E '^\| (Usage cap|Weekly usage reset) \|' || true)
  [ -n "$rows" ] || return 1
  if echo "$rows" | grep -qi 'answered: *yes'; then
    rm -f "$BASE" "$USAGE"; echo 0 > "$SESSIONS"
    log "Bobby said yes to continue; re-baselining"; return 0
  fi
  return 1
}

# Seconds until a rate-limit reset found in a session log, or 1800.
reset_wait() {
  local r now
  r=$(grep -o '"resetsAt":[0-9]*' "$1" | tail -1 | cut -d: -f2)
  now=$(date +%s)
  if [ -n "$r" ] && [ "$r" -gt "$now" ]; then echo $(( r - now + 60 )); else echo 1800; fi
}

# --- gates before the loop ---------------------------------------------------
log "run.sh start (pid $$)"
if ! scripts/queue.sh write-test; then
  log "vault QUEUE.md is not writable from this terminal. Approve the macOS file-access prompt or give this terminal app Full Disk Access, then start again."
  ./init.sh >/dev/null 2>&1
  exit 1
fi

no_progress=0
while :; do
  [ -f AGENT_STOP ] && { log "AGENT_STOP found; stopping"; break; }
  v1_done && { log "every v1 item passes; stopping"; break; }
  digest

  if [ -f WAITING ]; then
    if scripts/queue.sh answered | grep -q .; then
      log "answer found in QUEUE.md; resuming"; rm -f WAITING
      handle_cap_answers || true
    else
      sleep 600; continue
    fi
  fi

  # A stopped cap waits for Bobby's yes the same way.
  if ! usage_gate; then
    log "waiting for an answer to the usage question (checks every 10 minutes)"
    until handle_cap_answers; do [ -f AGENT_STOP ] && break 2; sleep 600; done
    continue
  fi

  comfy_check

  head_before=$(git rev-parse HEAD 2>/dev/null)
  n=$(( $(cat "$SESSIONS" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$SESSIONS"
  slog="logs/session-$(date +%Y%m%d-%H%M%S).jsonl"
  log "session $n start (model $MODEL)"
  claude -p "$(cat standing-prompt.md)" --dangerously-skip-permissions --model "$MODEL" \
    --output-format stream-json --verbose < /dev/null > "$slog" 2>&1
  rc=$?
  res=$(grep '"type":"result"' "$slog" | tail -1)
  sid=$(echo "$res" | jq -r '.session_id // "?"' 2>/dev/null)
  cost=$(echo "$res" | jq -r '.total_cost_usd // "?"' 2>/dev/null)
  read_usage_from "$slog" && pct=$(jq .pct "$USAGE") || pct="?"
  log "session $n end rc=$rc id=$sid cost_estimate_usd=$cost week=$pct% log=$slog"

  # Rate limit or usage error: not a no-progress failure.
  if grep -qiE '"api_error_status":(429|"rate_limit)|rate_limit_error|usage limit|"status":"rejected"' "$slog"; then
    w=$(reset_wait "$slog")
    if [ "$w" -gt 21600 ] && grep -q '"rateLimitType":"seven_day"' "$slog"; then
      scripts/queue.sh add "Weekly limit" "Answer yes once the weekly limit resets to continue with a new baseline" "The weekly limit was hit; Claude Code won't wait out a weekly reset" "State saved in progress.txt" >/dev/null
      log "weekly limit hit, reset over 6 h away; stopping"; break
    fi
    log "rate limited; sleeping $w s"; echo $((n - 1)) > "$SESSIONS"; sleep "$w"; continue
  fi

  if [ "$(git rev-parse HEAD 2>/dev/null)" != "$head_before" ] || [ -f WAITING ]; then
    no_progress=0
  else
    no_progress=$((no_progress + 1)); log "no new commit and no WAITING ($no_progress/3)"
    if [ "$no_progress" -ge 3 ]; then
      scripts/queue.sh add "Runner stalled" "Look at run.log and logs/ in ~/dev/locals-only, then restart run.sh" "3 sessions in a row made no commit and wrote no WAITING file" "Runner stopped" >/dev/null
      log "3 sessions without progress; stopping"; break
    fi
  fi
done
digest
log "run.sh exit"
