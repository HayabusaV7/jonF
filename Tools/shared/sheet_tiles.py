"""Pictures for character sheets, drawn with bpy. Every picture has a see-through background.
Ours(npz, pose)   a character from her .npz, in cel shading. Foreign(path) a .glb, .gltf, .fbx or .blend from any other builder.
Both have the same calls, so model_sheet.py treats every model alike:
  shot(name, w, h, look, turn, parts, posed, style)   returns a Pillow picture. Finished pictures are kept in the work folder and reused
  bones(...)                                          joints in picture pixels, for drawing the skeleton on top"""
import hashlib, json, math, os, sys
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "mouse"), str(HERE.parent / "brawler"), str(HERE)]
import mouse_blender as mb

VIEWS = (("Front", 0), ("Front left", -45), ("Left side", -90), ("Back left", -135), ("Back", 180), ("Back right", 135), ("Right side", 90), ("Front right", 45))
FRAME = 20                                                 # the moment of the idle that we show, the same for every version


class Base:
    samples = 16

    def start(self, work):
        self.work = Path(work)
        self.work.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.sc = sc = bpy.context.scene
        sc.view_settings.view_transform = "Standard"
        sc.render.film_transparent = True
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGBA"
        sc.render.threads_mode, sc.render.threads = "FIXED", int(os.environ.get("JONF_THREADS", "2"))
        light = bpy.data.lights.new("L_Sun", "SUN")
        light.energy, light.angle = 3.3, .02
        self.sun = bpy.data.objects.new("L_Sun", light)
        self.sun.rotation_euler = (-mb.LIGHT).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(self.sun)

    def engine(self, soft):
        sc = self.sc
        if soft:
            sc.render.engine = "BLENDER_EEVEE"
            sc.eevee.taa_render_samples = 24
        else:
            sc.render.engine = "CYCLES"
            sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.transparent_max_bounces = self.samples, self.denoise, 24

    def wire(self, on):
        """Swaps every material for a pale surface with its triangle edges drawn on it."""
        if on and not hasattr(self, "wire_mat"):
            m = self.wire_mat = bpy.data.materials.new("M_Sheet_Wire")
            m.use_nodes = True
            N, L = m.node_tree.nodes, m.node_tree.links.new
            N.clear()
            out, em, mix, wire, geo, dot, ramp = [N.new(k) for k in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeMix", "ShaderNodeWireframe", "ShaderNodeNewGeometry", "ShaderNodeVectorMath", "ShaderNodeMapRange")]
            wire.use_pixel_size = True
            wire.inputs[0].default_value = .8
            dot.operation = "DOT_PRODUCT"
            dot.inputs[1].default_value = mb.LIGHT
            ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = -1, 1
            ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = .55, 1.05
            mix.data_type = "RGBA"
            mix.inputs[6].default_value, mix.inputs[7].default_value = (*mb.lin("c4dcdb"), 1), (*mb.lin("1d4a57"), 1)
            L(geo.outputs["Normal"], dot.inputs[0]); L(dot.outputs["Value"], ramp.inputs["Value"]); L(ramp.outputs[0], em.inputs[1])
            L(wire.outputs[0], mix.inputs[0]); L(mix.outputs[2], em.inputs[0]); L(em.outputs[0], out.inputs[0])
        self.sc.view_layers[0].material_override = self.wire_mat if on else None
        for o in self.meshes:
            for m in o.modifiers:
                if m.type == "SOLIDIFY" and m.name == "Outline":
                    m.show_render = not on

    def shot(self, name, w, h, look, turn=0, parts=None, posed=True, style="flat", extra=""):
        """look: (target, distance, lens, up). turn: degrees she turns. style: flat, soft (with cast shadows) or wire."""
        key = hashlib.md5(repr((self.tag, w, h, tuple(np.round(look[0], 4)), look[1:], turn, sorted(parts) if parts else None, posed, style, extra, self.samples)).encode()).hexdigest()[:10]
        path = self.work / f"{name}_{key}.png"
        if not path.exists():
            self.place(turn, posed)
            for o in self.meshes:
                o.hide_render = bool(parts) and self.short(o) not in parts
            self.wire(style == "wire")
            self.engine(style == "soft")
            mb.camera(self.sc, look[0], look[1], 0, look[2], look[3], "Cam_Sheet")
            r = self.sc.render
            r.resolution_x, r.resolution_y, r.filepath = w, h, str(path)
            r.threads = int(os.environ.get("JONF_THREADS", "2"))
            bpy.ops.render.render(write_still=True)
            print("picture", name, flush=True)
        return Image.open(path).convert("RGBA")

    def pixels(self, points, w, h, look):
        """World points to picture pixels."""
        from bpy_extras.object_utils import world_to_camera_view as to
        mb.camera(self.sc, look[0], look[1], 0, look[2], look[3], "Cam_Sheet")
        self.sc.render.resolution_x, self.sc.render.resolution_y = w, h
        bpy.context.view_layer.update()
        return [(q.x * w, (1 - q.y) * h) for q in (to(self.sc, self.sc.camera, Vector(p)) for p in points)]

    def bones(self, w, h, look, turn=0, posed=False):
        """[(name, start, end)] in picture pixels."""
        if not self.rig:
            return []
        self.place(turn, posed)
        bpy.context.view_layer.update()
        M, out, pts = self.rig.matrix_world, [], []
        for b in self.rig.pose.bones:
            pts += [M @ b.head, M @ b.tail]
        px = self.pixels(pts, w, h, look)
        return [(b.name, px[2 * i], px[2 * i + 1]) for i, b in enumerate(self.rig.pose.bones)]


class Ours(Base):
    denoise = False

    def __init__(self, npz, pose, hip=1, work="sheet_work"):
        import brawler_motion as mm, sheet_measure as sm
        self.start(work)
        self.npz = Path(npz)
        self.tag = hashlib.md5(self.npz.read_bytes()).hexdigest()[:10]
        self.rig, col = mb.build(str(npz), self.sc, 0, False)
        self.meshes = [o for o in col.objects if o.type == "MESH"]
        _, meta, _ = sm.load(npz)
        self.names, self.shades = [p["name"] for p in meta["parts"]], meta.get("shades", {})
        self.pre = f"{col.name}_"
        _, _, self.chin, self.H, self.brow = sm.head(npz)
        self.tall = self.chin + self.H
        mm.ATT = float(hip)
        self.mats = {k: (m, next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE")) for m in bpy.data.materials for k in ("Face", "Lids", "Iris") if m.name.endswith("_" + k)}
        self.normal = {k: n.image for k, (m, n) in self.mats.items()}
        self.pose, self.mm, self.moved = pose, mm, False
        self.soft_ready = False

    def short(self, o):
        return o.name[len(self.pre):]

    def place(self, turn, posed):
        if posed and not self.moved:                       # the idle is only worked out when a picture needs it
            self.mm.apply(self.rig, self.pose, range(-30, FRAME + 1), True)
            self.moved = True
        self.rig.data.pose_position = "POSE" if posed else "REST"
        self.sc.frame_set(FRAME)
        self.rig.rotation_euler.z = math.radians(turn)

    def engine(self, soft):
        """The soft style uses the same materials as character_render.py, so hair and arms cast hard shadows."""
        super().engine(soft)
        if soft != self.soft_ready:
            if not hasattr(self, "swap"):
                self.swap = {}
                for m in {o.material_slots[0].material for o in self.meshes}:
                    n = m.name.split("_")[-1]
                    img = next(q for q in m.node_tree.nodes if q.type == "TEX_IMAGE").image
                    kind = self.shades[n] if n in self.shades else "face" if n in ("Face", "Lids", "Iris") else "hair" if n.startswith("Hair") else "skin" if n in ("Skin", "EarIn") else "glow" if n == "Glow" else "metal" if n in ("Brass", "Steel", "Plate") else "cloth"
                    self.swap[m] = mb.toon_mat(m.name + "_Soft", img, kind, True, n in ("Lids", "Iris"))
                self.back = {b: a for a, b in self.swap.items()}
            table = self.swap if soft else self.back
            for o in self.meshes:
                o.material_slots[0].material = table[o.material_slots[0].material]
            self.soft_ready = soft

    def face(self, pictures=None):
        """pictures: {"Face": path, "Lids": path, "Iris": path}, or nothing for her normal face."""
        for k, (m, node) in self.mats.items():
            node.image = self.normal[k] if not pictures else bpy.data.images.load(str(pictures[k]), check_existing=True)
            node.image.alpha_mode = "CHANNEL_PACKED"

    def group(self, *starts):
        return [n for n in self.names if n.startswith(starts)]

    def look_head(self, zoom=1.0, up=.5, posed=True):
        """Aims at the middle of her head, sized by her head, so every version is framed the same way."""
        p = Vector((0, self.brow + .45 * self.H, self.chin + up * self.H))
        if posed:
            self.place(0, True)
            bpy.context.view_layer.update()
            b = self.rig.pose.bones["Head"]
            p = self.rig.matrix_world @ (b.matrix @ (b.bone.matrix_local.inverted() @ p))
        return (tuple(p), 6.0 * self.H / zoom, 85, 0.0)

    def look_parts(self, parts, w, h, low=-.08):
        """Frames some head parts in the rest pose, from low (in head heights, 0 is the chin) to their top."""
        z = max(o.data.vertices[i].co.z for o in self.meshes if self.short(o) in parts for i in range(len(o.data.vertices)))
        top = (z - self.chin) / self.H + .06
        wide = (top - low) * self.H * max(w / h, 1)
        return ((0, self.brow + .45 * self.H, self.chin + (top + low) / 2 * self.H), wide * 85 / 36, 85, 0.0)

    def look_body(self, zoom=1.0, mid=.52):
        return ((0, 0, self.tall * mid), 3.3 * self.tall / zoom, 85, .02)


class Foreign(Base):
    denoise = True
    samples = 24

    def __init__(self, path, work="sheet_work"):
        self.start(work)
        path = Path(path).resolve()
        self.tag = hashlib.md5(path.read_bytes()).hexdigest()[:10]
        before = set(bpy.data.objects)
        ext = path.suffix.lower()
        if ext in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=str(path))
        elif ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(path))
        elif ext == ".blend":
            with bpy.data.libraries.load(str(path)) as (src, dst):
                dst.objects = src.objects
            for o in dst.objects:
                self.sc.collection.objects.link(o)
        else:
            raise SystemExit(f"{ext} is not supported. Use .glb, .gltf, .fbx or .blend.")
        self.sc = bpy.context.scene
        new = [o for o in self.sc.objects if o not in before and o is not self.sun]
        shapes = {b.custom_shape for o in new if o.type == "ARMATURE" for b in o.pose.bones if b.custom_shape}      # little shapes that only mark bones
        self.meshes = [o for o in new if o.type == "MESH" and not o.hide_render and len(o.data.polygons) and o not in shapes]
        for o in new:
            if o.type in ("LIGHT", "CAMERA") or (o.type == "MESH" and o not in self.meshes):
                o.hide_render = True
        if not self.meshes:
            raise SystemExit("No meshes found in that file.")
        self.rig = next((o for o in new if o.type == "ARMATURE"), None)
        w = bpy.data.worlds.new("W_Sheet")
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (.55, .58, .60, 1)
        self.sc.world = w
        bpy.context.view_layer.update()
        deps = bpy.context.evaluated_depsgraph_get()
        box = np.array([o.evaluated_get(deps).matrix_world @ Vector(c) for o in self.meshes for c in o.evaluated_get(deps).bound_box])
        lo, hi = box.min(0), box.max(0)
        self.pivot = bpy.data.objects.new("Sheet_Pivot", None)
        self.sc.collection.objects.link(self.pivot)
        c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
        self.pivot.location = c
        bpy.context.view_layer.update()
        for o in new:
            if o.parent is None:
                m = o.matrix_world.copy()
                o.parent = self.pivot
                o.matrix_world = m
        self.pivot.location = (0, 0, 0)
        self.size = hi - lo
        self.tall = float(self.size[2])
        self.names = [o.name for o in self.meshes]
        tris = 0
        for o in self.meshes:
            me = o.evaluated_get(deps).to_mesh()
            tris += sum(len(p.vertices) - 2 for p in me.polygons)
            o.evaluated_get(deps).to_mesh_clear()
        keys = [(o, k.name) for o in self.meshes if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]]
        self.keys = {}
        for o, n in keys:
            self.keys.setdefault(n, []).append(o)
        self.count = dict(triangles=tris, parts=len(self.meshes), bones=len(self.rig.data.bones) if self.rig else 0, height=round(self.tall, 2))
        self.front = 0

    def short(self, o):
        return o.name

    def place(self, turn, posed):
        if self.rig:
            self.rig.data.pose_position = "POSE" if posed else "REST"
        self.pivot.rotation_euler.z = math.radians(turn + self.front)

    def key(self, name=None):
        for n, obs in self.keys.items():
            for o in obs:
                o.data.shape_keys.key_blocks[n].value = float(n == name)

    def look_head(self, zoom=1.0, up=.5, posed=True):
        h = self.tall / 6.5
        return ((0, 0, self.tall - h * (1 - up)), 6.0 * h / zoom, 85, 0.0)

    def look_body(self, zoom=1.0, mid=.5):
        wide = max(self.size[0], self.size[1]) / (self.tall * .55)
        return ((0, 0, self.tall * .5), 3.3 * self.tall * max(1, wide) / zoom, 85, .02)
