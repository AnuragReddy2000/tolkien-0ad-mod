"""
Moria female civilian (Blender 3.0 headless) - the stout transform applied
to a stock FEMALE citizen body, mirroring the male Moria worker.

Source: stock skeletal/new/f_dress.dae (the long-dress female citizen
body used by most vanilla civs), chosen by user review of the preview
sheet (previews/moria_female_review.png) over a stout f_tunic_short
variant, which is not shipped. f_dress shares the exact Biped armature
of the male bodies (102 bones, head bone z=3.773), so the SAME
connected-safe transform from build_moria_stout / build_erebor_poc
applies verbatim: SX=1.16, SY=1.16, SZ=0.82, recentered, feet to Z=0,
bone names unchanged.

Heads: the Spartan actor's vanilla female head props
(dudette a/b/c/e - hair, no beard; Tolkien's dwarf-women are beardless).
No erebor beard is attached. Animations: the vanilla female set
(female_base_walk, female_carry_*, female_gather_*, female_build,
female_death, attack_melee_female) exactly as in the Spartan actor.

Textures: the Spartan dress skin (skeletal/spart/female_03.png, paired
with f_dress by the Spartan actor itself) recolored with the Moria
leather recipe from build_moria_stout.gen_textures (skin pixels stay
warm/dark, cloth goes charcoal) so the f_dress UV zoning is kept.

USAGE:
  blender --background --python tools\\art_build\\build_moria_female.py [-- bodies|textures|actor]

ZEROAD_REFERENCE_ART may point at a flattened ref dir
(meshes_skeletal_new_f_dress.dae, skeletal_spart_female_03.png),
a public mod root (art/meshes/...), or its art/ dir; all layouts resolve.

Outputs (all NEW files, nothing existing is modified):
  art/meshes/skeletal/tolkien/
    moria_dwarf_female_stout_dress.dae (+ CREDITS)
  art/textures/skins/skeletal/tolkien/
    moria_female_dress_01.png (+ moria_female_CREDITS.txt)
  art/actors/units/moria/support_female_worker.xml

Wiring: simulation template units/moria/support_female_worker.xml uses
this actor; it is trained alongside support_worker at the Civil Centre.
"""
import bpy
import os
import runpy
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, "..", "..", "tolkien"))
REF = os.environ.get("ZEROAD_REFERENCE_ART")
if not REF:
    raise RuntimeError("Set ZEROAD_REFERENCE_ART to the extracted 0 A.D. public art directory "
                       "(flattened ref dir, public mod root, or its art/ dir)")

SX, SY, SZ = 1.16, 1.16, 0.82  # same stout factors as build_moria_stout

# (stock ref file under skeletal/new/, mod output mesh name)
# dress only - the approved look (see docstring); the stout tunic
# variant from the review sheet is deliberately not shipped.
BODIES = [
    ("f_dress.dae", "moria_dwarf_female_stout_dress.dae"),
]

SKEL_OUT = os.path.join(MOD, "art", "meshes", "skeletal", "tolkien")
TEX_OUT = os.path.join(MOD, "art", "textures", "skins", "skeletal", "tolkien")
ACTOR_OUT = os.path.join(MOD, "art", "actors", "units", "moria",
                         "support_female_worker.xml")

# vanilla female head props, exactly the Spartan female_citizen head group
HEADS = [
    "props/units/heads/new/head_female_dudette_a.xml",
    "props/units/heads/new/head_female_dudette_b.xml",
    "props/units/heads/new/head_female_dudette_c.xml",
    "props/units/heads/new/head_female_e.xml",
]


def log(*a):
    print("[moria-female]", *a)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def find_ref(flat_name, nested_from_art):
    """Resolve a stock asset under any ZEROAD_REFERENCE_ART layout."""
    cands = [
        os.path.join(REF, flat_name),
        os.path.join(REF, "art", nested_from_art),
        os.path.join(REF, nested_from_art),
    ]
    for c in cands:
        if os.path.isfile(c):
            return c
    raise SystemExit("stock asset not found; searched:\n  " + "\n  ".join(cands))


def flat_body(stock_file):
    return "meshes_skeletal_new_" + stock_file


# ---------------------------------------------------------------- bodies

