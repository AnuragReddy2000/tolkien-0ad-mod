"""Moria female civilian preview (Blender 3.0 headless): front + 3/4.

Columns: stock Spartan female (reference) | stout dress female with
dudette_a head | stout dress female with head_female_e head (the
approved review look) | male Moria worker (scale/beard comparison).

ZEROAD_REFERENCE_ART may be a flattened ref dir or a public mod root.
Head props are placed on the armature's head bone with the stock 8-degree
lean (same placement as render_moria.py); vanilla dudette heads import at
0.01 object scale in Blender, reset to (1,1,1) per docs/art-unit-template
section 3 (local coords are already game units). Preview face textures use
.png faces only (a/e -> maur_fem_b, b/c -> hele_fem_c); in-game the actor's
own head prop actors carry their vanilla textures.
"""
import bpy
import math
import os
import runpy
from mathutils import Euler

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, "..", "..", "tolkien"))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "previews"))
REF = os.environ.get("ZEROAD_REFERENCE_ART")
if not REF:
    raise RuntimeError("Set ZEROAD_REFERENCE_ART to the extracted 0 A.D. public art directory")
LEAN = Euler((math.radians(8), 0, 0), "XYZ")


def find_ref(flat_name, nested_from_art):
    for c in (os.path.join(REF, flat_name),
              os.path.join(REF, "art", nested_from_art),
              os.path.join(REF, nested_from_art)):
        if os.path.isfile(c):
            return c
    raise SystemExit("stock asset not found: %s (under %s)" % (flat_name, REF))


