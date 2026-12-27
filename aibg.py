"""Vẽ nền tranh cho phim hoạt hình bằng AI, chạy ngay trên máy (Stable Diffusion qua thư viện diffusers, chip Apple M1).

Chỉ cần chạy MỘT LẦN: python main.py aibg
Ảnh được lưu vào thư mục backgrounds/ (vd park_1.png, rain_2.png). Từ đó mọi video tự dùng nền tranh này thay cho nền
vẽ phẳng; mưa, tuyết, máy quay vẫn chạy chồng lên trên. Không thích tấm nào thì xoá tấm đó rồi chạy lại aibg.
Bạn cũng có thể tự bỏ ảnh dọc 9:16 của mình vào backgrounds/ theo đúng cách đặt tên trên.

Hai cách vẽ (AIBG_ENGINE=auto tự chọn):
  - Ollama: nếu Ollama đã có mô hình vẽ ảnh (ollama pull x/flux2-klein:4b), dùng luôn Ollama, không cần cài thêm gì.
  - diffusers: pip install -r requirements-ai.txt, mô hình Lykon/dreamshaper-8 (CreativeML OpenRAIL-M), tải khoảng 2GB."""
import gc
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

import config as C

W, H = 1080, 1920
GEN_W, GEN_H = 576, 1024  # 9:16, chia hết cho 8

STYLE = ("children's picture book illustration, soft painted cartoon background art, warm pastel colors, "
         "gentle cinematic lighting, highly detailed, clean shapes, eye-level view, horizon line in the middle of the image, "
         "flat ground filling the lower half, empty scene, no people")
NEGATIVE = ("people, person, man, woman, child, character, animal, cat, dog, text, letters, words, watermark, logo, "
            "signature, frame, border, blurry, lowres, jpeg artifacts, deformed, ugly, dark, horror")
PROMPTS = {
    "park": "sunny city park, green lawn in the foreground, trees, flowers, wooden bench, blue sky with fluffy clouds",
    "street": "quiet vietnamese residential street, colorful narrow houses, sidewalk in the foreground, potted plants, "
              "blue sky, daytime",
    "indoor": "cozy living room interior, wooden floor in the foreground, sofa, big window with daylight, plants, "
              "bookshelf, warm light",
    "night": "quiet residential street at night, glowing street lamps, starry sky, moon, warm windows, "
             "empty pavement in the foreground",
    "beach": "tropical beach, golden sand in the foreground, calm turquoise sea, palm trees, bright sunny sky",
    "winter": "snowy park in winter, snow covered ground in the foreground, bare trees with snow, soft white sky",
    "rain": "rainy city street, wet shiny pavement in the foreground, puddles, grey cloudy sky, cozy shop windows",
}


def bg_dir():
    d = Path(C.STICK_BG_DIR)
    return d if d.is_absolute() else C.ROOT / d


def files_for(name):
    """Các ảnh nền đã có cho một loại cảnh (vd park_1.png, park_2.jpg)."""
    d = bg_dir()
    if not d.exists():
        return []
    return sorted(p for p in d.glob(f"{name}_*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")
                  and not p.stem.endswith("_goc"))


def finish(img):
    """Đưa ảnh AI về khung 1080x1920 và làm dịu đi để nhân vật nổi bật: làm mờ nhẹ (như máy quay lấy nét vào nhân vật),
    giảm độ tương phản một chút và tối dần ở các góc."""
    img = img.convert("RGB")
    r = max(W / img.width, H / img.height)
    img = img.resize((round(img.width * r), round(img.height * r)), Image.LANCZOS)
    left, top = (img.width - W) // 2, (img.height - H) // 2
    img = img.crop((left, top, left + W, top + H))
    img = img.filter(ImageFilter.GaussianBlur(1.4))
    img = ImageEnhance.Contrast(img).enhance(0.9)
    img = ImageEnhance.Color(img).enhance(1.05)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse([-W * 0.35, -H * 0.2, W * 1.35, H * 1.2], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(160))
    dark = ImageEnhance.Brightness(img).enhance(0.72)
    return Image.composite(img, dark, mask)


# ---------- Ollama (tính năng vẽ ảnh thử nghiệm trên macOS) ----------
def ollama_has_model():
    """Ollama đang chạy và đã tải mô hình vẽ ảnh chưa."""
    import requests
    try:
        tags = requests.get(f"{C.OLLAMA_HOST}/api/tags", timeout=5).json().get("models", [])
    except Exception:
        return False
    want = C.AIBG_OLLAMA_MODEL
    names = {m.get("name", "") for m in tags} | {m.get("model", "") for m in tags}
    return want in names or (":" not in want and any(n.split(":")[0] == want for n in names))


