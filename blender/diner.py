"""Rosie's Diner, built procedurally for Blender (bpy 5.x).

Run:  python blender/diner.py --out renders/sets/diner_booth4.png [--preview]
      (or: blender -b -P blender/diner.py -- --out ...)

Builds the permanent diner set and renders one 9:16 background plate from the
viewer's seat across Booth Four. 2D characters are composited on top later.
Time on the wall clock: 11:40 (Dead Air, Part 1).
"""
import math
import sys
import argparse
import json
import os

import bpy
from mathutils import Matrix, Vector

# ------------------------------------------------------------------ args
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--out", default="renders/sets/diner_booth4.png")
ap.add_argument("--preview", action="store_true")
ap.add_argument("--samples", type=int, default=96)
ap.add_argument("--clock", default="11:40")
ap.add_argument("--toon", action="store_true", help="cartoon shading + outlines, EEVEE")
ap.add_argument("--walt", default="", help="PNG cutout to place in Booth Four as a 3D card")
ap.add_argument("--engine", default="", help="override render engine (e.g. BLENDER_EEVEE, CYCLES)")
ap.add_argument("--studio", action="store_true", help="also build the WHFR studio (x offset 30 m)")
ap.add_argument("--plan", default="", help="baked frames JSON from the three.js planner: render an animation")
ap.add_argument("--frames", default="", help="frame range for --plan, e.g. 0:40 (end exclusive)")
ap.add_argument("--outdir", default="renders/frames", help="where --plan frames go")
ap.add_argument("--export-layout", default="", help="write set boxes as JSON for the planner and quit")
args = ap.parse_args(argv)

# ------------------------------------------------------------------ reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = scene.collection


def hex_rgb(h, a=1.0):
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, a)


_mats = {}


