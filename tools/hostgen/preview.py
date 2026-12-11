"""Cycles previews: a full-body check render and the square HUD portrait."""
import bpy, math
from mathutils import Vector


def _world(sc, hdr="/tmp/work/monochrome_studio_02_1k.hdr", strength=0.45, bg=(0.11, 0.11, 0.11)):
    w = bpy.data.worlds.new("Studio"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(hdr)
    bg_hdr = nt.nodes["Background"]; bg_hdr.inputs[1].default_value = strength
    nt.links.new(env.outputs[0], bg_hdr.inputs[0])
    lp = nt.nodes.new("ShaderNodeLightPath"); mix = nt.nodes.new("ShaderNodeMixShader")
    bg2 = nt.nodes.new("ShaderNodeBackground"); bg2.inputs[0].default_value = (*bg, 1)
    nt.links.new(bg_hdr.outputs[0], mix.inputs[1]); nt.links.new(bg2.outputs[0], mix.inputs[2])
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(mix.outputs[0], nt.nodes["World Output"].inputs[0])


def _light(sc, name, loc, energy, size, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.size = size; l.color = color
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    d = Vector((0, 0, 1.4)) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def _cam(sc, loc, target, lens):
    c = bpy.data.objects.get("PreviewCam")
    if c is None:
        c = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam")); sc.collection.objects.link(c)
    c.data.lens = lens; c.location = loc
    c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = c


def render(sc, arm, prefix, cfg, frame=45):
    _world(sc)
    _light(sc, "Key", (-1.4, -2.0, 2.4), 110, 1.6)
    _light(sc, "Rim", (1.2, 1.6, 2.4), 150, 0.8, (0.9, 0.95, 1.0))
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 40
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception: pass
    sc.view_settings.view_transform = "Standard"
    sc.frame_set(frame)
    top = max((arm.matrix_world @ b.head).z for b in arm.pose.bones if b.name == "head") + 0.13
    eye = [b for b in arm.pose.bones if b.name == "eye.L"][0]
    eye_z = (arm.matrix_world @ eye.head).z
    # full body
    sc.render.resolution_x, sc.render.resolution_y = 480, 800
    _cam(sc, (0, -4.6, top * 0.55), (0, 0, top * 0.5), 50)
    sc.render.filepath = prefix + "_full.png"; bpy.ops.render.render(write_still=True)
    # portrait
    sc.render.resolution_x, sc.render.resolution_y = 512, 512
    sc.cycles.samples = 64
    _cam(sc, (0.18, -1.05, eye_z + 0.01), (0, 0, eye_z - 0.05), 85)
    sc.render.filepath = prefix + "_portrait.png"; bpy.ops.render.render(write_still=True)
    # three-quarter close-up for QA
    sc.render.resolution_x, sc.render.resolution_y = 512, 640
    _cam(sc, (0.9, -1.9, eye_z - 0.15), (0, 0, eye_z - 0.32), 70)
    sc.render.filepath = prefix + "_threequarter.png"; bpy.ops.render.render(write_still=True)
