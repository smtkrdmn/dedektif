#!/usr/bin/env python3
"""Generate Walt Penny's expression and pose assets as SVG.

Canon: Walt Penny Character Bible (visual section approved from lineup_v1).
Coffee cup is NOT a permanent prop: it appears only where a pose needs it
(booth table, sip).

Usage: python3 tools/walt.py   (writes characters/src/walt/*.svg and sheets)
"""
import math
import os

OUT = "#2B1E16"
SKIN = "#F2D6BE"
CAP = "#6B6F75"
CAP_DARK = "#55595E"
CARDIGAN = "#C8962E"
PATCH = "#7A4E2D"
COLLAR = "#F5F1E8"
RED = "#B8322C"
PANTS = "#4A3426"
SHOE = "#3A2A1E"
CANE = "#6E4426"
GOLD = "#C9A227"
GLASS = "#634812"  # reading glasses + chain: dark antique gold
WHITE = "#FFFFFF"
BG = "#EFC25E"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.join(ROOT, "characters", "src", "walt")


def p(x, y):
    return f"{x:.1f} {y:.1f}"


# ---------------------------------------------------------------- head
BROWS = {
    # (left brow, right brow) as quadratic (x1,y1,cx,cy,x2,y2), head-centred
    "neutral": ((-44, -16, -26, -24, -8, -17), (8, -17, 26, -24, 44, -16)),
    "skeptical": ((-44, -12, -26, -16, -8, -10), (8, -20, 26, -33, 46, -25)),
    "noticing": ((-44, -22, -26, -34, -8, -26), (8, -26, 26, -34, 44, -22)),
    "thinking": ((-44, -24, -26, -24, -8, -13), (8, -13, 26, -24, 44, -24)),
    "dry": ((-44, -16, -26, -24, -8, -17), (8, -20, 26, -33, 46, -25)),
    "soft": ((-44, -11, -26, -25, -8, -23), (8, -23, 26, -25, 44, -11)),
    "stern": ((-46, -12, -26, -14, -6, -9), (6, -9, 26, -14, 46, -12)),
    "tired": ((-44, -10, -26, -18, -8, -16), (8, -16, 26, -18, 44, -10)),
}


def brow(b, thick=False):
    x1, y1, cx, cy, x2, y2 = b
    d = f"M {x1} {y1} Q {cx} {cy} {x2} {y2}"
    o, i = (18, 12) if thick else (15, 9)
    return (f'<path d="{d}" fill="none" stroke="{OUT}" stroke-width="{o}" stroke-linecap="round"/>'
            f'<path d="{d}" fill="none" stroke="{WHITE}" stroke-width="{i}" stroke-linecap="round"/>')


def eyes(expr):
    if expr == "noticing":
        return "".join(f'<circle cx="{x}" cy="-3" r="7.5" fill="{OUT}"/>' for x in (-21, 21))
    if expr == "skeptical":
        return (f'<ellipse cx="-21" cy="-1" rx="6" ry="3" fill="{OUT}"/>'
                f'<circle cx="21" cy="-2" r="5.5" fill="{OUT}"/>')
    if expr == "thinking":
        return "".join(f'<circle cx="{x}" cy="-7" r="5" fill="{OUT}"/>' for x in (-15, 27))
    if expr == "soft":
        return "".join(f'<circle cx="{x}" cy="3" r="5" fill="{OUT}"/>' for x in (-21, 21))
    if expr == "tired":
        return "".join(
            f'<path d="M {x-8} -1 Q {x} 7 {x+8} -1 Z" fill="{OUT}"/>'
            f'<line x1="{x-10}" y1="-1" x2="{x+10}" y2="-1" stroke="{OUT}" stroke-width="4" stroke-linecap="round"/>'
            for x in (-21, 21))
    return "".join(f'<circle cx="{x}" cy="-2" r="5.5" fill="{OUT}"/>' for x in (-21, 21))


MUSTACHE = ("M -36 32 Q -20 10 0 20 Q 20 10 36 32 Q 34 46 20 42 "
            "Q 8 32 0 36 Q -8 32 -20 42 Q -34 46 -36 32 Z")