def mat(name, color, rough=0.5, metal=0.0, emit=None, strength=0.0, checker=None, coat=0.0, stripes=None):
    key = (name,)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m["flat_hex"] = (emit if strength and strength > 1 else None) or (checker[0] if checker else color)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = hex_rgb(color)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if coat:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emit:
        bsdf.inputs["Emission Color"].default_value = hex_rgb(emit)
        bsdf.inputs["Emission Strength"].default_value = strength
    if stripes:
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "X"
        wave.inputs["Scale"].default_value = stripes[2]
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = hex_rgb(stripes[0])
        ramp.color_ramp.elements[1].color = hex_rgb(stripes[1])
        ramp.color_ramp.interpolation = "CONSTANT"
        ramp.color_ramp.elements[1].position = 0.5
        coord = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(coord.outputs["Object"], wave.inputs["Vector"])
        nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if checker:
        tex = nt.nodes.new("ShaderNodeTexChecker")
        tex.inputs["Color1"].default_value = hex_rgb(checker[0])
        tex.inputs["Color2"].default_value = hex_rgb(checker[1])
        tex.inputs["Scale"].default_value = checker[2]
        coord = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(coord.outputs["Object"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    _mats[key] = m
    return m


def obj(o, material=None, bevel=0.0, smooth=False):
    if material:
        o.data.materials.clear()
        o.data.materials.append(material)
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width = bevel
        b.segments = 3
        b.limit_method = "ANGLE"
    if smooth and o.type == "MESH":
        for poly in o.data.polygons:
            poly.use_smooth = True
    return o


def box(name, loc, size, material=None, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return obj(o, material, bevel)


def cyl(name, loc, r, depth, material=None, rot=(0, 0, 0), verts=48, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.active_object
    o.name = name
    return obj(o, material, bevel, smooth=True)


def sphere(name, loc, r, material=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=48, ring_count=24)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    return obj(o, material, smooth=True)


def text(name, body, loc, size, material, rot=(math.radians(90), 0, 0), align="CENTER", extrude=0.004):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = extrude
    o = bpy.data.objects.new(name, cu)
    col.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    o.data.materials.append(material)
    return o


# ------------------------------------------------------------------ materials
M = {
    "wall": mat("wall", "#CDB894", 0.85, stripes=("#CDB894", "#BCA47E", 3.0)),
    "wainscot": mat("wainscot", "#5FB3A1", 0.5, coat=0.3),
    "chrome": mat("chrome", "#D8DCE0", 0.18, 1.0),
    "floor": mat("floor", "#111111", 0.35, checker=("#F4F0E6", "#1A1A1A", 3.0), coat=0.6),
    "ceiling": mat("ceiling", "#3A2C25", 0.9),
    "vinyl": mat("vinyl", "#B3262B", 0.32, coat=0.5),
    "vinyl_dark": mat("vinyl_dark", "#7E1A1E", 0.4),
    "formica": mat("formica", "#F3EEE4", 0.25, coat=0.4),
    "wood": mat("wood", "#6B3E26", 0.55),
    "wood_light": mat("wood_light", "#9A6338", 0.5),
    "counter_top": mat("counter_top", "#E9E3D6", 0.22, coat=0.5),
    "counter_front": mat("counter_front", "#B3262B", 0.35, coat=0.4),
    "night": mat("night", "#0B1736", 1.0, emit="#16295E", strength=0.6),
    "neon_red": mat("neon_red", "#FF3B5C", 0.3, emit="#FF1E4A", strength=40),
    "neon_blue": mat("neon_blue", "#38D6FF", 0.3, emit="#38D6FF", strength=10),
    "lamp": mat("lamp", "#FFE3A8", 0.3, emit="#FFD08A", strength=25),
    "lamp_shade": mat("lamp_shade", "#1E5B52", 0.35, 0.2),
    "cork": mat("cork", "#B98A55", 0.9),
    "paper": mat("paper", "#FBF7EC", 0.8),
    "paper_pink": mat("paper_pink", "#F7C9D2", 0.8),
    "paper_yellow": mat("paper_yellow", "#F6E27A", 0.8),
    "ink": mat("ink", "#2B1E16", 0.6),
    "clock_face": mat("clock_face", "#FFFBF0", 0.4, emit="#FFF5DD", strength=0.4),
    "radio_body": mat("radio_body", "#7A4A2A", 0.35, coat=0.6),
    "grille": mat("grille", "#D9C49A", 0.7),
    "dial": mat("dial", "#FFD27A", 0.3, emit="#FFB84A", strength=3),
    "glass": mat("glass", "#FFFFFF", 0.05),
    "ketchup": mat("ketchup", "#C8241E", 0.3),
    "mustard": mat("mustard", "#E8B21E", 0.3),
    "street": mat("street", "#FFC36B", 0.5, emit="#FFB050", strength=12),
    "building": mat("building", "#0A1024", 0.9),
    "window_lit": mat("window_lit", "#FFCF7A", 0.5, emit="#FFC870", strength=4),
}

# ------------------------------------------------------------------ room
# Coordinates: x = left/right, y = depth (camera looks +y), z = up. Units: m.
W, D, H = 7.0, 7.0, 3.1
RIGHT = 2.05  # right wall x (narrow diner: booths left, counter right)
box("floor", (0, 2.0, -0.05), (W, D + 2, 0.1), M["floor"])
box("ceiling", (0, 2.0, H + 0.05), (W, D + 2, 0.1), M["ceiling"])
# far wall (y=4): window x in [-2.4, 0.25], z in [0.95, 2.45]; front door x in [0.42, 1.08]
FY = 4.0
wx0, wx1, wz0, wz1 = -2.4, 0.25, 0.95, 2.45
DX0, DX1, DH = 0.42, 1.08, 2.1
box("farwall_left", ((-W / 2 + wx0) / 2, FY, H / 2), (wx0 + W / 2, 0.2, H), M["wall"])
box("farwall_mid", ((wx1 + DX0) / 2, FY, H / 2), (DX0 - wx1, 0.2, H), M["wall"])
box("farwall_door_head", ((DX0 + DX1) / 2, FY, (DH + H) / 2), (DX1 - DX0, 0.2, H - DH), M["wall"])
box("farwall_right", ((RIGHT + 0.1 + DX1) / 2, FY, H / 2), (RIGHT + 0.1 - DX1, 0.2, H), M["wall"])
box("farwall_low", ((wx0 + wx1) / 2, FY, wz0 / 2), (wx1 - wx0, 0.2, wz0), M["wall"])
box("farwall_high", ((wx0 + wx1) / 2, FY, (wz1 + H) / 2), (wx1 - wx0, 0.2, H - wz1), M["wall"])
# window frame (chrome) + mullions
for x in (wx0, wx1, (wx0 + wx1) / 2):
    box(f"mullion_{x:.2f}", (x, FY - 0.09, (wz0 + wz1) / 2), (0.06, 0.06, wz1 - wz0), M["chrome"], 0.01)
for z in (wz0, wz1):
    box(f"sill_{z}", ((wx0 + wx1) / 2, FY - 0.09, z), (wx1 - wx0 + 0.06, 0.08, 0.06), M["chrome"], 0.01)
# left & right walls
box("wall_left", (-W / 2, 2.0, H / 2), (0.2, D + 2, H), M["wall"])
box("wall_right", (RIGHT, 2.0, H / 2), (0.2, D + 2, H), M["wall"])
# wainscot + chrome strip around
for name, loc, size in [
    ("wain_far", (0, FY - 0.11, 0.45), (W, 0.03, 0.9)),
    ("wain_left", (-W / 2 + 0.11, 2.0, 0.45), (0.03, D + 2, 0.9)),
    ("wain_right", (RIGHT - 0.11, 2.0, 0.45), (0.03, D + 2, 0.9)),
]:
    box(name, loc, size, M["wainscot"])
for name, loc, size in [
    ("strip_far", (0, FY - 0.13, 0.92), (W, 0.03, 0.04)),
    ("strip_left", (-W / 2 + 0.13, 2.0, 0.92), (0.03, D + 2, 0.04)),
    ("strip_right", (RIGHT - 0.13, 2.0, 0.92), (0.03, D + 2, 0.04)),
]:
    box(name, loc, size, M["chrome"])

# ------------------------------------------------------------------ outside (night street)
box("night_sky", (0, FY + 3.0, 2.0), (12, 0.1, 8), M["night"])
for i, x in enumerate([-3.2, -1.6, 0.4, 2.2]):
    h = [2.6, 3.4, 2.2, 3.0][i]
    box(f"bldg_{i}", (x, FY + 2.6, h / 2 + 0.3), (1.3, 0.4, h), M["building"])
    for wz in (1.2, 2.0, 2.8):
        if wz < h:
            for wxo in (-0.3, 0.3):
                if (i + int(wz * 10) + int(wxo * 10)) % 3:
                    box(f"bw_{i}_{wz}_{wxo}", (x + wxo, FY + 2.38, wz + 0.3), (0.22, 0.02, 0.3), M["window_lit"])
cyl("streetpole", (-0.6, FY + 1.6, 1.4), 0.03, 2.8, M["building"])
sphere("streetlamp", (-0.6, FY + 1.6, 2.85), 0.12, M["street"])

# the 11:50 train passes behind the street (animated along x by the plan)
M["train"] = mat("train", "#151826", 0.8)
M["train_win"] = mat("train_win", "#FFE2A0", 0.5, emit="#FFD27A", strength=3)
M["headlight"] = mat("headlight", "#FFFFFF", 0.3, emit="#FFF6D8", strength=30)
TRAIN_Y = FY + 2.05
box("train_body", (0, TRAIN_Y, 1.35), (18.0, 0.5, 1.9), M["train"])
for k in range(16):
    box(f"train_win_{k}", (-8.4 + k * 1.1, TRAIN_Y - 0.26, 1.65), (0.7, 0.02, 0.45), M["train_win"])
cyl("train_headlight", (9.02, TRAIN_Y - 0.1, 1.0), 0.16, 0.04, M["headlight"], rot=(0, math.radians(90), 0))
TRAIN_PARTS = ["train_body", "train_headlight"] + [f"train_win_{k}" for k in range(16)]
TRAIN_PARK = -40.0
for _n in TRAIN_PARTS:
    bpy.data.objects[_n].location.x = TRAIN_PARK

# ------------------------------------------------------------------ neon sign over window
box("neon_board", (-1.0, FY - 0.115, 2.78), (1.3, 0.03, 0.5), M["ceiling"], 0.02)
text("neon_rosies", "Rosie's", (-1.0, FY - 0.14, 2.78), 0.36, M["neon_red"], extrude=0.012)
text("neon_open", "OPEN", (-0.2, FY - 0.12, 1.25), 0.13, M["neon_blue"], extrude=0.008)

# ------------------------------------------------------------------ Booth Four (against window, left of centre)
BX = -0.75
box("booth_seat", (BX, 3.35, 0.45), (1.75, 0.6, 0.18), M["vinyl"], 0.05)
box("booth_back", (BX, 3.72, 0.95), (1.75, 0.22, 0.95), M["vinyl"], 0.08)
for i in range(5):  # tufted channels
    box(f"booth_channel_{i}", (BX - 0.7 + i * 0.35, 3.6, 0.98), (0.02, 0.02, 0.78), M["vinyl_dark"])
box("booth_base", (BX, 3.35, 0.18), (1.7, 0.55, 0.36), M["chrome"], 0.02)
# table
box("table_top", (BX, 2.75, 0.76), (1.25, 0.8, 0.04), M["formica"], 0.015)
box("table_edge", (BX, 2.75, 0.735), (1.27, 0.82, 0.025), M["chrome"], 0.01)
cyl("table_leg", (BX, 2.75, 0.37), 0.05, 0.74, M["chrome"])
cyl("table_foot", (BX, 2.75, 0.02), 0.28, 0.03, M["chrome"])
# table props
cyl("sugar", (BX + 0.5, 3.0, 0.86), 0.05, 0.16, M["glass"])
cyl("sugar_top", (BX + 0.5, 3.0, 0.96), 0.052, 0.04, M["chrome"])
cyl("ketchup", (BX + 0.39, 3.05, 0.88), 0.035, 0.2, M["ketchup"])
cyl("mustard", (BX + 0.31, 3.02, 0.88), 0.035, 0.2, M["mustard"])
box("napkins", (BX + 0.58, 2.92, 0.86), (0.1, 0.12, 0.16), M["chrome"], 0.01)
# Margaret's old mug (on Walt's side) — canon prop
cyl("mug", (BX - 0.05, 2.55, 0.83), 0.045, 0.1, M["paper_pink"])
# neighbouring booth further left
box("booth2_back", (BX - 2.0, 3.72, 0.95), (1.2, 0.22, 0.95), M["vinyl"], 0.08)

# pendant lamp over Booth Four
cyl("pendant_cord", (BX, 2.75, 2.85), 0.008, 0.5, M["ink"])
bpy.ops.mesh.primitive_cone_add(radius1=0.24, radius2=0.06, depth=0.22, location=(BX, 2.75, 2.5), vertices=48)
shade = obj(bpy.context.active_object, M["lamp_shade"], smooth=True)
sphere("pendant_bulb", (BX, 2.75, 2.41), 0.065, M["lamp"])

# ------------------------------------------------------------------ counter (right side, runs in depth)
CX = 1.45
box("counter_front", (CX - 0.28, 1.6, 0.5), (0.06, 4.6, 1.0), M["counter_front"])
box("counter_body", (CX, 1.6, 0.5), (0.5, 4.6, 1.0), M["counter_front"])
box("counter_top", (CX - 0.05, 1.6, 1.03), (0.7, 4.7, 0.06), M["counter_top"], 0.02)
box("counter_kick", (CX - 0.3, 1.6, 0.06), (0.04, 4.6, 0.12), M["chrome"])
box("counter_strip", (CX - 0.31, 1.6, 0.85), (0.02, 4.6, 0.05), M["chrome"])
for i, y in enumerate([-0.4, 0.5, 1.4, 2.3]):
    cyl(f"stool_post_{i}", (CX - 0.75, y, 0.36), 0.035, 0.72, M["chrome"])
    cyl(f"stool_seat_{i}", (CX - 0.75, y, 0.76), 0.2, 0.09, M["vinyl"], bevel=0.02)
    cyl(f"stool_ring_{i}", (CX - 0.75, y, 0.72), 0.205, 0.03, M["chrome"])
    cyl(f"stool_base_{i}", (CX - 0.75, y, 0.02), 0.18, 0.03, M["chrome"])

# radio on the counter (Dale's show) — key prop
RX, RY, RZ = CX - 0.02, 2.55, 1.06
box("radio_body", (RX, RY, RZ + 0.13), (0.22, 0.4, 0.26), M["radio_body"], 0.04)
box("radio_grille", (RX - 0.112, RY + 0.06, RZ + 0.14), (0.01, 0.2, 0.16), M["grille"], 0.005)
cyl("radio_dial", (RX - 0.112, RY - 0.12, RZ + 0.14), 0.045, 0.012, M["dial"], rot=(0, math.radians(90), 0))
cyl("radio_knob", (RX - 0.115, RY - 0.12, RZ + 0.06), 0.022, 0.02, M["chrome"], rot=(0, math.radians(90), 0))

# coffee machine + pie case at counter back
box("coffee_machine", (CX + 0.1, 3.35, 1.3), (0.35, 0.4, 0.5), M["chrome"], 0.03)
cyl("coffee_pot", (CX - 0.06, 3.3, 1.13), 0.07, 0.16, M["glass"])
cyl("pie_case", (CX - 0.05, 1.5, 1.2), 0.2, 0.3, M["glass"])
cyl("pie", (CX - 0.05, 1.5, 1.1), 0.15, 0.05, M["mustard"])

# cork board on right wall above counter, with flyers (Bev's flyer readable-ish)
RW = RIGHT - 0.12
box("corkboard", (RW, 2.6, 1.85), (0.03, 0.9, 0.62), M["cork"], 0.01)
box("cork_frame", (RW + 0.01, 2.6, 1.85), (0.02, 0.96, 0.68), M["wood"])
flyers = [
    ("flyer_bev", 2.38, 1.9, M["paper"], (0.0, 0.26, 0.34)),
    ("flyer_pie", 2.75, 2.0, M["paper_yellow"], (0.0, 0.24, 0.2)),
    ("flyer_band", 2.85, 1.7, M["paper_pink"], (0.0, 0.2, 0.22)),
]
for name, y, z, m, s in flyers:
    box(name, (RW - 0.025, y, z), (0.008, s[1], s[2]), m)
rot_w = (math.radians(90), 0, math.radians(-90))
text("bev_1", "IN LOVING MEMORY", (RW - 0.032, 2.38, 2.02), 0.028, M["ink"], rot=rot_w, extrude=0.0005)
text("bev_2", "BEV", (RW - 0.032, 2.38, 1.93), 0.07, M["ink"], rot=rot_w, extrude=0.0005)
text("bev_3", "LINDQVIST", (RW - 0.032, 2.38, 1.86), 0.04, M["ink"], rot=rot_w, extrude=0.0005)
text("bev_4", "1944 - 2026", (RW - 0.032, 2.38, 1.79), 0.026, M["ink"], rot=rot_w, extrude=0.0005)

# menu board above counter back
box("menu_board", (RIGHT - 0.1, 1.2, 2.45), (0.03, 1.3, 0.55), M["ceiling"], 0.02)
for i, line in enumerate(["COFFEE  .99", "PIE OF THE DAY  2.50", "BLUE PLATE  6.75"]):
    text(f"menu_{i}", line, (RIGHT - 0.125, 1.2, 2.6 - i * 0.13), 0.075, M["paper"], rot=rot_w, extrude=0.001)
# framed pictures on far wall, left of window
for i, (x, z, w, h) in enumerate([(-2.95, 1.9, 0.4, 0.5), (-2.95, 1.3, 0.4, 0.3)]):
    box(f"frame_{i}", (x, FY - 0.12, z), (w, 0.03, h), M["wood"], 0.01)
    box(f"photo_{i}", (x, FY - 0.135, z), (w - 0.08, 0.01, h - 0.08), M["paper_yellow"] if i else M["wainscot"])

# wall clock (far wall, right of window) — reads 11:40
CLX, CLZ = 1.45, 2.3
cyl("clock_rim", (CLX, FY - 0.12, CLZ), 0.27, 0.05, M["chrome"], rot=(math.radians(90), 0, 0))
cyl("clock_face", (CLX, FY - 0.15, CLZ), 0.24, 0.02, M["clock_face"], rot=(math.radians(90), 0, 0))
for h in range(12):
    a = math.radians(h * 30)
    box(f"tick_{h}", (CLX + 0.2 * math.sin(a), FY - 0.165, CLZ + 0.2 * math.cos(a)), (0.012, 0.005, 0.04),
        M["ink"], rot=(0, a, 0))
HAND_SPECS = (("hand_min", 0.19, 0.014), ("hand_hour", 0.12, 0.022))
HAND_PIVOT = Vector((CLX, FY - 0.175, CLZ))
for name, length, width in HAND_SPECS:
    hand = box(name, (CLX, FY - 0.175, CLZ + length / 2), (width, 0.006, length), M["ink"])
    # box() bakes the transform into the mesh; move the origin to the clock centre so the
    # hand can simply be rotated about the y axis
    hand.data.transform(Matrix.Translation(-HAND_PIVOT))
    hand.location = HAND_PIVOT


def set_clock(minutes):
    """Rotate the hands for a time given in minutes after midnight (float ok)."""
    m = minutes % 60
    h = (minutes / 60.0) % 12
    for name, _len, _w in HAND_SPECS:
        ang = math.radians(m * 6 if name == "hand_min" else h * 30)
        bpy.data.objects[name].rotation_euler = (0, ang, 0)


_hh, _mm = (int(v) for v in args.clock.split(":"))
set_clock(_hh * 60 + _mm)
cyl("clock_pin", (CLX, FY - 0.18, CLZ), 0.015, 0.01, M["counter_front"], rot=(math.radians(90), 0, 0))

# ------------------------------------------------------------------ front door (hinge on the right), bell
M["door"] = mat("door", "#2F5D57", 0.5)
M["door_glass"] = mat("door_glass", "#16295E", 0.2, emit="#1E3470", strength=0.5)
M["brass"] = mat("brass", "#C9A227", 0.3, 0.8)
box("door_frame_l", (DX0 - 0.03, FY - 0.1, DH / 2), (0.06, 0.08, DH), M["chrome"])
box("door_frame_r", (DX1 + 0.03, FY - 0.1, DH / 2), (0.06, 0.08, DH), M["chrome"])
box("door_frame_t", ((DX0 + DX1) / 2, FY - 0.1, DH + 0.03), (DX1 - DX0 + 0.12, 0.08, 0.06), M["chrome"])
DOOR_HINGE = Vector((DX1, FY - 0.06, 0.0))
for name, loc, size, m in (("door_panel", ((DX0 + DX1) / 2, FY - 0.06, DH / 2), (DX1 - DX0, 0.05, DH), M["door"]),
                           ("door_window", ((DX0 + DX1) / 2, FY - 0.09, 1.45), (DX1 - DX0 - 0.16, 0.02, 0.8), M["door_glass"]),
                           ("door_handle", (DX0 + 0.08, FY - 0.12, 1.05), (0.03, 0.05, 0.16), M["brass"])):
    part = box(name, loc, size, m)
    part.data.transform(Matrix.Translation(-DOOR_HINGE))   # pivot on the hinge so it can swing
    part.location = DOOR_HINGE
DOOR_PARTS = ("door_panel", "door_window", "door_handle")
bpy.ops.mesh.primitive_cone_add(radius1=0.06, radius2=0.015, depth=0.09, location=(DX0 + 0.12, FY - 0.16, DH - 0.08), vertices=24)
bell = obj(bpy.context.active_object, M["brass"], smooth=True)
bell.name = "door_bell"
cyl("door_bell_arm", (DX0 + 0.12, FY - 0.12, DH - 0.02), 0.006, 0.08, M["brass"], rot=(math.radians(90), 0, 0))
BELL_PIVOT = Vector((DX0 + 0.12, FY - 0.16, DH - 0.03))
bell.data.transform(Matrix.Translation(-(BELL_PIVOT - bell.location)))
bell.location = BELL_PIVOT

# ceiling pendants along counter
for i, y in enumerate([0.6, 1.8, 3.0]):
    cyl(f"cpend_cord_{i}", (CX - 0.4, y, 2.8), 0.006, 0.6, M["ink"])
    sphere(f"cpend_{i}", (CX - 0.4, y, 2.45), 0.11, M["lamp"])

# ------------------------------------------------------------------ WHFR studio (separate set, x offset 30 m)
SX = 30.0
if args.studio or args.plan:
    M.update({
        "st_wall": mat("st_wall", "#2E3446", 0.9),
        "st_floor": mat("st_floor", "#23201F", 0.8),
        "st_panel": mat("st_panel", "#3B4257", 0.9, stripes=("#3B4257", "#343A4E", 6.0)),
        "blind": mat("blind", "#C9D2EA", 0.6, emit="#9DB2F0", strength=0.9),
        "desk": mat("desk", "#4A3326", 0.5),
        "console": mat("console", "#1C1D22", 0.4),
        "btn_g": mat("btn_g", "#46E08A", 0.3, emit="#46E08A", strength=6),
        "btn_a": mat("btn_a", "#FFB347", 0.3, emit="#FFB347", strength=6),
        "onair": mat("onair", "#FF2A2A", 0.3, emit="#FF1E1E", strength=30),
        "onair_txt": mat("onair_txt", "#FFF4E8", 0.3, emit="#FFF4E8", strength=8),
        "sil": mat("sil", "#0E0B10", 0.9),
        "mic": mat("mic", "#2A2A2E", 0.3, 0.8),
    })
    box("st_floor", (SX, 1.5, -0.05), (4.4, 6.0, 0.1), M["st_floor"])
    box("st_ceiling", (SX, 1.5, 2.85), (4.4, 6.0, 0.1), M["st_wall"])
    box("st_far", (SX, 4.0, 1.4), (4.4, 0.2, 2.8), M["st_panel"])
    box("st_left", (SX - 2.2, 1.5, 1.4), (0.2, 6.0, 2.8), M["st_wall"])
    box("st_right", (SX + 2.2, 1.5, 1.4), (0.2, 6.0, 2.8), M["st_wall"])
    box("st_near", (SX, -1.5, 1.4), (4.4, 0.2, 2.8), M["st_wall"])
    # window on far wall, blinds down (Lights Out ritual)
    box("st_win_frame", (SX + 0.8, 3.88, 1.55), (1.7, 0.04, 1.3), M["console"])
    for i in range(16):
        box(f"st_slat_{i}", (SX + 0.8, 3.84, 0.97 + i * 0.075), (1.6, 0.02, 0.055), M["blind"], rot=(math.radians(20), 0, 0))
    # ON AIR lamp over the door side
    box("st_onair", (SX - 0.9, 3.86, 2.25), (0.7, 0.06, 0.22), M["onair"], 0.02)
    text("st_onair_txt", "ON AIR", (SX - 0.9, 3.82, 2.25), 0.12, M["onair_txt"], extrude=0.004)
    # desk + console + mic
    box("st_desk", (SX, 2.6, 0.74), (1.8, 0.8, 0.05), M["desk"], 0.01)
    box("st_desk_front", (SX, 2.22, 0.38), (1.8, 0.04, 0.72), M["desk"])
    box("st_console", (SX + 0.35, 2.55, 0.8), (0.7, 0.4, 0.06), M["console"], 0.01)
    for i in range(6):
        box(f"st_btn_{i}", (SX + 0.1 + i * 0.1, 2.45, 0.835), (0.04, 0.04, 0.01), M["btn_g"] if i % 2 else M["btn_a"])
    # Dale: distant featureless silhouette at the desk

# ------------------------------------------------------------------ lights
def light(name, kind, loc, energy, color, size=0.3, rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = hex_rgb(color)[:3]
    if kind == "AREA":
        ld.size = size
    elif kind in ("POINT", "SPOT"):
        ld.shadow_soft_size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = rot
    col.objects.link(lo)
    return lo


light("booth_key", "POINT", (BX, 2.75, 2.3), 320, "#FFB868", 0.15)
light("counter_fill_0", "POINT", (CX - 0.4, 0.6, 2.3), 32 if args.toon else 90, "#FFD49A", 0.2)
light("counter_fill_1", "POINT", (CX - 0.4, 1.8, 2.3), 32 if args.toon else 90, "#FFD49A", 0.2)
light("counter_fill_2", "POINT", (CX - 0.4, 3.0, 2.3), 32 if args.toon else 90, "#FFD49A", 0.2)
light("neon_spill", "AREA", (0.0, FY - 0.4, 2.7), 90, "#FF3B6B", 1.4, rot=(math.radians(100), 0, 0))
light("window_blue", "AREA", (-0.75, FY + 0.4, 1.7), 140, "#4A6CFF", 2.5, rot=(math.radians(-90), 0, 0))
light("room_ambient", "AREA", (0, 1.0, 3.0), 10 if args.toon else 45, "#C9C2E8" if args.toon else "#FFE2B8", 4.0)
train_light = light("train_light", "POINT", (9.3 + TRAIN_PARK, TRAIN_Y - 0.6, 1.1), 400, "#FFF2CC", 0.3)
if args.studio or args.plan:
    light("st_red", "POINT", (SX - 0.9, 3.4, 2.1), 120, "#FF2A2A", 0.2)
    light("st_desk", "POINT", (SX + 0.4, 2.2, 1.5), 40, "#FFC27A", 0.2)
    light("st_blind", "AREA", (SX + 0.8, 3.5, 1.6), 30, "#7D95E0", 1.4, rot=(math.radians(90), 0, 0))

world = bpy.data.worlds.new("world")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = hex_rgb("#0B1430")
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.3

# ------------------------------------------------------------------ camera: viewer's seat across Booth Four
cam_d = bpy.data.cameras.new("cam_booth4")
cam_d.lens = 21
cam_d.dof.use_dof = True
cam_d.dof.aperture_fstop = 4.0
cam = bpy.data.objects.new("cam_booth4", cam_d)
col.objects.link(cam)
cam.location = (-0.15, 0.75, 1.3)
target = Vector((0.05, 3.6, 1.32))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
focus = bpy.data.objects.new("focus", None)
col.objects.link(focus)
focus.location = (BX, 3.3, 1.2)
cam_d.dof.focus_object = focus
scene.camera = cam

# ------------------------------------------------------------------ toon conversion
SOFT = {"wall", "ceiling", "floor", "st_wall", "st_panel", "st_floor", "wainscot"}
DESAT = 0.15          # pull base colours 15% toward their grey: night, not candy


def toonify(m):
    """Flat 3-step night-time cartoon shading: cool dark shadows, muted colours, capped glow."""
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    out = nt.nodes.get("Material Output")
    if not bsdf or not out:
        return
    base_link = next((l for l in nt.links if l.to_socket == bsdf.inputs["Base Color"]), None)
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    # big surfaces get a smooth ramp so point-light falloff does not draw rings on the walls
    ramp.color_ramp.interpolation = "EASE" if m.name in SOFT else "CONSTANT"
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.05, 0.05, 0.09, 1)
    e[1].position, e[1].color = 0.12, (0.22, 0.21, 0.29, 1)
    e3 = e.new(0.50); e3.color = (0.64, 0.60, 0.58, 1)
    sat = nt.nodes.new("ShaderNodeHueSaturation")
    sat.inputs["Saturation"].default_value = 1.0 - DESAT
    if base_link:
        nt.links.new(base_link.from_socket, sat.inputs["Color"])
    else:
        sat.inputs["Color"].default_value = bsdf.inputs["Base Color"].default_value
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(sat.outputs["Color"], mix.inputs["A"])
    nt.links.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
    nt.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["B"])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mix.outputs["Result"], em.inputs["Color"])
    strength = bsdf.inputs["Emission Strength"].default_value
    if strength > 1.0:
        # light sources (neon, lamps, ON AIR, dial): pure saturated colour, not shaded, not clipped
        glow = nt.nodes.new("ShaderNodeEmission")
        glow.inputs["Color"].default_value = bsdf.inputs["Emission Color"].default_value
        glow.inputs["Strength"].default_value = 1.0
        nt.links.new(glow.outputs["Emission"], out.inputs["Surface"])
    elif strength > 0:
        glow = nt.nodes.new("ShaderNodeEmission")
        glow.inputs["Color"].default_value = bsdf.inputs["Emission Color"].default_value
        glow.inputs["Strength"].default_value = strength
        add = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(em.outputs["Emission"], add.inputs[0])
        nt.links.new(glow.outputs["Emission"], add.inputs[1])
        nt.links.new(add.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

if args.toon:
    for m in bpy.data.materials:
        if m.use_nodes:
            toonify(m)
    # dark ink outline on everything, like the characters
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = 2.2
    ls = scene.view_layers[0].freestyle_settings.linesets[0]
    ls.select_by_visibility = True
    ls.select_crease = True
    ls.select_silhouette = True
    ls.select_border = True
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("ink")
    ls.linestyle.color = (0.10, 0.06, 0.05)
    ls.linestyle.thickness = 2.2
    cam_d.dof.use_dof = False

# ------------------------------------------------------------------ 2D character cards in the 3D sets
_cards = None


def add_card(name, png, x, y, z_bottom, height, tint="#FFFFFF"):
    """A cut-out character as an unlit, alpha-blended plane facing the camera side (-y)."""
    global _cards
    img = bpy.data.images.load(os.path.abspath(png))
    w_px, h_px = img.size
    width = height * w_px / h_px
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y, z_bottom + height / 2),
                                     rotation=(math.radians(90), 0, 0))
    card = bpy.context.active_object
    card.name = name
    card.scale = (width, height, 1)
    cm = bpy.data.materials.new(name)
    cm.use_nodes = True
    nt = cm.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
    em = nt.nodes.new("ShaderNodeEmission")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    tn = nt.nodes.new("ShaderNodeMix"); tn.data_type = "RGBA"; tn.blend_type = "MULTIPLY"
    tn.inputs["Factor"].default_value = 1.0
    tn.inputs["B"].default_value = hex_rgb(tint)
    nt.links.new(tex.outputs["Color"], tn.inputs["A"])
    nt.links.new(tn.outputs["Result"], em.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], mx.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mx.inputs[1])
    nt.links.new(em.outputs["Emission"], mx.inputs[2])
    nt.links.new(mx.outputs["Shader"], nt.nodes["Material Output"].inputs["Surface"])
    card.data.materials.append(cm)
    card.visible_shadow = False
    # keep cards out of the freestyle outline pass (their edges would draw a frame)
    if _cards is None:
        _cards = bpy.data.collections.new("cards")
        col.children.link(_cards)
        if scene.render.use_freestyle:
            ls = scene.view_layers[0].freestyle_settings.linesets[0]
            ls.select_by_collection = True
            ls.collection = _cards
            ls.collection_negation = "EXCLUSIVE"
    for c in list(card.users_collection):
        c.objects.unlink(card)
    _cards.objects.link(card)
    return card


