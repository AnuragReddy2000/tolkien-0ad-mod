"""Parse a 0 A.D. .pmd (cached mesh); report bounds; optionally scale vertices.

Layout (from CModelDef::Load / FileHeader):
  header: magic(4) version(u32) payloadSize(u32)
  numVerts(u32) [numUVs(u32) if version>=4]
  verts: numVerts * (coords 12 + norm 12 + uv 8*numUVs + SVertexBlend 20)
  numFaces(u32) faces * 6 (u16[3])
  numBones(u32) bones * 28 (quaternion 16 + translation 12)
  if version>=2: numPropPoints(u32) each: name(u32 len + bytes) pos 12 rot 16 boneIndex u8
"""
import struct
import sys

BLEND = 20
FACE = 6
BONE = 28


def parse(data):
    off = 0
    magic = data[off:off + 4]; off += 4
    assert magic == b"PSMD", magic
    version, = struct.unpack_from("<I", data, off); off += 4
    payload, = struct.unpack_from("<I", data, off); off += 4
    assert len(data) == 12 + payload
    num_verts, = struct.unpack_from("<I", data, off); off += 4
    num_uvs = 1
    if version >= 4:
        num_uvs, = struct.unpack_from("<I", data, off); off += 4
    vsize = 24 + 8 * num_uvs + BLEND
    verts_off = off
    off += num_verts * vsize
    num_faces, = struct.unpack_from("<I", data, off); off += 4
    faces_off = off
    off += num_faces * FACE
    num_bones, = struct.unpack_from("<I", data, off); off += 4
    bones_off = off
    off += num_bones * BONE
    prop_points = []
    if version >= 2:
        num_pp, = struct.unpack_from("<I", data, off); off += 4
        for _ in range(num_pp):
            slen, = struct.unpack_from("<I", data, off); off += 4
            name = data[off:off + slen].decode(); off += slen
            pos = struct.unpack_from("<3f", data, off); off += 12
            rot = struct.unpack_from("<4f", data, off); off += 16
            bone = data[off]; off += 1
            prop_points.append((name, pos, rot, bone))
    assert off == len(data), (off, len(data))
    return dict(version=version, num_verts=num_verts, num_uvs=num_uvs,
                verts_off=verts_off, vsize=vsize, num_faces=num_faces,
                num_bones=num_bones, prop_points=prop_points)


def scale(data, factor):
    info = parse(data)
    out = bytearray(data)
    for i in range(info["num_verts"]):
        o = info["verts_off"] + i * info["vsize"]
        x, y, z = struct.unpack_from("<3f", out, o)
        struct.pack_into("<3f", out, o, x * factor, y * factor, z * factor)
    return bytes(out), info


if __name__ == "__main__":
    src, dst, factor = sys.argv[1], sys.argv[2], float(sys.argv[3])
    data = open(src, "rb").read()
    out, info = scale(data, factor)
    open(dst, "wb").write(out)
    xs, ys, zs = [], [], []
    for i in range(info["num_verts"]):
        x, y, z = struct.unpack_from("<3f", out, info["verts_off"] + i * info["vsize"])
        xs.append(x); ys.append(y); zs.append(z)
    print("scaled x%.2f -> %s" % (factor, dst))
    print("verts %d faces %d bones %d" % (info["num_verts"], info["num_faces"], info["num_bones"]))
    print("X %.2f..%.2f Y %.2f..%.2f Z %.2f..%.2f" % (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
    for name, pos, rot, bone in info["prop_points"]:
        print("prop", name, tuple(round(v, 3) for v in pos), "bone", bone)