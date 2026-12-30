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
    Generate two 512x512 4-quadrant PBR texture sets:
      Body atlas (fcl_siege_skeleton_*.dds):
        Q0 (u 0..0.5, v 0..0.5): Aged yellowed ivory bone (cracks + grime)
        Q1 (u 0.5..1, v 0..0.5): Hollow charcoal/obsidian socket & shadow void
        Q2 (u 0..0.5, v 0.5..1): Tattered ancient dark wool/leather loincloth & straps
        Q3 (u 0.5..1, v 0.5..1): Corroded Nordic iron pauldron/bracers with rust
      Weapons atlas (fcl_siege_skeleton_weapons_*.dds):
        Q0 (u 0..0.5, v 0..0.5): Weathered oak shield planks (woodgrain + plank seams)
        Q1 (u 0.5..1, v 0..0.5): Rusted iron shield rim/boss & notched axe head
        Q2 (u 0..0.5, v 0.5..1): Faded dried-ochre/crimson Nordic warpaint & leather grip
        Q3 (u 0.5..1, v 0.5..1): Aged ash weapon haft wood
    Note: PDX/DirectX DDS V=0 is TOP of image (row 0), so v in [0..0.5] -> rows 0..255.
    """
    S = 512
    H = S // 2

    # --- 1. BODY ATLAS ---
    diff = np.zeros((S, S, 4), dtype=np.uint8)
    # CK3 pdxmesh.shader (`standard`) _properties.dds channel layout:
    # R=0 (unused), G=specular, B=metalness, A=roughness
    prop = np.zeros((S, S, 4), dtype=np.uint8)
    hmap = np.zeros((S, S), dtype=np.float32)

    # Q0: Aged ivory bone (top-left: rows 0..256, cols 0..256)
    n_bone = _fbm(H, H, 32, 4, seed=101)
    n_fine = _fbm(H, H, 8, 3, seed=102)
    cracks = (np.abs(_fbm(H, H, 16, 3, seed=103) - 0.5) < 0.018).astype(np.float32)
    bone_r = np.clip(218 - 42 * n_bone - 22 * n_fine - 65 * cracks, 65, 240)
    bone_g = np.clip(202 - 46 * n_bone - 22 * n_fine - 60 * cracks, 58, 225)
    bone_b = np.clip(164 - 48 * n_bone - 18 * n_fine - 50 * cracks, 45, 190)
    diff[0:H, 0:H, 0] = bone_r
    diff[0:H, 0:H, 1] = bone_g
    diff[0:H, 0:H, 2] = bone_b
    diff[0:H, 0:H, 3] = 255
    prop[0:H, 0:H, 0] = 0    # unused in CK3 standard shader
    prop[0:H, 0:H, 1] = 45   # dielectric specular
    prop[0:H, 0:H, 2] = 0    # non-metal
    prop[0:H, 0:H, 3] = np.clip(195 + 35 * n_bone, 170, 240)  # matte bone
    hmap[0:H, 0:H] = 0.5 + 0.18 * n_fine - 0.35 * cracks

    # Q1: Deep hollow socket black (top-right: rows 0..256, cols 256..512)
    n_void = _fbm(H, H, 16, 2, seed=201)
    diff[0:H, H:S, 0] = np.clip(18 + 14 * n_void, 10, 40)
    diff[0:H, H:S, 1] = np.clip(15 + 12 * n_void, 8, 35)
    diff[0:H, H:S, 2] = np.clip(14 + 10 * n_void, 8, 32)
    diff[0:H, H:S, 3] = 255
    prop[0:H, H:S, 0] = 0
    prop[0:H, H:S, 1] = 10   # deep shadow void low specular
    prop[0:H, H:S, 2] = 0    # non-metal
    prop[0:H, H:S, 3] = 245
    hmap[0:H, H:S] = 0.2 + 0.05 * n_void

    # Q2: Tattered dark ancient wool & leather (bottom-left: rows 256..512, cols 0..256)
    n_cloth = _fbm(H, H, 20, 4, seed=301)
    yy, xx = np.mgrid[0:H, 0:H]
    weave = 0.5 * np.sin(xx * 0.9) * np.sin(yy * 0.9)
    diff[H:S, 0:H, 0] = np.clip(62 + 30 * n_cloth + 8 * weave, 28, 105)
    diff[H:S, 0:H, 1] = np.clip(48 + 24 * n_cloth + 6 * weave, 22, 85)
    diff[H:S, 0:H, 2] = np.clip(38 + 18 * n_cloth + 5 * weave, 18, 70)
    diff[H:S, 0:H, 3] = 255
    prop[H:S, 0:H, 0] = 0
    prop[H:S, 0:H, 1] = 35   # matte dielectric specular
    prop[H:S, 0:H, 2] = 0    # non-metal
    prop[H:S, 0:H, 3] = np.clip(218 + 25 * n_cloth, 195, 248)
    hmap[H:S, 0:H] = 0.5 + 0.14 * weave + 0.22 * n_cloth

    # Q3: Corroded ancient Nordic iron (bottom-right: rows 256..512, cols 256..512)
    n_iron = _fbm(H, H, 24, 4, seed=401)
    n_rust = _fbm(H, H, 14, 4, seed=402)
    rust_mask = np.clip((n_rust - 0.52) * 3.2, 0.0, 1.0)
    iron_r = (86 + 38 * n_iron) * (1 - rust_mask) + (128 + 30 * n_rust) * rust_mask
    iron_g = (90 + 36 * n_iron) * (1 - rust_mask) + (62 + 22 * n_rust) * rust_mask
    iron_b = (96 + 34 * n_iron) * (1 - rust_mask) + (34 + 14 * n_rust) * rust_mask
    diff[H:S, H:S, 0] = np.clip(iron_r, 35, 195)
    diff[H:S, H:S, 1] = np.clip(iron_g, 30, 175)
    diff[H:S, H:S, 2] = np.clip(iron_b, 25, 165)
    diff[H:S, H:S, 3] = 255
    prop[H:S, H:S, 0] = 0
    prop[H:S, H:S, 1] = 48   # dielectric specular for rust; unrusted iron F0 comes from albedo
    prop[H:S, H:S, 2] = np.clip(225 * (1 - 0.75 * rust_mask), 40, 235)  # metallic iron, matte rust
    prop[H:S, H:S, 3] = np.clip(115 + 95 * rust_mask + 25 * n_iron, 95, 235)
    hmap[H:S, H:S] = 0.5 + 0.25 * n_iron - 0.18 * rust_mask

    norm = _height_to_rrxg_normal(hmap, strength=2.4)
    write_dds_rgba8(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_diffuse.dds"), diff)
    write_dds_rgba8(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_normal.dds"), norm, is_normal=True)
    write_dds_rgba8(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_properties.dds"), prop)

    # --- 2. WEAPONS & SHIELD ATLAS ---
    wdiff = np.zeros((S, S, 4), dtype=np.uint8)
    # CK3 pdxmesh.shader (`standard`) _properties.dds channel layout:
    # R=0 (unused), G=specular, B=metalness, A=roughness
    wprop = np.zeros((S, S, 4), dtype=np.uint8)
    whmap = np.zeros((S, S), dtype=np.float32)

    # Q0: Weathered oak shield planks (top-left)
    n_wood = _fbm(H, H, 28, 4, seed=501)
    grain = np.sin((xx * 0.22 + n_wood * 6.0) * math.pi) * 0.5 + 0.5
    plank_seam = ((xx % 42) < 3).astype(np.float32)
    plank_tint = (((xx // 42) * 37) % 19 - 9) * 1.4
    wdiff[0:H, 0:H, 0] = np.clip(92 + 34 * grain + plank_tint - 52 * plank_seam, 22, 150)
    wdiff[0:H, 0:H, 1] = np.clip(70 + 26 * grain + plank_tint * 0.8 - 42 * plank_seam, 18, 120)
    wdiff[0:H, 0:H, 2] = np.clip(50 + 18 * grain + plank_tint * 0.6 - 30 * plank_seam, 14, 92)
    wdiff[0:H, 0:H, 3] = 255
    wprop[0:H, 0:H, 0] = 0
    wprop[0:H, 0:H, 1] = 35  # dielectric specular
    wprop[0:H, 0:H, 2] = 0   # non-metal
    wprop[0:H, 0:H, 3] = np.clip(200 + 30 * n_wood, 175, 242)
    whmap[0:H, 0:H] = 0.55 + 0.16 * grain - 0.42 * plank_seam

    # Q1: Rusted iron shield rim, boss, & notched Nord axe blade (top-right)
    n_steel = _fbm(H, H, 18, 4, seed=601)
    n_rust2 = _fbm(H, H, 12, 4, seed=602)
    rmask2 = np.clip((n_rust2 - 0.50) * 3.0, 0.0, 1.0)
    # Brighter worn cutting edge streak near bottom of Q1
    edge_gleam = np.clip((yy - (H - 36)) / 36.0, 0.0, 1.0) * (1.0 - 0.6 * rmask2)
    sr = (102 + 42 * n_steel) * (1 - rmask2) + (138 + 28 * n_rust2) * rmask2 + 55 * edge_gleam
    sg = (108 + 40 * n_steel) * (1 - rmask2) + (64 + 18 * n_rust2) * rmask2 + 55 * edge_gleam
    sb = (116 + 38 * n_steel) * (1 - rmask2) + (34 + 12 * n_rust2) * rmask2 + 58 * edge_gleam
    wdiff[0:H, H:S, 0] = np.clip(sr, 38, 225)
    wdiff[0:H, H:S, 1] = np.clip(sg, 32, 220)
    wdiff[0:H, H:S, 2] = np.clip(sb, 26, 225)
    wdiff[0:H, H:S, 3] = 255
    wprop[0:H, H:S, 0] = 0
    wprop[0:H, H:S, 1] = 50  # dielectric specular for rust; unrusted iron F0 comes from albedo
    wprop[0:H, H:S, 2] = np.clip(235 * (1 - 0.72 * rmask2), 45, 245)  # metallic iron/steel
    wprop[0:H, H:S, 3] = np.clip(102 + 100 * rmask2 - 32 * edge_gleam, 65, 232)
    whmap[0:H, H:S] = 0.5 + 0.22 * n_steel - 0.20 * rmask2

    # Q2: Faded dark crimson/ochre Nordic shield trim & leather grip wrap (bottom-left)
    n_paint = _fbm(H, H, 16, 4, seed=701)
    chip = (n_paint < 0.34).astype(np.float32)
    wdiff[H:S, 0:H, 0] = np.clip((118 + 25 * n_paint) * (1 - chip) + 74 * chip, 35, 160)
    wdiff[H:S, 0:H, 1] = np.clip((42 + 16 * n_paint) * (1 - chip) + 56 * chip, 24, 95)
    wdiff[H:S, 0:H, 2] = np.clip((34 + 12 * n_paint) * (1 - chip) + 42 * chip, 20, 78)
    wdiff[H:S, 0:H, 3] = 255
    wprop[H:S, 0:H, 0] = 0
    wprop[H:S, 0:H, 1] = 35  # dielectric specular
    wprop[H:S, 0:H, 2] = 0   # non-metal
    wprop[H:S, 0:H, 3] = np.clip(210 + 25 * n_paint, 185, 245)
    whmap[H:S, 0:H] = 0.52 + 0.14 * n_paint - 0.12 * chip

    # Q3: Aged ash axe haft (bottom-right)
    n_haft = _fbm(H, H, 22, 3, seed=801)
    hgrain = np.sin((yy * 0.25 + n_haft * 4.5) * math.pi) * 0.5 + 0.5
    wdiff[H:S, H:S, 0] = np.clip(108 + 28 * hgrain, 48, 155)
    wdiff[H:S, H:S, 1] = np.clip(82 + 22 * hgrain, 36, 122)
    wdiff[H:S, H:S, 2] = np.clip(56 + 16 * hgrain, 24, 88)
    wdiff[H:S, H:S, 3] = 255
    wprop[H:S, H:S, 0] = 0
    wprop[H:S, H:S, 1] = 35  # dielectric specular
    wprop[H:S, H:S, 2] = 0   # non-metal
    wprop[H:S, H:S, 3] = 208
    whmap[H:S, H:S] = 0.5 + 0.14 * hgrain

    wnorm = _height_to_rrxg_normal(whmap, strength=2.6)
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
    pos = {b["name"]: pdx_to_bl(b["world_pos"]) for b in skeleton}
    bnames = [b["name"] for b in skeleton]
    B = RiggedMeshBuilder("fcl_siege_skeleton", bone_names=bnames)

    # Quadrant IDs in body atlas:
    BONE = 0
    VOID = 1
    CLOTH = 2
    IRON = 3

    # ---- 1. SKULL & ROARING JAW (slightly scaled up 1.18x for crisp map readability) ----
    head_p = pos["Character1_Head"]
    neck_p = pos["Character1_Neck"]
    w_head = {"Character1_Head": 1.0}
    w_neck = {"Character1_Neck": 1.0}

    # Cranium dome
    B.add_sphere(head_p + Vector((0, 1.5, 11.5)), (11.2, 12.8, 12.2), BONE, w_head, segs=12, rings=8)
    # Pronounced Skyrim-style brow ridge (angry/menacing slant)
    B.add_box(head_p + Vector((0, -9.8, 13.8)), (17.5, 4.8, 3.6), BONE, w_head, rot_euler=(0.14, 0, 0))
    # Cheekbones / zygomatic arches
    for side in (-1.0, 1.0):
        B.add_sphere(head_p + Vector((side * 7.2, -7.8, 6.2)), (4.4, 4.6, 3.8), BONE, w_head, segs=8, rings=6)
        # Deep hollow eye sockets (obsidian void)
        B.add_sphere(head_p + Vector((side * 4.4, -9.8, 10.4)), (3.3, 3.4, 2.9), VOID, w_head, segs=8, rings=6)
    # Nasal cavity dark triangle + maxilla (upper jaw)
    B.add_box(head_p + Vector((0, -11.0, 6.4)), (3.2, 3.2, 4.0), VOID, w_head)
    B.add_box(head_p + Vector((0, -8.5, 3.5)), (11.5, 7.6, 4.4), BONE, w_head)
    # Upper teeth bar
    for tx in (-3.6, -1.8, 0.0, 1.8, 3.6):
        B.add_box(head_p + Vector((tx, -11.6, 0.9)), (1.35, 1.6, 2.1), BONE, w_head)
    # Open roaring mandible (jaw) + dark mouth cavity
    B.add_box(head_p + Vector((0, -7.2, -1.8)), (9.6, 6.8, 4.8), VOID, w_head)
    B.add_box(head_p + Vector((0, -7.8, -5.2)), (10.6, 8.6, 3.2), BONE, w_head, rot_euler=(0.24, 0, 0))
    for side in (-1.0, 1.0):
        B.add_segment(
            head_p + Vector((side * 6.4, -2.5, 4.2)),
            head_p + Vector((side * 4.8, -7.2, -4.6)),
            2.0, 1.8, BONE, w_head, segs=6,
        )
    # Lower teeth row
    for tx in (-3.0, -1.5, 0.0, 1.5, 3.0):
        B.add_box(head_p + Vector((tx, -11.2, -3.2)), (1.2, 1.4, 1.8), BONE, w_head)
    # Cracked Nordic iron circlet/helmet rim (optional subtle warrior silhouette detail!)
    B.add_box(head_p + Vector((0, 0.5, 16.5)), (21.5, 24.0, 2.8), IRON, w_head, rot_euler=(-0.10, 0, 0))

    # ---- 2. SPINE & RIBCAGE ----
    hips_p = pos["Character1_Hips"]
    sp0 = pos["Character1_Spine"]
    sp1 = pos["Character1_Spine1"]
    sp2 = pos["Character1_Spine2"]

    spine_pts = [
        (hips_p, sp0, {"Character1_Hips": 0.5, "Character1_Spine": 0.5}),
        (sp0, sp1, {"Character1_Spine": 0.5, "Character1_Spine1": 0.5}),
        (sp1, sp2, {"Character1_Spine1": 0.5, "Character1_Spine2": 0.5}),
        (sp2, neck_p, {"Character1_Spine2": 0.5, "Character1_Neck": 0.5}),
        (neck_p, head_p + Vector((0, 1.0, 3.0)), w_neck),
    ]
    for a, b, w in spine_pts:
        B.add_segment(a + Vector((0, 5.5, 0)), b + Vector((0, 5.5, 0)), 4.6, 4.4, BONE, w, segs=7)
        # Vertebra dorsal knobs
        mid = 0.5 * (a + b) + Vector((0, 8.8, 0))
        B.add_box(mid, (4.2, 4.4, 4.0), BONE, w)

    # Ribcage (5 bold curved rib pairs so gaps clearly read on the campaign map)
    rib_specs = [
        (sp2 + Vector((0, 5.0, 5.0)),  17.5, 11.0, 2.3, 3.0, {"Character1_Spine2": 1.0}),
        (sp2 + Vector((0, 5.0, -1.5)), 18.8, 12.2, 2.4, 3.5, {"Character1_Spine2": 0.8, "Character1_Spine1": 0.2}),
        (sp1 + Vector((0, 5.0, 5.5)),  18.2, 12.0, 2.3, 3.5, {"Character1_Spine1": 0.8, "Character1_Spine2": 0.2}),
        (sp1 + Vector((0, 5.0, -1.0)), 16.5, 11.2, 2.2, 3.0, {"Character1_Spine1": 1.0}),
        (sp0 + Vector((0, 5.0, 4.5)),  14.2, 9.8,  2.0, 2.5, {"Character1_Spine": 0.7, "Character1_Spine1": 0.3}),
    ]
    for rpos, rw, rd, rth, rtilt, rwt in rib_specs:
        B.add_rib_arch(rpos, rw, rd, rth, rtilt, BONE, rwt)

    # Sternum breastbone plate (front of ribcage)
    B.add_box(sp2 + Vector((0, -9.8, -2.0)), (7.2, 3.4, 21.0), BONE, {"Character1_Spine2": 0.65, "Character1_Spine1": 0.35})

    # Clavicles (collarbones)
    for side, sname in ((1.0, "Character1_LeftShoulder"), (-1.0, "Character1_RightShoulder")):
        aname = sname.replace("Shoulder", "Arm")
        B.add_segment(
            sp2 + Vector((0, -5.5, 7.5)),
            pos[aname] + Vector((0, -2.5, 4.5)),
            2.6, 2.5, BONE, {sname: 0.7, "Character1_Spine2": 0.3}, segs=6,
        )

    # Asymmetric Skyrim Draugr-style rusty iron pauldron on LEFT (shield) shoulder + diagonal leather strap
    larm_p = pos["Character1_LeftArm"]
    B.add_sphere(
        larm_p + Vector((2.5, 0.0, 5.5)), (11.5, 11.0, 7.5), IRON,
        {"Character1_LeftShoulder": 0.6, "Character1_LeftArm": 0.4}, segs=9, rings=6, smooth=False,
    )
    # Rusted shoulder rim ridge
    B.add_box(
        larm_p + Vector((4.5, 0.0, 2.5)), (13.5, 14.5, 3.2), IRON,
        {"Character1_LeftShoulder": 0.5, "Character1_LeftArm": 0.5}, rot_euler=(0, 0.35, 0),
    )
    # Diagonal tattered leather baldric strap across ribcage
    B.add_segment(
        larm_p + Vector((-4.0, -7.5, 5.0)),
        hips_p + Vector((-13.0, -9.5, 3.0)),
        3.2, 3.0, CLOTH, {"Character1_Spine2": 0.5, "Character1_Spine1": 0.5}, segs=6,
    )

    # ---- 3. PELVIS & TATTERED WAR-SKIRT ----
    w_hips = {"Character1_Hips": 1.0}
    B.add_box(hips_p + Vector((0, 0.0, 1.5)), (27.5, 15.0, 12.0), BONE, w_hips)
    # Hip sockets / iliac crests
    for side in (-1.0, 1.0):
        B.add_sphere(hips_p + Vector((side * 12.5, -1.0, 4.5)), (7.2, 8.2, 7.8), BONE, w_hips, segs=8, rings=6)
    # Rusted iron belt buckle & tattered ancient cloth loincloth flaps
    B.add_box(hips_p + Vector((0, -9.2, 4.2)), (9.0, 3.6, 6.2), IRON, w_hips)
    B.add_box(hips_p + Vector((0, 0.0, 4.5)), (30.5, 18.0, 4.4), CLOTH, w_hips)
    # Front & back tattered loincloth strips (weighted to hips + skirt bones)
    B.add_box(
        hips_p + Vector((0, -10.5, -14.0)), (14.0, 2.6, 26.0), CLOTH,
        {"Character1_Hips": 0.7, "Left_skirt_front_1": 0.15, "Rright_skirt_front_1": 0.15},
        rot_euler=(0.08, 0, 0),
    )
    B.add_box(
        hips_p + Vector((0, 10.5, -15.0)), (16.5, 2.6, 28.0), CLOTH,
        {"Character1_Hips": 0.7, "Left_skirt_back_1": 0.15, "Rright_skirt_back_1": 0.15},
        rot_euler=(-0.10, 0, 0),
    )

    # ---- 4. ARMS & HANDS ----
    for prefix in ("Left", "Right"):
        b_arm = f"Character1_{prefix}Arm"
        b_fa = f"Character1_{prefix}ForeArm"
        b_roll = f"Character1_{prefix}ForeArmRoll"
        b_hand = f"Character1_{prefix}Hand"
        b_idx = f"Character1_{prefix}HandIndex1"

        # Humerus (upper arm bone)
        B.add_segment(pos[b_arm], pos[b_fa], 4.4, 3.8, BONE, {b_arm: 1.0}, segs=7, end_knobs=1.35)
        # Forearm: radius + ulna twin bones + rusty iron bracer cuff
        dir_fa = (pos[b_hand] - pos[b_fa]).normalized()
        perp = dir_fa.cross(Vector((0, 0, 1))).normalized() * 1.8
        B.add_segment(pos[b_fa] + perp, pos[b_hand] + perp * 0.7, 2.5, 2.1, BONE, {b_fa: 0.65, b_roll: 0.35}, segs=6)
        B.add_segment(pos[b_fa] - perp, pos[b_hand] - perp * 0.7, 2.3, 2.0, BONE, {b_fa: 0.65, b_roll: 0.35}, segs=6)
        # Rusty iron vambrace around lower forearm
        B.add_segment(
            pos[b_fa].lerp(pos[b_hand], 0.42),
            pos[b_fa].lerp(pos[b_hand], 0.88),
            5.2, 4.4, IRON, {b_roll: 0.7, b_fa: 0.3}, segs=8, smooth=False,
        )
        # Skeletal hand & claw-like finger block
        B.add_sphere(pos[b_hand], (4.2, 3.6, 3.8), BONE, {b_hand: 1.0}, segs=7, rings=5)
        B.add_segment(pos[b_hand], pos[b_idx] + (pos[b_idx] - pos[b_hand]) * 0.45, 3.6, 2.4, BONE, {b_hand: 1.0}, segs=6)

    # ---- 5. LEGS & FEET ----
    for prefix in ("Left", "Right"):
        b_up = f"Character1_{prefix}UpLeg"
        b_leg = f"Character1_{prefix}Leg"
        b_foot = f"Character1_{prefix}Foot"
        b_toe = f"Character1_{prefix}ToeBase"

        # Femur (thigh bone)
        B.add_segment(pos[b_up], pos[b_leg], 5.4, 4.6, BONE, {b_up: 1.0}, segs=8, end_knobs=1.35)
        # Kneecap (patella)
        B.add_sphere(pos[b_leg] + Vector((0, -4.5, 0)), (4.4, 3.2, 4.6), BONE, {b_leg: 0.6, b_up: 0.4}, segs=7, rings=5)
        # Shin: tibia + fibula twin bones
        B.add_segment(pos[b_leg], pos[b_foot], 4.2, 3.4, BONE, {b_leg: 1.0}, segs=7, end_knobs=1.25)
        offset_x = 3.0 if prefix == "Left" else -3.0
        B.add_segment(
            pos[b_leg] + Vector((offset_x, 1.5, -2.0)),
            pos[b_foot] + Vector((offset_x * 0.8, 1.2, 2.0)),
            2.0, 1.8, BONE, {b_leg: 1.0}, segs=6,
        )
        # Rusty iron shin greave wrap
        B.add_segment(
            pos[b_leg].lerp(pos[b_foot], 0.30),
            pos[b_leg].lerp(pos[b_foot], 0.82),
            5.8, 4.6, IRON, {b_leg: 1.0}, segs=8, smooth=False,
        )
        # Skeletal foot & toes
        B.add_segment(pos[b_foot], pos[b_toe], 4.2, 3.8, BONE, {b_foot: 1.0}, segs=6)
        B.add_box(pos[b_toe] + Vector((0, -3.0, -0.5)), (9.5, 8.5, 3.4), BONE, {b_toe: 0.6, b_foot: 0.4})

    return B.build_object(armature_obj=arm_obj)


def build_rusty_round_shield():
    """
    Skyrim-style battered Nordic round shield aligned to Left_hand_node_1.
    Matches vanilla unit_western_infantry_02_shield.mesh bounds:
      PDX center ~(10.9, -6.4, 3.8), front facing -Z (Blender -Y).
    """
    WOOD = 0
    IRON = 1
    PAINT = 2
    B = RiggedMeshBuilder("fcl_siege_skeleton_shield")

    # Center in Blender coords: pdx (10.9, -6.4, 3.8) -> bl (10.9, 3.8, -6.4)
    c = Vector((10.9, 3.8, -6.4))
    radius = 31.5

    # Main wooden round shield disc (cylinder axis along Y in Blender -> Z in PDX)
    # Build face-normal-aligned disc
    B.add_segment(c + Vector((0, -2.2, 0)), c + Vector((0, 2.6, 0)), radius, radius, WOOD, segs=18, smooth=False)

    # Outer corroded iron rim ring (18 segmented rim brackets with battle dents/gaps)
    n_rim = 18
    for i in range(n_rim):
        if i == 5:
            # Battle-broken notch in rim for authentic ancient skeleton vibe!
            continue
        a0 = (i / n_rim) * 2.0 * math.pi
        a1 = ((i + 1) / n_rim) * 2.0 * math.pi
        p0 = c + Vector((math.cos(a0) * radius, 0.0, math.sin(a0) * radius))
        p1 = c + Vector((math.cos(a1) * radius, 0.0, math.sin(a1) * radius))
        B.add_segment(p0, p1, 3.4, 3.4, IRON, segs=6, smooth=False)

    # Faded dark Nordic war-paint ring band on the front (-Y in Blender -> -Z in PDX)
    B.add_segment(c + Vector((0, -2.8, 0)), c + Vector((0, -2.1, 0)), radius * 0.72, radius * 0.72, PAINT, segs=16, smooth=False)
    B.add_segment(c + Vector((0, -3.1, 0)), c + Vector((0, -2.4, 0)), radius * 0.48, radius * 0.48, WOOD, segs=16, smooth=False)

    # Iron cross-straps across the front face + rivets
    B.add_box(c + Vector((0, -3.4, 0)), (radius * 1.9, 1.4, 4.2), IRON)
    B.add_box(c + Vector((0, -3.4, 0)), (4.2, 1.4, radius * 1.9), IRON)
    for ang_deg in range(0, 360, 45):
        ang = math.radians(ang_deg)
        rp = c + Vector((math.cos(ang) * (radius - 3.0), -3.8, math.sin(ang) * (radius - 3.0)))
        B.add_sphere(rp, (1.9, 1.6, 1.9), IRON, segs=6, rings=4, smooth=False)

    # Protruding dented iron center umbo (boss) on front face (-Y -> PDX -Z)
    B.add_sphere(c + Vector((0, -4.6, 0)), (9.2, 6.2, 9.2), IRON, segs=10, rings=6, smooth=False)

    # Back handle grip bar (at origin near hand grip)
    B.add_box(Vector((2.0, 5.2, -3.0)), (16.0, 3.6, 3.4), PAINT)

    return B.build_object()


def build_notched_nord_axe():
    """
    Skyrim-style Ancient Nord War-Axe aligned to Right_hand_node_1.
    Matches vanilla unit_western_infantry_02_weapon.mesh bounds:
      PDX Y (Blender Z) in [-8.7, +67.1], grip at origin (0,0,0), edge along X.
    """
    IRON = 1
    LEATHER = 2
    HAFT = 3
    B = RiggedMeshBuilder("fcl_siege_skeleton_weapon")

    # Wooden haft (Blender Z = PDX Y)
    B.add_segment((0, 0, -9.0), (0, 0, 62.0), 2.1, 2.3, HAFT, segs=8, smooth=True)
    # Leather grip wrap around hand origin
    B.add_segment((0, 0, -6.5), (0, 0, 12.5), 2.6, 2.6, LEATHER, segs=8, smooth=True)
    # Iron pommel cap & top finial spike
    B.add_sphere((0, 0, -9.5), (3.4, 3.4, 3.8), IRON, segs=7, rings=5, smooth=False)
    B.add_segment((0, 0, 60.0), (0, 0, 67.5), 2.8, 0.5, IRON, segs=6, smooth=False)
    # Iron collar socket around axe head
    B.add_box((0, 0, 50.0), (7.6, 6.2, 13.0), IRON)

    # Broad curved bearded Nord axe blade (+X side) with battle notches
    B.add_box((8.5, 0, 50.5), (12.5, 3.4, 15.5), IRON, rot_euler=(0, 0.08, 0))
    # Upper sweeping blade horn
    B.add_box((15.5, 0, 57.0), (9.5, 2.2, 11.5), IRON, rot_euler=(0, -0.35, 0))
    # Lower bearded blade sweep (classic Skyrim Nord silhouette!)
    B.add_box((14.8, 0, 41.0), (10.5, 2.2, 14.5), IRON, rot_euler=(0, 0.28, 0))
    # Back counter-spike poll (-X side)
    B.add_segment((-3.5, 0, 50.5), (-13.0, 0, 51.5), 3.4, 0.7, IRON, segs=5, smooth=False)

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