_plan_has_cards = bool(args.plan and json.load(open(args.plan)).get("cards"))
if args.walt and not _plan_has_cards:
    # Walt in Booth Four; the table hides the lower quarter of the card
    WALT_H = 2.05
    add_card("walt_card", args.walt, BX - 0.05, 3.40, 0.78 - WALT_H * 0.25, WALT_H,
             tint="#D9C2A3" if args.toon else "#F3DDBE")
PLAN_CARDS = {}
if args.plan:
    _baked = json.load(open(args.plan))
    for cd in _baked.get("cards", []):
        c = add_card(cd["name"], cd["png"], 0, 0, 0, cd["height"], tint=cd.get("tint", "#D9C2A3" if args.toon else "#FFFFFF"))
        # re-pivot: origin at the bottom centre so per-frame positions are the feet / table line
        c.data.transform(Matrix.Translation((0, 0.5, 0)))  # unit plane, local y is up: bottom edge to origin
        c.rotation_euler = (math.radians(90), 0, math.radians(cd.get("rot_z", 0)))
        if cd.get("flip"):
            c.scale.x = -c.scale.x
        c.hide_render = True
        PLAN_CARDS[cd["name"]] = c
DALE_PNG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "renders", "characters", "dale_silhouette.png")
if (args.studio or args.plan) and os.path.exists(DALE_PNG):
    # Dale: pure silhouette against the lit blinds, mic in front of his face
    add_card("dale_card", DALE_PNG, SX + 0.78, 3.40, 0.42, 1.30)