def mustache(expr):
    t = ' transform="rotate(-8 0 30)"' if expr == "dry" else ""
    return f'<path d="{MUSTACHE}" fill="{WHITE}" stroke="{OUT}" stroke-width="4" stroke-linejoin="round"{t}/>'


def head(expr="neutral", glasses=False):
    s = [f'<g stroke-linejoin="round">']
    for x in (-60, 60):
        s.append(f'<ellipse cx="{x}" cy="-2" rx="8" ry="15" fill="{WHITE}" stroke="{OUT}" stroke-width="3"/>')
    s.append(f'<circle r="66" fill="{SKIN}" stroke="{OUT}" stroke-width="8"/>')
    for x in (-38, 38):
        s.append(f'<circle cx="{x}" cy="18" r="10" fill="#F2A99A" opacity="0.5"/>')
    s.append(eyes(expr))
    if glasses:
        for x in (-21, 21):
            s.append(f'<circle cx="{x}" cy="-1" r="13" fill="#FFFFFF" fill-opacity="0.25" stroke="{GLASS}" stroke-width="3.5"/>')
        s.append(f'<line x1="-8" y1="-2" x2="8" y2="-2" stroke="{GLASS}" stroke-width="3"/>')
    l, r = BROWS[expr]
    s.append(brow(l, expr == "stern"))
    s.append(brow(r, expr == "stern"))
    s.append(mustache(expr))
    s.append(f'<path d="M -70 -40 Q -70 -90 0 -90 Q 70 -90 71 -44 Q 40 -58 0 -56 Q -40 -56 -70 -40 Z" '
             f'fill="{CAP}" stroke="{OUT}" stroke-width="8"/>')
    s.append(f'<path d="M -46 -52 Q 4 -72 58 -48 Q 40 -38 0 -40 Q -30 -40 -46 -52 Z" '
             f'fill="{CAP_DARK}" stroke="{OUT}" stroke-width="5"/>')
    s.append("</g>")
    return "".join(s)


# ---------------------------------------------------------------- body parts
def limb(pts, w=7):
    d = "M " + " L ".join(p(*q) for q in pts)
    return f'<path d="{d}" fill="none" stroke="{OUT}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def hand(x, y):
    return f'<circle cx="{x}" cy="{y}" r="7" fill="{SKIN}" stroke="{OUT}" stroke-width="4"/>'


def shoe(x, y, rot=0):
    return (f'<ellipse cx="{x}" cy="{y}" rx="15" ry="8" fill="{SHOE}" stroke="{OUT}" stroke-width="4" '
            f'transform="rotate({rot} {x} {y})"/>')


def cane(grip, tip, side=-1):
    """Cane from tip to grip with a hook beyond the grip. side=-1 curls to viewer-left."""
    gx, gy = grip
    tx, ty = tip
    dx, dy = gx - tx, gy - ty
    n = math.hypot(dx, dy)
    ux, uy = dx / n, dy / n
    px, py = -uy * -side, ux * -side  # perpendicular
    px, py = (uy, -ux) if side == -1 else (-uy, ux)
    a = (gx + ux * 4, gy + uy * 4)
    b = (gx + ux * 28, gy + uy * 28)
    c = (b[0] + px * 20, b[1] + py * 20)
    e = (b[0] + px * 36, b[1] + py * 36)
    f = (gx + ux * 12 + px * 36, gy + uy * 12 + py * 36)
    d = f"M {p(tx, ty)} L {p(*a)} Q {p(*b)} {p(*c)} Q {p(*e)} {p(*f)}"
    return (f'<path d="{d}" fill="none" stroke="{OUT}" stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="{CANE}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>')


def cup(hx, hy, tilt=0):
    return (f'<g transform="rotate({tilt} {hx} {hy})">'
            f'<path d="M {hx-6} {hy-26} L {hx+22} {hy-26} L {hx+19} {hy+6} L {hx-3} {hy+6} Z" fill="{WHITE}"/>'
            f'<rect x="{hx-5}" y="{hy-16}" width="26" height="9" fill="{RED}"/>'
            f'<path d="M {hx-6} {hy-26} L {hx+22} {hy-26} L {hx+19} {hy+6} L {hx-3} {hy+6} Z" fill="none" stroke="{OUT}" stroke-width="4" stroke-linejoin="round"/>'
            f'</g>')


