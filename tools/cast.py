#!/usr/bin/env python3
"""Supporting cast cards for Dead Air (from the approved lineup_v1 designs).

Cal Duffy (afternoon host) and the waitress (Rosie, unnamed in Part 1), as full-figure
cards with transparent background, feet at the bottom edge, for add_card() in Blender.

Usage: python3 tools/cast.py   (writes characters/src/cast/*.svg + a review sheet)
"""
import os

OUT = "#2B1E16"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DST = os.path.join(ROOT, "characters", "src", "cast")


def limb(pts, w=7):
    d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
    return f'<path d="{d}" fill="none" stroke="{OUT}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def hand(x, y, skin):
    return f'<circle cx="{x}" cy="{y}" r="8" fill="{skin}" stroke="{OUT}" stroke-width="4"/>'


# ---------------------------------------------------------------- Cal Duffy
CAL_SKIN = "#E9C3A0"


def cal_face(expr):
    eyes = {"bright": (0, 0), "flat": (6, 0), "tense": (8, 2)}[expr]
    ex, ey = eyes
    s = [f'<circle cx="0" cy="-266" r="62" fill="{CAL_SKIN}" stroke="{OUT}" stroke-width="8"/>',
         f'<path d="M -62 -268 Q -66 -330 -12 -336 Q 34 -352 54 -328 Q 68 -308 62 -272 Q 44 -300 4 -302 Q -34 -300 -62 -268 Z" fill="#3A2A20" stroke="{OUT}" stroke-width="7"/>',
         f'<circle cx="{-20 + ex}" cy="{-268 + ey}" r="5" fill="{OUT}"/>',
         f'<circle cx="{20 + ex}" cy="{-268 + ey}" r="5" fill="{OUT}"/>']
    if expr == "bright":
        s.append(f'<path d="M -32 -286 L -10 -290 M 10 -290 L 32 -286" fill="none" stroke="{OUT}" stroke-width="5" stroke-linecap="round"/>')
        s.append(f'<path d="M -22 -240 Q 0 -218 22 -240" fill="#FFFFFF" stroke="{OUT}" stroke-width="4"/>')
    elif expr == "flat":
        s.append(f'<path d="M -32 -284 L -10 -286 M 10 -286 L 32 -284" fill="none" stroke="{OUT}" stroke-width="5" stroke-linecap="round"/>')
        s.append(f'<path d="M -14 -236 L 14 -236" fill="none" stroke="{OUT}" stroke-width="4" stroke-linecap="round"/>')
    else:  # tense: forced smile, brows pinched
        s.append(f'<path d="M -32 -282 L -10 -290 M 10 -290 L 32 -282" fill="none" stroke="{OUT}" stroke-width="5" stroke-linecap="round"/>')
        s.append(f'<path d="M -18 -238 Q 0 -230 18 -238" fill="none" stroke="{OUT}" stroke-width="4" stroke-linecap="round"/>')
    return "".join(s)


def cal_body():
    return (f'<path d="M -40 -206 L 40 -206 Q 48 -150 44 -96 L -44 -96 Q -48 -150 -40 -206 Z" fill="#5B6B3A" stroke="{OUT}" stroke-width="8" stroke-linejoin="round"/>'
            f'<rect x="-44" y="-108" width="88" height="12" fill="#3F4A28" stroke="{OUT}" stroke-width="4"/>'
            f'<path d="M -16 -206 L 0 -178 L 16 -206 Z" fill="#FFFFFF" stroke="{OUT}" stroke-width="4"/>'
            f'<line x1="0" y1="-178" x2="0" y2="-108" stroke="{OUT}" stroke-width="3"/>'
            # headphones round his neck: his trade mark
            f'<path d="M -34 -206 Q 0 -176 34 -206" fill="none" stroke="#222" stroke-width="7"/>'
            f'<ellipse cx="-34" cy="-204" rx="10" ry="13" fill="#333" stroke="{OUT}" stroke-width="4"/>'
            f'<ellipse cx="34" cy="-204" rx="10" ry="13" fill="#333" stroke="{OUT}" stroke-width="4"/>')


