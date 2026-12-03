"""Make Riruru's embroidered formal outfit on her existing VRM rig."""
from collections import defaultdict
import io
import json
from pathlib import Path
import struct

import av
import numpy as np

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "client" / "models"


def build():
    source = (MODELS / "riruru-original-wine.vrm").read_bytes()
    json_size = struct.unpack_from("<I", source, 12)[0]
    model = json.loads(source[20:20 + json_size])
    binary = bytearray(source[28 + json_size:20 + json_size + 8 + struct.unpack_from("<I", source, 20 + json_size)[0]])
    vrm = model["extensions"]["VRMC_vrm"]
    bones = {name: bone["node"] for name, bone in vrm["humanoid"]["humanBones"].items()}
    parents = {child: i for i, node in enumerate(model["nodes"]) for child in node.get("children", [])}
    scene = model["scenes"][model.get("scene", 0)]["nodes"]
    scene[:] = [i for i in scene if model["nodes"][i].get("mesh", -1) < 3]
    for node in model["nodes"]:
        if "children" in node:
            node["children"] = [i for i in node["children"] if model["nodes"][i].get("mesh", -1) < 3]

    def block(data, target=None):
        binary.extend(bytes(-len(binary) % 4))
        view = {"buffer": 0, "byteOffset": len(binary), "byteLength": len(data)}
        if target:
            view["target"] = target
        binary.extend(data)
        model["bufferViews"].append(view)
        return len(model["bufferViews"]) - 1

    def accessor(values, shape, dtype="<f4", index=False):
        data = np.ascontiguousarray(values, dtype=dtype)
        assert np.isfinite(data).all()
        entry = {"type": shape, "count": len(data), "componentType": 5126 if dtype == "<f4" else 5123,
                 "bufferView": block(data.tobytes(), 34963 if index else 34962),
                 "min": data.min(0).reshape(-1).tolist(), "max": data.max(0).reshape(-1).tolist()}
        model["accessors"].append(entry)
        return len(model["accessors"]) - 1

    def read(i):
        entry = model["accessors"][i]
        view = model["bufferViews"][entry["bufferView"]]
        dtype = np.dtype({5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[entry["componentType"]])
        cols = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[entry["type"]]
        return np.ndarray((entry["count"], cols), dtype, buffer=binary,
                          offset=view.get("byteOffset", 0) + entry.get("byteOffset", 0),
                          strides=(view.get("byteStride", cols*dtype.itemsize), dtype.itemsize)).copy()

    def png(pixels):
        encoder = av.CodecContext.create("png", "w")
        encoder.height, encoder.width = pixels.shape[:2]
        encoder.pix_fmt = "rgba"
        frame = av.VideoFrame.from_ndarray(pixels, format="rgba")
        return b"".join(bytes(packet) for packet in encoder.encode(frame) + encoder.encode(None))

    def recolor(name, colors):
        image = next(i for i in model["images"] if i["name"] == name)
        view = model["bufferViews"][image["bufferView"]]
        offset = view.get("byteOffset", 0)
        with av.open(io.BytesIO(binary[offset:offset+view["byteLength"]])) as stream:
            pixels = next(stream.decode(video=0)).to_ndarray(format="rgba")
        rgb = pixels[:, :, :3]
        lum = rgb.mean(2)
        levels = np.percentile(lum[pixels[:, :, 3] > 32], [2, 52, 98])
        for channel, stops in enumerate(zip(*colors)):
            rgb[:, :, channel] = np.interp(lum, levels, stops)
        image["bufferView"] = block(png(pixels))

    silver_hair = [(57, 58, 67), (170, 174, 183), (239, 237, 231)]
    for name in ["HairBack_00", "Hair_00", "FaceBrow_00"]:
        recolor(name, silver_hair)
    for i in (4, 12):
        model["materials"][i]["emissiveFactor"] = [.02, .023, .028]
        model["materials"][i].pop("emissiveTexture", None)
        toon = model["materials"][i]["extensions"]["VRMC_materials_mtoon"]
        toon["shadeColorFactor"] = [.72, .74, .82]
        toon["outlineWidthMode"] = "none"
    hair_node = next(node for node in model["nodes"] if node.get("mesh") == 2)
    strand = model["meshes"][2]["primitives"][0]["attributes"]
    hair = read(strand["POSITION"])
    below = np.clip((1.435 - hair[:, 1]) / .33, 0, 1)
    hair[:, 0] *= 1 - below * .25
    hair[:, 2] *= 1 - below * .26
    hair[:, 1] = np.where(hair[:, 1] < 1.435, 1.435 + (hair[:, 1] - 1.435)*.21, hair[:, 1])
    strand["POSITION"] = accessor(hair, "VEC3")
    head_joint = model["skins"][hair_node["skin"]]["joints"].index(bones["head"])
    strand["JOINTS_0"] = accessor(np.tile([head_joint, 0, 0, 0], (len(hair), 1)), "VEC4", "<u2")
    strand["WEIGHTS_0"] = accessor(np.tile([1, 0, 0, 0], (len(hair), 1)), "VEC4")

    def material(name, color, roughness, metallic=0):
        value = {"name": name, "doubleSided": True,
                 "pbrMetallicRoughness": {"baseColorFactor": [*color, 1],
                                         "metallicFactor": metallic, "roughnessFactor": roughness}}
        model["materials"].append(value)
        return len(model["materials"]) - 1

    velvet = material("Ink velvet", (.028, .020, .032), .82)
    cuff = material("Smoked plum weave", (.059, .035, .064), .65)
    silver = material("Pewter embroidery and trims", (.58, .63, .70), .41, .35)
    boot = material("Polished black leather", (.022, .021, .029), .28, .07)
    glove = material("Black satin gloves", (.028, .020, .030), .48)
    gem = material("Amethyst cabochon", (.31, .048, .37), .21, .23)
    skirt = material("Silver ginkgo embroidery", (1, 1, 1), .84)

    # The repeat is designed in UV space, with original leaf fans and beadwork.
    width, height = 1536, 512
    y, x = np.mgrid[:height, :width]
    u = x / width
    v = .35 + .65*y / height
    tile = (u * 14 % 1) - .5
    base = 22 + 4*np.cos(u*64*np.pi) ** 2
    cloth = np.zeros((height, width, 4), np.uint8)
    cloth[:, :, :3] = base[:, :, None] + np.array([0, -2, 3])
    cloth[:, :, 3] = 255

    def line(a, b, c, d, radius):
        dx, dy = c-a, d-b
        t = np.clip(((tile-a)*dx+(v-b)*dy)/(dx*dx+dy*dy), 0, 1)
        return np.hypot(tile-a-t*dx, v-b-t*dy) < radius

    border = (np.abs(v-.966)<.004) | (np.abs(v-.932)<.003)
    border |= np.abs(v - (.89 - .015*np.cos(tile*np.pi*2))) < .004
    for side in (-1, 1):
        for start, end in [((0,.884),(.31,.807)), ((.31,.807),(.33,.756)), ((.33,.756),(.16,.784)),
                           ((.16,.784),(.08,.732)), ((.08,.732),(0,.772)), ((.03,.859),(.26,.79)),
                           ((.08,.843),(.16,.784))]:
            border |= line(side*start[0], start[1], side*end[0], end[1], .007)
        border |= (np.abs(np.hypot((tile-side*.39)*1.15, (v-.865)*2)-.025)<.004)
    border |= np.hypot(tile, (v-.695)*2) < .022
    cloth[border, :3] = [222, 214, 229]
    model["images"].append({"name": "Ginkgo hem artwork", "mimeType": "image/png", "bufferView": block(png(cloth))})
    model["textures"].append({"source": len(model["images"]) - 1})
    model["materials"][skirt]["pbrMetallicRoughness"]["baseColorTexture"] = {"index": len(model["textures"]) - 1}

    # Preserve the exposed face, neck, and tattooed forearms; the rest sits beneath the outfit.
    original = model["meshes"][0]["primitives"]
    skin = original[0]
    skin_points = read(skin["attributes"]["POSITION"])
    skin_faces = read(skin["indices"]).reshape(-1, 3)
    center = skin_points[skin_faces].mean(1)
    hand = np.abs(center[:, 0]) > .515
    visible = ((center[:, 1] > 1.307) & (abs(center[:, 0]) < .12)) | (abs(center[:, 0]) > .313)
    visible |= (center[:, 1] > .63) & (center[:, 1] < .82)
    hands = dict(skin, material=glove, indices=accessor(skin_faces[hand].ravel(), "SCALAR", "<u2", True))
    skin["indices"] = accessor(skin_faces[visible & ~hand].ravel(), "SCALAR", "<u2", True)
    model["meshes"][0]["primitives"] = [skin, hands, original[2], original[3]]
    original[2]["material"] = boot

    parts = defaultdict(list)

    def grid(surface, rings, weights):
        points = np.array(rings)
        rows, columns, _ = points.shape
        indices = []
        for i in range(rows - 1):
            for j in range(columns - 1):
                k = i*columns+j
                indices.extend(((k, k+1, k+columns), (k+1, k+columns+1, k+columns)))
        uv = np.stack(np.meshgrid(np.linspace(0, 1, columns), np.linspace(0, 1, rows)), axis=-1)
        parts[surface].append((points.reshape(-1, 3), np.array(indices), uv.reshape(-1, 2),
                               [w for w in weights for _ in range(columns)]))

    def revolve(surface, levels, weights, flare=0, count=65):
        rings = []
        for y, x, z, rx, rz in levels:
            rings.append([[x+rx*(1+flare*np.cos(12*t))*np.sin(t), y+flare*.09*np.cos(12*t),
                           z+rz*(1+flare*np.cos(12*t))*np.cos(t)] for t in np.linspace(0, 2*np.pi, count)])
        grid(surface, rings, weights)

    def bind(name):
        primitives = []
        joints = model["skins"][0]["joints"]
        for surface, data in parts.items():
            points, faces, tex, weights = [], [], [], []
            for p, f, uv, w in data:
                faces.extend(f+len(points))
                points.extend(p)
                tex.extend(uv)
                weights.extend(w)
            p, f = np.array(points), np.array(faces)
            normals = np.zeros_like(p)
            cross = np.cross(p[f[:, 1]]-p[f[:, 0]], p[f[:, 2]]-p[f[:, 0]])
            valid = np.linalg.norm(cross, axis=1) > 1e-10
            f, cross = f[valid], cross[valid]
            for column in range(3):
                np.add.at(normals, f[:, column], cross)
            lengths = np.linalg.norm(normals, axis=1)
            normals[lengths < 1e-8] = [0, 1, 0]
            normals /= np.linalg.norm(normals, axis=1)[:, None]
            js, ws = [], []
            for weight in weights:
                mapping = {weight: 1} if isinstance(weight, str) else weight
                js.append(([joints.index(bones[k]) for k in mapping]+[0]*4)[:4])
                ws.append((list(mapping.values())+[0]*4)[:4])
            attrs = {"POSITION": accessor(p, "VEC3"), "NORMAL": accessor(normals, "VEC3"),
                     "TEXCOORD_0": accessor(tex, "VEC2"),
                     "JOINTS_0": accessor(js, "VEC4", "<u2"), "WEIGHTS_0": accessor(ws, "VEC4")}
            primitives.append({"attributes": attrs, "material": surface,
                               "indices": accessor(f.ravel(), "SCALAR", "<u2", True)})
        scene.append(len(model["nodes"]))
        model["nodes"].append({"name": name, "mesh": len(model["meshes"]), "skin": 0})
        model["meshes"].append({"name": name, "primitives": primitives})
        parts.clear()

    # Bodice, structured collar, embroidered bell skirt and mid-height satin sleeves.
    revolve(velvet, [(y,0,z,rx,rz) for y,z,rx,rz in [
        (.941,0,.138,.099),(.987,.005,.113,.086),(1.066,.005,.108,.092),
        (1.157,.004,.144,.126),(1.226,-.002,.154,.121),(1.28,-.02,.132,.102),
        (1.31,-.027,.064,.062),(1.333,-.028,.050,.049)]],
        ["hips","hips","spine","chest","upperChest","upperChest","upperChest","neck"])
    revolve(cuff, [(1.325,0,-.028,.051,.049),(1.35,0,-.028,.050,.046)], ["neck"]*2)
    # UV spacing near the hem gives the drawn embroidery a wide, visible band.
    revolve(skirt, [(y,0,-.007,rx,rz) for y,rx,rz in [
        (.983,.116,.092),(.936,.14,.104),(.88,.160,.114),(.831,.183,.133),
        (.786,.206,.145),(.762,.220,.151),(.744,.232,.159),(.730,.239,.163),
        (.719,.243,.166),(.708,.246,.167)]], ["hips"]*10, .033, 97)
    revolve(cuff, [(.720,0,-.007,.238,.163),(.695,0,-.007,.241,.165),(.688,0,-.007,.232,.161)],
            ["hips"]*3, .040, 97)
    revolve(cuff, [(.947,0,.001,.141,.107),(.970,0,.003,.125,.099)], ["hips"]*2)
    revolve(silver, [(.967,0,.003,.127,.100),(.971,0,.003,.125,.100)], ["hips"]*2)
    bind("Ginkgo evening dress")

    for sign, side in [(1, "left"), (-1, "right")]:
        upper, lower = side+"UpperArm", side+"LowerArm"
        angles = np.linspace(0, 2*np.pi, 49)
        for surface, data in [(velvet, [(.083,.040,.055),(.123,.070,.074),(.183,.079,.081),
                                       (.233,.069,.070),(.279,.054,.054),(.301,.039,.044)]),
                              (cuff, [(.294,.047,.048),(.311,.043,.045),(.332,.037,.041)])]:
            grid(surface, [[[sign*x, 1.274+ry*np.sin(t), -.027+rz*np.cos(t)] for t in angles]
                           for x,ry,rz in data], [upper]*len(data))
        grid(silver, [[[sign*x, 1.274+.038*np.sin(t), -.027+.042*np.cos(t)] for t in angles]
                      for x in (.333,.337)], [upper, lower])
        bind(side+" bell sleeve")
        thigh, shin, foot = side+"UpperLeg", side+"LowerLeg", side+"Foot"
        leg = [(y,sign*.078,z,rx,rz) for y,z,rx,rz in [
            (.038,.014,.048,.104),(.071,.016,.049,.100),(.103,-.018,.041,.061),
            (.195,-.024,.041,.055),(.291,-.023,.052,.059),(.400,-.005,.054,.067),
            (.499,-.004,.054,.063),(.543,-.001,.058,.070),(.604,-.001,.067,.079),
            (.645,-.006,.072,.092),(.662,-.006,.074,.093)]]
        revolve(boot,leg,[foot,foot,foot,shin,shin,shin,{shin:.55,thigh:.45},thigh,thigh,thigh,thigh])
        revolve(cuff,[(.640,sign*.078,-.006,.074,.094),(.661,sign*.078,-.006,.077,.096)], [thigh]*2)
        revolve(silver,[(.654,sign*.078,-.006,.077,.097),(.657,sign*.078,-.006,.077,.097)], [thigh]*2)
        bind(side+" over-the-knee leather boot")

    # Small front-facing ginkgo brooch and amethyst inset.
    for surface, radius, depth in [(silver,.023,.004),(gem,.013,.006)]:
        ring = np.linspace(0,2*np.pi,33)
        grid(surface, [[[radius*k*np.sin(t),1.247+radius*.86*k*np.cos(t), .105+depth*(1-k)]
                        for t in ring] for k in (.02,.45,.83,1)], ["upperChest"]*4)
    bind("Amethyst ginkgo brooch")

    vrm["meta"]["name"] = "Riruru - Silver Ginkgo"
    vrm["meta"].pop("thumbnailImage", None)
    model["buffers"][0]["byteLength"] = len(binary)
    binary.extend(bytes(-len(binary) % 4))
    metadata = json.dumps(model, separators=(",", ":")).encode()
    metadata += b" " * (-len(metadata) % 4)
    out = MODELS / "riruru-silver-ginkgo.vrm"
    out.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28+len(metadata)+len(binary),
                                len(metadata), 0x4E4F534A) + metadata +
                    struct.pack("<II", len(binary), 0x004E4942) + binary)
    print(f"Exported {out.name}: {out.stat().st_size:,} bytes")


if __name__ == "__main__":
    build()
