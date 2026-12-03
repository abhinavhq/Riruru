"""Build a fitted, importable GLB hair clip using Blender 4.5 in background mode.

Run with blender --background --factory-startup --python tools/blender_barrette.py,
or a build-only Python environment with bpy installed. Fits Riruru's raw Head bone.
"""
import json
import math
import struct
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "client/models/riruru-silver-ginkgo.vrm").read_bytes()
model = json.loads(source[20:20 + struct.unpack_from("<I", source, 12)[0]])
nodes = model["nodes"]
parents = {child: i for i, node in enumerate(nodes) for child in node.get("children", [])}


def world(index):
    node = nodes[index]
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    local = Matrix.LocRotScale(Vector(node.get("translation", [0, 0, 0])),
                               Quaternion((w, x, y, z)), Vector(node.get("scale", [1, 1, 1])))
    return world(parents[index]) @ local if index in parents else local


head = model["extensions"]["VRMC_vrm"]["humanoid"]["humanBones"]["head"]["node"]
to_head = world(head).inverted()
bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, rgb, metal, roughness):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


silver = material("Brushed sterling silver", (.82, .78, .78), .82, .25)
enamel = material("Mulberry enamel", (.20, .028, .074), .37, .20)


def point(u, v, relief=0):
    # Surface chart across the left temple, in glTF metres. Bend the pin around the bob.
    angle = .70 + u / .118
    model_point = Vector(((.130 + relief) * math.sin(angle), 1.509 + v + .23 * u,
                          -.020 + (.117 + relief) * math.cos(angle)))
    x, y, z = to_head @ model_point
    return x, -z, y


def wire(name, coordinates, thickness, mat, closed=False):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 5
    curve.bevel_resolution = 2
    curve.bevel_depth = thickness
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(coordinates) - 1)
    for bp, xyz in zip(spline.bezier_points, coordinates):
        bp.co = point(*xyz)
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    spline.use_cyclic_u = closed
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    curve.materials.append(mat)


wire("Spring clasp", [(-.028,-.002,0), (0,-.002,0), (.028,-.002,0),
                     (.026,-.005,0), (-.026,-.005,0)], .0015, silver, True)
wire("Curved branch", [(-.029,0,.001), (-.010,.002,.002), (.012,.001,.003),
                       (.030,.007,.002)], .0012, silver)
for i in range(5):
    u = -.020 + i * .009
    side = 1 if i % 2 == 0 else -1
    leaf = [(u,0,.003), (u-.001,side*.007,.005), (u+.004,side*.014,.004),
            (u+.010,side*.013,.003), (u+.008,side*.007,.005)]
    wire("Pierced leaf", leaf, .00082, silver, True)
    wire("Enamel vein", [leaf[0], (u+.004,side*.007,.006), leaf[3]], .0011, enamel)

bpy.ops.object.select_all(action="SELECT")
bpy.context.view_layer.objects.active = next(iter(bpy.context.selected_objects))
bpy.ops.object.convert(target="MESH")
bpy.ops.object.join()
bpy.context.object.name = "Sterling botanical barrette"
out = ROOT / "client/studio/assets/ginkgo-barrette.glb"
out.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", use_selection=True, export_yup=True)
print("Prepared", out)
