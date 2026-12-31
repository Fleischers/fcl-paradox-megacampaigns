"""
Siege Skeleton (fcl_siege_skeleton) - Local Skyrim Asset Importer
=================================================================
Converts assets from YOUR OWN local installation of The Elder Scrolls V: Skyrim
(Legendary Edition, BSA v104, or extracted loose NIF/DDS files) into CK3 1.19
`.mesh` and PBR `.dds` files for local personal use:

  Skyrim source assets (read locally from your Skyrim Data/ folder):
    - meshes/actors/draugr/character assets/draugrskeleton.nif  -> fcl_siege_skeleton.mesh
    - meshes/armor/iron/shield.nif                              -> fcl_siege_skeleton_shield.mesh
    - meshes/weapons/draugr/draugrsword.nif                     -> fcl_siege_skeleton_weapon.mesh
    - textures/actors/skeleton/skeleton.dds (+ _n.dds)          -> fcl_siege_skeleton_*.dds (512x512)
    - textures/armor/iron/shield.dds (+ _n/_em.dds)             -> fcl_siege_skeleton_weapons_*.dds (left half)
    - textures/weapons/draugr/draugrsword.dds (+ _n/_m.dds)     -> fcl_siege_skeleton_weapons_*.dds (right half, 1024x512 atlas)

IMPORTANT (Copyright / Git Hygiene):
  This script contains ZERO Bethesda/Skyrim assets. Do NOT commit or redistribute
  any generated Skyrim-converted `.mesh` or `.dds` files in public git repos or
  Steam Workshop uploads. Run `tools/build_skeleton.ps1` (or `git checkout`) to
  restore the original CC0 procedural meshes and textures at any time.

Requirements:
  - Python 3.9+ with Pillow (`pip install pillow`) for reading DXT-compressed DDS.
  - Local Skyrim installation (e.g. `M:\\SteamLibrary\\steamapps\\common\\Skyrim\\Data`).

Usage:
  python tools/import_skyrim_assets.py --skyrim-data "M:\\SteamLibrary\\steamapps\\common\\Skyrim\\Data"
"""

import argparse
import io
import json
import math
import os
import struct
import sys
import zlib

try:
    from PIL import Image
except ImportError:
    print(
        "ERROR: Pillow (PIL) is required to decode Skyrim DDS textures.\n"
        "Install it with:  python -m pip install pillow",
        file=sys.stderr,
    )
    sys.exit(1)


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
MOD_ROOT = os.path.dirname(TOOLS_DIR)
OUT_GFX_DIR = os.path.join(MOD_ROOT, "gfx", "models", "units", "infantry", "fcl_siege_skeleton")
SKEL_JSON_PATH = os.path.join(TOOLS_DIR, "ck3_infantry_skeleton.json")


