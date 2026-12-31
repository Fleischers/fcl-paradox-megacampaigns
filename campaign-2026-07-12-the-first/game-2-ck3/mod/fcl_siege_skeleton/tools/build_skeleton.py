"""
Siege Skeleton (fcl_siege_skeleton) - Repeatable Blender 5.3+ Asset Builder
===========================================================================
Generates:
  1. Stylized low-poly Skyrim-style Skeleton Warrior rigged to CK3 1.19's exact
     61-bone infantry skeleton (`THE_RIG` from unit_western_infantry_02.mesh).
  2. Rusty Ancient Nord round shield (`fcl_siege_skeleton_shield.mesh`) aligned
     to `Left_hand_node_1` with vanilla `shield_effect_1..5` locators.
  3. Notched Ancient Nord war-axe (`fcl_siege_skeleton_weapon.mesh`) aligned to
     `Right_hand_node_1` with vanilla `effect_tip` locator.
  4. Invisible `Collision`-shader bounding box (`fcl_siege_skeleton_collider.mesh`)
     for the wrapper entity so armies stay clickable on the campaign map.
  5. UV-mapped 512x512 PBR `.dds` textures (diffuse, RRxG normal, properties)
     with full 10-level mipmap chains for both skeleton and weapons.
  6. Editable Blender source scene (`tools/source/fcl_siege_skeleton.blend`).

Usage (headless):
  blender --background --python tools/build_skeleton.py

If `io_pdx_mesh` is installed in Blender, pass `--use-io-pdx-mesh` to also run
its exporter; by default this script writes CK3 1.19's verified `@@b@` binary
`.mesh` format directly with zero third-party addon dependencies.
"""

import json
import math
import os
import struct
import sys

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector
import numpy as np


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
MOD_ROOT = os.path.dirname(TOOLS_DIR)
OUT_GFX_DIR = os.path.join(MOD_ROOT, "gfx", "models", "units", "infantry", "fcl_siege_skeleton")
OUT_BLEND_DIR = os.path.join(TOOLS_DIR, "source")
SKEL_JSON_PATH = os.path.join(TOOLS_DIR, "ck3_infantry_skeleton.json")

