"""modeles/camion.glb (sortie brute de TRELLIS) -> modeles/camion-film.glb : vitres sombres, moyeux coupés, textures allégées."""
import io, json, struct
import numpy as np
from PIL import Image

d = open("modeles/camion.glb", "rb").read()
n = struct.unpack("<I", d[12:16])[0]
j, b = json.loads(d[20:20 + n]), d[28 + n:]


def vue(i):
    v = j["bufferViews"][i]
    o = v.get("byteOffset", 0)
    return b[o:o + v["byteLength"]]


def lire(i):
    a = j["accessors"][i]
    c = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a["type"]]
    t = {5126: "<f4", 5125: "<u4"}[a["componentType"]]
    return np.frombuffer(vue(a["bufferView"]), t, a["count"] * c, a.get("byteOffset", 0)).reshape(-1, c)


prim = j["meshes"][0]["primitives"][0]
pos, uv, nor = (lire(prim["attributes"][k]) for k in ("POSITION", "TEXCOORD_0", "NORMAL"))
tri = lire(prim["indices"]).reshape(-1, 3)
moyeu = np.zeros(len(pos), bool)
for z, y in ((-0.281, -0.262), (0.272, -0.290)):
    moyeu |= (abs(pos[:, 0]) > 0.183) & (np.hypot(pos[:, 2] - z, pos[:, 1] - y) < 0.075)
garde = ~moyeu[tri].all(1)
print("triangles", len(tri), "->", garde.sum())
tri = tri[garde]

image = lambda k: Image.open(io.BytesIO(vue(j["images"][k]["bufferView"])))
base = np.array(image(0).convert("RGBA")).astype("f4")
verre = np.clip((255 - base[..., 3:]) / 110, 0, 1)
couleur = base[..., :3] * (1 - verre) + np.array([24, 27, 29]) * verre
mr = np.array(image(1).convert("RGB")).astype("f4")
mr = mr * (1 - verre) + np.array([0, 22, 0]) * verre  # vert = rugosité, bleu = métal


def jpeg(a, cote):
    f = io.BytesIO()
    Image.fromarray(a.round().astype("u1")).resize((cote, cote), Image.LANCZOS).save(f, "JPEG", quality=93, subsampling=0)
    return f.getvalue()


morceaux = [pos.tobytes(), uv.tobytes(), nor.tobytes(), tri.astype("<u4").tobytes(), jpeg(couleur, 4096), jpeg(mr, 2048)]
vues, corps = [], b""
for m in morceaux:
    vues.append({"buffer": 0, "byteOffset": len(corps), "byteLength": len(m)})
    corps += m + b"\0" * (-len(m) % 4)
acc = lambda v, c, t, x=5126, **k: {"bufferView": v, "componentType": x, "count": c, "type": t, **k}
doc = {
    "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": "camion", "mesh": 0}],
    "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "TEXCOORD_0": 1, "NORMAL": 2}, "indices": 3, "material": 0}]}],
    "accessors": [acc(0, len(pos), "VEC3", min=pos.min(0).tolist(), max=pos.max(0).tolist()), acc(1, len(uv), "VEC2"),
                  acc(2, len(nor), "VEC3"), acc(3, tri.size, "SCALAR", 5125)],
    "materials": [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicRoughnessTexture": {"index": 1}}}],
    "textures": [{"source": 0}, {"source": 1}], "images": [{"bufferView": 4, "mimeType": "image/jpeg"}, {"bufferView": 5, "mimeType": "image/jpeg"}],
    "bufferViews": vues, "buffers": [{"byteLength": len(corps)}]}
t = json.dumps(doc).encode()
t += b" " * (-len(t) % 4)
with open("modeles/camion-film.glb", "wb") as f:
    f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(corps)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(corps), b"BIN\0") + corps)
for s in (1, -1):
    m = (s * pos[:, 0] > 0.15) & (abs(pos[:, 1] - 0.03) < 0.09) & (abs(pos[:, 2] + 0.26) < 0.1)
    print("flanc", s, np.percentile(abs(pos[m, 0]), [5, 50, 95, 99, 100]).round(3))
