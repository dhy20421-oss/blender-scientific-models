"""Create a stylized Ag@UiO-67 scientific visualization in Blender.

Run in Blender's Scripting workspace or with:
    blender --background --python scripts/create_atomic_structure.py
"""

import math
import bpy
from mathutils import Vector


def material(name, color, metallic=0.0, roughness=0.35):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    bsdf = next((node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


AG = material("Silver", (0.72, 0.78, 0.86), metallic=0.9, roughness=0.18)
ZR = material("Zirconium", (0.95, 0.45, 0.12), metallic=0.55, roughness=0.22)
CARBON = material("Carbon", (0.07, 0.08, 0.10), metallic=0.1, roughness=0.3)
OXYGEN = material("Oxygen", (0.85, 0.08, 0.05), metallic=0.0, roughness=0.25)
BACKGROUND = material("Backdrop", (0.015, 0.02, 0.035), roughness=0.6)
LABEL = material("Label", (0.92, 0.95, 1.0), roughness=0.25)


def sphere(name, location, radius, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=radius, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj


def rod(name, start, end, radius, mat):
    start, end = Vector(start), Vector(end)
    delta = end - start
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=delta.length, location=(start + end) / 2)
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = delta.to_track_quat("Z", "Y")
    return obj


def benzene(center, radius=0.85, z=0.0):
    points = []
    for i in range(6):
        a = 2 * math.pi * i / 6
        points.append((center[0] + radius * math.cos(a), center[1] + radius * math.sin(a), z))
    for i, point in enumerate(points):
        sphere("Linker_C", point, 0.10, CARBON)
        rod("Linker_bond", point, points[(i + 1) % 6], 0.045, CARBON)
    return points


def label(text, location, size=0.42):
    """Add a camera-facing scientific annotation."""
    bpy.ops.object.text_add(location=location)
    obj = bpy.context.object
    obj.name = f"Label_{text}"
    obj.data.body = text
    obj.data.align_x = "CENTER"
    obj.data.align_y = "CENTER"
    obj.data.size = size
    obj.data.extrude = 0.008
    obj.data.materials.append(LABEL)
    return obj


def main():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    # Central silver atom and a translucent coordination shell.
    sphere("Ag_central_atom", (0, 0, 0), 0.55, AG)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.05, location=(0, 0, 0))
    shell = bpy.context.object
    shell.name = "Ag_coordination_shell"
    shell.scale = (1.0, 1.0, 0.72)
    shell.data.materials.append(material("Shell", (0.25, 0.55, 1.0), metallic=0.1, roughness=0.2))
    shell.display_type = "WIRE"

    # Stylized UiO-67: six Zr nodes connected by biphenyl-like linker rings.
    zr_nodes = [(3, 0, 0), (-3, 0, 0), (0, 3, 0), (0, -3, 0), (0, 0, 3), (0, 0, -3)]
    for i, p in enumerate(zr_nodes):
        sphere(f"Zr_node_{i+1}", p, 0.28, ZR)
        rod(f"Zr_link_{i+1}", (0, 0, 0), p, 0.035, OXYGEN)

    for idx, p in enumerate(((0, 0, 1.55), (0, 0, -1.55), (1.55, 0, 0), (-1.55, 0, 0), (0, 1.55, 0), (0, -1.55, 0))):
        benzene(p, radius=0.52, z=p[2])

    # Labels make the figure useful as a standalone research schematic.
    label("Ag", (0, 0, 0.82), size=0.46)
    label("UiO-67 framework", (0, 0, -3.55), size=0.36)

    # Ground plane, camera, and lighting for a reproducible render.
    bpy.ops.mesh.primitive_plane_add(size=24, location=(0, 0, -4.0))
    plane = bpy.context.object
    plane.name = "Ground"
    plane.data.materials.append(BACKGROUND)

    bpy.ops.object.camera_add(location=(10, -12, 9))
    camera = bpy.context.object
    bpy.context.scene.camera = camera
    direction = Vector((0, 0, 0)) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    bpy.ops.object.light_add(type="AREA", location=(4, -4, 10))
    bpy.context.object.data.energy = 1200
    bpy.context.object.data.shape = "DISK"
    bpy.context.object.data.size = 6
    bpy.ops.object.light_add(type="AREA", location=(-6, 3, 4))
    bpy.context.object.data.energy = 700
    bpy.context.object.data.size = 5

    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except TypeError:
        # Blender 5.0 exposes the same realtime engine as BLENDER_EEVEE.
        scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = "//Ag_at_UiO67_labeled.png"
    scene.world.color = (0.005, 0.008, 0.015)
    scene.render.film_transparent = False
    bpy.ops.wm.save_as_mainfile(filepath="//Ag_at_UiO67_labeled.blend")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