os.makedirs(OUT_GFX_DIR, exist_ok=True)
os.makedirs(OUT_BLEND_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Coordinate conversion helpers
# ---------------------------------------------------------------------------
# CK3 PDX `.mesh` space (verified against unit_western_infantry_02.mesh):
#   +X = character's LEFT, -X = character's RIGHT
#   +Y = UP (cm; height ~178 cm; pdxmesh scale = 0.06)
#   -Z = FORWARD (face/toes), +Z = BACK
# Blender modeling space (Front view = Numpad 1 looking from -Y toward +Y):
#   +X = character's LEFT, -X = character's RIGHT
#   +Z = UP (cm)
#   -Y = FORWARD (face/toes), +Y = BACK
def pdx_to_bl(p):
    return Vector((p[0], p[2], p[1]))


def bl_to_pdx(v):
    return (float(v[0]), float(v[2]), float(v[1]))


# ---------------------------------------------------------------------------
# Procedural 512x512 PBR DDS Texture Generator (BGRA8888 with full mipmaps)
# ---------------------------------------------------------------------------
def _value_noise(h, w, scale, seed):
    rng = np.random.default_rng(seed)
    gh = max(2, h // scale + 2)
    gw = max(2, w // scale + 2)
    grid = rng.random((gh, gw), dtype=np.float32)
    ys = np.arange(h, dtype=np.float32) / scale
    xs = np.arange(w, dtype=np.float32) / scale
    y0 = np.floor(ys).astype(np.int32)
    x0 = np.floor(xs).astype(np.int32)
    fy = (ys - y0)[:, None]
    fx = (xs - x0)[None, :]
    # smoothstep
    fy = fy * fy * (3.0 - 2.0 * fy)
    fx = fx * fx * (3.0 - 2.0 * fx)
    v00 = grid[y0[:, None], x0[None, :]]
    v10 = grid[y0[:, None], x0[None, :] + 1]
    v01 = grid[y0[:, None] + 1, x0[None, :]]
    v11 = grid[y0[:, None] + 1, x0[None, :] + 1]
    return (v00 * (1 - fx) + v10 * fx) * (1 - fy) + (v01 * (1 - fx) + v11 * fx) * fy


def _fbm(h, w, base_scale, octaves, seed):
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    tot = 0.0
    sc = base_scale
    for o in range(octaves):
        acc += amp * _value_noise(h, w, max(2, sc), seed + o * 17)
        tot += amp
        amp *= 0.5
        sc = max(2, sc // 2)
    return acc / tot


def _height_to_rrxg_normal(height_map, strength=2.2):
    # Sobel-like gradient -> tangent space normal packed for CK3 UnpackRRxGNormal
    # R = nx, G = ny, B = 0 (not USER_COLOR), A = nx (compat for both RRxG & AG)
    gy = np.roll(height_map, -1, axis=0) - np.roll(height_map, 1, axis=0)
    gx = np.roll(height_map, -1, axis=1) - np.roll(height_map, 1, axis=1)
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(height_map)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx = np.clip((nx * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    ny = np.clip((ny * inv_len * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)
    rgba = np.zeros((height_map.shape[0], height_map.shape[1], 4), dtype=np.uint8)
    rgba[..., 0] = nx
    rgba[..., 1] = ny
    rgba[..., 2] = 0
    rgba[..., 3] = nx
    return rgba


def write_dds_rgba8(path, rgba_u8, is_normal=False):
    """Write uncompressed 32-bit A8R8G8B8 (BGRA) DDS with complete mipmap chain."""
    h, w, ch = rgba_u8.shape
    assert ch == 4 and h == w and (h & (h - 1)) == 0
    mips = []
    cur = rgba_u8.astype(np.float32)
    while True:
        mips.append(np.clip(cur, 0, 255).astype(np.uint8))
        if cur.shape[0] == 1 and cur.shape[1] == 1:
            break
        nh = max(1, cur.shape[0] // 2)
        nw = max(1, cur.shape[1] // 2)
        cur = cur.reshape(nh, 2, nw, 2, 4).mean(axis=(1, 3))
        if is_normal:
            # Keep neutral normal bias clean at tiny mips
            cur[..., 2] = 0.0

    # DDS header (128 bytes total: 'DDS ' + 124-byte DDS_HEADER)
    DDSD_CAPS = 0x1
    DDSD_HEIGHT = 0x2
    DDSD_WIDTH = 0x4
    DDSD_PITCH = 0x8
    DDSD_PIXELFORMAT = 0x1000
    DDSD_MIPMAPCOUNT = 0x20000
    flags = DDSD_CAPS | DDSD_HEIGHT | DDSD_WIDTH | DDSD_PITCH | DDSD_PIXELFORMAT | DDSD_MIPMAPCOUNT

    DDPF_ALPHAPIXELS = 0x1
    DDPF_RGB = 0x40
    pf_flags = DDPF_RGB | DDPF_ALPHAPIXELS

    DDSCAPS_COMPLEX = 0x8
    DDSCAPS_TEXTURE = 0x1000
    DDSCAPS_MIPMAP = 0x400000
    caps1 = DDSCAPS_COMPLEX | DDSCAPS_TEXTURE | DDSCAPS_MIPMAP

    header = bytearray()
    header += b"DDS "
    header += struct.pack(
        "<7I",
        124,           # dwSize
        flags,         # dwFlags
        h,             # dwHeight
        w,             # dwWidth
        w * 4,         # dwPitchOrLinearSize
        0,             # dwDepth
        len(mips),     # dwMipMapCount
    )
    header += b"\x00" * (11 * 4)  # dwReserved1[11]
    # DDS_PIXELFORMAT (32 bytes): A8R8G8B8 -> memory order B, G, R, A
    header += struct.pack(
        "<8I",
        32,            # dwSize
        pf_flags,      # dwFlags
        0,             # dwFourCC
        32,            # dwRGBBitCount
        0x00FF0000,    # dwRBitMask
        0x0000FF00,    # dwGBitMask
        0x000000FF,    # dwBBitMask
        0xFF000000,    # dwABitMask
    )
    header += struct.pack("<5I", caps1, 0, 0, 0, 0)
    assert len(header) == 128

    with open(path, "wb") as f:
        f.write(header)
        for m in mips:
            # Convert RGBA -> BGRA bytes for A8R8G8B8 masks
            bgra = m[..., [2, 1, 0, 3]]
            f.write(bgra.tobytes())


def generate_textures():
    """
    Generate two 512x512 4-quadrant PBR texture sets matching the Skyrim meme skeleton:
      Body atlas (fcl_siege_skeleton_*.dds):
        Q0 (u 0..0.5, v 0..0.5): Warm antique ochre/sepia aged bone (pops on snow & grass)
        Q1 (u 0.5..1, v 0..0.5): Deep obsidian hollow eye/nose/mouth socket void
        Q2 (u 0..0.5, v 0.5..1): Dark weathered crevice bone (spine, joints, inner rib/pelvis shadow)
        Q3 (u 0.5..1, v 0.5..1): Sun-bleached ivory highlight bone (skull dome, teeth, sternum)
      Weapons atlas (fcl_siege_skeleton_weapons_*.dds):
        Q0 (u 0..0.5, v 0..0.5): Warm chestnut/walnut wood planks (Banded Iron Shield body)
        Q1 (u 0.5..1, v 0..0.5): Bright hammered weathered silver-iron (shield boss, flared bands, rim, sword edge)
        Q2 (u 0..0.5, v 0.5..1): Dark forged Ancient Nord iron (sword blade fuller, winged crossguard, pommel)
        Q3 (u 0.5..1, v 0.5..1): Dark weathered leather (sword grip & shield back strap)
    Note: PDX/DirectX DDS V=0 is TOP of image (row 0), so v in [0..0.5] -> rows 0..255.
    CK3 pdxmesh.shader (`standard`) _properties.dds channel layout:
      R=0 (unused), G=specular, B=metalness, A=roughness
    """
    S = 512
    H = S // 2
    yy, xx = np.mgrid[0:H, 0:H]

    # --- 1. BODY ATLAS ---
    diff = np.zeros((S, S, 4), dtype=np.uint8)
    prop = np.zeros((S, S, 4), dtype=np.uint8)
    hmap = np.zeros((S, S), dtype=np.float32)

    # Q0: Warm antique ochre/sepia bone (top-left)
    n_bone = _fbm(H, H, 28, 4, seed=101)
    n_fine = _fbm(H, H, 8, 3, seed=102)
    cracks = (np.abs(_fbm(H, H, 16, 3, seed=103) - 0.5) < 0.018).astype(np.float32)
    diff[0:H, 0:H, 0] = np.clip(192 - 48 * n_bone - 20 * n_fine - 58 * cracks, 68, 212)
    diff[0:H, 0:H, 1] = np.clip(158 - 46 * n_bone - 18 * n_fine - 52 * cracks, 52, 180)
    diff[0:H, 0:H, 2] = np.clip(104 - 40 * n_bone - 14 * n_fine - 40 * cracks, 30, 128)
    diff[0:H, 0:H, 3] = 255
    prop[0:H, 0:H, 0] = 0
    prop[0:H, 0:H, 1] = 48   # subtle dry bone specular
    prop[0:H, 0:H, 2] = 0    # non-metal
    prop[0:H, 0:H, 3] = np.clip(182 + 40 * n_bone, 155, 232)
    hmap[0:H, 0:H] = 0.5 + 0.20 * n_fine - 0.36 * cracks

    # Q1: Deep hollow obsidian socket void (top-right)
    n_void = _fbm(H, H, 16, 2, seed=201)
    diff[0:H, H:S, 0] = np.clip(12 + 10 * n_void, 6, 26)
    diff[0:H, H:S, 1] = np.clip(10 + 8 * n_void, 5, 22)
    diff[0:H, H:S, 2] = np.clip(9 + 7 * n_void, 4, 20)
    diff[0:H, H:S, 3] = 255
    prop[0:H, H:S, 0] = 0
    prop[0:H, H:S, 1] = 8
    prop[0:H, H:S, 2] = 0
    prop[0:H, H:S, 3] = 248
    hmap[0:H, H:S] = 0.15 + 0.04 * n_void

    # Q2: Dark crevice/weathered umber bone (bottom-left: spine gaps, joints, inner pelvis)
    n_dark = _fbm(H, H, 20, 4, seed=301)
    diff[H:S, 0:H, 0] = np.clip(112 - 36 * n_dark, 48, 134)
    diff[H:S, 0:H, 1] = np.clip(86 - 30 * n_dark, 36, 106)
    diff[H:S, 0:H, 2] = np.clip(54 - 22 * n_dark, 22, 72)
    diff[H:S, 0:H, 3] = 255
    prop[H:S, 0:H, 0] = 0
    prop[H:S, 0:H, 1] = 32
    prop[H:S, 0:H, 2] = 0
    prop[H:S, 0:H, 3] = np.clip(212 + 28 * n_dark, 185, 245)
    hmap[H:S, 0:H] = 0.42 + 0.22 * n_dark

    # Q3: Highlighted antique ivory bone (bottom-right: skull crown, teeth, sternum)
    n_hi = _fbm(H, H, 26, 4, seed=401)
    cracks_hi = (np.abs(_fbm(H, H, 18, 3, seed=402) - 0.5) < 0.014).astype(np.float32)
    diff[H:S, H:S, 0] = np.clip(216 - 36 * n_hi - 55 * cracks_hi, 85, 232)
    diff[H:S, H:S, 1] = np.clip(186 - 38 * n_hi - 50 * cracks_hi, 72, 204)
    diff[H:S, H:S, 2] = np.clip(134 - 36 * n_hi - 38 * cracks_hi, 48, 156)
    diff[H:S, H:S, 3] = 255
    prop[H:S, H:S, 0] = 0
    prop[H:S, H:S, 1] = 56
    prop[H:S, H:S, 2] = 0
    prop[H:S, H:S, 3] = np.clip(168 + 34 * n_hi, 145, 220)
    hmap[H:S, H:S] = 0.55 + 0.16 * n_hi - 0.30 * cracks_hi

    norm = _height_to_rrxg_normal(hmap, strength=2.6)
    write_dds_rgba8(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_diffuse.dds"), diff)
    write_dds_rgba8(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_normal.dds"), norm, is_normal=True)
    write_dds_rgba8(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_properties.dds"), prop)

    # --- 2. WEAPONS & SHIELD ATLAS ---
    wdiff = np.zeros((S, S, 4), dtype=np.uint8)
    wprop = np.zeros((S, S, 4), dtype=np.uint8)
    whmap = np.zeros((S, S), dtype=np.float32)

    # Q0: Rich warm chestnut/walnut planks for Skyrim Banded Iron Shield (top-left)
    n_wood = _fbm(H, H, 26, 4, seed=501)
    grain = np.sin((xx * 0.24 + n_wood * 6.5) * math.pi) * 0.5 + 0.5
    plank_seam = ((xx % 40) < 3).astype(np.float32)
    plank_tint = (((xx // 40) * 37) % 17 - 8) * 1.8
    wdiff[0:H, 0:H, 0] = np.clip(118 + 34 * grain + plank_tint - 58 * plank_seam, 26, 165)
    wdiff[0:H, 0:H, 1] = np.clip(72 + 22 * grain + plank_tint * 0.7 - 38 * plank_seam, 18, 108)
    wdiff[0:H, 0:H, 2] = np.clip(44 + 14 * grain + plank_tint * 0.5 - 24 * plank_seam, 12, 72)
    wdiff[0:H, 0:H, 3] = 255
    wprop[0:H, 0:H, 0] = 0
    wprop[0:H, 0:H, 1] = 38
    wprop[0:H, 0:H, 2] = 0
    wprop[0:H, 0:H, 3] = np.clip(192 + 34 * n_wood, 165, 238)
    whmap[0:H, 0:H] = 0.55 + 0.18 * grain - 0.45 * plank_seam

    # Q1: Bright hammered silver-iron for Banded Iron Shield boss, flared bands, rim & rivets (top-right)
    n_ham = _fbm(H, H, 10, 4, seed=601)
    n_pit = _fbm(H, H, 18, 3, seed=602)
    pit_mask = np.clip((0.40 - n_pit) * 3.5, 0.0, 1.0)
    wdiff[0:H, H:S, 0] = np.clip(162 + 38 * n_ham - 68 * pit_mask, 58, 212)
    wdiff[0:H, H:S, 1] = np.clip(164 + 36 * n_ham - 70 * pit_mask, 56, 214)
    wdiff[0:H, H:S, 2] = np.clip(168 + 34 * n_ham - 72 * pit_mask, 56, 218)
    wdiff[0:H, H:S, 3] = 255
    wprop[0:H, H:S, 0] = 0
    wprop[0:H, H:S, 1] = 52
    wprop[0:H, H:S, 2] = np.clip(232 - 90 * pit_mask, 110, 245)  # bright hammered metal
    wprop[0:H, H:S, 3] = np.clip(98 + 85 * pit_mask + 28 * n_ham, 72, 215)
    whmap[0:H, H:S] = 0.55 + 0.28 * n_ham - 0.34 * pit_mask

    # Q2: Dark forged Ancient Nord sword iron (bottom-left: blade fuller, winged crossguard, pommel)
    n_nord = _fbm(H, H, 14, 4, seed=701)
    n_etch = _fbm(H, H, 6, 3, seed=702)
    wdiff[H:S, 0:H, 0] = np.clip(74 + 36 * n_nord + 14 * n_etch, 36, 132)
    wdiff[H:S, 0:H, 1] = np.clip(76 + 34 * n_nord + 14 * n_etch, 36, 134)
    wdiff[H:S, 0:H, 2] = np.clip(82 + 34 * n_nord + 14 * n_etch, 40, 142)
    wdiff[H:S, 0:H, 3] = 255
    wprop[H:S, 0:H, 0] = 0
    wprop[H:S, 0:H, 1] = 50
    wprop[H:S, 0:H, 2] = np.clip(218 - 55 * (1 - n_nord), 120, 238)
    wprop[H:S, 0:H, 3] = np.clip(112 + 52 * (1 - n_nord), 80, 195)
    whmap[H:S, 0:H] = 0.50 + 0.26 * n_etch - 0.16 * n_nord

    # Q3: Dark weathered leather grip & back shield strap (bottom-right)
    n_lth = _fbm(H, H, 18, 3, seed=801)
    wrap = np.sin(yy * 0.45) * 0.5 + 0.5
    wdiff[H:S, H:S, 0] = np.clip(68 + 20 * n_lth + 8 * wrap, 34, 98)
    wdiff[H:S, H:S, 1] = np.clip(46 + 14 * n_lth + 6 * wrap, 22, 70)
    wdiff[H:S, H:S, 2] = np.clip(30 + 10 * n_lth + 4 * wrap, 14, 48)
    wdiff[H:S, H:S, 3] = 255
    wprop[H:S, H:S, 0] = 0
    wprop[H:S, H:S, 1] = 32
    wprop[H:S, H:S, 2] = 0
    wprop[H:S, H:S, 3] = 218
    whmap[H:S, H:S] = 0.48 + 0.18 * wrap + 0.12 * n_lth

    wnorm = _height_to_rrxg_normal(whmap, strength=2.8)
    write_dds_rgba8(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_weapons_diffuse.dds"), wdiff)
    write_dds_rgba8(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_weapons_normal.dds"), wnorm, is_normal=True)
    write_dds_rgba8(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_weapons_properties.dds"), wprop)
    print("[DDS] Generated 6 PBR textures (512x512, 10 mips) in", OUT_GFX_DIR)


# ---------------------------------------------------------------------------
# Pure-Python CK3 1.19 `@@b@` Binary PDX `.mesh` Writer
# ---------------------------------------------------------------------------
class PdxBinWriter:
    """Verified against CK3 1.19 unit_western_infantry_02.mesh binary layout."""

    def __init__(self):
        self.buf = bytearray(b"@@b@")

    def prop_i(self, name, vals):
        nb = name.encode("latin1")
        self.buf += b"!" + bytes([len(nb)]) + nb + b"i" + struct.pack("<I", len(vals))
        self.buf += struct.pack(f"<{len(vals)}i", *vals)

    def prop_f(self, name, vals):
        nb = name.encode("latin1")
        self.buf += b"!" + bytes([len(nb)]) + nb + b"f" + struct.pack("<I", len(vals))
        self.buf += struct.pack(f"<{len(vals)}f", *vals)

    def prop_s(self, name, vals):
        nb = name.encode("latin1")
        self.buf += b"!" + bytes([len(nb)]) + nb + b"s" + struct.pack("<I", len(vals))
        for s in vals:
            sb = s.encode("latin1") + b"\x00"
            self.buf += struct.pack("<I", len(sb)) + sb

    def obj(self, depth, name):
        self.buf += (b"[" * depth) + name.encode("latin1") + b"\x00"

    def save(self, path):
        with open(path, "wb") as f:
            f.write(self.buf)


def extract_blender_mesh_to_pdx(obj, bone_name_to_ix=None):
    """
    Evaluate a Blender Mesh object and return PDX-space vertex arrays:
      p (3N), n (3N), ta (4N), u0 (2N), tri (3T), aabb_min, aabb_max, bsphere,
      and optional skin_ix (4N), skin_w (4N).
    Guarantees outward CCW winding in PDX coordinate space.
    """
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()

    # Apply object world transform (geometry built in cm)
    mesh.transform(obj.matrix_world)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()

    mesh.calc_loop_triangles()

    uv_layer = mesh.uv_layers.active.data if mesh.uv_layers.active else None

    # Vertex group weights lookup
    vgroup_to_bone = {}
    if bone_name_to_ix is not None:
        for vg in obj.vertex_groups:
            if vg.name in bone_name_to_ix:
                vgroup_to_bone[vg.index] = bone_name_to_ix[vg.name]

    p_out = []
    n_out = []
    u0_out = []
    tri_out = []
    skin_ix_out = []
    skin_w_out = []

    vert_cache = {}

    def get_skin(v_idx):
        if bone_name_to_ix is None:
            return None, None
        v = mesh.vertices[v_idx]
        pairs = []
        for g in v.groups:
            if g.group in vgroup_to_bone and g.weight > 1e-5:
                pairs.append((vgroup_to_bone[g.group], float(g.weight)))
        pairs.sort(key=lambda x: -x[1])
        pairs = pairs[:4]
        if not pairs:
            pairs = [(0, 1.0)]
        tot = sum(w for _, w in pairs)
        ixs = [b for b, _ in pairs] + [-1] * (4 - len(pairs))
        ws = [w / tot for _, w in pairs] + [0.0] * (4 - len(pairs))
        return ixs, ws

    for lt in mesh.loop_triangles:
        face_n_bl = Vector(lt.normal)
        face_n_pdx = Vector(bl_to_pdx(face_n_bl))
        if face_n_pdx.length > 1e-8:
            face_n_pdx.normalize()
        else:
            face_n_pdx = Vector((0.0, 1.0, 0.0))

        loop_idxs = list(lt.loops)
        tri_vidxs = []
        for li in loop_idxs:
            vi = mesh.loops[li].vertex_index
            pos_pdx = bl_to_pdx(mesh.vertices[vi].co)
            # Use vertex normal for smooth shading, or face normal for crisp faceted bones
            if lt.use_smooth:
                vn = Vector(bl_to_pdx(mesh.vertices[vi].normal))
                if vn.length > 1e-8:
                    vn.normalize()
                else:
                    vn = face_n_pdx
                n_pdx = (float(vn.x), float(vn.y), float(vn.z))
            else:
                n_pdx = (float(face_n_pdx.x), float(face_n_pdx.y), float(face_n_pdx.z))
            if uv_layer is not None:
                uv = uv_layer[li].uv
                # Blender V=0 is bottom; DirectX/DDS V=0 is top -> flip V
                u0 = (float(uv.x), float(1.0 - uv.y))
            else:
                u0 = (0.25, 0.25)

            key = (vi, round(n_pdx[0], 4), round(n_pdx[1], 4), round(n_pdx[2], 4), round(u0[0], 4), round(u0[1], 4))
            idx = vert_cache.get(key)
            if idx is None:
                idx = len(p_out) // 3
                vert_cache[key] = idx
                p_out.extend(pos_pdx)
                n_out.extend(n_pdx)
                u0_out.extend(u0)
                if bone_name_to_ix is not None:
                    ixs, ws = get_skin(vi)
                    skin_ix_out.extend(ixs)
                    skin_w_out.extend(ws)
            tri_vidxs.append(idx)

        # Enforce PDX outward winding: dot(cross(v1-v0, v2-v0), n_avg) > 0
        i0, i1, i2 = tri_vidxs
        v0 = Vector(p_out[3 * i0 : 3 * i0 + 3])
        v1 = Vector(p_out[3 * i1 : 3 * i1 + 3])
        v2 = Vector(p_out[3 * i2 : 3 * i2 + 3])
        cr = (v1 - v0).cross(v2 - v0)
        if cr.dot(face_n_pdx) < 0.0:
            i1, i2 = i2, i1
        tri_out.extend((i0, i1, i2))

    eval_obj.to_mesh_clear()

    nverts = len(p_out) // 3
    # Compute smooth per-vertex tangents orthogonal to normal
    tan_acc = [Vector((0.0, 0.0, 0.0)) for _ in range(nverts)]
    for t in range(0, len(tri_out), 3):
        i0, i1, i2 = tri_out[t], tri_out[t + 1], tri_out[t + 2]
        v0 = Vector(p_out[3 * i0 : 3 * i0 + 3])
        v1 = Vector(p_out[3 * i1 : 3 * i1 + 3])
        v2 = Vector(p_out[3 * i2 : 3 * i2 + 3])
        u0x, u0y = u0_out[2 * i0], u0_out[2 * i0 + 1]
        u1x, u1y = u0_out[2 * i1], u0_out[2 * i1 + 1]
        u2x, u2y = u0_out[2 * i2], u0_out[2 * i2 + 1]
        du1, dv1 = u1x - u0x, u1y - u0y
        du2, dv2 = u2x - u0x, u2y - u0y
        det = du1 * dv2 - du2 * dv1
        e1 = v1 - v0
        e2 = v2 - v0
        if abs(det) > 1e-8:
            r = 1.0 / det
            tvec = (e1 * dv2 - e2 * dv1) * r
        else:
            tvec = Vector((1.0, 0.0, 0.0))
        tan_acc[i0] += tvec
        tan_acc[i1] += tvec
        tan_acc[i2] += tvec

    ta_out = []
    for i in range(nverts):
        nv = Vector(n_out[3 * i : 3 * i + 3])
        tv = tan_acc[i]
        tv = tv - nv * nv.dot(tv)
        if tv.length < 1e-6:
            ref = Vector((0.0, 1.0, 0.0)) if abs(nv.y) < 0.9 else Vector((1.0, 0.0, 0.0))
            tv = nv.cross(ref)
        tv.normalize()
        ta_out.extend((float(tv.x), float(tv.y), float(tv.z), 1.0))

    xs = p_out[0::3]
    ys = p_out[1::3]
    zs = p_out[2::3]
    aabb_min = (min(xs), min(ys), min(zs))
    aabb_max = (max(xs), max(ys), max(zs))
    cx = 0.5 * (aabb_min[0] + aabb_max[0])
    cy = 0.5 * (aabb_min[1] + aabb_max[1])
    cz = 0.5 * (aabb_min[2] + aabb_max[2])
    rad = max(
        math.sqrt((xs[i] - cx) ** 2 + (ys[i] - cy) ** 2 + (zs[i] - cz) ** 2)
        for i in range(nverts)
    )
    bsphere = (cx, cy, cz, rad)

    return {
        "p": p_out,
        "n": n_out,
        "ta": ta_out,
        "u0": u0_out,
        "tri": tri_out,
        "aabb_min": aabb_min,
        "aabb_max": aabb_max,
        "bsphere": bsphere,
        "skin_ix": skin_ix_out if bone_name_to_ix is not None else None,
        "skin_w": skin_w_out if bone_name_to_ix is not None else None,
    }


def write_collision_box_shape(w, skeleton=None):
    """Append standard CK3 clickable collision_boxShape (matches unit_western_infantry_02)."""
    xmin, ymin, zmin = -25.35, -1.23, -25.35
    xmax, ymax, zmax = 25.35, 178.77, 25.35
    verts = [
        (xmin, ymin, zmin), (xmax, ymin, zmin), (xmax, ymax, zmin), (xmin, ymax, zmin),
        (xmin, ymin, zmax), (xmax, ymin, zmax), (xmax, ymax, zmax), (xmin, ymax, zmax),
    ]
    tris = [
        0, 2, 1, 0, 3, 2,  # -Z
        4, 5, 6, 4, 6, 7,  # +Z
        0, 4, 7, 0, 7, 3,  # -X
        1, 2, 6, 1, 6, 5,  # +X
        3, 7, 6, 3, 6, 2,  # +Y
        0, 1, 5, 0, 5, 4,  # -Y
    ]
    p_flat = [c for v in verts for c in v]
    w.obj(2, "collision_boxShape")
    w.obj(3, "mesh")
    w.prop_f("p", p_flat)
    w.prop_i("tri", tris)
    w.prop_f("boundingsphere", [0.0, 88.77, 0.0, 96.88])
    w.obj(4, "aabb")
    w.prop_f("min", [xmin, ymin, zmin])
    w.prop_f("max", [xmax, ymax, zmax])
    w.obj(4, "material")
    w.prop_s("shader", ["Collision"])
    if skeleton is not None:
        w.obj(3, "skeleton")
        for b in skeleton:
            w.obj(4, b["name"])
            w.prop_i("ix", [b["ix"]])
            if b["pa"] >= 0:
                w.prop_i("pa", [b["pa"]])
            w.prop_f("tx", b["tx"])


def export_pdx_mesh(path, shape_name, mdata, mat_info, skeleton=None, locators=None, include_collision=False):
    w = PdxBinWriter()
    w.prop_i("pdxasset", [1, 0])
    w.obj(1, "object")
    w.obj(2, shape_name)
    w.obj(3, "mesh")
    w.prop_f("p", mdata["p"])
    w.prop_f("n", mdata["n"])
    w.prop_f("ta", mdata["ta"])
    w.prop_f("u0", mdata["u0"])
    w.prop_i("tri", mdata["tri"])
    w.prop_f("boundingsphere", list(mdata["bsphere"]))
    w.obj(4, "aabb")
    w.prop_f("min", list(mdata["aabb_min"]))
    w.prop_f("max", list(mdata["aabb_max"]))
    w.obj(4, "material")
    w.prop_s("shader", [mat_info["shader"]])
    w.prop_s("diff", [mat_info["diff"]])
    w.prop_s("n", [mat_info["n"]])
    w.prop_s("spec", [mat_info["spec"]])
    if mdata["skin_ix"] is not None:
        w.obj(4, "skin")
        w.prop_i("bones", [4])
        w.prop_i("ix", mdata["skin_ix"])
        w.prop_f("w", mdata["skin_w"])
    if skeleton is not None:
        w.obj(3, "skeleton")
        for b in skeleton:
            w.obj(4, b["name"])
            w.prop_i("ix", [b["ix"]])
            if b["pa"] >= 0:
                w.prop_i("pa", [b["pa"]])
            w.prop_f("tx", b["tx"])
    if include_collision:
        write_collision_box_shape(w, skeleton=skeleton)
    w.obj(1, "locator")
    if locators:
        for lname, lpos in locators:
            w.obj(2, lname)
            w.prop_f("p", list(lpos))
            w.prop_f("q", [0.0, 0.0, 0.0, -1.0])
            w.prop_f("tx", [
                1.0, 0.0, 0.0, 0.0,
                0.0, 1.0, 0.0, 0.0,
                0.0, 0.0, 1.0, 0.0,
                0.0, 0.0, 0.0, 1.0,
            ])
    w.save(path)
    print(f"[MESH] Wrote {os.path.basename(path)} ({len(mdata['p'])//3} verts, {len(mdata['tri'])//3} tris)")


def export_collider_only_mesh(path):
    """Lightweight invisible collision_box + root locator mesh for wrapper entities."""
    root_only = [{
        "name": "root",
        "ix": 0,
        "pa": -1,
        "tx": [
            1.0, 0.0, 0.0,
            0.0, 1.0, 0.0,
            0.0, 0.0, 1.0,
            0.0, 0.0, 0.0,
        ],
    }]
    w = PdxBinWriter()
    w.prop_i("pdxasset", [1, 0])
    w.obj(1, "object")
    write_collision_box_shape(w, skeleton=root_only)
    w.obj(1, "locator")
    w.obj(2, "root")
    w.prop_f("p", [0.0, 0.0, 0.0])
    w.prop_f("q", [0.0, 0.0, 0.0, -1.0])
    w.prop_f("tx", [
        1.0, 0.0, 0.0, 0.0,
        0.0, 1.0, 0.0, 0.0,
        0.0, 0.0, 1.0, 0.0,
        0.0, 0.0, 0.0, 1.0,
    ])
    w.save(path)
    print(f"[MESH] Wrote {os.path.basename(path)} (wrapper collider + root locator)")


# ---------------------------------------------------------------------------
# BMesh Stylized Low-Poly Builder Primitives (with Quadrant UVs & Bone Weights)
# ---------------------------------------------------------------------------
# Quadrant UV rectangles in Blender UV space (V=0 bottom, V=1 top).
# Remember: exporter flips V -> DDS V=0 top!
#   Q0 (DDS top-left,    v_dds 0..0.5)   -> Blender UV u [0.04..0.46], v [0.54..0.96]
#   Q1 (DDS top-right,   v_dds 0..0.5)   -> Blender UV u [0.54..0.96], v [0.54..0.96]
#   Q2 (DDS bottom-left, v_dds 0.5..1.0) -> Blender UV u [0.04..0.46], v [0.04..0.46]
#   Q3 (DDS bottom-right,v_dds 0.5..1.0) -> Blender UV u [0.54..0.96], v [0.04..0.46]
QUAD_UV = {
    0: (0.04, 0.46, 0.54, 0.96),
    1: (0.54, 0.96, 0.54, 0.96),
    2: (0.04, 0.46, 0.04, 0.46),
    3: (0.54, 0.96, 0.04, 0.46),
}


class RiggedMeshBuilder:
    def __init__(self, name, bone_names=None):
        self.name = name
        self.bm = bmesh.new()
        self.uv_layer = self.bm.loops.layers.uv.new("UVMap")
        self.deform_layer = self.bm.verts.layers.deform.new() if bone_names else None
        self.bone_to_vg = {bn: i for i, bn in enumerate(bone_names)} if bone_names else {}

    def _apply_uv_and_weights(self, verts, faces, quad_id, weights, smooth=False):
        u0, u1, v0, v1 = QUAD_UV[quad_id]
        # Box-project UVs into chosen texture quadrant
        for f in faces:
            f.smooth = smooth
            n = f.normal
            ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
            for loop in f.loops:
                co = loop.vert.co
                if az >= ax and az >= ay:
                    su, sv = co.x, co.y
                elif ax >= ay and ax >= az:
                    su, sv = co.y, co.z
                else:
                    su, sv = co.x, co.z
                lu = u0 + ((su * 0.035) % 1.0) * (u1 - u0)
                lv = v0 + ((sv * 0.035) % 1.0) * (v1 - v0)
                loop[self.uv_layer].uv = (lu, lv)
        if self.deform_layer is not None and weights:
            for v in verts:
                d = v[self.deform_layer]
                for bname, w in weights.items():
                    if bname in self.bone_to_vg and w > 0:
                        d[self.bone_to_vg[bname]] = w

    def add_sphere(self, center, radii, quad_id, weights=None, segs=10, rings=7, rot_euler=(0, 0, 0), smooth=True):
        mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        mat = mat @ Matrix.Diagonal((radii[0], radii[1], radii[2], 1.0))
        ret = bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=mat)
        verts = ret["verts"]
        vset = set(verts)
        faces = [f for f in self.bm.faces if all(v in vset for v in f.verts)]
        self._apply_uv_and_weights(verts, faces, quad_id, weights, smooth=smooth)
        return verts

    def add_box(self, center, size, quad_id, weights=None, rot_euler=(0, 0, 0), smooth=False):
        mat = Matrix.Translation(Vector(center)) @ Euler(rot_euler, "XYZ").to_matrix().to_4x4()
        mat = mat @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        ret = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mat)
        verts = ret["verts"]
        vset = set(verts)
        faces = [f for f in self.bm.faces if all(v in vset for v in f.verts)]
        self._apply_uv_and_weights(verts, faces, quad_id, weights, smooth=smooth)
        return verts

    def add_segment(self, p0, p1, r0, r1, quad_id, weights=None, segs=7, smooth=True, end_knobs=0.0):
        """Add a tapered bone/limb cylinder between p0 and p1 in Blender coordinates."""
        v0 = Vector(p0)
        v1 = Vector(p1)
        vec = v1 - v0
        length = vec.length
        if length < 1e-4:
            return
        mid = 0.5 * (v0 + v1)
        q = Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())
        mat = Matrix.Translation(mid) @ q.to_matrix().to_4x4()
        ret = bmesh.ops.create_cone(
            self.bm,
            cap_ends=True,
            cap_tris=False,
            segments=segs,
            radius1=r0,
            radius2=r1,
            depth=length,
            matrix=mat,
        )
        verts = ret["verts"]
        vset = set(verts)
        faces = [f for f in self.bm.faces if all(v in vset for v in f.verts)]
        self._apply_uv_and_weights(verts, faces, quad_id, weights, smooth=smooth)
        if end_knobs > 0.0:
            self.add_sphere(v0, (r0 * end_knobs, r0 * end_knobs, r0 * end_knobs), quad_id, weights, segs=7, rings=5)
            self.add_sphere(v1, (r1 * end_knobs, r1 * end_knobs, r1 * end_knobs), quad_id, weights, segs=7, rings=5)

    def add_rib_arch(self, spine_pos, width, depth, thickness, tilt_z, quad_id, weights):
        """Build a curved ribcage pair wrapping around the torso from spine (+Y) to sternum (-Y)."""
        steps = 8
        for side in (-1.0, 1.0):
            pts = []
            for k in range(steps + 1):
                t = k / steps  # 0 = back spine (+Y), 1 = front sternum (-Y)
                ang = t * math.pi
                x = side * math.sin(ang) * width
                y = math.cos(ang) * depth
                z = -math.sin(ang * 0.85) * tilt_z
                pts.append(Vector(spine_pos) + Vector((x, y - depth * 0.45, z)))
            for k in range(steps):
                r = thickness * (0.85 if k in (0, steps - 1) else 1.0)
                self.add_segment(pts[k], pts[k + 1], r, r, quad_id, weights, segs=6, smooth=True)

    def build_object(self, armature_obj=None):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new(self.name + "_Mesh")
        self.bm.to_mesh(me)
        self.bm.free()
        obj = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(obj)
        for bn in sorted(self.bone_to_vg, key=lambda k: self.bone_to_vg[k]):
            obj.vertex_groups.new(name=bn)
        if armature_obj is not None:
            obj.parent = armature_obj
            mod = obj.modifiers.new(name="Armature", type="ARMATURE")
            mod.object = armature_obj
        return obj


# ---------------------------------------------------------------------------
# Build Armature + Skeleton Warrior + Rusty Round Shield + Ancient Nord War-Axe
# ---------------------------------------------------------------------------
def build_armature(skeleton):
    arm_data = bpy.data.armatures.new("CK3_Infantry_THE_RIG")
    arm_obj = bpy.data.objects.new("CK3_Infantry_THE_RIG", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    pos_by_ix = {b["ix"]: pdx_to_bl(b["world_pos"]) for b in skeleton}
    children_map = {}
    for b in skeleton:
        children_map.setdefault(b["pa"], []).append(b["ix"])

    ebones = {}
    for b in skeleton:
        eb = arm_data.edit_bones.new(b["name"])
        head = pos_by_ix[b["ix"]]
        kids = children_map.get(b["ix"], [])
        if kids:
            tail = sum((pos_by_ix[k] for k in kids), Vector((0, 0, 0))) / len(kids)
            if (tail - head).length < 1.0:
                tail = head + Vector((0, 0, 6.0))
        else:
            tail = head + Vector((0, 0, 6.0))
        eb.head = head
        eb.tail = tail
        ebones[b["ix"]] = eb

    for b in skeleton:
        if b["pa"] >= 0:
            ebones[b["ix"]].parent = ebones[b["pa"]]

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def build_skeleton_warrior(skeleton, arm_obj):
    """
    Pure, bare anatomical Skyrim-style Skeleton Warrior matching the YouTube meme
    reference (https://www.youtube.com/watch?v=79JwJT4SCvQ):
      - Bare weathered antique-ochre skull (no helmet/circlet), deep obsidian sockets,
        high cheekbones, and wide-open screaming jaw with ivory teeth.
      - Segmented bare vertebral spine with dark intervertebral crevices.
      - 6-pair hollow sculpted ribcage + central highlighted sternum + curved clavicles
        & dorsal scapulae (zero armor/pauldrons/cloth hiding the silhouette).
      - Iconic flared bare butterfly pelvis with dark hip sockets.
      - Slender anatomical bare limbs (humerus, twin radius/ulna, bony hands,
        femur, patella, twin tibia/fibula, skeletal feet).
    """
    pos = {b["name"]: pdx_to_bl(b["world_pos"]) for b in skeleton}
    bnames = [b["name"] for b in skeleton]
    B = RiggedMeshBuilder("fcl_siege_skeleton", bone_names=bnames)

    # Body atlas quadrants:
    BONE = 0   # warm antique ochre/sepia bone
    VOID = 1   # pitch-black hollow sockets & open throat
    DARK = 2   # deep aged umber crevice/joint bone
    HIGH = 3   # sun-bleached ivory highlight bone (skull dome, teeth, sternum)

    # ---- 1. BARE SKULL & WIDE-OPEN SCREAMING JAW (smooth anatomical proportions) ----
    head_p = pos["Character1_Head"]
    neck_p = pos["Character1_Neck"]
    w_head = {"Character1_Head": 1.0}
    w_neck = {"Character1_Neck": 1.0}

    # Smooth elongated cranium dome + subtle face/brow integration (zero circlet!)
    B.add_sphere(head_p + Vector((0, 1.4, 12.2)), (10.0, 12.4, 12.0), HIGH, w_head, segs=16, rings=10)
    B.add_sphere(head_p + Vector((0, 5.6, 8.6)), (8.2, 8.2, 8.4), BONE, w_head, segs=12, rings=8)
    # Recessed dark face backing plate behind eye sockets & nose (creates true hollow sockets!)
    B.add_sphere(head_p + Vector((0, -5.8, 8.6)), (8.0, 4.8, 6.2), VOID, w_head, segs=12, rings=8)
    # Sculpted curved brow ridge arching over the sockets (smooth rounded spheres/segments, no boxy corners)
    for side in (-1.0, 1.0):
        B.add_segment(
            head_p + Vector((0.0, -9.6, 12.4)),
            head_p + Vector((side * 7.2, -7.8, 13.4)),
            2.3, 2.0, HIGH, w_head, segs=8, smooth=True,
        )
        # Outer orbital rim wrapping around outside of eye socket down to cheekbone
        B.add_segment(
            head_p + Vector((side * 7.2, -7.8, 13.4)),
            head_p + Vector((side * 7.4, -7.4, 7.0)),
            1.9, 2.3, BONE, w_head, segs=7, smooth=True,
        )
        # Sculpted cheekbone blending smoothly into maxilla & back zygomatic arch
        B.add_sphere(head_p + Vector((side * 6.0, -7.8, 6.0)), (3.4, 3.6, 2.8), HIGH, w_head, segs=10, rings=7)
        B.add_segment(
            head_p + Vector((side * 6.4, -7.0, 6.2)),
            head_p + Vector((side * 7.6, 0.8, 7.2)),
            1.8, 1.5, BONE, w_head, segs=6, smooth=True,
        )
        # Recessed dark orbital shadow disc INSIDE the bony eye rim (never protrudes!)
        B.add_sphere(head_p + Vector((side * 3.8, -8.5, 9.8)), (2.9, 1.6, 2.7), VOID, w_head, segs=10, rings=6)

    # Central nasal bridge bone + dark recessed nasal cavity
    B.add_segment(
        head_p + Vector((0, -9.8, 12.2)),
        head_p + Vector((0, -10.4, 8.6)),
        1.7, 1.2, HIGH, w_head, segs=7, smooth=True,
    )
    B.add_sphere(head_p + Vector((0, -9.5, 6.4)), (1.7, 1.3, 2.3), VOID, w_head, segs=8, rings=6)

    # Sculpted curved maxilla (upper jaw) + upper teeth row
    B.add_sphere(head_p + Vector((0, -7.2, 3.6)), (5.6, 4.8, 2.8), BONE, w_head, segs=12, rings=7)
    for tx in (-3.2, -1.9, -0.65, 0.65, 1.9, 3.2):
        # Curve teeth slightly along dental arch
        ty = -10.7 + (tx * tx) * 0.08
        B.add_box(head_p + Vector((tx, ty, 1.2)), (1.05, 1.2, 2.2), HIGH, w_head)

    # Wide-open screaming jaw (mandible hinged wide with dark hollow throat!)
    B.add_sphere(head_p + Vector((0, -6.2, -2.4)), (4.6, 3.8, 4.0), VOID, w_head, segs=10, rings=6)
    # Rounded skeletal chin & mandible arch (smooth segments, no blocky cube!)
    B.add_sphere(head_p + Vector((0, -8.8, -7.2)), (4.2, 3.2, 2.2), BONE, w_head, segs=10, rings=6)
    for side in (-1.0, 1.0):
        B.add_segment(
            head_p + Vector((side * 6.0, -1.6, 4.8)),
            head_p + Vector((side * 4.8, -4.6, -5.6)),
            1.8, 1.6, DARK, w_head, segs=7, smooth=True,
        )
        B.add_segment(
            head_p + Vector((side * 4.8, -4.6, -5.6)),
            head_p + Vector((side * 2.8, -9.4, -7.4)),
            1.7, 1.6, BONE, w_head, segs=7, smooth=True,
        )
    # Lower teeth row curved inside the roaring mandible
    for tx in (-2.7, -1.6, -0.55, 0.55, 1.6, 2.7):
        ty = -10.2 + (tx * tx) * 0.09
        B.add_box(head_p + Vector((tx, ty, -5.1)), (0.95, 1.1, 2.0), HIGH, w_head, rot_euler=(0.24, 0, 0))

    # ---- 2. SEGMENTED BARE SPINE & HOLLOW TEARDROP 6-PAIR RIBCAGE ----
    hips_p = pos["Character1_Hips"]
    sp0 = pos["Character1_Spine"]
    sp1 = pos["Character1_Spine1"]
    sp2 = pos["Character1_Spine2"]

    # Build individual sculpted vertebrae discs with dark gaps along neck + torso + bare waist
    spine_chain = [
        (hips_p + Vector((0, 2.2, 3.0)),  sp0 + Vector((0, 3.8, 0.0)),    {"Character1_Hips": 0.5, "Character1_Spine": 0.5}, 3, 4.0),
        (sp0 + Vector((0, 3.8, 0.0)),     sp1 + Vector((0, 5.0, 0.0)),    {"Character1_Spine": 0.5, "Character1_Spine1": 0.5}, 3, 3.7),
        (sp1 + Vector((0, 5.0, 0.0)),     sp2 + Vector((0, 5.4, 0.0)),    {"Character1_Spine1": 0.5, "Character1_Spine2": 0.5}, 3, 3.4),
        (sp2 + Vector((0, 5.4, 0.0)),     neck_p + Vector((0, 3.4, 0.0)), {"Character1_Spine2": 0.5, "Character1_Neck": 0.5}, 3, 3.0),
        (neck_p + Vector((0, 3.4, 0.0)),  head_p + Vector((0, 1.8, 2.2)), w_neck, 3, 2.7),
    ]
    for a, b, w, count, rad in spine_chain:
        B.add_segment(a, b, rad * 0.62, rad * 0.60, DARK, w, segs=7)
        for k in range(count):
            t = (k + 0.5) / count
            vp = a.lerp(b, t)
            B.add_sphere(vp, (rad * 1.08, rad * 0.90, rad * 0.62), BONE, w, segs=8, rings=5)
            B.add_box(vp + Vector((0, rad * 1.10, -0.5)), (2.0, 3.2, 2.0), DARK, w)

    # 6 crisp, slender teardrop rib pairs with generous open hollow gaps (exact frame 00:02!)
    rib_specs = [
        (sp2 + Vector((0, 5.0, 8.2)),  14.8, 8.6,  1.35, 2.8, {"Character1_Spine2": 1.0}),
        (sp2 + Vector((0, 5.0, 3.4)),  17.8, 11.2, 1.48, 3.8, {"Character1_Spine2": 0.85, "Character1_Spine1": 0.15}),
        (sp2 + Vector((0, 5.0, -1.6)), 18.8, 12.2, 1.52, 4.4, {"Character1_Spine2": 0.5, "Character1_Spine1": 0.5}),
        (sp1 + Vector((0, 5.0, 5.4)),  18.2, 12.0, 1.48, 4.4, {"Character1_Spine1": 0.85, "Character1_Spine2": 0.15}),
        (sp1 + Vector((0, 5.0, 0.2)),  16.4, 10.8, 1.40, 3.8, {"Character1_Spine1": 0.85, "Character1_Spine": 0.15}),
        (sp1 + Vector((0, 5.0, -4.8)), 13.6, 8.8,  1.28, 3.0, {"Character1_Spine": 0.6, "Character1_Spine1": 0.4}),
    ]
    for rpos, rw, rd, rth, rtilt, rwt in rib_specs:
        B.add_rib_arch(rpos, rw, rd, rth, rtilt, BONE, rwt)

    # Sculpted tapered Sternum breastbone (bright ivory highlight down front of chest!)
    B.add_sphere(sp2 + Vector((0, -8.2, 5.8)), (4.0, 2.0, 3.6), HIGH, {"Character1_Spine2": 1.0}, segs=8, rings=6)
    B.add_segment(
        sp2 + Vector((0, -9.2, 4.2)),
        sp1 + Vector((0, -8.8, -2.5)),
        2.8, 1.9, HIGH, {"Character1_Spine2": 0.5, "Character1_Spine1": 0.5}, segs=7, smooth=True,
    )

    # Bare graceful S-curved Clavicles + dorsal Scapulae (angling cleanly into shoulders)
    for side, sname in ((1.0, "Character1_LeftShoulder"), (-1.0, "Character1_RightShoulder")):
        aname = sname.replace("Shoulder", "Arm")
        sw = {sname: 0.7, "Character1_Spine2": 0.3}
        mid_cl = Vector((side * 10.5, -7.2, sp2.z + 8.6))
        B.add_segment(sp2 + Vector((side * 2.2, -7.8, 7.2)), mid_cl, 1.7, 1.6, HIGH, sw, segs=6)
        B.add_segment(mid_cl, pos[aname] + Vector((0, -1.2, 2.8)), 1.6, 1.9, HIGH, {sname: 0.85, "Character1_Spine2": 0.15}, segs=6)
        B.add_box(
            sp2 + Vector((side * 10.2, 9.0, 1.0)), (8.8, 2.2, 13.0), DARK, sw,
            rot_euler=(0.15, side * 0.22, side * -0.25),
        )

    # ---- 3. ICONIC FLARED BARE BUTTERFLY PELVIS (ZERO LOINCLOTH!) ----
    w_hips = {"Character1_Hips": 1.0}
    # Sacrum central triangle
    B.add_box(hips_p + Vector((0, 4.2, 2.2)), (11.5, 6.4, 11.5), DARK, w_hips, rot_euler=(0.18, 0, 0))
    # Flared left & right iliac pelvic wings (unmistakable silhouette from frame 00:02!)
    for side in (-1.0, 1.0):
        B.add_sphere(
            hips_p + Vector((side * 12.2, -0.5, 4.2)), (6.6, 8.8, 8.6), BONE, w_hips,
            segs=9, rings=6, rot_euler=(0.15, side * -0.32, side * 0.28),
        )
        # Iliac crest ridge highlight along top rim of hip wing
        B.add_segment(
            hips_p + Vector((side * 6.5, 4.5, 9.0)),
            hips_p + Vector((side * 16.2, -4.8, 8.2)),
            2.4, 2.2, HIGH, w_hips, segs=6,
        )
        # Dark recessed hip socket (acetabulum) + lower ischium/pubic loop
        hip_j = pos[f"Character1_{'Left' if side > 0 else 'Right'}UpLeg"]
        B.add_sphere(hip_j + Vector((side * -1.0, 0, 1.0)), (4.8, 5.0, 4.8), DARK, w_hips, segs=7, rings=5)
        B.add_segment(
            hip_j + Vector((0, -1.5, -2.5)),
            hips_p + Vector((side * 2.5, -5.2, -6.5)),
            2.4, 2.2, BONE, w_hips, segs=6,
        )
    # Pubic symphysis bridge connecting left & right pelvis fronts
    B.add_box(hips_p + Vector((0, -5.6, -5.8)), (8.5, 4.0, 4.2), HIGH, w_hips)

    # ---- 4. BARE SLENDER ARMS & SKELETAL HANDS (ZERO BRACERS!) ----
    for prefix in ("Left", "Right"):
        b_arm = f"Character1_{prefix}Arm"
        b_fa = f"Character1_{prefix}ForeArm"
        b_roll = f"Character1_{prefix}ForeArmRoll"
        b_hand = f"Character1_{prefix}Hand"
        b_idx = f"Character1_{prefix}HandIndex1"
        b_rng = f"Character1_{prefix}HandRing1"
        b_thm = f"Character1_{prefix}HandThumb1"

        # Slender anatomical humerus with sculpted shoulder ball & elbow condyles
        B.add_sphere(pos[b_arm], (4.8, 4.6, 4.8), HIGH, {b_arm: 1.0}, segs=8, rings=6)
        B.add_segment(pos[b_arm], pos[b_fa], 3.1, 2.7, BONE, {b_arm: 1.0}, segs=7)
        B.add_sphere(pos[b_fa], (4.2, 3.8, 4.0), DARK, {b_arm: 0.5, b_fa: 0.5}, segs=7, rings=5)

        # Bare twin forearm bones (radius + ulna clearly separated!)
        dir_fa = (pos[b_hand] - pos[b_fa]).normalized()
        perp = dir_fa.cross(Vector((0, 0, 1))).normalized() * 2.1
        B.add_segment(pos[b_fa] + perp, pos[b_hand] + perp * 0.65, 2.0, 1.7, BONE, {b_fa: 0.65, b_roll: 0.35}, segs=6)
        B.add_segment(pos[b_fa] - perp, pos[b_hand] - perp * 0.65, 1.8, 1.5, DARK, {b_fa: 0.65, b_roll: 0.35}, segs=6)

        # Bony skeletal wrist & clutching fingers
        B.add_sphere(pos[b_hand], (3.4, 3.0, 3.2), BONE, {b_hand: 1.0}, segs=7, rings=5)
        for fb in (b_idx, b_rng, b_thm):
            if fb in pos:
                B.add_segment(pos[b_hand], pos[fb] + (pos[fb] - pos[b_hand]) * 0.5, 1.9, 1.2, HIGH, {b_hand: 1.0}, segs=5)

    # ---- 5. BARE SLENDER LEGS & SKELETAL FEET (ZERO GREAVES!) ----
    for prefix in ("Left", "Right"):
        b_up = f"Character1_{prefix}UpLeg"
        b_leg = f"Character1_{prefix}Leg"
        b_foot = f"Character1_{prefix}Foot"
        b_toe = f"Character1_{prefix}ToeBase"

        # Femur with bulbous hip trochanter & knee condyles
        B.add_sphere(pos[b_up], (5.2, 5.0, 5.2), BONE, {b_up: 1.0}, segs=8, rings=6)
        B.add_segment(pos[b_up], pos[b_leg], 3.8, 3.3, BONE, {b_up: 1.0}, segs=8)
        B.add_sphere(pos[b_leg], (5.0, 4.6, 4.8), DARK, {b_up: 0.5, b_leg: 0.5}, segs=8, rings=6)
        # Distinct patella (kneecap)
        B.add_sphere(pos[b_leg] + Vector((0, -4.4, 0.5)), (3.4, 2.4, 3.6), HIGH, {b_leg: 0.6, b_up: 0.4}, segs=7, rings=5)

        # Bare twin shin bones (tibia + slender fibula clearly visible!)
        B.add_segment(pos[b_leg], pos[b_foot], 3.1, 2.5, BONE, {b_leg: 1.0}, segs=7)
        offset_x = 3.2 if prefix == "Left" else -3.2
        B.add_segment(
            pos[b_leg] + Vector((offset_x, 1.4, -2.5)),
            pos[b_foot] + Vector((offset_x * 0.75, 1.0, 2.0)),
            1.7, 1.4, DARK, {b_leg: 1.0}, segs=6,
        )
        # Ankle knob + skeletal foot metatarsals
        B.add_sphere(pos[b_foot], (3.8, 4.0, 3.4), DARK, {b_foot: 1.0}, segs=7, rings=5)
        B.add_segment(pos[b_foot], pos[b_toe], 3.2, 2.8, BONE, {b_foot: 1.0}, segs=6)
        for tx in (-2.8, 0.0, 2.8):
            B.add_segment(
                pos[b_foot] + Vector((tx * 0.6, -1.0, -1.0)),
                pos[b_toe] + Vector((tx, -5.5, -1.2)),
                1.6, 1.1, HIGH, {b_toe: 0.6, b_foot: 0.4}, segs=5,
            )

    return B.build_object(armature_obj=arm_obj)


def build_rusty_round_shield():
    """
    Iconic Skyrim Banded Iron Shield matching the YouTube meme skeleton:
      - Slightly domed warm chestnut-wood round body (radius ~33.5 cm)
      - Thick hammered bright silver-iron rim ring
      - HUGE bright hammered silver-iron domed center boss (~45% of shield diameter!)
        with raised collar ring
      - 4 wide flared trapezoidal hammered-steel cross arms radiating to the rim
      - Prominent bright iron rivets on the 4 exposed chestnut wood wedges
    Aligned to Left_hand_node_1 (PDX center ~(10.9, -6.4, 3.8), front facing -Z / Blender -Y).
    """
    WOOD = 0
    SILVER = 1
    DARK_IRON = 2
    LEATHER = 3
    B = RiggedMeshBuilder("fcl_siege_skeleton_shield")

    # Center in Blender coords: pdx (10.9, -6.4, 3.8) -> bl (10.9, 3.8, -6.4)
    c = Vector((10.9, 3.8, -6.4))
    radius = 33.5

    # 1. Convex/domed chestnut wooden shield body (2 stepped rings for gentle dome profile)
    B.add_segment(c + Vector((0, -1.6, 0)), c + Vector((0, 2.6, 0)), radius, radius * 0.98, WOOD, segs=24, smooth=False)
    B.add_segment(c + Vector((0, -3.2, 0)), c + Vector((0, -1.4, 0)), radius * 0.86, radius * 0.96, WOOD, segs=24, smooth=False)

    # 2. Thick hammered bright silver-iron outer rim ring (24 smooth segments)
    n_rim = 24
    for i in range(n_rim):
        a0 = (i / n_rim) * 2.0 * math.pi
        a1 = ((i + 1) / n_rim) * 2.0 * math.pi
        p0 = c + Vector((math.cos(a0) * radius, -0.8, math.sin(a0) * radius))
        p1 = c + Vector((math.cos(a1) * radius, -0.8, math.sin(a1) * radius))
        B.add_segment(p0, p1, 3.3, 3.3, SILVER, segs=7, smooth=False)

    # 3. 4 iconic wide flared trapezoidal silver-iron cross bands (rotated 20 deg like frame 00:01!)
    base_rot = math.radians(18.0)
    for arm_idx in range(4):
        ang = base_rot + arm_idx * (math.pi * 0.5)
        ca, sa = math.cos(ang), math.sin(ang)
        # Flared silhouette built from 3 layered tapered brackets from boss (r=14) to rim (r=32.5)
        for seg_r0, seg_r1, w_half, y_off in (
            (13.5, 21.0, 5.2, -3.6),
            (20.0, 27.5, 6.8, -3.2),
            (26.5, 32.8, 8.6, -2.5),
        ):
            rmid = 0.5 * (seg_r0 + seg_r1)
            rlen = (seg_r1 - seg_r0) + 1.2
            pos_b = c + Vector((ca * rmid, y_off, sa * rmid))
            # Outer bright silver band
            B.add_box(pos_b, (rlen, 1.8, w_half * 2.0), SILVER, rot_euler=(0, -ang, 0))
            # Inner dark forged recess inlay stripe for authentic Banded Iron filigree look
            B.add_box(pos_b + Vector((0, -0.35, 0)), (rlen * 0.72, 1.4, w_half * 0.95), DARK_IRON, rot_euler=(0, -ang, 0))

    # 4. Prominent silver rivets on each of the 4 exposed chestnut wood wedges (3 rivets per wedge!)
    for q_idx in range(4):
        q_ang = base_rot + (q_idx + 0.5) * (math.pi * 0.5)
        for d_ang, r_riv in ((-0.26, 26.0), (0.0, 27.2), (0.26, 26.0)):
            ra = q_ang + d_ang
            rp = c + Vector((math.cos(ra) * r_riv, -3.4, math.sin(ra) * r_riv))
            B.add_sphere(rp, (2.2, 1.6, 2.2), SILVER, segs=7, rings=4, smooth=False)

    # 5. HUGE bright hammered silver-iron center boss (umbo, ~45% of shield diameter!)
    # Raised outer collar ring around boss
    n_col = 18
    col_r = 15.6
    for i in range(n_col):
        a0 = (i / n_col) * 2.0 * math.pi
        a1 = ((i + 1) / n_col) * 2.0 * math.pi
        p0 = c + Vector((math.cos(a0) * col_r, -3.8, math.sin(a0) * col_r))
        p1 = c + Vector((math.cos(a1) * col_r, -3.8, math.sin(a1) * col_r))
        B.add_segment(p0, p1, 1.9, 1.9, SILVER, segs=6, smooth=False)
    # Giant hammered domed umbo protruding forward (-Y in Blender -> -Z in PDX)
    B.add_sphere(c + Vector((0, -4.0, 0)), (15.0, 6.8, 15.0), SILVER, segs=16, rings=9, smooth=True)

    # 6. Back leather grip strap at hand origin
    B.add_box(Vector((2.0, 5.2, -3.0)), (17.0, 3.4, 3.6), LEATHER)

    return B.build_object()


def build_notched_nord_axe():
    """
    Iconic Skyrim Ancient Nord Sword matching the YouTube meme skeleton:
      - Broad dark-forged iron blade with recessed etched fuller & bright worn steel edges
      - Signature sweeping/hooked Ancient Nord winged crossguard
      - Dark leather-wrapped grip & flanged dark-iron pommel
    Aligned to Right_hand_node_1: PDX Y (Blender Z) in [-10, +70], grip at (0,0,0), edge along X.
    """
    SILVER = 1
    DARK_IRON = 2
    LEATHER = 3
    B = RiggedMeshBuilder("fcl_siege_skeleton_weapon")

    # 1. Leather-wrapped grip around Right_hand_node_1 origin (Z in [-7.5, +8.5])
    B.add_segment((0, 0, -7.5), (0, 0, 8.8), 2.1, 2.3, LEATHER, segs=8, smooth=True)

    # 2. Flanged dark-iron Ancient Nord pommel
    B.add_sphere((0, 0, -9.8), (3.8, 3.0, 3.2), DARK_IRON, segs=8, rings=5, smooth=False)
    B.add_box((0, 0, -8.0), (6.2, 2.8, 2.0), DARK_IRON)

    # 3. Signature Ancient Nord curved/hooked winged crossguard (Z ~ 9..13)
    B.add_box((0, 0, 10.2), (9.0, 4.0, 3.6), DARK_IRON)
    for side in (-1.0, 1.0):
        # Swept guard arm angling slightly up toward the blade with curled wing tip
        B.add_box((side * 7.2, 0, 11.4), (7.6, 3.2, 3.0), DARK_IRON, rot_euler=(0, side * -0.28, 0))
        B.add_box((side * 11.0, 0, 13.0), (3.2, 2.6, 4.2), DARK_IRON, rot_euler=(0, side * -0.55, 0))
        # Subtle scroll barb underneath crossguard
        B.add_sphere((side * 6.4, 0, 8.8), (1.8, 1.6, 1.8), SILVER, segs=6, rings=4, smooth=False)

    # 4. Smoothly tapered diamond-profile Ancient Nord sword blade (Z in [11.2, 71.0])
    # Single continuous lofted hexagonal blade cross-section (zero stair-stepping!)
    rings_spec = [
        # (z, half_width, half_thick_center, half_thick_bevel)
        (11.2, 5.0, 1.55, 0.85),
        (18.0, 4.6, 1.45, 0.80),
        (34.0, 4.1, 1.30, 0.70),
        (52.0, 3.4, 1.05, 0.55),
        (62.0, 2.5, 0.78, 0.40),
    ]
    ring_verts = []
    for z, hw, tc, tb in rings_spec:
        # 6-point symmetric sword cross-section: +X edge, +X/+Y bevel, -X/+Y bevel, -X edge, -X/-Y bevel, +X/-Y bevel
        pts = [
            Vector((hw, 0.0, z)),
            Vector((hw * 0.55, tc, z)),
            Vector((-hw * 0.55, tc, z)),
            Vector((-hw, 0.0, z)),
            Vector((-hw * 0.55, -tc, z)),
            Vector((hw * 0.55, -tc, z)),
        ]
        ring_verts.append([B.bm.verts.new(p) for p in pts])
    tip_v = B.bm.verts.new(Vector((0.0, 0.0, 71.2)))

    blade_faces_dark = []
    blade_faces_silver = []
    # Connect consecutive rings
    for r_i in range(len(ring_verts) - 1):
        r0 = ring_verts[r_i]
        r1 = ring_verts[r_i + 1]
        for k in range(6):
            kn = (k + 1) % 6
            f = B.bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            # Faces 1 and 4 are the flat dark-forged central fuller faces; 0,2,3,5 are the bright beveled steel edges!
            if k in (1, 4):
                blade_faces_dark.append(f)
            else:
                blade_faces_silver.append(f)
    # Connect last ring to spear tip
    last_r = ring_verts[-1]
    for k in range(6):
        kn = (k + 1) % 6
        f = B.bm.faces.new((last_r[k], last_r[kn], tip_v))
        if k in (1, 4):
            blade_faces_dark.append(f)
        else:
            blade_faces_silver.append(f)
    # Cap hilt base
    B.bm.faces.new(tuple(reversed(ring_verts[0])))

    all_bverts = [v for r in ring_verts for v in r] + [tip_v]
    B._apply_uv_and_weights(all_bverts, blade_faces_dark, DARK_IRON, None, smooth=False)
    B._apply_uv_and_weights(all_bverts, blade_faces_silver, SILVER, None, smooth=False)
    # Central dark-iron decorative fuller rib running up lower two-thirds of blade
    B.add_segment((0, 0, 11.5), (0, 0, 52.0), 1.45, 0.75, DARK_IRON, segs=6, smooth=False)

    return B.build_object()


# ---------------------------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------------------------
def main():
    use_io_pdx = "--use-io-pdx-mesh" in sys.argv

    with open(SKEL_JSON_PATH, "r", encoding="utf-8") as f:
        skeleton = json.load(f)
    bone_name_to_ix = {b["name"]: b["ix"] for b in skeleton}

    # Reset Blender scene cleanly
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # 1. Generate PBR DDS textures
    generate_textures()

    # 2. Build armature + 3 meshes in Blender
    arm_obj = build_armature(skeleton)
    skel_obj = build_skeleton_warrior(skeleton, arm_obj)
    shield_obj = build_rusty_round_shield()
    weapon_obj = build_notched_nord_axe()

    # Position shield & weapon off to the side in the .blend ONLY AFTER export?
    # Keep them at exact attachment-local origins in Blender for clean re-export!

    # 3. Export CK3 1.19 `@@b@` binary `.mesh` files directly
    skel_data = extract_blender_mesh_to_pdx(skel_obj, bone_name_to_ix=bone_name_to_ix)
    export_pdx_mesh(
        os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton.mesh"),
        shape_name="fcl_siege_skeletonShape",
        mdata=skel_data,
        mat_info={
            "shader": "standard",
            "diff": "fcl_siege_skeleton_diffuse.dds",
            "n": "fcl_siege_skeleton_normal.dds",
            "spec": "fcl_siege_skeleton_properties.dds",
        },
        skeleton=skeleton,
        include_collision=True,
    )

    shield_data = extract_blender_mesh_to_pdx(shield_obj, bone_name_to_ix=None)
    export_pdx_mesh(
        os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_shield.mesh"),
        shape_name="fcl_siege_skeleton_shieldShape",
        mdata=shield_data,
        mat_info={
            "shader": "standard",
            "diff": "fcl_siege_skeleton_weapons_diffuse.dds",
            "n": "fcl_siege_skeleton_weapons_normal.dds",
            "spec": "fcl_siege_skeleton_weapons_properties.dds",
        },
        locators=[
            ("shield_effect_1", (12.32, 2.36, -8.25)),
            ("shield_effect_2", (0.98, -9.97, -4.59)),
            ("shield_effect_3", (15.96, -12.03, -4.59)),
            ("shield_effect_4", (21.31, 13.90, -4.59)),
            ("shield_effect_5", (0.20, 14.58, -4.59)),
        ],
    )

    weapon_data = extract_blender_mesh_to_pdx(weapon_obj, bone_name_to_ix=None)
    export_pdx_mesh(
        os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_weapon.mesh"),
        shape_name="fcl_siege_skeleton_weaponShape",
        mdata=weapon_data,
        mat_info={
            "shader": "standard",
            "diff": "fcl_siege_skeleton_weapons_diffuse.dds",
            "n": "fcl_siege_skeleton_weapons_normal.dds",
            "spec": "fcl_siege_skeleton_weapons_properties.dds",
        },
        locators=[
            ("effect_tip", (0.0, 61.62, 0.0)),
        ],
    )

    # 4. Export lightweight wrapper collider mesh
    export_collider_only_mesh(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_collider.mesh"))

    # 5. Optional io_pdx_mesh hook if user installs the addon later
    if use_io_pdx:
        if hasattr(bpy.ops, "io_pdx_mesh"):
            print("[IO_PDX_MESH] Addon detected; available for manual export from .blend.")
        else:
            print("[IO_PDX_MESH] Addon not installed; used built-in CK3 1.19 binary .mesh exporter.")

    # 6. Save editable Blender 5.3 source file
    blend_path = os.path.join(OUT_BLEND_DIR, "fcl_siege_skeleton.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"[BLEND] Saved editable source scene to {blend_path}")


if __name__ == "__main__":
    main()