_OLLAMA_ROUTE = {"route": None}


def _b64_from(js):
    """Lấy ảnh base64 từ câu trả lời của Ollama (mỗi phiên bản trả về một kiểu)."""
    if not isinstance(js, dict):
        return None
    if js.get("image"):
        return js["image"]
    if js.get("images"):
        return js["images"][0]
    d = js.get("data")
    if d and isinstance(d, list) and d[0].get("b64_json"):
        return d[0]["b64_json"]
    return None


def ollama_image(prompt, seed):
    """Vẽ một ảnh bằng Ollama. Tính năng này còn thử nghiệm nên mỗi phiên bản Ollama nhận lệnh ở một cổng khác nhau:
    bản mới dùng /api/generate, bản cũ dùng /v1/images/generations. Thử lần lượt, nhớ cổng nào chạy được."""
    import base64
    import io
    import json
    import requests
    routes = {
        "generate": (f"{C.OLLAMA_HOST}/api/generate",
                     {"model": C.AIBG_OLLAMA_MODEL, "prompt": prompt, "stream": False, "width": GEN_W, "height": GEN_H,
                      "options": {"seed": seed}}),
        "openai": (f"{C.OLLAMA_HOST}/v1/images/generations",
                   {"model": C.AIBG_OLLAMA_MODEL, "prompt": prompt, "size": f"{GEN_W}x{GEN_H}", "response_format": "b64_json"}),
    }
    order = [_OLLAMA_ROUTE["route"]] if _OLLAMA_ROUTE["route"] else ["generate", "openai"]
    errors = []
    for name in order:
        url, body = routes[name]
        try:
            r = requests.post(url, json=body, timeout=1800)
        except requests.RequestException as e:
            raise RuntimeError(f"Không kết nối được Ollama ({e}). Ollama có đang chạy không?")
        if r.status_code == 404:
            errors.append(f"{url.replace(C.OLLAMA_HOST, '')}: 404")
            continue
        if r.status_code >= 400:
            errors.append(f"{url.replace(C.OLLAMA_HOST, '')}: lỗi {r.status_code} {r.text[:200]}")
            continue
        try:
            js = r.json()
        except ValueError:  # có bản trả về nhiều dòng JSON (tiến độ từng bước), ảnh nằm ở dòng cuối
            js = next((json.loads(x) for x in reversed(r.text.strip().splitlines()) if x.strip().startswith("{")), {})
        b64 = _b64_from(js)
        if not b64:
            errors.append(f"{url.replace(C.OLLAMA_HOST, '')}: không có ảnh trong câu trả lời ({str(js)[:150]})")
            continue
        _OLLAMA_ROUTE["route"] = name
        return Image.open(io.BytesIO(base64.b64decode(b64)))
    raise RuntimeError("Ollama không vẽ được ảnh: " + " | ".join(errors) +
                       "\n   👉 Cập nhật Ollama lên bản mới nhất (tải lại ở ollama.com hoặc: brew upgrade ollama), mở lại Ollama "
                       "rồi chạy lại. Thử nhanh trong Terminal: ollama run " + C.AIBG_OLLAMA_MODEL + " \"a red apple\"\n"
                       "   Hoặc vẽ bằng cách khác: đặt AIBG_ENGINE=diffusers trong .env (cần pip install -r requirements-ai.txt).")


def pick_engine():
    eng = C.AIBG_ENGINE
    if eng == "ollama" or (eng == "auto" and ollama_has_model()):
        if not ollama_has_model():
            raise SystemExit(f"Ollama chưa có mô hình vẽ ảnh {C.AIBG_OLLAMA_MODEL}. Chạy: ollama pull {C.AIBG_OLLAMA_MODEL}\n"
                             "(tính năng vẽ ảnh của Ollama chỉ có trên macOS, cần bản Ollama mới)")
        return "ollama"
    return "diffusers"