def bake_body(stock_file, out_name):
    src = find_ref(flat_body(stock_file),
                   os.path.join("meshes", "skeletal", "new", stock_file))
    clear()
    before = set(bpy.data.objects)
    bpy.ops.wm.collada_import(filepath=src)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    arms = [o for o in new if o.type == "ARMATURE"]
    mesh = max(meshes, key=lambda o: len(o.data.vertices)) if meshes else None
    arm = max(arms, key=lambda o: len(o.data.bones)) if arms else None
    for o in list(new):
        if o is not mesh and o is not arm:
            bpy.data.objects.remove(o, do_unlink=True)
    if mesh is None or arm is None or not len(arm.data.bones):
        raise SystemExit(f"bad import for {stock_file}")
    log(f"stock {stock_file}: verts={len(mesh.data.vertices)} "
        f"bones={len(arm.data.bones)} height={mesh.dimensions.z:.2f}")
    hb0 = arm.data.bones.get("head")
    hm0 = arm.data.bones.get("helmet")
    if hb0 is None or abs(hb0.head_local[2] - 3.773) > 0.15:
        raise SystemExit("stock armature unexpected - aborting loudly")
    # stock gaps, scaled by SZ below (female stock gap is 0.088 -> 0.072;
    # the male bodies validate against 0.064, same transform, same check)
    stock_top = max(v.co.z for v in mesh.data.vertices)
    stock_gap_head = stock_top - hb0.head_local[2]
    stock_gap_helm = hb0.head_local[2] - hm0.head_local[2]

    for v in mesh.data.vertices:
        x, y, z = v.co
        v.co = (x * SX, y * SY, z * SZ)
    xs = [v.co.x for v in mesh.data.vertices]
    ys = [v.co.y for v in mesh.data.vertices]
    zs = [v.co.z for v in mesh.data.vertices]
    dx = -((max(xs) + min(xs)) / 2)
    dy = -((max(ys) + min(ys)) / 2)
    dz = -min(zs)

    def T(p):
        return (p[0] * SX + dx, p[1] * SY + dy, p[2] * SZ + dz)

    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for b in arm.data.edit_bones:
        b.tail = T(b.tail)
        if not b.use_connect:
            b.head = T(b.head)
    bpy.ops.object.mode_set(mode="OBJECT")
    for v in mesh.data.vertices:
        v.co = (v.co[0] + dx, v.co[1] + dy, v.co[2] + dz)

    zs = [v.co.z for v in mesh.data.vertices]
    mesh_top = max(zs)
    hb = arm.data.bones.get("head")
    hm = arm.data.bones.get("helmet")
    d_head = mesh_top - hb.head_local[2]
    d_helm = hb.head_local[2] - hm.head_local[2]
    want_head, want_helm = stock_gap_head * SZ, stock_gap_helm * SZ
    log(f"validate {out_name}: mesh_top={mesh_top:.3f} "
        f"gaps {d_head:.3f}/{d_helm:.3f} (want ~{want_head:.3f}/~{want_helm:.3f})")
    if abs(d_head - want_head) > 0.02 or abs(d_helm - want_helm) > 0.02:
        raise SystemExit(f"VALIDATION FAILED for {out_name} - aborting")

    os.makedirs(SKEL_OUT, exist_ok=True)
    out = os.path.join(SKEL_OUT, out_name)
    bpy.ops.object.select_all(action="DESELECT")
    mesh.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.wm.collada_export(filepath=out, selected=True,
                              include_animations=False)
    log("EXPORTED", out)
    with open(os.path.join(SKEL_OUT,
                           out_name.replace(".dae", "_CREDITS.txt")),
              "w", encoding="utf-8") as f:
        f.write("B+C body: derived from 0 A.D. public stock mesh "
                f"skeletal/new/{stock_file} (female citizen dress body; "
                "CC BY-SA 3.0, Wildfire Games - see ASSET-CREDITS.md).\n"
                f"Baked stout scale X*{SX} Y*{SY} Z*{SZ} (same transform as "
                "moria_dwarf_stout_tunic.dae); bone names unchanged so all "
                "stock female biped/* animation variants keep working.\n")


# --------------------------------------------------------------- textures