def main():
    base = runpy.run_path(os.path.join(HERE, "render_doriath.py"))
    base["MOD"] = MOD
    base["OUT"] = OUT
    base["clear"]()

    skel = os.path.join(MOD, "art", "meshes", "skeletal", "tolkien")
    texd = os.path.join(MOD, "art", "textures", "skins", "skeletal", "tolkien")
    props_mesh = os.path.join(MOD, "art", "meshes", "props", "new")
    head_tex = os.path.join(MOD, "art", "textures", "skins", "props", "head")

    def ref_mesh(name):
        return find_ref("meshes_props_new_" + name,
                        os.path.join("meshes", "props", "new", name))

    def ref_head_tex(name):
        return find_ref("props_head_" + name,
                        os.path.join("textures", "skins", "props", "head", name))

    # (label, body dae, body tex, head dae, head tex, beard?)
    UNITS = [
        ("stock_spartan_female",
         find_ref("meshes_skeletal_new_f_tunic_short.dae",
                  os.path.join("meshes", "skeletal", "new", "f_tunic_short.dae")),
         find_ref("skeletal_spart_tunic_female_01.png",
                  os.path.join("textures", "skins", "skeletal", "spart",
                               "tunic_female_01.png")),
         ref_mesh("dudette_head_a.dae"), ref_head_tex("maur_fem_b.png"), False),
        ("stout_dress_female_b",
         os.path.join(skel, "moria_dwarf_female_stout_dress.dae"),
         os.path.join(texd, "moria_female_dress_01.png"),
         ref_mesh("dudette_head_a.dae"), ref_head_tex("maur_fem_b.png"), False),
        ("stout_dress_female",
         os.path.join(skel, "moria_dwarf_female_stout_dress.dae"),
         os.path.join(texd, "moria_female_dress_01.png"),
         ref_mesh("head_female_e.dae"), ref_head_tex("maur_fem_b.png"), False),
        ("male_worker",
         os.path.join(skel, "moria_dwarf_stout_tunic.dae"),
         os.path.join(texd, "moria_cloth_01.png"),
         os.path.join(props_mesh, "erebor_head.dae"),
         os.path.join(head_tex, "erebor_face_a.png"), True),
    ]

    def place_unit(unit, x):
        _label, body_dae, body_tex, head_dae, face_tex, beard = unit
        before = set(bpy.data.objects)
        bpy.ops.wm.collada_import(filepath=body_dae)
        new = [o for o in bpy.data.objects if o not in before]
        mesh = max((o for o in new if o.type == "MESH"),
                   key=lambda o: len(o.data.vertices))
        darms = [o for o in new if o.type == "ARMATURE"]
        arm = max(darms, key=lambda o: len(o.data.bones)) if darms else None
        base["set_tex"](mesh, body_tex)
        hb = arm.data.bones.get("head") if arm else None
        if arm:
            arm.location.x = x  # move ONLY the armature; mesh follows
        before = set(bpy.data.objects)
        bpy.ops.wm.collada_import(filepath=head_dae)
        head = next(o for o in bpy.data.objects
                    if o not in before and o.type == "MESH")
        head.scale = (1.0, 1.0, 1.0)  # importer artifact; local == game units
        base["set_tex"](head, face_tex)
        if hb is not None:
            head.location = (x + hb.head_local[0], hb.head_local[1],
                             hb.head_local[2])
            head.rotation_euler = LEAN
        if beard and hb is not None:
            bb = set(bpy.data.objects)
            bpy.ops.wm.collada_import(
                filepath=os.path.join(props_mesh, "erebor_beard.dae"))
            bd = next(o for o in bpy.data.objects
                      if o not in bb and o.type == "MESH")
            base["set_tex"](bd, face_tex)
            bd.location = (head.location[0], head.location[1],
                           head.location[2])
            bd.rotation_euler = LEAN
        print("[moria-female-render] placed %s at x=%.1f head_z=%.3f"
              % (_label, x, hb.head_local[2] if hb else -1))

    for i, unit in enumerate(UNITS):
        place_unit(unit, i * 3.2)

    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    base["link"](cam)
    bpy.context.scene.camera = cam
    base["place"](cam, (4.8, -25, 4.6), rot=(87, 0, 0))
    cam_data.lens = 45
    sun_d = bpy.data.lights.new("sun", "SUN")
    sun_d.energy = 3.0
    sun = bpy.data.objects.new("sun", sun_d)
    base["link"](sun)
    base["place"](sun, (4.8, 0, 10), rot=(50, 0, 30))
    bpy.ops.mesh.primitive_plane_add(size=80, location=(4.8, 0, 0))
    gnd = bpy.context.active_object
    gm = bpy.data.materials.new("gnd")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs[
        "Base Color"].default_value = (0.05, 0.05, 0.05, 1)
    gnd.data.materials.append(gm)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "FLAT"
    sc.display.shading.color_type = "TEXTURE"
    sc.display.shading.show_cavity = True
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 720
    sc.render.filepath = os.path.join(OUT, "moria_female_front.png")
    bpy.ops.render.render(write_still=True)
    # close front review shot for user approval (look-iteration gate)
    base["place"](cam, (4.8, -17.0, 2.0), rot=(90, 0, 0))
    cam_data.lens = 50
    sc.render.filepath = os.path.join(OUT, "moria_female_review.png")
    bpy.ops.render.render(write_still=True)
    cam_data.lens = 45
    base["place"](cam, (14.8, -25, 7.0), rot=(82, 0, 32))
    cam_data.lens = 36
    sc.render.filepath = os.path.join(OUT, "moria_female_34.png")
    bpy.ops.render.render(write_still=True)

    # pixel check: non-background pixels per unit column (head/body present)
    import numpy as np
    for fname in ("moria_female_front.png", "moria_female_review.png",
                  "moria_female_34.png"):
        p = os.path.join(OUT, fname)
        img = bpy.data.images.load(p)
        w, h = img.size
        arr = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(arr)
        arr = arr.reshape(h, w, 4)
        fg = (arr[..., 0] > 0.09) | (arr[..., 1] > 0.09) | (arr[..., 2] > 0.09)
        print("VERIFY", fname, "size", (w, h))
        for i, unit in enumerate(UNITS):
            x0 = int((i * 3.2 / 12.8) * w)
            band = slice(max(0, x0 - 40), min(w, x0 + 260))
            print("  ", unit[0], "fg_px:", int(fg[:, band].sum()))
    print("MORIA FEMALE RENDERS DONE")


if __name__ == "__main__":
    main()