# ---------------------------------------------------------------------------
# Pure-Python 3D Vector & 3x3 Matrix Math
# ---------------------------------------------------------------------------
def v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_len(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def v_norm(a, fallback=(0.0, 1.0, 0.0)):
    ln = v_len(a)
    if ln < 1e-8:
        return fallback
    return (a[0] / ln, a[1] / ln, a[2] / ln)


def m3_mul(A, B):
    return tuple(
        sum(A[3 * r + k] * B[3 * k + c] for k in range(3))
        for r in range(3)
        for c in range(3)
    )


def m3_T(M):
    return (
        M[0], M[3], M[6],
        M[1], M[4], M[7],
        M[2], M[5], M[8],
    )


def m3_vec(M, v):
    return (
        M[0] * v[0] + M[1] * v[1] + M[2] * v[2],
        M[3] * v[0] + M[4] * v[1] + M[5] * v[2],
        M[6] * v[0] + M[7] * v[1] + M[8] * v[2],
    )


def m3_from_cols(u, v, w):
    return (
        u[0], v[0], w[0],
        u[1], v[1], w[1],
        u[2], v[2], w[2],
    )


def build_ortho_frame(axis_vec, up_hint):
    """Build right-handed orthonormal basis (u, v, w) with u along axis_vec."""
    u = v_norm(axis_vec, (0.0, 1.0, 0.0))
    proj = v_sub(up_hint, v_scale(u, v_dot(up_hint, u)))
    if v_len(proj) < 1e-5:
        alt = (0.0, 0.0, 1.0) if abs(u[2]) < 0.9 else (1.0, 0.0, 0.0)
        proj = v_sub(alt, v_scale(u, v_dot(alt, u)))
    v = v_norm(proj)
    w = v_norm(v_cross(u, v))
    return m3_from_cols(u, v, w)


def skyrim_to_pdx(p):
    """
    Convert Skyrim world coordinates (+X Right, +Y Forward, +Z Up)
    to CK3 PDX `.mesh` coordinates (+X Left, +Y Up, -Z Forward).
    """
    return (-p[0], p[2], -p[1])


# ---------------------------------------------------------------------------
# Skyrim BSA v104 / Loose File Loader
# ---------------------------------------------------------------------------
class SkyrimDataLoader:
    """Reads loose files first, then falls back to Skyrim LE BSA v104 archives."""

    def __init__(self, data_dir):
        self.data_dir = data_dir
        self._bsa_cache = {}

    def _load_bsa_index(self, bsa_name):
        if bsa_name in self._bsa_cache:
            return self._bsa_cache[bsa_name]
        bsa_path = os.path.join(self.data_dir, bsa_name)
        if not os.path.isfile(bsa_path):
            self._bsa_cache[bsa_name] = None
            return None
        with open(bsa_path, "rb") as f:
            magic = f.read(4)
            if magic != b"BSA\x00":
                raise RuntimeError(f"Invalid BSA magic in {bsa_path}: {magic!r}")
            ver, off, aflags, folder_cnt, file_cnt, tfn_len, tfile_len, fflags = struct.unpack(
                "<8I", f.read(32)
            )
            if ver != 104:
                raise RuntimeError(
                    f"Unsupported BSA version {ver} in {bsa_name} (expected 104 for Skyrim LE). "
                    f"For Skyrim SE/AE (BSA v105), extract the NIF/DDS files as loose files into "
                    f"{self.data_dir} and re-run this script."
                )
            default_comp = bool(aflags & 0x4)
            embed_names = bool(aflags & 0x100)
            f.seek(off)
            folders = [struct.unpack("<QII", f.read(16))[1] for _ in range(folder_cnt)]
            folder_names = []
            file_recs = []
            for cnt in folders:
                nlen = struct.unpack("<B", f.read(1))[0]
                fname = f.read(nlen).rstrip(b"\x00").decode("latin1")
                folder_names.append(fname)
                recs = [struct.unpack("<QII", f.read(16)) for _ in range(cnt)]
                file_recs.append(recs)
            names_raw = f.read(tfile_len).split(b"\x00")
            entries = {}
            idx = 0
            for fn, recs in zip(folder_names, file_recs):
                for _fh, fsz, foff in recs:
                    nm = names_raw[idx].decode("latin1")
                    idx += 1
                    full = f"{fn}\\{nm}".lower()
                    entries[full] = (fsz, foff)
        info = (bsa_path, default_comp, embed_names, entries)
        self._bsa_cache[bsa_name] = info
        return info

    def read_bytes(self, rel_path, bsa_name):
        norm_rel = rel_path.replace("/", "\\")
        loose_path = os.path.join(self.data_dir, norm_rel)
        if os.path.isfile(loose_path):
            with open(loose_path, "rb") as f:
                return f.read()

        info = self._load_bsa_index(bsa_name)
        if info is None:
            raise FileNotFoundError(
                f"Neither loose file '{loose_path}' nor archive '{bsa_name}' found in {self.data_dir}"
            )
        bsa_path, default_comp, embed_names, entries = info
        key = norm_rel.lower()
        if key not in entries:
            raise FileNotFoundError(f"Asset '{rel_path}' not found inside {bsa_path}")
        fsz, foff = entries[key]
        comp = default_comp ^ bool(fsz & 0x40000000)
        sz = fsz & 0x3FFFFFFF
        with open(bsa_path, "rb") as f:
            f.seek(foff)
            if embed_names:
                elen = struct.unpack("<B", f.read(1))[0]
                f.read(elen)
                sz -= 1 + elen
            if comp:
                orig_sz = struct.unpack("<I", f.read(4))[0]
                raw = zlib.decompress(f.read(sz - 4))
                if len(raw) != orig_sz:
                    raise RuntimeError(f"Decompression size mismatch for {rel_path}")
                return raw
            return f.read(sz)


# ---------------------------------------------------------------------------
# Skyrim LE NIF v20.2.0.7 (uver=12, uver2=83) Parser
# ---------------------------------------------------------------------------
def parse_nif(data):
    nl = data.index(b"\n")
    pos = nl + 1
    _ver, _endian, uver, nblk, uver2 = struct.unpack_from("<IBIII", data, pos)
    pos += 17
    if (uver, uver2) != (12, 83):
        raise RuntimeError(f"Expected Skyrim LE NIF (uver=12/83), got ({uver}/{uver2})")
    for _ in range(3):
        pos += 1 + data[pos]
    ntypes = struct.unpack_from("<H", data, pos)[0]
    pos += 2
    types = []
    for _ in range(ntypes):
        ln = struct.unpack_from("<I", data, pos)[0]
        pos += 4
        types.append(data[pos : pos + ln].decode("latin1"))
        pos += ln
    bt_ix = struct.unpack_from(f"<{nblk}H", data, pos)
    pos += 2 * nblk
    bsizes = struct.unpack_from(f"<{nblk}I", data, pos)
    pos += 4 * nblk
    nstr, _ = struct.unpack_from("<II", data, pos)
    pos += 8
    strings = []
    for _ in range(nstr):
        ln = struct.unpack_from("<I", data, pos)[0]
        pos += 4
        strings.append(data[pos : pos + ln].decode("latin1", errors="ignore"))
        pos += ln
    ngrp = struct.unpack_from("<I", data, pos)[0]
    pos += 4 + 4 * ngrp
    blocks = []
    for i in range(nblk):
        bt = types[bt_ix[i]]
        bsz = bsizes[i]
        blocks.append((i, bt, data[pos : pos + bsz]))
        pos += bsz
    return strings, blocks


def parse_nif_node_world_positions(strings, blocks):
    nodes = {}
    children = {}
    for i, bt, raw in blocks:
        if bt in ("NiNode", "BSFadeNode"):
            p = 0
            nix = struct.unpack_from("<i", raw, p)[0]
            p += 4
            nm = strings[nix] if 0 <= nix < len(strings) else ""
            ne = struct.unpack_from("<I", raw, p)[0]
            p += 4 + 4 * ne
            p += 8  # controller(i) + flags(I)
            t = struct.unpack_from("<3f", raw, p)
            p += 12
            r = struct.unpack_from("<9f", raw, p)
            p += 36
            sc = struct.unpack_from("<f", raw, p)[0]
            p += 4
            p += 4  # collision ref
            nc = struct.unpack_from("<I", raw, p)[0]
            p += 4
            cs = struct.unpack_from(f"<{nc}i", raw, p) if nc else ()
            nodes[i] = (nm, t, r, sc)
            children[i] = [c for c in cs if c >= 0]

    world_pos = {}

    def walk(idx, pt=(0.0, 0.0, 0.0), pr=(1, 0, 0, 0, 1, 0, 0, 0, 1), ps=1.0):
        if idx not in nodes:
            return
        nm, t, r, sc = nodes[idx]
        rv = m3_vec(pr, t)
        wt = (pt[0] + rv[0] * ps, pt[1] + rv[1] * ps, pt[2] + rv[2] * ps)
        wr = m3_mul(pr, r)
        ws = ps * sc
        world_pos[nm] = wt
        for c in children.get(idx, []):
            walk(c, wt, wr, ws)

    walk(0)
    return world_pos


def parse_nif_trishape(raw, strings):
    p = 0
    nix = struct.unpack_from("<i", raw, p)[0]
    p += 4
    name = strings[nix] if 0 <= nix < len(strings) else ""
    ne = struct.unpack_from("<I", raw, p)[0]
    p += 4 + 4 * ne
    p += 8  # ctrl(i), flags(I)
    t = struct.unpack_from("<3f", raw, p)
    p += 12
    rot = struct.unpack_from("<9f", raw, p)
    p += 36
    sc = struct.unpack_from("<f", raw, p)[0]
    p += 4
    p += 4  # collision
    data_ref, skin_ref = struct.unpack_from("<ii", raw, p)
    return {
        "name": name,
        "t": t,
        "rot": rot,
        "s": sc,
        "data_ref": data_ref,
        "skin_ref": skin_ref,
    }


def parse_nif_trishape_data(raw):
    p = 0
    p += 4  # group_id
    nverts = struct.unpack_from("<H", raw, p)[0]
    p += 2
    _keep, _comp, has_verts = struct.unpack_from("<BBB", raw, p)
    p += 3
    verts = []
    if has_verts:
        vf = struct.unpack_from(f"<{3 * nverts}f", raw, p)
        p += 12 * nverts
        verts = [(vf[3 * i], vf[3 * i + 1], vf[3 * i + 2]) for i in range(nverts)]
    bs_vflags = struct.unpack_from("<H", raw, p)[0]
    p += 2
    p += 4  # material_crc
    has_norms = raw[p]
    p += 1
    norms = []
    if has_norms:
        nf = struct.unpack_from(f"<{3 * nverts}f", raw, p)
        p += 12 * nverts
        norms = [(nf[3 * i], nf[3 * i + 1], nf[3 * i + 2]) for i in range(nverts)]
    if has_norms and (bs_vflags & 0x1000):
        p += 24 * nverts  # tangents + bitangents
    p += 16  # bounding sphere
    has_vcol = raw[p]
    p += 1
    if has_vcol:
        p += 16 * nverts
    num_uv = 1 if (bs_vflags & 0x0001) else 0
    uvs = []
    if num_uv > 0:
        uvf = struct.unpack_from(f"<{2 * nverts}f", raw, p)
        p += 8 * nverts
        uvs = [(uvf[2 * i], uvf[2 * i + 1]) for i in range(nverts)]
    else:
        uvs = [(0.5, 0.5)] * nverts
    p += 6  # consistency_flags(H) + additional_data(i)
    ntris, _ntri_pts, has_tris = struct.unpack_from("<HIB", raw, p)
    p += 7
    tris = []
    if has_tris:
        tf = struct.unpack_from(f"<{3 * ntris}H", raw, p)
        tris = [(tf[3 * i], tf[3 * i + 1], tf[3 * i + 2]) for i in range(ntris)]
    return verts, norms, uvs, tris


def parse_nif_skin(skin_inst_raw, blocks, strings):
    data_ref, _part_ref, _root_ref, nbones = struct.unpack_from("<iiiI", skin_inst_raw, 0)
    bone_refs = struct.unpack_from(f"<{nbones}i", skin_inst_raw, 16)
    bone_names = []
    for br in bone_refs:
        nix = struct.unpack_from("<i", blocks[br][2], 0)[0]
        bone_names.append(strings[nix] if 0 <= nix < len(strings) else f"bone_{br}")
    sd = blocks[data_ref][2]
    p = 52
    sd_nbones, has_vw = struct.unpack_from("<IB", sd, p)
    p += 5
    if sd_nbones != nbones:
        raise RuntimeError(f"NiSkinData bone count mismatch: {sd_nbones} vs {nbones}")
    vert_weights = {}
    for bi in range(nbones):
        p += 52 + 16
        nv = struct.unpack_from("<H", sd, p)[0]
        p += 2
        if has_vw:
            for _ in range(nv):
                vi, w = struct.unpack_from("<Hf", sd, p)
                p += 6
                if w > 1e-6:
                    vert_weights.setdefault(vi, []).append((bone_names[bi], w))
    return bone_names, vert_weights


# ---------------------------------------------------------------------------
# Pure-Python CK3 1.19 `@@b@` Binary PDX `.mesh` Writer & DDS Mipmap Writer
# ---------------------------------------------------------------------------
class PdxBinWriter:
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


def write_collision_box_shape(w, skeleton=None):
    xmin, ymin, zmin = -25.35, -1.23, -25.35
    xmax, ymax, zmax = 25.35, 178.77, 25.35
    verts = [
        (xmin, ymin, zmin), (xmax, ymin, zmin), (xmax, ymax, zmin), (xmin, ymax, zmin),
        (xmin, ymin, zmax), (xmax, ymin, zmax), (xmax, ymax, zmax), (xmin, ymax, zmax),
    ]
    tris = [
        0, 2, 1, 0, 3, 2,
        4, 5, 6, 4, 6, 7,
        0, 4, 7, 0, 7, 3,
        1, 2, 6, 1, 6, 5,
        3, 7, 6, 3, 6, 2,
        0, 1, 5, 0, 5, 4,
    ]
    w.obj(2, "collision_boxShape")
    w.obj(3, "mesh")
    w.prop_f("p", [c for v in verts for c in v])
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


def finalize_mesh_data(positions, normals, uvs, tris, skin_ix=None, skin_w=None):
    """
    Enforce outward PDX CCW winding, compute smooth per-vertex tangents,
    AABB, and bounding sphere.
    """
    nverts = len(positions)
    tri_out = []
    for i0, i1, i2 in tris:
        v0, v1, v2 = positions[i0], positions[i1], positions[i2]
        cr = v_cross(v_sub(v1, v0), v_sub(v2, v0))
        na = v_add(v_add(normals[i0], normals[i1]), normals[i2])
        if v_dot(cr, na) < 0.0:
            i1, i2 = i2, i1
        tri_out.extend((i0, i1, i2))

    # Compute smooth per-vertex tangents orthogonal to normal
    tan_acc = [[0.0, 0.0, 0.0] for _ in range(nverts)]
    for t in range(0, len(tri_out), 3):
        i0, i1, i2 = tri_out[t], tri_out[t + 1], tri_out[t + 2]
        v0, v1, v2 = positions[i0], positions[i1], positions[i2]
        u0x, u0y = uvs[i0]
        u1x, u1y = uvs[i1]
        u2x, u2y = uvs[i2]
        du1, dv1 = u1x - u0x, u1y - u0y
        du2, dv2 = u2x - u0x, u2y - u0y
        det = du1 * dv2 - du2 * dv1
        e1 = v_sub(v1, v0)
        e2 = v_sub(v2, v0)
        if abs(det) > 1e-8:
            r = 1.0 / det
            tv = (
                (e1[0] * dv2 - e2[0] * dv1) * r,
                (e1[1] * dv2 - e2[1] * dv1) * r,
                (e1[2] * dv2 - e2[2] * dv1) * r,
            )
        else:
            tv = (1.0, 0.0, 0.0)
        for idx in (i0, i1, i2):
            tan_acc[idx][0] += tv[0]
            tan_acc[idx][1] += tv[1]
            tan_acc[idx][2] += tv[2]

    ta_out = []
    for i in range(nverts):
        nv = normals[i]
        tv = tuple(tan_acc[i])
        tv = v_sub(tv, v_scale(nv, v_dot(nv, tv)))
        if v_len(tv) < 1e-6:
            ref = (0.0, 1.0, 0.0) if abs(nv[1]) < 0.9 else (1.0, 0.0, 0.0)
            tv = v_cross(nv, ref)
        tv = v_norm(tv, (1.0, 0.0, 0.0))
        ta_out.extend((tv[0], tv[1], tv[2], 1.0))

    p_flat = [c for v in positions for c in v]
    n_flat = [c for n in normals for c in n]
    u0_flat = [c for uv in uvs for c in uv]
    xs = [v[0] for v in positions]
    ys = [v[1] for v in positions]
    zs = [v[2] for v in positions]
    aabb_min = (min(xs), min(ys), min(zs))
    aabb_max = (max(xs), max(ys), max(zs))
    cx = 0.5 * (aabb_min[0] + aabb_max[0])
    cy = 0.5 * (aabb_min[1] + aabb_max[1])
    cz = 0.5 * (aabb_min[2] + aabb_max[2])
    rad = max(v_len((v[0] - cx, v[1] - cy, v[2] - cz)) for v in positions)

    return {
        "p": p_flat,
        "n": n_flat,
        "ta": ta_out,
        "u0": u0_flat,
        "tri": tri_out,
        "aabb_min": aabb_min,
        "aabb_max": aabb_max,
        "bsphere": (cx, cy, cz, rad),
        "skin_ix": skin_ix,
        "skin_w": skin_w,
    }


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
    print(f"[MESH] Wrote {os.path.basename(path)} ({len(mdata['p']) // 3} verts, {len(mdata['tri']) // 3} tris)")


def write_dds_rgba8_image(path, img_rgba, is_normal=False):
    """Write uncompressed 32-bit A8R8G8B8 (BGRA) DDS with full mipmap chain (supports non-square POT)."""
    w, h = img_rgba.size
    if (w & (w - 1)) != 0 or (h & (h - 1)) != 0:
        raise ValueError(f"DDS dimensions must be powers of two, got {w}x{h}")

    resamp = getattr(Image, "Resampling", Image).BOX
    mips = []
    cur = img_rgba.convert("RGBA")
    while True:
        mips.append(cur)
        cw, ch = cur.size
        if cw == 1 and ch == 1:
            break
        nw = max(1, cw // 2)
        nh = max(1, ch // 2)
        cur = cur.resize((nw, nh), resamp)
        if is_normal:
            r, g, _b, a = cur.split()
            zero_b = Image.new("L", cur.size, 0)
            cur = Image.merge("RGBA", (r, g, zero_b, a))

    flags = 0x1 | 0x2 | 0x4 | 0x8 | 0x1000 | 0x20000
    pf_flags = 0x40 | 0x1
    caps1 = 0x8 | 0x1000 | 0x400000

    header = bytearray(b"DDS ")
    header += struct.pack("<7I", 124, flags, h, w, w * 4, 0, len(mips))
    header += b"\x00" * 44
    header += struct.pack("<8I", 32, pf_flags, 0, 32, 0x00FF0000, 0x0000FF00, 0x000000FF, 0xFF000000)
    header += struct.pack("<5I", caps1, 0, 0, 0, 0)
    assert len(header) == 128

    with open(path, "wb") as f:
        f.write(header)
        for m in mips:
            r, g, b, a = m.split()
            bgra = Image.merge("RGBA", (b, g, r, a))
            f.write(bgra.tobytes())
    print(f"[DDS]  Wrote {os.path.basename(path)} ({w}x{h}, {len(mips)} mips)")


# ---------------------------------------------------------------------------
# Skyrim -> CK3 Skeleton Bone Map & Pose Retargeting
# ---------------------------------------------------------------------------
SKYRIM_TO_CK3_BONE = {
    "NPC Pelvis [Pelv]": "Character1_Hips",
    "NPC Spine [Spn0]": "Character1_Spine",
    "NPC Spine1 [Spn1]": "Character1_Spine1",
    "NPC Spine2 [Spn2]": "Character1_Spine2",
    "NPC Neck [Neck]": "Character1_Neck",
    "NPC Head [Head]": "Character1_Head",
    "NPC Head [Jaw]": "Character1_Head",
    "NPC L Clavicle [LClv]": "Character1_LeftShoulder",
    "NPC L UpperArm [LUar]": "Character1_LeftArm",
    "NPC L Forearm [LLar]": "Character1_LeftForeArm",
    "NPC L Hand [LHnd]": "Character1_LeftHand",
    "NPC L Finger00 [LF00]": "Character1_LeftHandThumb1",
    "NPC L Finger01 [LF01]": "Character1_LeftHandThumb2",
    "NPC L Finger02 [LF02]": "Character1_LeftHandThumb3",
    "NPC L Finger10 [LF10]": "Character1_LeftHandIndex1",
    "NPC L Finger11 [LF11]": "Character1_LeftHandIndex2",
    "NPC L Finger12 [LF12]": "Character1_LeftHandIndex3",
    "NPC L Finger20 [LF20]": "Character1_LeftHandRing1",
    "NPC L Finger21 [LF21]": "Character1_LeftHandRing2",
    "NPC L Finger22 [LF22]": "Character1_LeftHandRing3",
    "NPC L Finger30 [LF30]": "Character1_LeftHandRing1",
    "NPC L Finger31 [LF31]": "Character1_LeftHandRing2",
    "NPC L Finger32 [LF32]": "Character1_LeftHandRing3",
    "NPC L Finger40 [LF40]": "Character1_LeftHandRing1",
    "NPC L Finger41 [LF41]": "Character1_LeftHandRing2",
    "NPC L Finger42 [LF42]": "Character1_LeftHandRing3",
    "NPC R Clavicle [RClv]": "Character1_RightShoulder",
    "NPC R UpperArm [RUar]": "Character1_RightArm",
    "NPC R Forearm [RLar]": "Character1_RightForeArm",
    "NPC R Hand [RHnd]": "Character1_RightHand",
    "NPC R Finger00 [RF00]": "Character1_RightHandThumb1",
    "NPC R Finger01 [RF01]": "Character1_RightHandThumb2",
    "NPC R Finger02 [RF02]": "Character1_RightHandThumb3",
    "NPC R Finger10 [RF10]": "Character1_RightHandIndex1",
    "NPC R Finger11 [RF11]": "Character1_RightHandIndex2",
    "NPC R Finger12 [RF12]": "Character1_RightHandIndex3",
    "NPC R Finger20 [RF20]": "Character1_RightHandRing1",
    "NPC R Finger21 [RF21]": "Character1_RightHandRing2",
    "NPC R Finger22 [RF22]": "Character1_RightHandRing3",
    "NPC R Finger30 [RF30]": "Character1_RightHandRing1",
    "NPC R Finger31 [RF31]": "Character1_RightHandRing2",
    "NPC R Finger32 [RF32]": "Character1_RightHandRing3",
    "NPC R Finger40 [RF40]": "Character1_RightHandRing1",
    "NPC R Finger41 [RF41]": "Character1_RightHandRing2",
    "NPC R Finger42 [RF42]": "Character1_RightHandRing3",
    "NPC L Thigh [LThg]": "Character1_LeftUpLeg",
    "NPC L Calf [LClf]": "Character1_LeftLeg",
    "NPC L Foot [LLft ]": "Character1_LeftFoot",
    "NPC L Toe0 [LToe]": "Character1_LeftToeBase",
    "NPC R Thigh [RThg]": "Character1_RightUpLeg",
    "NPC R Calf [RClf]": "Character1_RightLeg",
    "NPC R Foot [Rft ]": "Character1_RightFoot",
    "NPC R Toe0 [RToe]": "Character1_RightToeBase",
}


def build_bone_retarget_transforms(sk_pdx_pos, ck3_pos, jaw_open_deg=32.0):
    """
    Build per-Skyrim-bone transforms mapping Skyrim Draugr rest-pose vertices
    (already converted to PDX axes) directly onto CK3 1.19's `THE_RIG` A-pose.

    Each transform is a callable `(pos_pdx, norm_pdx) -> (new_pos, new_norm)`.
    Bone segments match parent->child endpoints seamlessly while preserving
    natural anatomical cross-sectional proportions (anisotropic axial/radial scale).
    """
    transforms = {}

    def make_segment_xform(sk_a, sk_b, ck_a, ck_b, up_sk, up_ck, rad_scale=1.18):
        vec_sk = v_sub(sk_b, sk_a)
        vec_ck = v_sub(ck_b, ck_a)
        len_sk = v_len(vec_sk)
        len_ck = v_len(vec_ck)
        s_len = len_ck / max(len_sk, 1e-5)
        F_sk = build_ortho_frame(vec_sk, up_sk)
        F_ck = build_ortho_frame(vec_ck, up_ck)
        F_sk_T = m3_T(F_sk)
        R = m3_mul(F_ck, F_sk_T)

        def xform(p, n):
            loc = m3_vec(F_sk_T, v_sub(p, sk_a))
            loc_scaled = (loc[0] * s_len, loc[1] * rad_scale, loc[2] * rad_scale)
            p_out = v_add(ck_a, m3_vec(F_ck, loc_scaled))
            n_out = v_norm(m3_vec(R, n))
            return p_out, n_out

        return xform

    def make_rigid_xform(sk_a, ck_a, R, scale):
        def xform(p, n):
            p_out = v_add(ck_a, v_scale(m3_vec(R, v_sub(p, sk_a)), scale))
            n_out = v_norm(m3_vec(R, n))
            return p_out, n_out

        return xform

    I3 = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)

    # 1. Spine chain & Pelvis
    transforms["NPC Pelvis [Pelv]"] = make_rigid_xform(
        sk_pdx_pos["NPC Pelvis [Pelv]"], ck3_pos["Character1_Hips"], I3, 1.20
    )
    transforms["NPC Spine [Spn0]"] = make_segment_xform(
        sk_pdx_pos["NPC Spine [Spn0]"], sk_pdx_pos["NPC Spine1 [Spn1]"],
        ck3_pos["Character1_Spine"], ck3_pos["Character1_Spine1"],
        (0.0, 0.0, 1.0), (0.0, 0.0, 1.0), rad_scale=1.20,
    )
    transforms["NPC Spine1 [Spn1]"] = make_segment_xform(
        sk_pdx_pos["NPC Spine1 [Spn1]"], sk_pdx_pos["NPC Spine2 [Spn2]"],
        ck3_pos["Character1_Spine1"], ck3_pos["Character1_Spine2"],
        (0.0, 0.0, 1.0), (0.0, 0.0, 1.0), rad_scale=1.20,
    )
    transforms["NPC Spine2 [Spn2]"] = make_segment_xform(
        sk_pdx_pos["NPC Spine2 [Spn2]"], sk_pdx_pos["NPC Neck [Neck]"],
        ck3_pos["Character1_Spine2"], ck3_pos["Character1_Neck"],
        (0.0, 0.0, 1.0), (0.0, 0.0, 1.0), rad_scale=1.20,
    )
    transforms["NPC Neck [Neck]"] = make_segment_xform(
        sk_pdx_pos["NPC Neck [Neck]"], sk_pdx_pos["NPC Head [Head]"],
        ck3_pos["Character1_Neck"], ck3_pos["Character1_Head"],
        (0.0, 0.0, 1.0), (0.0, 0.0, 1.0), rad_scale=1.22,
    )

    # 2. Head & roaring open Jaw (rotated around +X by -jaw_open_deg so chin drops down!)
    head_sk = sk_pdx_pos["NPC Head [Head]"]
    head_ck = ck3_pos["Character1_Head"]
    head_scale = 1.24
    head_xf = make_rigid_xform(head_sk, head_ck, I3, head_scale)
    transforms["NPC Head [Head]"] = head_xf

    jaw_pivot_sk = sk_pdx_pos["NPC Head [Jaw]"]
    ang = -math.radians(jaw_open_deg)
    ca, sa = math.cos(ang), math.sin(ang)
    R_jaw = (
        1.0, 0.0, 0.0,
        0.0, ca, -sa,
        0.0, sa, ca,
    )

    def jaw_xf(p, n):
        rel = v_sub(p, jaw_pivot_sk)
        p_open = v_add(jaw_pivot_sk, m3_vec(R_jaw, rel))
        n_open = m3_vec(R_jaw, n)
        return head_xf(p_open, n_open)

    transforms["NPC Head [Jaw]"] = jaw_xf

    # 3. Arms, Hands, and Fingers (Left & Right)
    for side, ck_side, sgn in (("L", "Left", 1.0), ("R", "Right", -1.0)):
        b_clv = f"NPC {side} Clavicle [{side}Clv]"
        b_uar = f"NPC {side} UpperArm [{side}Uar]"
        b_lar = f"NPC {side} Forearm [{side}Lar]"
        b_hnd = f"NPC {side} Hand [{side}Hnd]"
        b_f00 = f"NPC {side} Finger00 [{side}F00]"
        b_f20 = f"NPC {side} Finger20 [{side}F20]"

        ck_sh = f"Character1_{ck_side}Shoulder"
        ck_ar = f"Character1_{ck_side}Arm"
        ck_fa = f"Character1_{ck_side}ForeArm"
        ck_hd = f"Character1_{ck_side}Hand"
        ck_hn = f"{ck_side}_hand_node_1"
        ck_th = f"Character1_{ck_side}HandThumb1"

        # Anchor clavicle from sternum edge right out to Character1_Left/RightArm so humerus meets scapula cleanly
        ck_clav_start = (sgn * 4.6, ck3_pos[ck_sh][1], ck3_pos[ck_sh][2])
        transforms[b_clv] = make_segment_xform(
            sk_pdx_pos[b_clv], sk_pdx_pos[b_uar],
            ck_clav_start, ck3_pos[ck_ar],
            (0.0, 1.0, 0.0), (0.0, 1.0, 0.0), rad_scale=1.18,
        )
        # UpperArm & ForeArm use PDX +Z (back/elbow side) as twist-free reference
        transforms[b_uar] = make_segment_xform(
            sk_pdx_pos[b_uar], sk_pdx_pos[b_lar],
            ck3_pos[ck_ar], ck3_pos[ck_fa],
            (0.0, 0.0, 1.0), (0.0, 0.0, 1.0), rad_scale=1.16,
        )
        transforms[b_lar] = make_segment_xform(
            sk_pdx_pos[b_lar], sk_pdx_pos[b_hnd],
            ck3_pos[ck_fa], ck3_pos[ck_hd],
            (0.0, 0.0, 1.0), (0.0, 0.0, 1.0), rad_scale=1.16,
        )

        # Align hand & fingers cleanly using Hand->MiddleFinger & Hand->Thumb vectors
        sk_hand_dir = (
            v_sub(sk_pdx_pos[b_f20], sk_pdx_pos[b_hnd])
            if b_f20 in sk_pdx_pos
            else v_sub(sk_pdx_pos[b_hnd], sk_pdx_pos[b_lar])
        )
        sk_thumb_dir = (
            v_sub(sk_pdx_pos[b_f00], sk_pdx_pos[b_hnd])
            if b_f00 in sk_pdx_pos
            else (0.0, 0.0, -1.0)
        )
        ck_hand_dir = v_sub(ck3_pos[ck_hn], ck3_pos[ck_hd])
        ck_thumb_dir = v_sub(ck3_pos[ck_th], ck3_pos[ck_hd])

        F_sk_h = build_ortho_frame(sk_hand_dir, sk_thumb_dir)
        F_ck_h = build_ortho_frame(ck_hand_dir, ck_thumb_dir)
        R_hand = m3_mul(F_ck_h, m3_T(F_sk_h))
        hand_xf = make_rigid_xform(sk_pdx_pos[b_hnd], ck3_pos[ck_hd], R_hand, 1.15)
        transforms[b_hnd] = hand_xf
        for fi in range(5):
            for fj in range(3):
                bf = f"NPC {side} Finger{fi}{fj} [{side}F{fi}{fj}]"
                transforms[bf] = hand_xf

    # 4. Legs & Feet (Left & Right)
    for side, ck_side, foot_bn in (
        ("L", "Left", "NPC L Foot [LLft ]"),
        ("R", "Right", "NPC R Foot [Rft ]"),
    ):
        b_thg = f"NPC {side} Thigh [{side}Thg]"
        b_clf = f"NPC {side} Calf [{side}Clf]"
        b_toe = f"NPC {side} Toe0 [{side}Toe]"

        ck_ul = f"Character1_{ck_side}UpLeg"
        ck_lg = f"Character1_{ck_side}Leg"
        ck_ft = f"Character1_{ck_side}Foot"
        ck_tb = f"Character1_{ck_side}ToeBase"

        transforms[b_thg] = make_segment_xform(
            sk_pdx_pos[b_thg], sk_pdx_pos[b_clf],
            ck3_pos[ck_ul], ck3_pos[ck_lg],
            (0.0, 0.0, -1.0), (0.0, 0.0, -1.0), rad_scale=1.18,
        )
        transforms[b_clf] = make_segment_xform(
            sk_pdx_pos[b_clf], sk_pdx_pos[foot_bn],
            ck3_pos[ck_lg], ck3_pos[ck_ft],
            (0.0, 0.0, -1.0), (0.0, 0.0, -1.0), rad_scale=1.16,
        )
        transforms[foot_bn] = make_segment_xform(
            sk_pdx_pos[foot_bn], sk_pdx_pos[b_toe],
            ck3_pos[ck_ft], ck3_pos[ck_tb],
            (0.0, 1.0, 0.0), (0.0, 1.0, 0.0), rad_scale=1.16,
        )
        transforms[b_toe] = transforms[foot_bn]

    return transforms


# ---------------------------------------------------------------------------
# Mesh Conversion Pipelines
# ---------------------------------------------------------------------------
def convert_skyrim_skeleton(loader, ck3_skeleton, jaw_open_deg=32.0):
    raw = loader.read_bytes(
        r"meshes\actors\draugr\character assets\draugrskeleton.nif",
        "Skyrim - Meshes.bsa",
    )
    strings, blocks = parse_nif(raw)
    sk_world_raw = parse_nif_node_world_positions(strings, blocks)
    sk_pdx_pos = {bn: skyrim_to_pdx(pos) for bn, pos in sk_world_raw.items()}

    ck3_pos = {b["name"]: tuple(b["world_pos"]) for b in ck3_skeleton}
    ck3_ix = {b["name"]: b["ix"] for b in ck3_skeleton}
    bone_xforms = build_bone_retarget_transforms(sk_pdx_pos, ck3_pos, jaw_open_deg=jaw_open_deg)

    positions = []
    normals = []
    uvs = []
    tris = []
    skin_ix = []
    skin_w = []

    for _i, bt, blk_raw in blocks:
        if bt != "NiTriShape":
            continue
        ts = parse_nif_trishape(blk_raw, strings)
        verts, norms, v_uvs, v_tris = parse_nif_trishape_data(blocks[ts["data_ref"]][2])
        _bnames, vw = (
            parse_nif_skin(blocks[ts["skin_ref"]][2], blocks, strings)
            if ts["skin_ref"] >= 0
            else ([], {})
        )

        R_sh = ts["rot"]
        T_sh = ts["t"]
        S_sh = ts["s"]
        base_idx = len(positions)

        for vi, v in enumerate(verts):
            # Apply NiTriShape local transform in Skyrim space
            v_rot = m3_vec(R_sh, v)
            v_sk = (
                T_sh[0] + S_sh * v_rot[0],
                T_sh[1] + S_sh * v_rot[1],
                T_sh[2] + S_sh * v_rot[2],
            )
            n_sk = m3_vec(R_sh, norms[vi]) if norms else (0.0, 1.0, 0.0)
            p_pdx = skyrim_to_pdx(v_sk)
            n_pdx = v_norm(skyrim_to_pdx(n_sk))

            raw_weights = vw.get(vi, [("NPC Pelvis [Pelv]", 1.0)])
            tot_w = sum(w for _, w in raw_weights)
            if tot_w <= 1e-6:
                raw_weights = [("NPC Pelvis [Pelv]", 1.0)]
                tot_w = 1.0

            # Blend retargeted position & normal via Skyrim skin weights (LBS)
            px = py = pz = 0.0
            nx = ny = nz = 0.0
            ck3_w_acc = {}
            for sk_bn, w in raw_weights:
                wn = w / tot_w
                xf = bone_xforms.get(sk_bn, bone_xforms["NPC Pelvis [Pelv]"])
                tp, tn = xf(p_pdx, n_pdx)
                px += tp[0] * wn
                py += tp[1] * wn
                pz += tp[2] * wn
                nx += tn[0] * wn
                ny += tn[1] * wn
                nz += tn[2] * wn
                ck_bn = SKYRIM_TO_CK3_BONE.get(sk_bn, "Character1_Hips")
                bi = ck3_ix[ck_bn]
                ck3_w_acc[bi] = ck3_w_acc.get(bi, 0.0) + wn

            # Top-4 normalized CK3 skin weights
            pairs = sorted(ck3_w_acc.items(), key=lambda kv: -kv[1])[:4]
            psum = sum(w for _, w in pairs)
            ixs = [b for b, _ in pairs] + [-1] * (4 - len(pairs))
            ws = [w / psum for _, w in pairs] + [0.0] * (4 - len(pairs))

            positions.append((px, py, pz))
            normals.append(v_norm((nx, ny, nz)))
            # Skyrim NIF UV V=0 is top (DirectX DDS) — matches CK3 PDX directly!
            uvs.append(v_uvs[vi])
            skin_ix.extend(ixs)
            skin_w.extend(ws)

        for i0, i1, i2 in v_tris:
            tris.append((base_idx + i0, base_idx + i1, base_idx + i2))

    # Plant feet cleanly on ground plane Y = 0
    min_y = min(p[1] for p in positions)
    if abs(min_y) > 0.05:
        positions = [(p[0], p[1] - min_y, p[2]) for p in positions]

    return finalize_mesh_data(positions, normals, uvs, tris, skin_ix=skin_ix, skin_w=skin_w)


def convert_skyrim_shield(loader):
    """Convert Skyrim Banded Iron Shield (`meshes\\armor\\iron\\shield.nif`) to CK3 Left_hand_node_1 space."""
    raw = loader.read_bytes(r"meshes\armor\iron\shield.nif", "Skyrim - Meshes.bsa")
    strings, blocks = parse_nif(raw)

    positions, normals, uvs, tris = [], [], [], []
    # Scale 1.48x (~65 cm diameter) and position center onto CK3 shield attachment center
    scale = 1.48
    offset = (10.9, -6.4, 3.8)

    for _i, bt, blk_raw in blocks:
        if bt != "NiTriShape":
            continue
        ts = parse_nif_trishape(blk_raw, strings)
        verts, norms, v_uvs, v_tris = parse_nif_trishape_data(blocks[ts["data_ref"]][2])
        R_sh, T_sh, S_sh = ts["rot"], ts["t"], ts["s"]
        base_idx = len(positions)
        for vi, v in enumerate(verts):
            vr = m3_vec(R_sh, v)
            vs = (
                (T_sh[0] + S_sh * vr[0]) * scale + offset[0],
                (T_sh[1] + S_sh * vr[1]) * scale + offset[1],
                (T_sh[2] + S_sh * vr[2]) * scale + offset[2],
            )
            ns = v_norm(m3_vec(R_sh, norms[vi])) if norms else (0.0, 0.0, -1.0)
            positions.append(vs)
            normals.append(ns)
            # Pack into LEFT half of 1024x512 weapons atlas (u in [0.0, 0.5])
            u, vv = v_uvs[vi]
            u_clamped = max(0.002, min(0.998, u))
            uvs.append((u_clamped * 0.5, vv))
        for i0, i1, i2 in v_tris:
            tris.append((base_idx + i0, base_idx + i1, base_idx + i2))

    return finalize_mesh_data(positions, normals, uvs, tris)


def convert_skyrim_sword(loader):
    """Convert Skyrim Ancient Nord Sword (`draugrsword.nif`) to CK3 Right_hand_node_1 space."""
    raw = loader.read_bytes(r"meshes\weapons\draugr\draugrsword.nif", "Skyrim - Meshes.bsa")
    strings, blocks = parse_nif(raw)

    positions, normals, uvs, tris = [], [], [], []
    scale = 1.04
    x_center_fix = -0.80

    for _i, bt, blk_raw in blocks:
        if bt != "NiTriShape":
            continue
        ts = parse_nif_trishape(blk_raw, strings)
        # Skip dynamic Skyrim blood-decal overlay meshes
        if "blood" in ts["name"].lower():
            continue
        verts, norms, v_uvs, v_tris = parse_nif_trishape_data(blocks[ts["data_ref"]][2])
        R_sh, T_sh, S_sh = ts["rot"], ts["t"], ts["s"]
        base_idx = len(positions)
        for vi, v in enumerate(verts):
            vr = m3_vec(R_sh, v)
            vs = (
                (T_sh[0] + S_sh * vr[0] + x_center_fix) * scale,
                (T_sh[1] + S_sh * vr[1]) * scale,
                (T_sh[2] + S_sh * vr[2]) * scale,
            )
            ns = v_norm(m3_vec(R_sh, norms[vi])) if norms else (0.0, 0.0, 1.0)
            positions.append(vs)
            normals.append(ns)
            # Pack into RIGHT half of 1024x512 weapons atlas (u in [0.5, 1.0])
            u, vv = v_uvs[vi]
            u_clamped = max(0.002, min(0.998, u))
            uvs.append((0.5 + u_clamped * 0.5, vv))
        for i0, i1, i2 in v_tris:
            tris.append((base_idx + i0, base_idx + i1, base_idx + i2))

    return finalize_mesh_data(positions, normals, uvs, tris)


# ---------------------------------------------------------------------------
# Skyrim DDS -> CK3 1.19 PBR DDS Texture Conversion
# ---------------------------------------------------------------------------
def load_skyrim_dds(loader, rel_path, size=(512, 512)):
    raw = loader.read_bytes(rel_path, "Skyrim - Textures.bsa")
    im = Image.open(io.BytesIO(raw)).convert("RGBA")
    if im.size != size:
        im = im.resize(size, getattr(Image, "Resampling", Image).LANCZOS)
    return im


def lift_diffuse(im_rgba, gain=1.18, gamma=0.92):
    """Gentle exposure lift so dark Skyrim LE albedo reads crisply under CK3 map lighting."""
    lut = [min(255, int(round(((i / 255.0) ** gamma) * 255.0 * gain))) for i in range(256)]
    r, g, b, _a = im_rgba.split()
    opaque = Image.new("L", im_rgba.size, 255)
    return Image.merge("RGBA", (r.point(lut), g.point(lut), b.point(lut), opaque))


def skyrim_normal_to_ck3_rrxg(im_n_rgba):
    """Convert Skyrim tangent-space normal map to CK3 `UnpackRRxGNormal` (R=nx, G=ny, B=0, A=nx)."""
    r, g, _b, _a = im_n_rgba.split()
    zero_b = Image.new("L", im_n_rgba.size, 0)
    return Image.merge("RGBA", (r, g, zero_b, r))


def build_ck3_properties(im_diff, im_n, im_metal_mask=None, mode="bone"):
    """
    Build CK3 `pdxmesh.shader` (`standard`) `_properties.dds`:
      R = 0 (unused), G = specular, B = metalness, A = roughness
    """
    w, h = im_diff.size
    diff_px = im_diff.tobytes()
    norm_px = im_n.tobytes()
    mask_px = im_metal_mask.convert("L").tobytes() if im_metal_mask is not None else None
    out = bytearray(w * h * 4)

    for i in range(w * h):
        o4 = i * 4
        dr, dg, db = diff_px[o4], diff_px[o4 + 1], diff_px[o4 + 2]
        gloss = norm_px[o4 + 3]  # Skyrim stores specular gloss in _n.dds alpha

        if mode == "bone":
            spec = min(80, 32 + (gloss >> 2))
            metal = 0
            rough = max(140, min(232, 224 - int(gloss * 0.38)))
        elif mode == "shield":
            # Use Skyrim's exact shield_em.dds metalness mask when provided
            mval = mask_px[i] if mask_px is not None else 0
            if mval > 28:
                metal = max(130, min(240, int(mval * 1.25)))
                spec = min(115, 48 + (gloss >> 2) + (mval >> 3))
                rough = max(76, min(172, 162 - int(gloss * 0.35) - int(mval * 0.22)))
            else:
                metal = 0
                spec = min(65, 32 + (gloss >> 3))
                rough = max(172, min(236, 224 - int(gloss * 0.25)))
        elif mode == "sword":
            mval = mask_px[i] if mask_px is not None else 180
            # Dark Ancient Nord iron has lower mask in pitted fuller, high mask on forged steel
            metal = max(0, min(240, int(mval * 1.15))) if mval > 24 else 0
            spec = min(115, 42 + (gloss >> 2) + (mval >> 3))
            rough = max(72, min(225, 200 - int(gloss * 0.45) - int(mval * 0.22)))
        else:
            spec, metal, rough = 40, 0, 200

        out[o4] = 0
        out[o4 + 1] = spec
        out[o4 + 2] = metal
        out[o4 + 3] = rough

    return Image.frombytes("RGBA", (w, h), bytes(out))


def convert_textures(loader):
    # 1. Skeleton body (512x512)
    sk_d_raw = load_skyrim_dds(loader, r"textures\actors\skeleton\skeleton.dds", (512, 512))
    sk_n_raw = load_skyrim_dds(loader, r"textures\actors\skeleton\skeleton_n.dds", (512, 512))
    sk_d = lift_diffuse(sk_d_raw, gain=1.22, gamma=0.90)
    sk_n = skyrim_normal_to_ck3_rrxg(sk_n_raw)
    sk_p = build_ck3_properties(sk_d_raw, sk_n_raw, mode="bone")

    write_dds_rgba8_image(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_diffuse.dds"), sk_d)
    write_dds_rgba8_image(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_normal.dds"), sk_n, is_normal=True)
    write_dds_rgba8_image(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_properties.dds"), sk_p)

    # 2. Weapons atlas (1024x512: left = Banded Iron Shield, right = Ancient Nord Sword)
    sh_d_raw = load_skyrim_dds(loader, r"textures\armor\iron\shield.dds", (512, 512))
    sh_n_raw = load_skyrim_dds(loader, r"textures\armor\iron\shield_n.dds", (512, 512))
    sh_m_raw = load_skyrim_dds(loader, r"textures\armor\iron\shield_em.dds", (512, 512))
    sw_d_raw = load_skyrim_dds(loader, r"textures\weapons\draugr\draugrsword.dds", (512, 512))
    sw_n_raw = load_skyrim_dds(loader, r"textures\weapons\draugr\draugrsword_n.dds", (512, 512))
    sw_m_raw = load_skyrim_dds(loader, r"textures\weapons\draugr\draugrsword_m.dds", (512, 512))

    w_diff = Image.new("RGBA", (1024, 512))
    w_diff.paste(lift_diffuse(sh_d_raw, gain=1.32, gamma=0.88), (0, 0))
    w_diff.paste(lift_diffuse(sw_d_raw, gain=1.32, gamma=0.88), (512, 0))

    w_norm = Image.new("RGBA", (1024, 512))
    w_norm.paste(skyrim_normal_to_ck3_rrxg(sh_n_raw), (0, 0))
    w_norm.paste(skyrim_normal_to_ck3_rrxg(sw_n_raw), (512, 0))

    w_prop = Image.new("RGBA", (1024, 512))
    w_prop.paste(build_ck3_properties(sh_d_raw, sh_n_raw, sh_m_raw, mode="shield"), (0, 0))
    w_prop.paste(build_ck3_properties(sw_d_raw, sw_n_raw, sw_m_raw, mode="sword"), (512, 0))

    write_dds_rgba8_image(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_weapons_diffuse.dds"), w_diff)
    write_dds_rgba8_image(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_weapons_normal.dds"), w_norm, is_normal=True)
    write_dds_rgba8_image(os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_weapons_properties.dds"), w_prop)


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="Import local Skyrim skeleton, Banded Iron Shield & Ancient Nord Sword into CK3 1.19."
    )
    parser.add_argument(
        "--skyrim-data",
        default=os.environ.get("SKYRIM_DATA_DIR", r"M:\SteamLibrary\steamapps\common\Skyrim\Data"),
        help="Path to local Skyrim Data/ directory (containing Skyrim - Meshes.bsa & Skyrim - Textures.bsa).",
    )
    parser.add_argument(
        "--jaw-open-deg",
        type=float,
        default=32.0,
        help="Degrees to rotate the skeleton jaw open for the roaring meme pose (default: 32.0).",
    )
    args = parser.parse_args()

    if not os.path.isdir(args.skyrim_data):
        print(f"ERROR: Skyrim Data directory not found: {args.skyrim_data}", file=sys.stderr)
        sys.exit(1)

    with open(SKEL_JSON_PATH, "r", encoding="utf-8") as f:
        ck3_skeleton = json.load(f)

    os.makedirs(OUT_GFX_DIR, exist_ok=True)
    loader = SkyrimDataLoader(args.skyrim_data)

    print(f"[SKYRIM] Reading local Skyrim assets from: {args.skyrim_data}")
    skel_data = convert_skyrim_skeleton(loader, ck3_skeleton, jaw_open_deg=args.jaw_open_deg)
    shield_data = convert_skyrim_shield(loader)
    sword_data = convert_skyrim_sword(loader)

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
        skeleton=ck3_skeleton,
        include_collision=True,
    )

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

    export_pdx_mesh(
        os.path.join(OUT_GFX_DIR, "fcl_siege_skeleton_weapon.mesh"),
        shape_name="fcl_siege_skeleton_weaponShape",
        mdata=sword_data,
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

    convert_textures(loader)
    print("\n[DONE] Local Skyrim skeleton, Banded Iron Shield, and Ancient Nord Sword installed into gfx/!")
    print("       NOTE: Keep these Skyrim-derived binaries strictly local (do NOT commit or redistribute).")


if __name__ == "__main__":
    main()
