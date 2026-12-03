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


def draw_line(img, text, y_frac, size, age):
    W, H = img.size
    pop = 1.0 + 0.18 * max(0.0, 1 - age / 0.12)  # quick pop-in
    font = ImageFont.truetype(FONT, int(size * pop))
    d = ImageDraw.Draw(img)
    parts = runs(text)
    widths = [d.textlength(p, font=font) for p, _ in parts]
    x = (W - sum(widths)) / 2
    y = H * y_frac
    stroke = max(4, int(size * 0.11))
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
    for fr in baked["frames"]:
        src = os.path.join(a.frames, f"f{fr['f']:04d}.png")
        img = Image.open(src).convert("RGB")
        if a.scale != 1.0:
            img = img.resize((int(img.width * a.scale), int(img.height * a.scale)), Image.LANCZOS)
        base = img.width / 1080
        if fr["fade"] < 1:
            img = Image.blend(Image.new("RGB", img.size, (0, 0, 0)), img, max(0.0, fr["fade"]))
        if fr.get("caption"):
            draw_line(img, fr["caption"]["text"], 0.70, 92 * base, fr["caption"]["age"])
        if fr.get("title"):
            draw_line(img, fr["title"]["text"], fr["title"]["y"], 58 * base, fr["title"]["age"])
        img.save(os.path.join(tmp, f"f{fr['f']:04d}.png"))
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(baked["fps"]), "-i", os.path.join(tmp, "f%04d.png")]
    if a.audio:
        cmd += ["-i", a.audio, "-c:a", "aac", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart", a.out]
    subprocess.run(cmd, check=True)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