# ------------------------------------------------------------------ render settings
engine = args.engine or ("BLENDER_EEVEE" if args.toon else "CYCLES")
scene.render.engine = engine
if engine == "CYCLES":
    scene.cycles.device = "CPU"
    scene.cycles.samples = 24 if args.preview else args.samples
    scene.cycles.use_denoising = True
else:
    scene.eevee.taa_render_samples = 16 if args.preview else 32
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 50 if args.preview else 100
if args.toon:
    scene.view_settings.view_transform = "Standard"
else:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.image_settings.file_format = "PNG"
import time


def export_layout(path):
    """Every mesh as a world-space box + flat colour, for the three.js planner."""
    out = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in scene.objects:
        if o.type not in ("MESH", "FONT"):
            continue
        corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
        lo = [min(c[i] for c in corners) for i in range(3)]
        hi = [max(c[i] for c in corners) for i in range(3)]
        color = "#888888"
        if o.active_material:
            m = o.active_material
            src = m.get("flat_hex")
            color = src or color
        out.append({"name": o.name, "min": lo, "max": hi, "color": color})
    lights = [{"name": o.name, "pos": list(o.location), "color": "#%02x%02x%02x" % tuple(int(min(1, c) * 255) for c in o.data.color)}
              for o in scene.objects if o.type == "LIGHT"]
    with open(path, "w") as f:
        json.dump({"boxes": out, "lights": lights}, f)
    print("layout", path, len(out), "boxes")


