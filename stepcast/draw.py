"""Drawing primitives and scene renderers for stepcast (1920x1080 whiteboard style)."""
import io, os, math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

plt.rcParams["mathtext.fontset"] = "dejavusans"
W, H = 1920, 1080
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(HERE, "fonts")

THEME = dict(bg=(250, 247, 240), grid=(240, 236, 226), ink=(28, 36, 64), accent=(255, 122, 61),
             good=(30, 160, 100), bad=(220, 60, 60), dim=(130, 136, 150), card=(255, 255, 255), shadow=(232, 228, 218))

_fc, _mc = {}, {}

def font(weight, size):
    """weight: 'bold' | 'medium'. Falls back to DejaVu Sans when Poppins is missing."""
    k = (weight, size)
    if k not in _fc:
        name = {"bold": "Poppins-Bold.ttf", "medium": "Poppins-Medium.ttf"}[weight]
        path = os.path.join(FONT_DIR, name)
        try:
            _fc[k] = ImageFont.truetype(path, size)
        except OSError:
            _fc[k] = ImageFont.truetype("DejaVuSans-Bold.ttf" if weight == "bold" else "DejaVuSans.ttf", size)
    return _fc[k]

def tex(expr, px, color=None):
    """Render a mathtext expression (LaTeX subset, no $ needed) to a transparent RGBA image."""
    color = color or THEME["ink"]
    k = (expr, px, color)
    if k not in _mc:
        fig = plt.figure(figsize=(0.01, 0.01))
        fig.text(0, 0, f"${expr}$", fontsize=px * 0.72, color="#%02x%02x%02x" % color)
        b = io.BytesIO()
        fig.savefig(b, dpi=100, transparent=True, bbox_inches="tight", pad_inches=0.04)
        plt.close(fig)
        _mc[k] = Image.open(b).convert("RGBA")
    return _mc[k]

def fit(im, maxw, maxh=10_000):
    s = min(1.0, maxw / im.width, maxh / im.height)
    return im if s >= 1 else im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)

def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)

def card(d, box, fill=None, outline=None, w=4, r=28):
    x0, y0, x1, y1 = box
    d.rounded_rectangle([x0 + 6, y0 + 8, x1 + 6, y1 + 8], radius=r, fill=THEME["shadow"])
    d.rounded_rectangle(box, radius=r, fill=fill or THEME["card"], outline=outline, width=w if outline else 0)

def mark(d, x, y, kind, s=36):
    if kind == "ok":
        d.ellipse([x, y - s / 2, x + s, y + s / 2], fill=THEME["good"])
        d.line([(x + s * .25, y), (x + s * .43, y + s * .18), (x + s * .75, y - s * .2)], fill=(255, 255, 255), width=6)
    elif kind == "no":
        d.ellipse([x, y - s / 2, x + s, y + s / 2], fill=THEME["bad"])
        d.line([(x + s * .3, y - s * .2), (x + s * .7, y + s * .2)], fill=(255, 255, 255), width=6)
        d.line([(x + s * .7, y - s * .2), (x + s * .3, y + s * .2)], fill=(255, 255, 255), width=6)

def logo(img, brand, x, y, s=1.0):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x, y, x + 64 * s, y + 64 * s], radius=16 * s, fill=THEME["accent"])
    im = tex(brand.get("icon", "x^2"), int(40 * s), (255, 255, 255))
    img.paste(im, (int(x + 32 * s - im.width / 2), int(y + 32 * s - im.height / 2)), im)
    f = font("bold", int(40 * s))
    d.text((x + 80 * s, y + 32 * s), brand["name"], font=f, fill=THEME["ink"], anchor="lm")
    if brand.get("accent_name"):
        tw = d.textlength(brand["name"] + " ", font=f)
        d.text((x + 80 * s + tw, y + 32 * s), brand["accent_name"], font=f, fill=THEME["accent"], anchor="lm")

def background(img):
    d = ImageDraw.Draw(img)
    for gx in range(0, W, 60):
        d.line([(gx, 0), (gx, H)], fill=THEME["grid"], width=1)
    for gy in range(0, H, 60):
        d.line([(0, gy), (W, gy)], fill=THEME["grid"], width=1)
    return d

def progress(img, t, total):
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - 10, W, H], fill=THEME["shadow"])
    d.rectangle([0, H - 10, W * t / total, H], fill=THEME["accent"])

DECO = [(r"\pi", 160, 220), (r"\sqrt{x}", 1640, 180), (r"x^2", 260, 820), (r"\div", 1700, 820), (r"a+b", 1500, 470), (r"\frac{1}{2}", 380, 520)]

def deco(img):
    for e, x, y in DECO:
        im = tex(e, 90, (226, 220, 206))
        img.paste(im, (int(x - im.width / 2), int(y - im.height / 2)), im)

