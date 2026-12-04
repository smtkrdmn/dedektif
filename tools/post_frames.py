"""Finish rendered frames: dip-to-black fades, captions, titles; then encode an MP4.

Usage:
  python tools/post_frames.py BAKED.json FRAMES_DIR OUT.mp4 [--scale 0.5] [--audio narration.wav]

Frames are FRAMES_DIR/f0000.png ... (one per baked frame). Captions use *word* for the
highlight colour. Style: big white words, black outline, short pop-in, centred low-middle.
"""
import argparse
import json
import os
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(HERE, "assets", "fonts", "Inter-ExtraBold.otf")
WHITE, YELLOW, INK = (255, 255, 255), (255, 211, 77), (12, 8, 6)


def runs(text):
    """'At *11:52*,' -> [('At ', WHITE), ('11:52', YELLOW), (',', WHITE)]"""
    out, hl = [], False
    for i, part in enumerate(text.split("*")):
        if part:
            out.append((part, YELLOW if hl else WHITE))
        hl = not hl
    return out


def draw_line(img, text, y_frac, size, age, plate=False):
    W, H = img.size
    pop = 1.0 + 0.18 * max(0.0, 1 - age / 0.12)  # quick pop-in
    font = ImageFont.truetype(FONT, int(size * pop))
    d = ImageDraw.Draw(img)
    parts = runs(text)
    widths = [d.textlength(p, font=font) for p, _ in parts]
    if sum(widths) > W * 0.90:  # long chunk: shrink to fit the frame
        size = size * W * 0.90 / sum(widths)
        font = ImageFont.truetype(FONT, int(size * pop))
        widths = [d.textlength(p, font=font) for p, _ in parts]
    x = (W - sum(widths)) / 2
    y = H * y_frac
    stroke = max(4, int(size * 0.11))
    if plate:  # solid red backing plate, for titles
        pad_x, pad_y = size * 0.55, size * 0.42
        x0, x1 = x - pad_x, x + sum(widths) + pad_x
        y0, y1 = y - size * 0.62 - pad_y / 2, y + size * 0.62 + pad_y / 2
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.rounded_rectangle((x0, y0, x1, y1), radius=size * 0.18, fill=(184, 50, 44, 240))  # Walt red #B8322C
        img.paste(Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"))
        d = ImageDraw.Draw(img)
    for (p, col), w in zip(parts, widths):
        d.text((x, y), p, font=font, fill=col, anchor="lm", stroke_width=stroke, stroke_fill=INK)
        x += w


# ---------------------------------------------------------------- overlays (UI graphics on top of the 3D frame)
RED = (184, 50, 44)
DARK = (14, 11, 16)
CREAM = (245, 236, 220)
_png_cache = {}


def _font(size):
    return ImageFont.truetype(FONT, int(size))


def _ease(u):
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 3


def _panel(img, box, fill, radius, alpha=235):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle(box, radius=radius, fill=fill + (alpha,))
    return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")


def ov_label(img, o, s):
    """Name label for a character's first appearance: red name plate + cream role line, slides in from left."""
    W, H = img.size
    y = H * o.get("y", 0.56)
    f1, f2 = _font(56 * s), _font(36 * s)
    d = ImageDraw.Draw(img)
    w1 = d.textlength(o["text"], font=f1)
    slide = (1 - _ease(o["age"] / 0.25)) * 500 * s
    x = (60 * s - slide) if o.get("side", "left") == "left" else (W - 60 * s - w1 - 50 * s + slide)
    img = _panel(img, (x, y, x + w1 + 50 * s, y + 80 * s), RED, 12 * s)
    w2 = d.textlength(o["sub"], font=f2)
    img = _panel(img, (x, y + 84 * s, x + w2 + 40 * s, y + 140 * s), DARK, 10 * s, 220)
    d = ImageDraw.Draw(img)
    d.text((x + 25 * s, y + 40 * s), o["text"], font=f1, fill=(255, 255, 255), anchor="lm")
    d.text((x + 20 * s, y + 112 * s), o["sub"], font=f2, fill=CREAM, anchor="lm")
    return img


def ov_tag(img, o, s):
    """Sound tag for viewers watching muted, e.g. [TRAIN HORN]."""
    W, H = img.size
    f = _font(60 * s)
    d = ImageDraw.Draw(img)
    w = d.textlength(o["text"], font=f)
    x, y = (W - w) / 2, H * 0.20
    img = _panel(img, (x - 30 * s, y - 50 * s, x + w + 30 * s, y + 50 * s), DARK, 14 * s, 200)
    ImageDraw.Draw(img).text((W / 2, y), o["text"], font=f, fill=(255, 211, 77), anchor="mm")
    return img


def ov_waveforms(img, o, s, t):
    """Two scopes. OUTSIDE: the train horn spike. RADIO: Dale's calm voice, unchanged. mode=flat: RADIO goes dead."""
    import math
    W, H = img.size
    x0, x1 = 70 * s, W - 70 * s
    rows = [("OUTSIDE", H * 0.73), ("RADIO", H * 0.84)] if o.get("mode") != "flat" else [("RADIO", H * 0.80)]
    img = _panel(img, (x0 - 20 * s, rows[0][1] - 85 * s, x1 + 20 * s, rows[-1][1] + 70 * s), DARK, 16 * s, 205)
    d = ImageDraw.Draw(img)
    fl = _font(30 * s)
    n = 90
    for name, cy in rows:
        d.text((x0, cy - 58 * s), name, font=fl, fill=CREAM, anchor="lm")
        pts = []
        for i in range(n):
            u = i / (n - 1)
            x = x0 + u * (x1 - x0)
            ph = t * 9 + u * 40
            if o.get("mode") == "flat":
                a = 2 * s
            elif name == "OUTSIDE":
                # horn arrives at ~1.5 s into the overlay, swells, fades
                k = max(0.0, 1 - abs(o["age"] - 0.6) / 1.3)  # horn blast, then the train's rumble
                a = (12 + 44 * k * (0.6 + 0.4 * math.sin(u * 30 + t * 20)) + 5 * math.sin(u * 50 + t * 13)) * s
            else:
                a = (10 + 6 * math.sin(u * 7 + t * 3)) * s  # calm, steady talk: no spike
            pts.append((x, cy + a * math.sin(ph)))
        col = (255, 120, 90) if name == "OUTSIDE" else (120, 220, 255)
        d.line(pts, fill=col, width=max(2, int(5 * s)), joint="curve")
    return img


def ov_phone(img, o, s):
    """Incoming call screen: CHIEF, pulsing."""
    import math
    W, H = img.size
    pop = _ease(o["age"] / 0.2)
    w, h = 270 * s * pop, 470 * s * pop
    cx, cy = W * o.get("x", 0.80), H * o.get("y", 0.24)
    img = _panel(img, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), (24, 24, 30), 40 * s * pop, 245)
    if pop > 0.9:
        d = ImageDraw.Draw(img)
        d.text((cx, cy - 150 * s), "incoming call", font=_font(28 * s), fill=CREAM, anchor="mm")
        d.text((cx, cy - 70 * s), o["text"], font=_font(78 * s), fill=(255, 255, 255), anchor="mm")
        r = (42 + 10 * abs(math.sin(o["age"] * 8))) * s
        d.ellipse((cx - r, cy + 150 * s - r, cx + r, cy + 150 * s + r), fill=(70, 200, 110))
    return img