def gen_textures():
    base = runpy.run_path(os.path.join(HERE, "build_doriath.py"))

    def recolor(src, hue, value, output, seed):
        image = bpy.data.images.load(src)
        source = base["img_to_np"](image)
        sh, ss, sv = base["rgb2hsv"](source[..., :3])
        skin = (sh > 0.02) & (sh < 0.13) & (ss > 0.18) & (sv > 0.25)
        nh = np.where(skin, 0.075, hue)
        ns = np.where(skin, np.clip(ss * 0.42, 0.04, 0.22), ss * 0.18)
        nv = np.where(skin, 0.24 + sv * 0.27, sv * value + 0.02)
        result = base["hsv2rgb"](nh, ns, nv)
        result += (base["mottle"](result.shape[:2], seed, 32, 0.04)
                   - 0.02)[..., None]
        base["save_np"](result, output)

    os.makedirs(TEX_OUT, exist_ok=True)
    # (stock spart skin, hue, value-multiplier, output, seed) - recipes and
    # seeds follow build_moria_stout.gen_textures (73 = cloth, 72 = leather)
    jobs = [
        ("female_03.png", 0.05, 0.26, "moria_female_dress_01.png", 84),
    ]
    for stock_png, hue, value, out_png, seed in jobs:
        src = find_ref("skeletal_spart_" + stock_png,
                       os.path.join("textures", "skins", "skeletal",
                                    "spart", stock_png))
        recolor(src, hue, value, os.path.join(TEX_OUT, out_png), seed)
    with open(os.path.join(TEX_OUT, "moria_female_CREDITS.txt"), "w",
              encoding="utf-8") as f:
        f.write("Moria female-civilian skin is a recolored derivative of "
                "0 A.D. public Spartan female texture "
                "(skeletal/spart/female_03.png), using the same skin/cloth "
                "HSV recipe as moria_cloth_01.png / moria_leather_01.png.\n"
                "Source art Copyright (C) 2009 Wildfire Games; CC BY-SA 3.0:\n"
                "https://creativecommons.org/licenses/by-sa/3.0/\n"
                "Generated outputs: moria_female_dress_01.png.\n")
    log("textures done")


# ------------------------------------------------------------------ actor

def write_actor():
    head_variants = "\n".join(
        f'    <variant frequency="1" name="Head{i + 1}">\n'
        f'      <props><prop actor="{h}" attachpoint="head"/></props>\n'
        f'    </variant>'
        for i, h in enumerate(HEADS))
    body_variants = """    <variant frequency="1" name="Dress-01">
      <mesh>skeletal/tolkien/moria_dwarf_female_stout_dress.dae</mesh>
      <textures>
        <texture file="skeletal/tolkien/moria_female_dress_01.png" name="baseTex"/>
        <texture file="default_norm.png" name="normTex"/>
        <texture file="null_black.dds" name="specTex"/>
      </textures>
    </variant>"""
    walk = ["female_base_walk"] + \
           ["female_carry_" + r for r in ("food", "meat", "wood", "stone", "metal")] + \
           ["approach_" + r for r in ("tree", "grain", "fruit", "meat", "rock",
                                      "ore", "ruins", "praise")]
    idle = ["attack_melee_female", "attack_slaughter", "female_death"] + \
           ["female_gather_" + r for r in ("tree", "grain", "fruit", "meat",
                                           "rock", "ore", "ruins")] + \
           ["gather_praise", "female_build", "female_build_farm"]

    def group(names, idle_marker=False):
        lines = ['  <group>']
        if idle_marker:
            lines.append('    <variant frequency="1" name="Idle"/>')
        lines += [f'    <variant file="biped/{n}.xml"/>' for n in names]
        lines.append('  </group>')
        return "\n".join(lines)

    body = ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<actor version="1">\n'
            '  <castshadow/>\n'
            '  <group>\n'
            f'{head_variants}\n'
            '  </group>\n'
            '  <group>\n'
            f'{body_variants}\n'
            '  </group>\n'
            f'{group(walk)}\n'
            f'{group(idle, idle_marker=True)}\n'
            '  <material>player_trans_norm_spec.xml</material>\n'
            '</actor>\n')
    os.makedirs(os.path.dirname(ACTOR_OUT), exist_ok=True)
    with open(ACTOR_OUT, "w", encoding="utf-8") as f:
        f.write(body)
    log("wrote actor units/moria/support_female_worker.xml")


def validate_refs():
    """Every mod-side reference of the actor must exist on disk."""
    need = [os.path.join(SKEL_OUT, o) for _s, o in BODIES] + \
           [os.path.join(TEX_OUT, t) for t in (
               "moria_female_dress_01.png",)]
    missing = [p for p in need if not os.path.isfile(p)]
    # vanilla head prop actors must resolve in the reference art
    for h in HEADS:
        find_ref(os.path.basename(h), os.path.join("actors", h))
    if missing:
        raise SystemExit("MISSING OUTPUTS:\n  " + "\n  ".join(missing))
    log("reference check OK (%d mod-side files, %d vanilla head actors)"
        % (len(need), len(HEADS)))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    phase = args[0] if args else "all"
    if phase in ("all", "bodies"):
        for stock, out in BODIES:
            bake_body(stock, out)
    if phase in ("all", "textures"):
        gen_textures()
    if phase in ("all", "actor"):
        write_actor()
        validate_refs()
    log("MORIA FEMALE BUILD DONE (%s)" % phase)


if __name__ == "__main__":
    main()
