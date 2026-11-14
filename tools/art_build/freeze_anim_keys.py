"""Freeze every keyframe of a matrix-keyframed Collada animation to the first key.

Used to derive the Crebain Swarm's straight-flight carrier loop from the
circling idle: the flock holds its formation snapshot while the unit moves
(each crow is a full prop actor and still flaps on its own) instead of
wheeling in circles. Rotation and translation both collapse to the first
key, so no banking or orbiting survives. Time/interpolation structure is
left untouched; only OUTPUT sampler arrays are rewritten.

Usage:
  py tools/art_build/freeze_anim_keys.py <src.dae> <dst.dae>
"""

import sys
import xml.etree.ElementTree as ET


def main(src, dst):
    ET.register_namespace("", "http://www.collada.org/2005/11/COLLADASchema")
    tree = ET.parse(src)
    root = tree.getroot()

    def strip(tag):
        return tag.split("}")[-1]

    # Sampler id -> OUTPUT source id.
    samp_out = {}
    for el in root.iter():
        if strip(el.tag) == "sampler":
            for inp in el:
                if strip(inp.tag) == "input" and inp.get("semantic") == "OUTPUT":
                    samp_out[el.get("id")] = inp.get("source").lstrip("#")

    # Source id -> float_array element.
    src_arr = {}
    for el in root.iter():
        if strip(el.tag) == "source":
            for fa in el:
                if strip(fa.tag) == "float_array":
                    src_arr[el.get("id")] = fa

    changed = 0
    for sid, src_id in sorted(samp_out.items()):
        fa = src_arr[src_id]
        vals = list(map(float, fa.text.split()))
        if len(vals) % 16 != 0:
            raise SystemExit("non-matrix OUTPUT array: %s (%d floats)"
                             % (src_id, len(vals)))
        first = vals[:16]
        frozen = []
        for _ in range(len(vals) // 16):
            frozen.extend(first)
        if frozen != vals:
            fa.text = " ".join(repr(v) for v in frozen)
            changed += 1

    with open(dst, "wb") as f:
        tree.write(f, encoding="utf-8", xml_declaration=True)
    print("froze %d sampler outputs -> %s" % (changed, dst))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])