def cal(pose, expr):
    pants = f'<rect x="-40" y="-98" width="80" height="18" rx="4" fill="#3B4A6B" stroke="{OUT}" stroke-width="5"/>'
    shoe = lambda x, y: f'<ellipse cx="{x}" cy="{y}" rx="15" ry="8" fill="#F5F1E8" stroke="{OUT}" stroke-width="4"/>'
    if pose == "wave":   # walking in, waving at Walt
        legs = limb([(-16, -84), (-24, -44), (-30, -8)]) + limb([(16, -84), (20, -44), (30, -10)]) + shoe(-36, -4) + shoe(36, -6)
        arms = limb([(-38, -186), (-50, -150), (-56, -116)]) + hand(-56, -114, CAL_SKIN) + \
               limb([(38, -188), (74, -238)]) + hand(76, -242, CAL_SKIN)
        return legs + pants + cal_body() + arms + cal_face(expr)
    if pose in ("sit", "sit_cup"):  # on a counter stool, three-quarter to the counter (viewer right)
        legs = limb([(-16, -84), (14, -70), (14, -8)]) + limb([(16, -84), (46, -70), (46, -8)]) + shoe(20, -4) + shoe(52, -4)
        if pose == "sit":
            arms = limb([(-38, -186), (-20, -140), (30, -126)]) + hand(32, -126, CAL_SKIN) + \
                   limb([(38, -188), (60, -150), (70, -128)]) + hand(72, -126, CAL_SKIN)
        else:  # setting his cup down, slowly
            cupg = (f'<path d="M 64 -150 L 90 -150 L 87 -120 L 67 -120 Z" fill="#FFFFFF" stroke="{OUT}" stroke-width="4" stroke-linejoin="round"/>'
                    f'<rect x="66" y="-142" width="23" height="7" fill="#5FB3A1"/>')
            arms = limb([(-38, -186), (-20, -140), (30, -126)]) + hand(32, -126, CAL_SKIN) + \
                   limb([(38, -188), (62, -160), (70, -140)]) + cupg + hand(66, -138, CAL_SKIN)
        return legs + pants + cal_body() + arms + cal_face(expr)
    raise ValueError(pose)


# ---------------------------------------------------------------- Waitress (Rosie)
ROSIE_SKIN = "#F4D3BC"
HAIR = "#B0603A"


def rosie_face(expr):
    s = [f'<g fill="{HAIR}" stroke="{OUT}" stroke-width="5">'
         '<circle cx="-48" cy="-300" r="20"/><circle cx="-24" cy="-322" r="22"/><circle cx="6" cy="-330" r="22"/>'
         '<circle cx="34" cy="-318" r="21"/><circle cx="54" cy="-294" r="19"/><circle cx="-60" cy="-272" r="16"/><circle cx="62" cy="-268" r="15"/></g>',
         f'<circle cx="0" cy="-264" r="62" fill="{ROSIE_SKIN}" stroke="{OUT}" stroke-width="8"/>',
         f'<path d="M -56 -280 Q -40 -312 0 -310 Q 40 -312 56 -280 Q 30 -296 0 -294 Q -30 -296 -56 -280 Z" fill="{HAIR}"/>',
         '<circle cx="-36" cy="-244" r="10" fill="#F2A99A" opacity="0.6"/><circle cx="36" cy="-244" r="10" fill="#F2A99A" opacity="0.6"/>']
    if expr == "smile":
        s.append(f'<path d="M -27 -268 Q -20 -276 -13 -268 M 13 -268 Q 20 -276 27 -268" fill="none" stroke="{OUT}" stroke-width="4" stroke-linecap="round"/>')
        s.append(f'<path d="M -20 -240 Q 0 -222 20 -240" fill="#FFFFFF" stroke="{OUT}" stroke-width="4"/>')
    else:  # warm: eyes open, small smile, looking up at the clock
        s.append(f'<circle cx="-18" cy="-272" r="5" fill="{OUT}"/><circle cx="22" cy="-272" r="5" fill="{OUT}"/>')
        s.append(f'<path d="M -14 -238 Q 0 -228 14 -238" fill="none" stroke="{OUT}" stroke-width="4" stroke-linecap="round"/>')
    return "".join(s)


