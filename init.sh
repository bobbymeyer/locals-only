#!/bin/bash
# init.sh          fast mode, every session start: ComfyUI health, vault queue write, repo.
# init.sh --full   everything: toolchain, model files, LoRAs, browser, ffmpeg, VGM renderer,
#                  gh scopes, one real Krea 2 test generation and one ntfy test push.
# Missing items become Ask Queue rows (never duplicated). Exit 1 only if the queue write gate fails.
set -u
cd "$(dirname "$0")"
source ./config.sh
mkdir -p "$STATE" checks
MODE=fast; [ "${1:-}" = "--full" ] && MODE=full
fail=0; missing=()
ok()   { printf '  ok    %s\n' "$*"; }
bad()  { printf '  MISS  %s\n' "$*"; }
queue(){ scripts/queue.sh add "$@"; }

echo "init.sh ($MODE) $(date '+%F %T')"

# ComfyUI: health check only, never a second copy.
comfy_ok() { curl -s -m 10 -o /dev/null -w '%{http_code}' "$COMFY_URL/system_stats" | grep -q 200; }
if comfy_ok; then
  ok "ComfyUI $COMFY_URL ($(curl -s -m 10 "$COMFY_URL/system_stats" | jq -r .system.comfyui_version))"
else
  launchctl kickstart -k "gui/$(id -u)/$COMFY_JOB" 2>/dev/null; sleep 20
  if comfy_ok; then ok "ComfyUI restarted with launchctl kickstart"
  else bad "ComfyUI down"; missing+=(comfyui)
    queue "ComfyUI down" "Check the com.bobbymeyer.comfyui job on the Studio (runbook step 8)" "Image work (phases 4b, 5, 6) needs it" "init.sh health check and one launchctl kickstart failed"
  fi
fi

# Vault queue write: hard gate.
if scripts/queue.sh write-test; then ok "vault Ask Queue writable"
else
  bad "vault Ask Queue not writable"; fail=1
  scripts/queue.sh add "Vault access" "Run run.sh once from Terminal and approve the file-access prompt, or give the terminal app Full Disk Access" "Agents can't write the Ask Queue in the iCloud vault" "init.sh write test failed"
fi

# Repo.
if git rev-parse --is-inside-work-tree >/dev/null 2>&1 && jq -e 'length>=19' feature_list.json >/dev/null; then
  ok "repo $(git rev-parse --short HEAD 2>/dev/null || echo no-commit), feature_list.json $(jq length feature_list.json) items, $(jq '[.[]|select(.passes)]|length' feature_list.json) passing"
else bad "repo or feature_list.json"; fail=1; fi