def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        if d.textlength((cur + " " + w).strip(), font=f) > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + [cur]

# ---------------- scenes ----------------
def title_card(img, lt, L):
    d = background(img); deco(img); d = ImageDraw.Draw(img)
    k = ease(lt / 0.6)
    logo(img, L["brand"], W / 2 - 230, 230 - 30 * (1 - k), 1.4)
    d = ImageDraw.Draw(img)
    lab = L.get("label", "")
    if lab:
        bw = d.textlength(lab, font=font("bold", 34)) + 60
        d.rounded_rectangle([W / 2 - bw / 2, 400, W / 2 + bw / 2, 460], radius=30, fill=THEME["ink"])
        d.text((W / 2, 430), lab, font=font("bold", 34), fill=(255, 255, 255), anchor="mm")
    k2 = ease((lt - 0.3) / 0.6)
    lines = wrap(d, L["title"], font("bold", 76), 1500)
    for i, ln in enumerate(lines):
        d.text((W / 2, 560 + i * 100 + 30 * (1 - k2)), ln, font=font("bold", 76), fill=THEME["ink"], anchor="mm")
    if L["brand"].get("tagline"):
        d.text((W / 2, 580 + len(lines) * 100), L["brand"]["tagline"], font=font("medium", 38), fill=THEME["dim"], anchor="mm")

def end_card(img, lt, L):
    d = background(img); deco(img); d = ImageDraw.Draw(img)
    logo(img, L["brand"], 80, 60, 1.0)
    d = ImageDraw.Draw(img)
    k = ease(lt / 0.6)
    txt = L.get("end_text", {})
    d.text((W / 2, 300 - 20 * (1 - k)), txt.get("thanks", "Thanks for watching!"), font=font("bold", 84), fill=THEME["ink"], anchor="mm")
    pulse = 1 + 0.03 * math.sin(lt * 4)
    bw, bh = 520 * pulse, 110 * pulse
    d.rounded_rectangle([W / 2 - bw / 2, 430 - bh / 2, W / 2 + bw / 2, 430 + bh / 2], radius=bh / 2, fill=(230, 30, 40))
    d.text((W / 2, 430), txt.get("subscribe", "SUBSCRIBE"), font=font("bold", 50), fill=(255, 255, 255), anchor="mm")
    if L.get("next"):
        card(d, [W / 2 - 600, 640, W / 2 + 600, 840], outline=THEME["accent"])
        d.text((W / 2, 700), txt.get("next", "NEXT VIDEO"), font=font("bold", 30), fill=THEME["accent"], anchor="mm")
        d.text((W / 2, 775), L["next"], font=font("bold", 50), fill=THEME["ink"], anchor="mm")

def _line(item):
    return (item, None) if isinstance(item, str) else (item["tex"], item.get("mark"))

def layout_steps(L, top=130, bottom=830):
    def build(px):
        out, y = [], top
        for st in L["steps"]:
            imgs = []
            for it in st.get("lines", []):
                e, mk = _line(it)
                imgs.append((fit(tex(e, px), 960 - (60 if mk else 0)), mk))
            h = 62 + sum(im.height + 6 for im, _ in imgs) + (12 if imgs else -8)
            out.append([y, y + h, st["label"], imgs]); y += h + 12
        return out, y
    for px in (60, 56, 52, 48, 44, 40):
        out, y = build(px)
        if y <= bottom:
            return out
    mh = sum(im.height for c in out for im, _ in c[3])
    f = max(0.6, 1 - (y - bottom) / max(1, mh))
    yy = top
    for c in out:
        c[3] = [(im.resize((int(im.width * f), int(im.height * f)), Image.LANCZOS), mk) for im, mk in c[3]]
        h = 62 + sum(im.height + 6 for im, _ in c[3]) + (12 if c[3] else -8)
        c[0], c[1] = yy, yy + h; yy += h + 12
    return out