def rosie_body():
    return (f'<path d="M -32 -204 L 32 -204 L 52 -92 Q 52 -84 44 -84 L -44 -84 Q -52 -84 -52 -92 Z" fill="#E58FA6" stroke="{OUT}" stroke-width="8" stroke-linejoin="round"/>'
            f'<path d="M -30 -140 L 30 -140 L 38 -92 L -38 -92 Z" fill="#FFFFFF" stroke="{OUT}" stroke-width="4"/>'
            f'<path d="M -18 -204 L 0 -186 L 18 -204 Z" fill="#FFFFFF" stroke="{OUT}" stroke-width="4"/>'
            f'<rect x="-30" y="-178" width="20" height="9" rx="2" fill="#FFFFFF" stroke="{OUT}" stroke-width="2.5"/>')


def pot(x, y):
    return (f'<path d="M {x-4} {y-18} L {x+20} {y-18} L {x+28} {y+28} Q {x+8} {y+36} {x-12} {y+28} Z" fill="#DDE6EA" stroke="{OUT}" stroke-width="4"/>'
            f'<path d="M {x-11} {y+18} Q {x+8} {y+24} {x+27} {y+18} L {x+28} {y+28} Q {x+8} {y+36} {x-12} {y+28} Z" fill="#5A3A22" stroke="{OUT}" stroke-width="3"/>'
            f'<rect x="{x-2}" y="{y-28}" width="20" height="10" fill="#2B2B2B" stroke="{OUT}" stroke-width="3"/>')


def rosie(pose, expr):
    shoe = lambda x: f'<ellipse cx="{x}" cy="-4" rx="13" ry="7" fill="#FFFFFF" stroke="{OUT}" stroke-width="4"/>'
    legs = limb([(-14, -84), (-14, -8)]) + limb([(14, -84), (14, -8)]) + shoe(-19) + shoe(19)
    if pose == "pot":
        arms = limb([(-32, -184), (-46, -116)]) + hand(-46, -114, ROSIE_SKIN) + \
               limb([(32, -184), (62, -150)]) + pot(62, -150) + hand(62, -150, ROSIE_SKIN)
    elif pose == "point_up":  # "Ten minutes, Walt." pointing up-left at the clock
        arms = limb([(-32, -184), (-62, -232), (-80, -290)]) + hand(-82, -294, ROSIE_SKIN) + \
               limb([(32, -184), (62, -150)]) + pot(62, -150) + hand(62, -150, ROSIE_SKIN)
    else:
        raise ValueError(pose)
    return legs + rosie_body() + arms + rosie_face(expr)


# ---------------------------------------------------------------- Nora Fenn (producer), for her suspect card
NORA_SKIN = "#F0CDB0"