if [ "$MODE" = full ]; then
  ver=$(curl -s -m 10 "$COMFY_URL/system_stats" | jq -r .system.comfyui_version 2>/dev/null)
  if [ -n "$ver" ] && [ "$(printf '%s\n0.26.0\n' "$ver" | sort -V | head -1)" = 0.26.0 ] && \
     curl -s -m 20 "$COMFY_URL/object_info/CLIPLoader" | grep -q krea2; then ok "ComfyUI $ver with Krea 2 support"
  else bad "ComfyUI Krea 2 support"; missing+=(krea2-support); fi

  for f in diffusion_models/krea2_turbo_bf16.safetensors text_encoders/qwen3vl_4b_bf16.safetensors vae/qwen_image_vae.safetensors; do
    if [ -s "$KREA_DIR/$f" ]; then ok "Krea 2 file $f"; else bad "Krea 2 file $f"; missing+=("$f")
      queue "Krea 2 file missing" "Restore $f (~/models/krea-2/fetch.sh)" "No image generation without it" "init.sh --full"; fi
  done

  # Shortlisted LoRAs (roadmap: L1 to L4). Matched by file name in ~/models/krea-2/loras.
  lora() { find "$KREA_DIR/loras" -type f -iname "$2" | head -1 | grep -q . && ok "LoRA $1" || { bad "LoRA $1"; missing+=("LoRA $1"); }; }
  lora "L1 Pixel Art 16-Bit 5x5" "*PixelArt*Krea2*"
  lora "L2 QPixel V2" "qpixel*v2*"
  lora "L3 Sint Pixel" "sint-pixel*"
  lora "L4 PIXELATE 1991" "pixelate-1991*"
  if printf '%s\n' "${missing[@]:-}" | grep -q 'LoRA L1'; then
    queue "LoRA L1 download" "Download Pixel Art 16-Bit Style (5x5 Grid), civitai.com/models/2890305 (file PixelArt_One_Token_128_Krea2T_8x8_M_V1_krea2_3264755_epoch_10.safetensors, sha256 c76ba596…f81f) into ~/models/krea-2/loras/Style/" "CivitAI needs a login; CivArchive only links back to CivitAI. The bake-off (4b) runs without it" "3 tries: CivArchive page, CivitAI download (redirects to login), Hugging Face search. L2, L3, L4 are installed"
  fi

  # Scriptable browser.
  if node -e "require('playwright').chromium.launch().then(b=>b.close())" >/dev/null 2>&1; then ok "Playwright Chromium $(node -p "require('playwright/package.json').version")"
  else bad "scriptable browser"; missing+=(browser)
    queue "Scriptable browser" "Run npm ci && npx playwright install chromium in ~/dev/locals-only" "Frame capture and QA drive a browser" "init.sh --full launch failed"; fi

  command -v ffmpeg >/dev/null && command -v ffprobe >/dev/null && ok "ffmpeg $(ffmpeg -version | head -1 | awk '{print $3}')" || { bad ffmpeg; missing+=(ffmpeg)
    queue "ffmpeg" "brew install ffmpeg" "Phase 9 video" "init.sh --full"; }

  # VGM renderer: render a one-second SN76489 tone.
  if [ -x "$VGM2WAV" ] && python3 scripts/make_test_vgm.py "$STATE/test.vgm" && "$VGM2WAV" "$STATE/test.vgm" "$STATE/test.wav" >/dev/null 2>&1 && [ "$(stat -f%z "$STATE/test.wav")" -gt 10000 ]; then
    ok "VGM renderer (libvgm vgm2wav) rendered test.vgm"
  else bad "VGM renderer"; missing+=(vgm)
    queue "VGM renderer" "Build libvgm's vgm2wav into ~/dev/locals-only/.tools/bin (cmake)" "Phase 7c renders the music" "init.sh --full render test failed"; fi

  # gh: signed in, blog repo access, workflow scope, Pages permission (admin).
  if gh auth status >/dev/null 2>&1; then
    scopes=$(gh auth status 2>&1 | grep -i 'token scopes' | sed 's/.*: //')
    perm=$(gh repo view bobbymeyer/bobbymeyerdotcom --json viewerPermission -q .viewerPermission 2>/dev/null)
    [ "$perm" = ADMIN ] && ok "gh: blog repo access ADMIN (can enable Pages on own repos)" || { bad "gh blog access ($perm)"; missing+=(gh-blog); }
    if echo "$scopes" | grep -q "'workflow'"; then ok "gh workflow scope"
    else bad "gh workflow scope (has $scopes)"; missing+=(gh-workflow)
      queue "gh workflow scope" "On the Studio run: gh auth refresh -h github.com -s workflow (opens a browser)" "Phase 8 pushes a GitHub Actions workflow; pushing .github/workflows needs this scope" "init.sh --full: gh is signed in as bobbymeyer with repo scope and ADMIN on the blog repo; workflow scope missing"; fi
  else bad "gh not signed in"; missing+=(gh)
    queue "gh login" "gh auth login -s workflow on the Studio" "Phase 8 deploy" "init.sh --full"; fi

  # One small real Krea 2 generation.
  if [[ " ${missing[*]:-} " != *" comfyui "* ]]; then
    echo "  ..    Krea 2 test generation (can take several minutes)"
    if out=$(python3 scripts/comfy_test.py --host "$COMFY_URL" --out checks --timeout 1800); then ok "Krea 2 test generation: $out"
    else bad "Krea 2 test generation: $out"; missing+=(krea2-gen)
      queue "Krea 2 test generation" "Look at ComfyUI's log (~/Library/Logs/comfyui.log)" "Image phases need it" "init.sh --full: $out"; fi
  fi

  # One ntfy test push, first --full run only.
  if [ ! -f "$STATE/ntfy_tested" ]; then
    if scripts/notify.sh "Locals Only: test push from init.sh. Queue digests will come to this topic."; then date '+%F %T' > "$STATE/ntfy_tested"; ok "ntfy test push"
    else bad "ntfy test push (macOS notification sent)"; missing+=(ntfy); fi
  else ok "ntfy tested $(cat "$STATE/ntfy_tested")"; fi
fi

printf '%s\n' "${missing[@]:-}" | grep -v '^$' > "$STATE/init_missing.txt"
echo "init.sh: missing=${#missing[@]} gate=$([ $fail = 0 ] && echo pass || echo FAIL)"
exit $fail
