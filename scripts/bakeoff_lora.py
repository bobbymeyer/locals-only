#!/usr/bin/env python3
"""Phase 4b LoRA bake-off. One Ojai frame and one Sterling pose guide go through each installed
16-bit LoRA (and the no-LoRA baseline) at one seed on the running ComfyUI. Writes
assets-src/bakeoff/<case>_<variant>.png and bakeoff/metrics.json. Never starts ComfyUI.
Run with .tools/venv/bin/python. L1 is not installed (queued), so it is absent here."""
import json, os, sys, time, uuid, urllib.request, urllib.parse, io
from PIL import Image
import numpy as np

HOST = os.environ.get("COMFY_URL", "http://studio:8188")
OUT = "assets-src/bakeoff"; os.makedirs(OUT, exist_ok=True)
SEED = 20261211
VARIANTS = {  # name: (lora file, strength, prompt prefix)
    "base": (None, 0, ""),
    "L2_qpixel": ("Style/qpixel-v2-krea2.safetensors", 1.0, ""),
    "L3_sint": ("Style/sint-pixel-krea2-v1.safetensors", 1.0, ""),
    "L4_pixelate": ("Style/pixelate-1991-st4000.safetensors", 1.0, ""),
}
CASES = {
    "plate": dict(src="assets-src/frames/test-block/f003.png", size=(1024, 576), denoise=0.7,
        prompt="16-bit side-scrolling beat 'em up background, sunlit Ojai California main street, Spanish revival arcade storefronts, flat colors, limited palette, pixel art"),
    "sprite": dict(src="assets-src/poseguides/fighter/idle.png", crop=(0, 0, 96, 96), size=(768, 768), denoise=0.85,
        prompt="16-bit beat 'em up character sprite, a man in a loud plaid suit standing idle, side view, plain flat background, limited palette, pixel art"),
}

def api(path, data=None, raw=False):
    r = urllib.request.urlopen(urllib.request.Request(HOST + path, data=data), timeout=60)
    b = r.read(); return b if raw else json.loads(b)

def upload(img, name):
    bio = io.BytesIO(); img.save(bio, "PNG")
    bd = uuid.uuid4().hex
    body = (f'--{bd}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\nContent-Type: image/png\r\n\r\n').encode() + bio.getvalue() + \
           (f'\r\n--{bd}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{bd}--\r\n').encode()
    req = urllib.request.Request(HOST + "/upload/image", data=body, headers={"Content-Type": f"multipart/form-data; boundary={bd}"})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())["name"]

def workflow(imgname, size, denoise, prompt, lora, strength):
    wf = {
     "10": {"class_type": "UNETLoader", "inputs": {"unet_name": "krea2_turbo_bf16.safetensors", "weight_dtype": "default"}},
     "11": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_4b_bf16.safetensors", "type": "krea2", "device": "default"}},
     "12": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
     "20": {"class_type": "LoadImage", "inputs": {"image": imgname}},
     "21": {"class_type": "ImageScale", "inputs": {"image": ["20", 0], "upscale_method": "nearest-exact", "width": size[0], "height": size[1], "crop": "center"}},
     "22": {"class_type": "VAEEncode", "inputs": {"pixels": ["21", 0], "vae": ["12", 0]}},
    }
    m, c = ["10", 0], ["11", 0]
    if lora:
        wf["15"] = {"class_type": "LoraLoader", "inputs": {"model": m, "clip": c, "lora_name": lora, "strength_model": strength, "strength_clip": strength}}
        m, c = ["15", 0], ["15", 1]
    wf["6"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": c, "text": prompt}}
    wf["13"] = {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["6", 0]}}
    wf["3"] = {"class_type": "KSampler", "inputs": {"model": m, "positive": ["6", 0], "negative": ["13", 0], "latent_image": ["22", 0],
        "seed": SEED, "steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": denoise}}
    wf["8"] = {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["12", 0]}}
    wf["9"] = {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": "locals-only/bakeoff"}}
    return wf

def run(wf):
    pid = api("/prompt", json.dumps({"prompt": wf, "client_id": str(uuid.uuid4())}).encode())["prompt_id"]
    t0 = time.time()
    while time.time() - t0 < 900:
        h = api("/history/" + pid)
        if pid in h:
            st = h[pid]["status"]
            if st.get("status_str") == "error": raise RuntimeError(json.dumps(st["messages"])[:600])
            im = [i for n in h[pid]["outputs"].values() for i in n.get("images", [])][0]
            q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im["subfolder"], "type": im["type"]})
            return Image.open(io.BytesIO(api("/view?" + q, raw=True))).convert("RGB")
        time.sleep(3)
    raise TimeoutError(pid)

def metrics(img):
    a = np.asarray(img).astype(int)
    h, w, _ = a.shape
    # palette: distinct colors after 4-bit/channel rounding (ignores JPEG-like noise)
    q = (a >> 4).reshape(-1, 3)
    cols, counts = np.unique(q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2], return_counts=True)
    palette = int((counts > 0.002 * q.shape[0]).sum())
    # grid: for block size k, fraction of kxk aligned blocks whose pixels all lie within 12 of the mean
    best = (0, 1)
    for k in (4, 5, 6, 8, 10, 12, 16):
        hh, ww = h // k * k, w // k * k
        b = a[:hh, :ww].reshape(hh // k, k, ww // k, k, 3)
        spread = (b.max(axis=(1, 3)) - b.min(axis=(1, 3))).max(axis=-1)
        frac = float((spread <= 24).mean())
        best = max(best, (frac, k))
    return {"palette_colors_over_0.2pct": palette, "grid_uniformity": round(best[0], 3), "grid_px": best[1]}

if __name__ == "__main__":
    res = {}
    for cname, c in CASES.items():
        im = Image.open(c["src"]).convert("RGB")
        if "crop" in c: im = im.crop(c["crop"])
        name = upload(im, f"bakeoff_{cname}.png")
        for vname, (lora, s, pre) in VARIANTS.items():
            dest = f"{OUT}/{cname}_{vname}.png"
            if os.path.exists(dest) and "--force" not in sys.argv:
                out = Image.open(dest).convert("RGB")
            else:
                out = run(workflow(name, c["size"], c["denoise"], pre + c["prompt"], lora, s)); out.save(dest)
            res[f"{cname}/{vname}"] = metrics(out); print(cname, vname, res[f"{cname}/{vname}"], flush=True)
    json.dump(res, open(f"{OUT}/metrics.json", "w"), indent=1)
