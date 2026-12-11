#!/usr/bin/env python3
"""Submit one small Krea 2 Turbo generation to the running ComfyUI and wait for it.

Usage: comfy_test.py [--host http://studio:8188] [--out DIR] [--timeout SECONDS]
Never starts ComfyUI. Exits 0 and prints the saved image path on success.
"""
import argparse, json, sys, time, urllib.request, urllib.parse, uuid, os

p = argparse.ArgumentParser()
p.add_argument("--host", default=os.environ.get("COMFY_URL", "http://studio:8188"))
p.add_argument("--out", default="checks")
p.add_argument("--timeout", type=int, default=1200)
p.add_argument("--size", type=int, default=512)
a = p.parse_args()

S = a.size
wf = {
    "10": {"class_type": "UNETLoader", "inputs": {"unet_name": "krea2_turbo_bf16.safetensors", "weight_dtype": "default"}},
    "11": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_4b_bf16.safetensors", "type": "krea2", "device": "default"}},
    "12": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
    "6": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["11", 0], "text": "a small sunlit adobe storefront with an arcade, a pink mountain ridge behind it, simple flat colors"}},
    "13": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["6", 0]}},
    "5": {"class_type": "EmptyLatentImage", "inputs": {"width": S, "height": S, "batch_size": 1}},
    "3": {"class_type": "KSampler", "inputs": {"model": ["10", 0], "positive": ["6", 0], "negative": ["13", 0], "latent_image": ["5", 0],
           "seed": int(time.time()) % 2**31, "steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0}},
    "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["12", 0]}},
    "9": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": "locals-only/init_check"}},
}

def get(path):
    with urllib.request.urlopen(a.host + path, timeout=30) as r:
        return json.loads(r.read())

body = json.dumps({"prompt": wf, "client_id": str(uuid.uuid4())}).encode()
req = urllib.request.Request(a.host + "/prompt", data=body, headers={"Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        pid = json.loads(r.read())["prompt_id"]
except urllib.error.HTTPError as e:
    print("submit failed:", e.code, e.read().decode()[:800]); sys.exit(1)

t0 = time.time()
while time.time() - t0 < a.timeout:
    h = get("/history/" + pid)
    if pid in h:
        st = h[pid].get("status", {})
        if st.get("status_str") == "error":
            print("generation error:", json.dumps(st.get("messages", []))[:800]); sys.exit(1)
        imgs = [i for n in h[pid].get("outputs", {}).values() for i in n.get("images", [])]
        if imgs:
            im = imgs[0]
            q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im["subfolder"], "type": im["type"]})
            os.makedirs(a.out, exist_ok=True)
            dest = os.path.join(a.out, "krea2_init_check.png")
            with urllib.request.urlopen(a.host + "/view?" + q, timeout=60) as r, open(dest, "wb") as f:
                f.write(r.read())
            print(f"ok {dest} {int(time.time()-t0)}s prompt_id={pid}"); sys.exit(0)
    time.sleep(5)
print("timeout waiting for", pid); sys.exit(2)