def nora():
    shoe = lambda x: f'<ellipse cx="{x}" cy="-4" rx="13" ry="7" fill="#2B2B2B" stroke="{OUT}" stroke-width="4"/>'
    legs = limb([(-14, -84), (-14, -8)]) + limb([(14, -84), (14, -8)]) + shoe(-19) + shoe(19)
    body = (f'<rect x="-36" y="-98" width="72" height="18" rx="4" fill="#3A3A40" stroke="{OUT}" stroke-width="5"/>'
            + limb([(-32, -184), (-44, -112)]) +
            f'<path d="M -34 -204 L 34 -204 Q 42 -150 38 -96 L -38 -96 Q -42 -150 -34 -204 Z" fill="#2F6F73" stroke="{OUT}" stroke-width="8" stroke-linejoin="round"/>'
            f'<rect x="-22" y="-210" width="44" height="12" rx="5" fill="#2F6F73" stroke="{OUT}" stroke-width="4"/>'
            f'<path d="M -12 -200 L 0 -160 L 12 -200" fill="none" stroke="#B8322C" stroke-width="3"/>'
            f'<rect x="-9" y="-160" width="18" height="22" rx="2" fill="#FFFFFF" stroke="{OUT}" stroke-width="3"/>'
            + limb([(32, -184), (22, -140)]) +
            f'<rect x="14" y="-176" width="36" height="46" rx="3" fill="#A8794A" stroke="{OUT}" stroke-width="4"/>'
            f'<rect x="19" y="-168" width="26" height="34" fill="#FFFFFF" stroke="{OUT}" stroke-width="2"/>'
            f'<path d="M 23 -158 H 41 M 23 -150 H 41 M 23 -142 H 36" stroke="{OUT}" stroke-width="2"/>')
    head = (f'<circle cx="0" cy="-332" r="24" fill="#2A2220" stroke="{OUT}" stroke-width="7"/>'
            f'<line x1="-14" y1="-356" x2="18" y2="-326" stroke="#E8B830" stroke-width="5"/>'
            f'<circle cx="0" cy="-264" r="62" fill="{NORA_SKIN}" stroke="{OUT}" stroke-width="8"/>'
            f'<path d="M -62 -262 Q -62 -326 0 -326 Q 62 -326 62 -262 Q 50 -300 0 -302 Q -50 -300 -62 -262 Z" fill="#2A2220" stroke="{OUT}" stroke-width="7"/>'
            f'<rect x="-34" y="-276" width="26" height="18" rx="3" fill="none" stroke="{OUT}" stroke-width="4"/>'
            f'<rect x="8" y="-276" width="26" height="18" rx="3" fill="none" stroke="{OUT}" stroke-width="4"/>'
            f'<line x1="-8" y1="-268" x2="8" y2="-268" stroke="{OUT}" stroke-width="3"/>'
            f'<circle cx="-21" cy="-267" r="4.5" fill="{OUT}"/><circle cx="21" cy="-267" r="4.5" fill="{OUT}"/>'
            f'<path d="M -32 -290 L -12 -286 M 12 -286 L 32 -290" fill="none" stroke="{OUT}" stroke-width="4" stroke-linecap="round"/>'
            f'<path d="M -12 -232 Q 0 -237 12 -232" fill="none" stroke="{OUT}" stroke-width="4" stroke-linecap="round"/>')
    return legs + body + head


# ---------------------------------------------------------------- output
CARDS = {
    "cal_wave_bright": lambda: cal("wave", "bright"),
    "cal_sit_bright": lambda: cal("sit", "bright"),
    "cal_sit_cup_tense": lambda: cal("sit_cup", "tense"),
    "rosie_pot_smile": lambda: rosie("pot", "smile"),
    "rosie_point_up_warm": lambda: rosie("point_up", "warm"),
    "nora_stand": nora,
}


def svg(w, h, body, bg=None):
    b = f'<rect width="{w}" height="{h}" fill="{bg}"/>' if bg else ""
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{b}{body}</svg>\n'


def main():
    os.makedirs(DST, exist_ok=True)
    sheet = []
    for i, (name, fn) in enumerate(CARDS.items()):
        # 400x480 card, feet 8 px above the bottom edge, figure centred
        open(os.path.join(DST, f"{name}.svg"), "w").write(svg(400, 480, f'<g transform="translate(200 472)">{fn()}</g>'))
        sheet.append(f'<g transform="translate({i * 400 + 200} 472)">{fn()}</g>'
                     f'<text x="{i * 400 + 200}" y="40" font-family="DejaVu Sans, sans-serif" font-size="22" font-weight="bold" fill="{OUT}" text-anchor="middle">{name}</text>')
    open(os.path.join(DST, "sheet_cast_part1.svg"), "w").write(svg(400 * len(CARDS), 480, "".join(sheet), "#EFC25E"))
    print("ok")


if __name__ == "__main__":
    main()
