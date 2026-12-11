import bpy, math
from mathutils import Vector


def render(sc, arm, prefix, frame=45, only_full=False):
    w = bpy.data.worlds.new("Studio"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load("/tmp/work/monochrome_studio_02_1k.hdr")
    bg = nt.nodes["Background"]; bg.inputs[1].default_value = 0.6
    nt.links.new(env.outputs[0], bg.inputs[0])
    lp = nt.nodes.new("ShaderNodeLightPath"); mix = nt.nodes.new("ShaderNodeMixShader"); bg2 = nt.nodes.new("ShaderNodeBackground")
    bg2.inputs[0].default_value = (0.1, 0.1, 0.1, 1)
    nt.links.new(bg.outputs[0], mix.inputs[1]); nt.links.new(bg2.outputs[0], mix.inputs[2])
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0]); nt.links.new(mix.outputs[0], nt.nodes["World Output"].inputs[0])
    sc.frame_set(frame)
    hb = arm.pose.bones["head"]
    hp = arm.matrix_world @ hb.head
    fb = arm.data.bones
    fwd = (fb["ball_l"].head_local - fb["foot_l"].head_local); fwd.z = 0; fwd.normalize()
    fwd = (arm.matrix_world.to_3x3() @ fwd).normalized()
    def light(name, off, energy, size):
        l = bpy.data.lights.new(name, "AREA"); l.energy = energy; l.size = size
        o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = hp + off
        o.rotation_euler = (hp - o.location).to_track_quat("-Z", "Y").to_euler()
    side = fwd.cross(Vector((0, 0, 1)))
    light("Key", fwd * 1.6 - side * 1.2 + Vector((0, 0, 0.8)), 160, 1.2)
    light("Rim", -fwd * 1.4 + side * 1.0 + Vector((0, 0, 0.9)), 120, 0.6)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "Standard"
    def shot(path, eye, target, lens, w_, h_):
        cam.data.lens = lens; cam.location = eye
        cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
        sc.render.resolution_x, sc.render.resolution_y = w_, h_
        sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    face_c = hp + Vector((0, 0, 0.06)) + fwd * 0.05
    shot(prefix + "_portrait.png", face_c + fwd * 1.0 + side * 0.12, face_c - Vector((0, 0, 0.04)), 85, 512, 512)
    tor = Vector((hp.x, hp.y, hp.z * 0.68))
    shot(prefix + "_front.png", tor + fwd * 2.2, tor, 50, 480, 640)
    mid = Vector((hp.x, hp.y, hp.z * 0.5))
    shot(prefix + "_full.png", mid + fwd * 4.2, mid, 50, 420, 760)
    shot(prefix + "_threequarter.png", hp + fwd * 1.5 + side * 0.9 - Vector((0, 0, 0.25)), hp - Vector((0, 0, 0.35)), 60, 512, 640)
