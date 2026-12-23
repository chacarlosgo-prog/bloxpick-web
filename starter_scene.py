# Block cartoon starter, by Bloxpick.
# Blender: Scripting tab > New > paste this > Run (the play button).
# Then: Render > Render Animation. You get my_cartoon.mp4 next to your .blend file (or in your home folder if you didn't save it).
# License: GPL-3.0-or-later. Use it, change it, make your own characters.
import bpy, math, os

# ---- CHANGE THESE FIRST ----
HAIR   = (0.95, 0.32, 0.12)
SHIRT  = (0.10, 0.42, 0.55)
PANTS  = (0.10, 0.11, 0.20)
SKIN   = (0.86, 0.56, 0.38)
WALL   = (0.09, 0.13, 0.32)
SECONDS, FPS = 3, 24
# ----------------------------

scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

def material(color, glow=0):
    m = bpy.data.materials.new("m"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 0.6
    if glow:
        b.inputs["Emission Color"].default_value = (*color, 1)
        b.inputs["Emission Strength"].default_value = glow
    return m

def box(size, place, mat, parent=None, round_=0.04):
    x, y, z = (s / 2 for s in size)
    v = [(a, b, c) for c in (-z, z) for a, b in ((-x, -y), (x, -y), (x, y), (-x, y))]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh = bpy.data.meshes.new("box"); mesh.from_pydata(v, [], f); mesh.materials.append(mat)
    o = bpy.data.objects.new("box", mesh); scene.collection.objects.link(o)
    o.location = place; o.parent = parent
    if round_:
        b = o.modifiers.new("round", "BEVEL"); b.width = round_; b.segments = 3
    return o

def pivot(place, parent=None):
    o = bpy.data.objects.new("pivot", None); scene.collection.objects.link(o)
    o.location = place; o.parent = parent
    return o

def light(kind, power, color, place, size=1.0, target=(0, 0, 1.3)):
    d = bpy.data.lights.new("light", kind); d.energy = power; d.color = color
    if kind == "AREA": d.size = size
    else: d.shadow_soft_size = size
    o = bpy.data.objects.new("light", d); scene.collection.objects.link(o); o.location = place
    aim(o, target)
    return d

def aim(o, target):
    from mathutils import Vector
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()

# The room
wall, wood = material(WALL), material((0.30, 0.15, 0.08))
box((9, 9, 0.2), (0, 0, -0.1), wood, round_=0)
box((9, 0.2, 7), (0, 2.0, 3.4), wall, round_=0)
box((2.6, 0.5, 0.12), (0, 1.7, 3.35), wood)
for i, c in enumerate([(0.75, 0.16, 0.14), (0.95, 0.66, 0.14), (0.14, 0.52, 0.42), (0.36, 0.22, 0.62)]):
    box((0.2, 0.36, 0.62 + 0.09 * (i % 2)), (-0.95 + i * 0.25, 1.7, 3.74), material(c))
box((0.52, 0.42, 0.12), (0.75, 1.7, 3.47), wood)
box((0.42, 0.34, 0.46), (0.75, 1.7, 3.76), material((1.0, 0.62, 0.22), 7), round_=0.1)

# The character (front is -Y)
skin, shirt, pants, hair = map(material, (SKIN, SHIRT, PANTS, HAIR))
white, black = material((0.95, 0.95, 0.95)), material((0.015, 0.015, 0.02))
body = pivot((0, 0, 0))
for x in (-0.24, 0.24):
    box((0.42, 0.44, 0.85), (x, 0, 0.45), pants, body)
    box((0.46, 0.60, 0.20), (x, -0.07, 0.10), white, body)
box((0.98, 0.52, 1.0), (0, 0, 1.38), shirt, body, 0.07)
box((0.34, 0.04, 0.34), (0, -0.27, 1.46), material((0.98, 0.76, 0.2)), body, 0.05)
def arm(x):
    p = pivot((x, 0, 1.80), body)
    box((0.30, 0.38, 0.62), (0, 0, -0.27), shirt, p, 0.06)
    box((0.28, 0.34, 0.34), (0, 0, -0.74), skin, p, 0.06)
    return p
left, right = arm(-0.67), arm(0.67)
head = pivot((0, 0, 1.92), body)
box((1.0, 0.88, 0.88), (0, 0, 0.46), skin, head, 0.12)
box((1.10, 0.98, 0.26), (0, 0.03, 0.92), hair, head, 0.08)
box((1.10, 0.36, 0.62), (0, 0.33, 0.62), hair, head, 0.08)
for x, z, r in ((-0.30, 1.10, 0.25), (0.05, 1.14, -0.15), (0.34, 1.09, -0.35)):
    box((0.40, 0.66, 0.28), (x, -0.06, z), hair, head, 0.08).rotation_euler[1] = r
eyes = []
for x in (-0.24, 0.24):
    e = pivot((x, -0.445, 0.50), head); eyes.append(e)
    box((0.27, 0.04, 0.32), (0, 0, 0), white, e, 0.02)
    box((0.12, 0.04, 0.16), (0, -0.025, 0), black, e, 0.02)
mouth = box((0.30, 0.05, 0.10), (0, -0.445, 0.16), material((0.28, 0.04, 0.05)), head, 0.02)

# Light: one warm, one cool, one behind
scene.world = scene.world or bpy.data.worlds.new("World")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.08, 0.20, 1)
light("AREA", 190, (1.0, 0.78, 0.55), (-2.6, -3.4, 4.0), 1.6)
light("AREA", 110, (0.45, 0.62, 1.0), (3.2, -2.2, 2.2), 2.0)
light("AREA", 160, (0.60, 0.70, 1.0), (1.8, 1.6, 4.4), 0.8)
light("POINT", 45, (1.0, 0.55, 0.2), (0.75, 1.2, 3.75), 0.25)