def torso(chain=True):
    s = [f'<rect x="-42" y="-92" width="84" height="16" rx="4" fill="{PANTS}" stroke="{OUT}" stroke-width="5"/>',
         f'<path d="M -36 -202 L 36 -202 Q 52 -150 52 -98 Q 52 -88 42 -88 L -42 -88 Q -52 -88 -52 -98 Q -52 -150 -36 -202 Z" '
         f'fill="{CARDIGAN}" stroke="{OUT}" stroke-width="8" stroke-linejoin="round"/>',
         f'<line x1="0" y1="-182" x2="0" y2="-90" stroke="{PATCH}" stroke-width="3"/>',
         f'<circle cx="-7" cy="-118" r="3.5" fill="{PATCH}"/><circle cx="-7" cy="-100" r="3.5" fill="{PATCH}"/>',
         f'<path d="M -20 -202 L 0 -178 L 20 -202 Z" fill="{COLLAR}" stroke="{OUT}" stroke-width="4" stroke-linejoin="round"/>',
         f'<path d="M -17 -203 L 0 -194 L -17 -185 Z" fill="{RED}" stroke="{OUT}" stroke-width="3" stroke-linejoin="round"/>',
         f'<path d="M 17 -203 L 0 -194 L 17 -185 Z" fill="{RED}" stroke="{OUT}" stroke-width="3" stroke-linejoin="round"/>',
         f'<circle cx="0" cy="-194" r="4" fill="{RED}" stroke="{OUT}" stroke-width="2.5"/>']
    if chain:
        s.append(f'<path d="M -24 -200 Q -14 -150 -9 -150 M 24 -200 Q 14 -150 9 -150" fill="none" stroke="{GLASS}" stroke-width="2.5"/>'
                 f'<circle cx="-9" cy="-148" r="7" fill="none" stroke="{GLASS}" stroke-width="3.5"/>'
                 f'<circle cx="9" cy="-148" r="7" fill="none" stroke="{GLASS}" stroke-width="3.5"/>')
    else:
        s.append(f'<path d="M -24 -200 Q -30 -230 -36 -258 M 24 -200 Q 30 -230 36 -258" fill="none" stroke="{GLASS}" stroke-width="2.5"/>')
    return "".join(s)


def standing_legs():
    return limb([(-16, -78), (-16, -8)]) + limb([(16, -78), (16, -8)]) + shoe(-22, -4) + shoe(22, -4)


def figure(expr, legs, back, arms_front, front_props="", lean=0, glasses=False, head_dx=0, head_dy=0):
    """Assemble: back props, legs, torso+head (leaned), arms, front props."""
    upper = (torso(chain=not glasses) + f'<g transform="translate({head_dx} {-264 + head_dy})">' + head(expr, glasses) + "</g>")
    return (back + legs + f'<g transform="rotate({lean} 0 -88)">' + upper + arms_front + "</g>" + front_props)


# ---------------------------------------------------------------- scenery
def booth_back():
    return (f'<rect x="-120" y="-330" width="240" height="250" rx="26" fill="#9E2F2A" stroke="{OUT}" stroke-width="6"/>'
            f'<line x1="-60" y1="-310" x2="-60" y2="-90" stroke="#7E2420" stroke-width="5"/>'
            f'<line x1="0" y1="-310" x2="0" y2="-90" stroke="#7E2420" stroke-width="5"/>'
            f'<line x1="60" y1="-310" x2="60" y2="-90" stroke="#7E2420" stroke-width="5"/>')


def table(y=-110):
    return (f'<rect x="-150" y="{y}" width="300" height="18" rx="5" fill="#D9D4CC" stroke="{OUT}" stroke-width="6"/>'
            f'<rect x="-140" y="{y+18}" width="280" height="{-y-18}" fill="#6B3E2E" stroke="{OUT}" stroke-width="6"/>')