def apply_frame(fr):
    cam.location = Vector(fr["pos"])
    cam.rotation_euler = (Vector(fr["target"]) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_d.lens = fr["lens"]
    if fr.get("clock") is not None:
        set_clock(fr["clock"])
    an = fr.get("anim", {})
    tx = an.get("train_x", TRAIN_PARK)
    for n in TRAIN_PARTS:
        bpy.data.objects[n].location.x = tx
    train_light.location.x = 9.3 + tx
    for n in DOOR_PARTS:
        bpy.data.objects[n].rotation_euler = (0, 0, math.radians(an.get("door_open", 0)))
    bpy.data.objects["door_bell"].rotation_euler = (math.radians(an.get("bell_swing", 0)), 0, 0)
    bpy.data.objects["mug"].location = Vector(an.get("mug_shake", (0, 0, 0)))
    hidden = set(fr.get("hidden", []))
    for n in ("radio_dial",):
        bpy.data.objects[n].hide_render = n in hidden
    for name, c in PLAN_CARDS.items():
        pos = fr.get("cards", {}).get(name)
        c.hide_render = pos is None
        if pos is not None:
            c.location = Vector(pos)


if args.export_layout:
    export_layout(args.export_layout)
elif args.plan:
    plan = json.load(open(args.plan))
    frames = plan["frames"]
    a, b = 0, len(frames)
    if args.frames:
        a, b = (int(v) for v in args.frames.split(":"))
        b = min(b, len(frames))
    os.makedirs(args.outdir, exist_ok=True)
    t0 = time.time()
    for i in range(a, b):
        apply_frame(frames[i])
        scene.render.filepath = os.path.join(os.path.abspath(args.outdir), f"f{i:04d}.png")
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"frame {i} render_seconds {time.time() - t:.1f}", flush=True)
    print(f"done {b - a} frames in {time.time() - t0:.0f}s")
else:
    scene.render.filepath = args.out
    _t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"render_seconds {time.time() - _t:.1f}")
    print("rendered", args.out)