def ov_suspect(img, o, s, root):
    """Suspect card over a blurred, darkened background."""
    from PIL import ImageFilter
    W, H = img.size
    u = _ease(o["age"] / 0.3)
    img = Image.blend(img, img.filter(ImageFilter.GaussianBlur(18 * s)), u)
    img = Image.blend(img, Image.new("RGB", img.size, DARK), 0.35 * u)
    key = (o["png"], s)
    if key not in _png_cache:
        im = Image.open(os.path.join(root, o["png"])).convert("RGBA")
        _png_cache[key] = im.resize((int(560 * s), int(672 * s)), Image.LANCZOS)
    por = _png_cache[key]
    cw, ch = 760 * s, 1140 * s
    cx = W / 2
    top = H * 0.16 + (1 - u) * 200 * s
    img = _panel(img, (cx - cw / 2, top, cx + cw / 2, top + ch), CREAM, 30 * s, int(250 * u))
    img = _panel(img, (cx - cw / 2, top, cx + cw / 2, top + 90 * s), RED, 30 * s, int(255 * u))
    d = ImageDraw.Draw(img)
    d.text((cx, top + 46 * s), "SUSPECT", font=_font(48 * s), fill=(255, 255, 255), anchor="mm")
    base = img.convert("RGBA")
    base.alpha_composite(por, (int(cx - por.width / 2), int(top + 110 * s)))
    img = base.convert("RGB")
    d = ImageDraw.Draw(img)
    d.text((cx, top + 830 * s), o["name"], font=_font(84 * s), fill=DARK, anchor="mm")
    d.text((cx, top + 920 * s), o["role"], font=_font(48 * s), fill=RED, anchor="mm")
    d.text((cx, top + 1010 * s), o["line"], font=_font(46 * s), fill=(60, 50, 50), anchor="mm")
    return img