def stool():
    return (f'<rect x="-50" y="-96" width="100" height="16" rx="8" fill="#9E2F2A" stroke="{OUT}" stroke-width="5"/>'
            f'<line x1="0" y1="-80" x2="0" y2="-6" stroke="#8C8C8C" stroke-width="8"/>'
            f'<ellipse cx="0" cy="-4" rx="34" ry="7" fill="#8C8C8C" stroke="{OUT}" stroke-width="4"/>')


# ---------------------------------------------------------------- poses
def pose(name):
    if name == "stand":
        arms = limb([(-34, -182), (-48, -150), (-62, -124)]) + hand(-63, -122) + \
               limb([(34, -182), (46, -150), (50, -120)]) + hand(50, -118)
        return figure("neutral", standing_legs(), cane((-63, -122), (-66, 0)), arms, lean=-3)

    if name == "booth":
        arms = limb([(-34, -182), (-56, -140), (-30, -118)]) + hand(-28, -118) + \
               limb([(34, -182), (58, -140), (40, -118)]) + hand(40, -118)
        props = table() + cup(46, -116) + cane((-150, -116), (-178, 0), side=1)
        return figure("neutral", "", booth_back(), arms, front_props=props)

    if name == "booth_layer":  # for compositing over a 3D plate: no scenery, clipped at table line
        return booth_layer("rest", "neutral")

    if name == "walk":
        legs = limb([(-16, -78), (-26, -40), (-36, -8)]) + limb([(16, -78), (22, -40), (34, -10)]) + \
               shoe(-42, -4, -10) + shoe(40, -6, 12)
        arms = limb([(-34, -182), (-56, -150), (-76, -126)]) + hand(-77, -124) + \
               limb([(34, -182), (48, -150), (60, -126)]) + hand(61, -124)
        motion = (f'<path d="M -120 -40 h -26 M -116 -60 h -18 M -124 -20 h -16" stroke="{OUT}" '
                  f'stroke-width="4" stroke-linecap="round" opacity="0.5"/>')
        return figure("neutral", legs, cane((-77, -124), (-96, 0)) + motion, arms, lean=-4)

    if name == "point_cane":
        arms = limb([(-34, -182), (-44, -150), (-6, -136)]) + \
               limb([(34, -182), (46, -150), (50, -120)]) + hand(50, -118)
        props = cane((-6, -136), (170, -158), side=1) + hand(-6, -136)
        return figure("stern", standing_legs(), "", arms, front_props=props, lean=2)

    if name == "tap":
        arms = limb([(-34, -182), (-50, -152), (-62, -136)]) + hand(-63, -134) + \
               limb([(34, -182), (46, -150), (50, -120)]) + hand(50, -118)
        fx = (f'<g stroke="{OUT}" stroke-width="4" stroke-linecap="round">'
              f'<path d="M -96 -6 l -12 -10 M -92 -2 l -16 0 M -40 -6 l 12 -10 M -44 -2 l 16 0"/></g>'
              f'<text x="-112" y="-30" font-family="DejaVu Sans, sans-serif" font-weight="bold" font-size="22" '
              f'fill="{OUT}" text-anchor="end">tok tok</text>')
        return figure("noticing", standing_legs(), cane((-63, -134), (-68, -8)) + fx, arms, lean=-3)

    if name == "examine":
        arms = limb([(-34, -182), (-48, -150), (-62, -124)]) + hand(-63, -122) + \
               limb([(34, -182), (74, -176), (88, -204)]) + hand(89, -206)
        clue = (f'<rect x="78" y="-252" width="44" height="40" rx="4" fill="#F4F0FF" fill-opacity="0.85" '
                f'stroke="{OUT}" stroke-width="4" transform="rotate(10 100 -232)"/>'
                f'<rect x="92" y="-238" width="16" height="10" rx="2" fill="#2E6FD8" stroke="{OUT}" stroke-width="2.5" '
                f'transform="rotate(10 100 -232)"/>')
        return figure("thinking", standing_legs(), cane((-63, -122), (-66, 0)), arms + clue,
                      lean=8, glasses=True, head_dx=4, head_dy=10)

    if name == "napkin":
        arms = limb([(-34, -182), (-60, -140), (-40, -116)]) + hand(-38, -116) + \
               limb([(34, -182), (40, -140), (14, -118)]) + hand(14, -118)
        napkin = (f'<path d="M -50 -114 L 40 -114 L 52 -100 L -62 -100 Z" fill="{WHITE}" stroke="{OUT}" stroke-width="3"/>'
                  f'<path d="M -40 -106 L 30 -106 M -30 -110 v 8 M -2 -110 v 8 M 22 -110 v 8" stroke="{OUT}" stroke-width="2"/>'
                  f'<line x1="14" y1="-118" x2="24" y2="-104" stroke="#1F3F8A" stroke-width="5" stroke-linecap="round"/>')
        props = table() + napkin + cane((-150, -116), (-178, 0), side=1)
        return figure("thinking", "", booth_back(), arms, front_props=props, lean=6, glasses=True, head_dy=8)

    if name == "sip":
        arms = limb([(-34, -182), (-48, -150), (-62, -124)]) + hand(-63, -122) + \
               limb([(34, -182), (56, -176), (44, -232)]) + hand(42, -234)
        props = cup(30, -232, tilt=-25)
        return figure("tired", standing_legs(), cane((-63, -122), (-66, 0)), arms + props, lean=-3)

    if name == "camera":
        arms = limb([(-34, -182), (-48, -150), (-62, -124)]) + hand(-63, -122) + \
               limb([(34, -182), (66, -168), (84, -194)]) + hand(86, -196)
        return figure("stern", standing_legs(), cane((-63, -122), (-66, 0)), arms, lean=4, head_dy=6)

    if name == "sit_knee":
        legs = limb([(-16, -86), (-26, -50), (-20, -8)]) + limb([(16, -86), (28, -50), (22, -8)]) + \
               shoe(-26, -4) + shoe(28, -4)
        arms = limb([(-34, -182), (-48, -150), (-62, -124)]) + hand(-63, -122) + \
               limb([(34, -182), (50, -130), (32, -60)]) + hand(30, -58)
        ache = (f'<g stroke="{OUT}" stroke-width="3.5" stroke-linecap="round">'
                f'<path d="M 50 -66 l 14 -6 M 52 -52 l 16 0 M 50 -38 l 14 6"/></g>')
        return figure("tired", legs, stool() + cane((-63, -122), (-80, -4)), arms + ache, lean=-6, head_dy=6)

    raise ValueError(name)