# The camera
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scene.collection.objects.link(cam)
cam.data.lens = 42; scene.camera = cam

# The acting: hello, blink, talk
last = SECONDS * FPS
def key(o, path, frame, value, axis):
    getattr(o, path)[axis] = value; o.keyframe_insert(path, index=axis, frame=frame)
left.rotation_euler[1] = 0.10
for f in range(1, last + 1, 2):
    t = (f - 1) / FPS
    up = min(1, max(0, (t - 0.25) / 0.3)); up = up * up * (3 - 2 * up)
    key(right, "rotation_euler", f, -0.10 - up * (2.45 + 0.28 * math.sin(t * 13)), 1)
    key(head, "rotation_euler", f, 0.10 * up + 0.03 * math.sin(t * 5), 1)
    key(body, "location", f, 0.05 * abs(math.sin(t * 5)), 2)
    key(mouth, "scale", f, 1 + 1.3 * abs(math.sin(t * 11)) * (0.6 < t < 2.2), 2)
for e in eyes:
    for f, s in ((1, 1), (last // 2, 1), (last // 2 + 2, 0.08), (last // 2 + 5, 1)):
        key(e, "scale", f, s, 2)
for f, y in ((1, -7.6), (last, -6.6)):   # slow push in
    cam.location = (0.5, y, 1.9); aim(cam, (0.05, 0, 1.75))
    cam.keyframe_insert("location", frame=f); cam.keyframe_insert("rotation_euler", frame=f)

try: scene.view_settings.look = "AgX - Medium High Contrast"
except TypeError: pass

# Vertical video, small on purpose: go to 100% when you like it
r = scene.render
r.engine = "CYCLES"; scene.cycles.samples = 24; scene.cycles.use_denoising = True
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 50
r.fps = FPS; scene.frame_start, scene.frame_end = 1, last
folder = os.path.dirname(bpy.data.filepath) or os.path.expanduser("~")
try: r.image_settings.media_type = "VIDEO"   # Blender 5
except AttributeError: pass
r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "HIGH"
r.use_file_extension = False
r.filepath = os.path.join(folder, "my_cartoon.mp4")
print("Your video will be saved here:", r.filepath)
