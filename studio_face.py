"""Author bounded identity morphs and eye detail on Riruru's existing face rig."""
import numpy as np

FACE_CONTROLS = ["faceShape", "cheeks", "jaw", "chin", "nose", "eyeSpacing", "irisSize", "brows", "lipShape"]


def gaussian(value, center, width):
    return np.exp(-((value - center) / width) ** 2)


def identity_delta(points, control, material):
    x, y, z = points.T
    delta = np.zeros_like(points)
    front = np.clip((z - .015) / .035, 0, 1)
    lower = gaussian(y, 1.384, .045)
    if control == "faceShape":
        delta[:, 0] = -x * .055 * lower
    elif control == "cheeks":
        influence = gaussian(y, 1.415, .026) * gaussian(abs(x), .056, .035) * front
        delta[:, 0] = np.sign(x) * .0035 * influence
        delta[:, 2] = .0016 * influence
    elif control == "jaw":
        delta[:, 0] = -x * .065 * lower
    elif control == "chin":
        delta[:, 1] = .003 * gaussian(x, 0, .028) * gaussian(y, 1.362, .025)
    elif control == "nose":
        delta[:, 2] = .0022 * gaussian(x, 0, .012) * gaussian(y, 1.418, .025) * front
    elif control == "eyeSpacing":
        influence = np.ones(len(x)) if material.startswith("Eye") or "Eyeline" in material else gaussian(y, 1.445, .025) * front
        delta[:, 0] = np.sign(x) * .003 * influence
    elif control == "irisSize" and any(name in material for name in ["EyeIris", "EyeHighlight", "EyeCornea"]):
        delta[:, 0] = (x - np.sign(x) * .0405) * .12
        delta[:, 1] = (y - 1.443) * .12
    elif control == "brows":
        influence = np.ones(len(x)) if "FaceBrow" in material else gaussian(y, 1.480, .010) * front
        delta[:, 1] = .003 * influence * (abs(x) / .075 - .25)
    elif control == "lipShape":
        influence = gaussian(y, 1.389, .014) * gaussian(x, 0, .029) * front
        delta[:, 0] = x * .13 * influence
        delta[:, 1] = .0012 * np.cos(x * 110) * influence
    return delta


def premium_face(lib):
    face = lib.doc["meshes"][1]
    primitives = face["primitives"]
    # A transparent, skinned corneal layer follows every existing eye expression.
    cornea = lib.mat("EyeCornea clear gloss", [1, 1, 1], .045)
    lib.doc["materials"][cornea].update(alphaMode="BLEND", doubleSided=False)
    lib.doc["materials"][cornea]["pbrMetallicRoughness"]["baseColorFactor"][3] = .055
    lib.doc["materials"][cornea]["extensions"] = {
        "KHR_materials_clearcoat": {"clearcoatFactor": 1, "clearcoatRoughnessFactor": .035}}
    used = lib.doc.setdefault("extensionsUsed", [])
    if "KHR_materials_clearcoat" not in used:
        used.append("KHR_materials_clearcoat")
    for primitive in list(primitives):
        name = lib.doc["materials"][primitive["material"]]["name"]
        if name.startswith("EyeIris"):
            positions = lib.array(primitive["attributes"]["POSITION"])
            positions[:, 2] += .0003
            gloss = dict(primitive, attributes=dict(primitive["attributes"], POSITION=lib.acc(positions, "VEC3")), material=cornea)
            primitives.append(gloss)
    names = face.setdefault("extras", {}).setdefault("targetNames", [])
    count = len(primitives[0].get("targets", []))
    if len(names) < count:
        names.extend("expression_" + str(i) for i in range(len(names), count))
    controls = {}
    for control in FACE_CONTROLS:
        controls[control] = [len(names), len(names) + 1]
        names.extend(["studio_" + control + "_positive", "studio_" + control + "_negative"])
    custom = lib.vrm["expressions"].setdefault("custom", {})
    for control, indices in controls.items():
        for index, sign in zip(indices, ["positive", "negative"]):
            custom["studio_" + control + "_" + sign] = {
                "isBinary": False, "morphTargetBinds": [{"node": 1, "index": index, "weight": 1}]}
    for primitive in primitives:
        material = lib.doc["materials"][primitive["material"]]["name"]
        points = lib.array(primitive["attributes"]["POSITION"])
        # The base sculpt is deliberately subtle so her identity and expression rig carry over.
        points += .20 * identity_delta(points, "jaw", material) + .14 * identity_delta(points, "cheeks", material)
        primitive["attributes"]["POSITION"] = lib.acc(points, "VEC3")
        primitive["targets"] = list(primitive.get("targets", []))
        for control in FACE_CONTROLS:
            delta = identity_delta(points, control, material)
            primitive["targets"].extend([{"POSITION": lib.acc(delta, "VEC3")}, {"POSITION": lib.acc(-delta, "VEC3")}])
    face["weights"] = list(face.get("weights", [0] * count)) + [0] * (len(names) - count)
    face["extras"]["studioFaceControls"] = controls
    skin = next(m for m in lib.doc["materials"] if m["name"] == "Face_00_SKIN")
    toon = skin.get("extensions", {}).get("VRMC_materials_mtoon", {})
    toon.update(shadingToonyFactor=.57, shadingShiftFactor=.02, giEqualizationFactor=.65, outlineWidthFactor=.00045)
    skin["pbrMetallicRoughness"].update(metallicFactor=0, roughnessFactor=.79)
    for material in lib.doc["materials"]:
        if material["name"].startswith("EyeIris"):
            material["pbrMetallicRoughness"].update(metallicFactor=0, roughnessFactor=.19)
    # Layered radial fibres in the existing eye UV atlas. Color remains editable per iris.
    iris_material = next(i for i, m in enumerate(lib.doc["materials"]) if m["name"] == "EyeIris_Left")
    image = lib.pixels(iris_material)
    height, width = image.shape[:2]
    yy, xx = np.mgrid[:height, :width]
    result = np.full((height, width, 3), 7., dtype=float)
    for cx in [.253, .747]:
        x = (xx / width - cx) / .108
        y = (yy / height - .51) / .242
        radius, angle = np.sqrt(x*x + y*y), np.arctan2(y, x)
        fibres = .12 * np.sin(angle * 79 + radius * 23) + .07 * np.sin(angle * 143 - radius * 37)
        value = (112 + 70 * y + 30 * np.sin(radius * 13) + fibres * 90)
        value *= .25 + .75 * np.clip((1 - radius) / .17, 0, 1)
        value *= .06 + .94 * np.clip((radius - .29) / .10, 0, 1)
        rgb = value[:, :, None] * np.array([1.04, .96, 1.10])
        for px, py, rx, ry, strength in [(-.35, -.43, .19, .12, 195), (.37, .39, .08, .07, 110)]:
            highlight = np.exp(-(((x-px)/rx)**2 + ((y-py)/ry)**2) * 2) * strength
            rgb += highlight[:, :, None]
        mask = radius < 1
        result[mask] = rgb[mask]
    image[:, :, :3] = np.clip(result, 0, 255).astype(np.uint8)
    texture = lib.texture("Layered iris fibres", image)
    for i, material in enumerate(lib.doc["materials"]):
        if material["name"].startswith("EyeIris"):
            lib.replace_texture(i, texture)