def booth_layer(arms="rest", expr="neutral"):
    """Walt seated in the booth, no scenery, clipped at the table line (for 3D cards / compositing).
    arms: rest (hands on table), sip (cup at mouth), phone (phone at right ear), camera (open hand to viewer)."""
    left = limb([(-34, -182), (-56, -140), (-30, -118)]) + hand(-28, -118)
    extra, lean, hdy = "", 0, 0
    if arms == "rest":
        right = limb([(34, -182), (58, -140), (40, -118)]) + hand(40, -118)
    elif arms == "sip":
        # cup rim at the mouth (below the mustache), hand under the cup
        right = limb([(34, -182), (64, -164), (42, -200)]) + hand(40, -202)
        extra = cup(24, -204, tilt=-25)
    elif arms == "phone":
        # phone over the ear (ear centre is about y -262 with this lean), hand holding its lower half
        right = limb([(34, -182), (82, -196), (66, -238)]) + hand(64, -240)
        extra = (f'<rect x="52" y="-286" width="22" height="46" rx="5" fill="#1E1E24" stroke="{OUT}" stroke-width="4" '
                 f'transform="rotate(10 63 -263)"/>')
        lean, hdy = -4, 4
    elif arms == "camera":
        right = limb([(34, -182), (70, -170), (92, -150)]) + hand(94, -148)
        lean, hdy = 3, 6
    else:
        raise ValueError(arms)
    body = figure(expr, "", "", left + right, front_props="", lean=lean, head_dy=hdy)
    if arms == "phone":  # phone sits over the head, at the ear
        body += f'<g transform="rotate({lean} 0 -88)">{extra}</g>'
    else:
        body += f'<g transform="rotate({lean} 0 -88)">{extra}</g>' if extra else ""
    return ('<clipPath id="tableline"><rect x="-400" y="-600" width="800" height="490"/></clipPath>'
            '<g clip-path="url(#tableline)">' + body + "</g>")


