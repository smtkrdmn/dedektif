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
    x = (W - sum(widths)) / 2
    y = H * y_frac
    stroke = max(4, int(size * 0.11))
    if plate:  # dark backing plate with a red rule, for titles
        pad_x, pad_y = size * 0.55, size * 0.42
        x0, x1 = x - pad_x, x + sum(widths) + pad_x
        y0, y1 = y - size * 0.62 - pad_y / 2, y + size * 0.62 + pad_y / 2
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.rounded_rectangle((x0, y0, x1, y1), radius=size * 0.18, fill=(10, 8, 12, 215))
        od.rectangle((x0 + size * 0.3, y1 - size * 0.12, x1 - size * 0.3, y1 - size * 0.06), fill=(200, 40, 44, 255))
        img.paste(Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB"))
        d = ImageDraw.Draw(img)
    for (p, col), w in zip(parts, widths):
        d.text((x, y), p, font=font, fill=col, anchor="lm", stroke_width=stroke, stroke_fill=INK)
        x += w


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
        if fr.get("caption"):
            draw_line(img, fr["caption"]["text"], 0.70, 92 * base, fr["caption"]["age"])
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
