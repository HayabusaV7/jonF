"""Loads characters for the slicing tests, standing in a pose."""
import bpy, os, numpy as np, models as M
def load(f, clip="standing_idle", frame=12, eevee=False):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    if f.endswith(".npz"):
        import mouse_blender as mb, character as C
        import brawler_motion as mm
        rig, _ = mb.build(f,sc,0,eevee); D, I = C.load(f); 
        if I["name"] in mm.POSE: mm.apply(rig,I["name"],range(0,21)) if False else mm.apply(rig,I["name"]); sc.frame_set(20)
        bpy.context.view_layer.update(); P, sk, names = C.posed(D,I,rig); return P, sk, M.parents(rig,names)
    bpy.ops.import_scene.gltf(filepath=f); rig = next(o for o in bpy.data.objects if o.type == "ARMATURE"); names = [b.name for b in rig.data.bones]; a = bpy.data.actions.get(clip)
    if a: rig.animation_data_create(); rig.animation_data.action = a; rig.animation_data.action_slot = a.slots[0] if len(a.slots) else None
    sc.frame_set(frame); bpy.context.view_layer.update(); O = [o for o in bpy.data.objects if o.type == "MESH" and o.name != "Icosphere" and not o.name.endswith("_Outline")]
    single = len(O) == 1; return M.from_blender(O,names,flesh=single), M.skeleton(rig,names), M.parents(rig,names)