# booth layers used in Dead Air Part 1 (arms, expression)
BOOTH_LAYERS = [("rest", "neutral"), ("rest", "dry"), ("rest", "noticing"), ("sip", "skeptical"),
                ("phone", "soft"), ("camera", "stern")]

EXPRESSIONS = ["neutral", "skeptical", "noticing", "thinking", "dry", "soft", "stern", "tired"]
POSES = ["stand", "booth", "walk", "point_cane", "tap", "examine", "napkin", "sip", "camera", "sit_knee"]


def svg(w, h, body, bg=None):
    b = f'<rect width="{w}" height="{h}" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f"{b}{body}</svg>\n")


def label(x, y, text, sub=None):
    s = (f'<text x="{x}" y="{y}" font-family="DejaVu Sans, Arial, sans-serif" font-size="22" '
         f'font-weight="bold" fill="{OUT}" text-anchor="middle">{text}</text>')
    if sub:
        s += (f'<text x="{x}" y="{y+24}" font-family="DejaVu Sans, Arial, sans-serif" font-size="16" '
              f'fill="{OUT}" text-anchor="middle">{sub}</text>')
    return s


def main():
    os.makedirs(DST, exist_ok=True)
    # individual assets (transparent background)
    for e in EXPRESSIONS:
        open(os.path.join(DST, f"walt_exp_{e}.svg"), "w").write(
            svg(220, 220, f'<g transform="translate(110 130)">{head(e)}</g>'))
    for n in POSES:
        open(os.path.join(DST, f"walt_pose_{n}.svg"), "w").write(
            svg(400, 480, f'<g transform="translate(200 460)">{pose(n)}</g>'))

    # compositing layers (not in sheets)
    open(os.path.join(DST, "walt_layer_booth_seated.svg"), "w").write(
        svg(400, 480, f'<g transform="translate(200 470)">{pose("booth_layer")}</g>'))
    sheet = []
    for i, (a, e) in enumerate(BOOTH_LAYERS):
        open(os.path.join(DST, f"walt_layer_booth_{a}_{e}.svg"), "w").write(
            svg(400, 480, f'<g transform="translate(200 470)">{booth_layer(a, e)}</g>'))
        sheet.append(f'<g transform="translate({i * 400} 0)"><g transform="translate(200 470)">{booth_layer(a, e)}</g>'
                     f'{label(200, 420, f"{a} · {e}")}</g>')
    open(os.path.join(DST, "sheet_booth_layers.svg"), "w").write(svg(400 * len(BOOTH_LAYERS), 480, "".join(sheet), BG))

    # expression sheet 4x2
    body = []
    for i, e in enumerate(EXPRESSIONS):
        cx, cy = 200 + (i % 4) * 340, 210 + (i // 4) * 340
        body.append(f'<g transform="translate({cx} {cy}) scale(1.45)">{head(e)}</g>')
        body.append(label(cx, cy + 140, f"walt_exp_{e}"))
    open(os.path.join(DST, "sheet_expressions.svg"), "w").write(svg(1360, 720, "".join(body), BG))

    # pose sheet 5x2
    body = []
    for i, n in enumerate(POSES):
        cx, gy = 170 + (i % 5) * 340, 470 + (i // 5) * 520
        body.append(f'<g transform="translate({cx} {gy})">{pose(n)}</g>')
        body.append(label(cx, gy + 36, f"walt_pose_{n}"))
    open(os.path.join(DST, "sheet_poses.svg"), "w").write(svg(1700, 1060, "".join(body), BG))
    print("ok")


if __name__ == "__main__":
    main()