def ov_vote(img, o, s):
    """A / B vote card."""
    W, H = img.size
    u = _ease(o["age"] / 0.3)
    f, fb = _font(64 * s), _font(90 * s)
    y = H * 0.10 - (1 - u) * 300 * s
    for i, (letter, text) in enumerate((("A", o["a"]), ("B", o["b"]))):
        yy = y + i * 150 * s
        img = _panel(img, (70 * s, yy, W - 70 * s, yy + 125 * s), DARK, 22 * s, 225)
        img = _panel(img, (70 * s, yy, 210 * s, yy + 125 * s), RED, 22 * s, 255)
        d = ImageDraw.Draw(img)
        d.text((140 * s, yy + 64 * s), letter, font=fb, fill=(255, 255, 255), anchor="mm")
        d.text((250 * s, yy + 64 * s), text, font=f, fill=(255, 255, 255), anchor="lm")
    return img


def apply_overlays(img, overlays, t):
    s = img.width / 1080
    for o in overlays or []:
        k = o["kind"]
        if k == "label":
            img = ov_label(img, o, s)
        elif k == "tag":
            img = ov_tag(img, o, s)
        elif k == "waveforms":
            img = ov_waveforms(img, o, s, t)
        elif k == "phone":
            img = ov_phone(img, o, s)
        elif k == "suspect":
            img = ov_suspect(img, o, s, HERE)
        elif k == "vote":
            img = ov_vote(img, o, s)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("baked")
    ap.add_argument("frames")
    ap.add_argument("out")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--audio", default="")
    a = ap.parse_args()
    baked = json.load(open(a.baked))
    tmp = tempfile.mkdtemp()
    vignette = None
    for fr in baked["frames"]:
        src = os.path.join(a.frames, f"f{fr['f']:04d}.png")
        img = Image.open(src).convert("RGB")
        if a.scale != 1.0:
            img = img.resize((int(img.width * a.scale), int(img.height * a.scale)), Image.LANCZOS)
        base = img.width / 1080
        if vignette is None or vignette.size != img.size:
            # soft dark edges: radial mask, 100% in the centre, ~55% in the corners
            g = Image.radial_gradient("L").resize(img.size)
            vignette = g.point(lambda v: int(255 - min(115, max(0, v - 90) * 0.75)))
        img = Image.composite(img, Image.new("RGB", img.size, (0, 0, 0)), vignette)
        if fr["fade"] < 1:
            img = Image.blend(Image.new("RGB", img.size, (0, 0, 0)), img, max(0.0, fr["fade"]))
        img = apply_overlays(img, fr.get("overlays"), fr["t"])
        if fr.get("caption"):
            busy = any(o["kind"] == "waveforms" for o in fr.get("overlays") or [])
            draw_line(img, fr["caption"]["text"], 0.58 if busy else 0.70, 92 * base, fr["caption"]["age"])
        if fr.get("title"):
            draw_line(img, fr["title"]["text"], fr["title"]["y"], 58 * base, fr["title"]["age"], plate=True)
        img.save(os.path.join(tmp, f"f{fr['f']:04d}.png"))
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(baked["fps"]), "-i", os.path.join(tmp, "f%04d.png")]
    if a.audio:
        cmd += ["-i", a.audio, "-c:a", "aac", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", a.out]
    subprocess.run(cmd, check=True)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