def load_pipeline():
    try:
        import torch
        from diffusers import DPMSolverMultistepScheduler, StableDiffusionPipeline
    except ImportError:
        raise SystemExit("Chưa cài thư viện AI vẽ tranh. Chạy: pip install -r requirements-ai.txt")
    dev = "mps" if torch.backends.mps.is_available() else ("cuda" if torch.cuda.is_available() else "cpu")
    dtype = torch.float16 if dev != "cpu" else torch.float32
    print(f"🧠 Nạp mô hình {C.AIBG_MODEL} (lần đầu tải về khoảng 2GB, cần mạng)...")
    kw = {"torch_dtype": dtype, "safety_checker": None, "requires_safety_checker": False}
    try:
        pipe = StableDiffusionPipeline.from_pretrained(C.AIBG_MODEL, variant="fp16" if dtype == torch.float16 else None, **kw)
    except (OSError, ValueError):
        pipe = StableDiffusionPipeline.from_pretrained(C.AIBG_MODEL, **kw)
    try:  # mô hình này mang sẵn cấu hình bộ lấy mẫu kiểu 'deis', phải ép về dpmsolver++ mới dùng được
        pipe.scheduler = DPMSolverMultistepScheduler.from_config(
            pipe.scheduler.config, algorithm_type="dpmsolver++", final_sigmas_type="sigma_min", use_karras_sigmas=True)
    except Exception as e:  # không đổi được thì dùng bộ lấy mẫu mặc định của mô hình, vẫn vẽ bình thường
        print(f"   (giữ bộ lấy mẫu mặc định: {str(e)[:80]})")
    pipe = pipe.to(dev)
    pipe.enable_attention_slicing()  # tiết kiệm RAM cho máy 8GB
    if dev == "cpu":
        print("   ⚠️  Không thấy GPU Apple (mps), vẽ bằng CPU sẽ rất chậm.")
    return pipe, dev, torch


def generate(only=None, variants=None, force=False, steps=None):
    variants = variants or C.AIBG_VARIANTS
    steps = steps or C.AIBG_STEPS
    names = [n for n in PROMPTS if not only or n in only]
    todo = []
    for n in names:
        have = files_for(n)
        for k in range(1, variants + 1):
            out = bg_dir() / f"{n}_{k}.png"
            if force or not out.exists():
                todo.append((n, k, out))
        if have and not force:
            print(f"   ✓ {n}: đã có {len(have)} ảnh")
    if not todo:
        print("✅ Đã có đủ nền tranh. Muốn vẽ lại: thêm --force (hoặc xoá ảnh không thích trong thư mục backgrounds/).")
        return []
    bg_dir().mkdir(parents=True, exist_ok=True)
    try:
        import ai
        ai.unload_llm()  # nhả RAM của Ollama trước khi vẽ (máy 8GB)
    except Exception:
        pass
    engine = pick_engine()
    if engine == "ollama":
        print(f"🧠 Vẽ bằng Ollama, mô hình {C.AIBG_OLLAMA_MODEL}")
        pipe = dev = torch = None
    else:
        pipe, dev, torch = load_pipeline()
    print(f"🎨 Vẽ {len(todo)} ảnh nền. Máy M1 8GB mất khoảng 1 đến vài phút mỗi ảnh.")
    done = []
    t_all = time.time()
    for i, (n, k, out) in enumerate(todo, 1):
        t0 = time.time()
        seed = 1000 * k + sum(map(ord, n))
        if engine == "ollama":  # Ollama không có câu lệnh phủ định riêng: dặn thẳng trong lời nhắc
            try:
                img = ollama_image(f"{PROMPTS[n]}, {STYLE}. No people, no animals, no text, no watermark.", seed)
            except RuntimeError as e:
                if C.AIBG_ENGINE != "auto":
                    print(f"\n❌ {e}")
                    if done:
                        print(f"   Đã vẽ xong {len(done)} tấm, chạy lại aibg sẽ vẽ tiếp các tấm còn thiếu.")
                    raise SystemExit(1)
                print(f"\n⚠️  Ollama trên máy này chưa vẽ được ảnh ({str(e).splitlines()[0][:150]})")
                print("   👉 Tự chuyển sang vẽ bằng diffusers (cần pip install -r requirements-ai.txt, lần đầu tải mô hình ~2GB)...")
                engine = "diffusers"
                pipe, dev, torch = load_pipeline()
        if engine != "ollama":
            gen = torch.Generator("cpu").manual_seed(seed)
            img = pipe(f"{PROMPTS[n]}, {STYLE}", negative_prompt=NEGATIVE, width=GEN_W, height=GEN_H,
                       num_inference_steps=steps, guidance_scale=6.5, generator=gen).images[0]
        img.save(out.with_name(out.stem + "_goc.png"))  # bản gốc của AI, để xem hoặc tự sửa
        finish(img).save(out)
        done.append(out)
        print(f"   [{i}/{len(todo)}] {out.name}  ({time.time() - t0:.0f}s)")
        gc.collect()
        if dev == "mps":
            torch.mps.empty_cache()
    print(f"✅ Xong {len(done)} ảnh trong {(time.time() - t_all) / 60:.1f} phút, lưu ở {bg_dir()}")
    print("   Mở thư mục xem thử, tấm nào không ưng thì xoá rồi chạy lại: python main.py aibg")
    return done