def board(img, lt, L, stage, lay):
    """stage: 0 = problem + rule, k = step k, 'result', 'extra'."""
    T = THEME
    d = background(img)
    logo(img, L["brand"], 70, 40, 0.8)
    d = ImageDraw.Draw(img)
    d.text((W - 70, 72), L.get("short", ""), font=font("bold", 34), fill=T["dim"], anchor="rm")
    labels = L.get("board_labels", {})
    shown = len(L["steps"]) if stage in ("result", "extra") else stage
    card(d, [70, 140, 700, 400], outline=T["ink"])
    d.text((110, 185), labels.get("problem", "PROBLEM"), font=font("bold", 30), fill=T["accent"], anchor="lm")
    pim = fit(tex(L["problem"], 80), 560, 170)
    img.paste(pim, (int(385 - pim.width / 2), int(300 - pim.height / 2)), pim)
    d = ImageDraw.Draw(img)
    ry = 430
    rk = ease(lt / 0.5) if stage == 0 else 1
    items = [("m", fit(tex(r.strip("$"), 46), 540)) if r.startswith("$") else ("t", r) for r in L.get("rules", [])]
    rh = 70 + sum((im.height + 10) if k == "m" else 48 for k, im in items)
    if items and rk > 0:
        card(d, [70, ry + 20 * (1 - rk), 700, ry + rh + 20 * (1 - rk)])
        d.text((110, ry + 40), labels.get("rule", "RULE"), font=font("bold", 28), fill=T["accent"], anchor="lm")
        yy = ry + 75
        for k, it in items:
            if k == "m":
                img.paste(it, (110, int(yy)), it); yy += it.height + 10
            else:
                d.text((110, yy + 20), it, font=font("medium", 32), fill=T["ink"], anchor="lm"); yy += 48
    d = ImageDraw.Draw(img)
    step_word = labels.get("step", "Step")
    for i, (y0, y1, lab, imgs) in enumerate(lay):
        if i + 1 > shown:
            break
        cur = stage == i + 1
        dx = 60 * (1 - ease(lt / 0.5)) if cur else 0
        card(d, [770 + dx, y0, 1850 + dx, y1], outline=T["accent"] if cur else None, w=5)
        d.rounded_rectangle([800 + dx, y0 + 16, 925 + dx, y0 + 52], radius=18, fill=T["accent"] if cur else (236, 232, 222))
        d.text((862 + dx, y0 + 34), f"{step_word} {i + 1}", font=font("bold", 24), fill=(255, 255, 255) if cur else T["dim"], anchor="mm")
        d.text((945 + dx, y0 + 34), lab, font=font("medium", 30), fill=T["ink"] if cur else T["dim"], anchor="lm")
        yy = y0 + 60
        for im, mk in imgs:
            pim = im if cur else Image.blend(Image.new("RGBA", im.size, (0, 0, 0, 0)), im, 0.75)
            img.paste(pim, (int(810 + dx), int(yy)), pim)
            if mk:
                mark(ImageDraw.Draw(img), 810 + dx + im.width + 18, yy + im.height / 2, mk, 40)
            yy += im.height + 6
        d = ImageDraw.Draw(img)
    if stage in ("result", "extra"):
        a = ease(lt / 0.5) if stage == "result" else 1
        card(d, [770, 850, 1850, 1040], fill=(232, 248, 238), outline=T["good"], w=6)
        d.text((810, 890), labels.get("result", "RESULT"), font=font("bold", 30), fill=T["good"], anchor="lm")
        rim = fit(tex(L["result"], 86, (20, 110, 70)), 760, 160)
        img.paste(rim, (int(1450 - rim.width / 2), int(945 - rim.height / 2 + 20 * (1 - a))), rim)
        d = ImageDraw.Draw(img)
        if L.get("result_note"):
            card(d, [70, 850, 700, 1040], fill=(255, 240, 232), outline=T["accent"], w=5)
            d.text((110, 890), labels.get("note", "WATCH OUT!"), font=font("bold", 30), fill=T["accent"], anchor="lm")
            for j, ln in enumerate(wrap(d, L["result_note"], font("medium", 28), 550)):
                d.text((110, 935 + 38 * j), ln, font=font("medium", 28), fill=T["ink"], anchor="lm")
    if stage == "extra" and L.get("extra"):
        ex = L["extra"]
        a = ease(lt / 0.5)
        col = {"check": T["good"], "error": T["bad"], "tip": T["accent"]}[ex["kind"]]
        fill = {"check": (232, 248, 238), "error": (253, 236, 236), "tip": (255, 240, 232)}[ex["kind"]]
        y0 = max(430 + rh + 30, 560)
        card(d, [70 - 40 * (1 - a), y0, 700 - 40 * (1 - a), 1040], fill=fill, outline=col, w=5)
        d.text((110, y0 + 40), ex["label"].upper(), font=font("bold", 28), fill=col, anchor="lm")
        yy = y0 + 80
        for it in ex["lines"]:
            if isinstance(it, str) and not it.startswith("$"):
                ImageDraw.Draw(img).text((110, yy + 18), it, font=font("medium", 30), fill=T["ink"], anchor="lm"); yy += 46
            else:
                e, mk = _line(it if not isinstance(it, str) else it.strip("$"))
                im = fit(tex(e, 44), 480)
                img.paste(im, (110, int(yy)), im)
                if mk:
                    mark(ImageDraw.Draw(img), 110 + im.width + 14, yy + im.height / 2, mk, 34)
                yy += im.height + 14
