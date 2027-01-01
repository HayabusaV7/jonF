"""Writes the walks and habits of a character for Unreal: one AN_<Name>_<Clip>.fbx each, and <Name>_Moves.json with what the game has to know about them. Her mesh is not touched, so this takes seconds and not minutes.
python export_clips.py <brawler|smith|scout> <out folder> [Yawn,Wave]        first: python Tools/anim/bake.py brawler.  Needs bpy
Clips out of Animations/Drop are written by Tools/anim/drop.py with the same write()."""
import os, sys, json, numpy as np
T_ = os.path.join(os.path.dirname(os.path.abspath(__file__)),".."); sys.path[:0] = [os.path.join(T_,d) for d in ("slicing","shared","mouse","brawler","anim")]
def rig_of(npz):
    """Her bones in an empty Blender scene, exactly as export_fbx.py has them."""
    import bpy, mouse_blender as mb
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30; sc.unit_settings.scale_length = 1.; rig, col = mb.build(npz,sc,0,False)
    for o in list(col.objects):
        if o.type == "MESH": bpy.data.objects.remove(o)
    rig.name = "Armature"; rig.data.name = "Armature"; return sc, rig
def write(sc, rig, names, clip, Q, h, out):
    """Q: turn of every bone in its parent as 3x3 in model space, [pictures, bones]. h: shift of the hips in meters."""
    import bpy; from mathutils import Matrix
    rig.animation_data_create(); rig.animation_data.action = bpy.data.actions.new(clip); pb = [rig.pose.bones[n] for n in names]; B = [np.array(b.bone.matrix_local.to_3x3(),float) for b in pb]; prev = [None]*len(pb)
    for f in range(len(Q)):
        for i, b in enumerate(pb):
            q = Matrix((B[i].T@Q[f][i]@B[i]).tolist()).to_quaternion()
            if prev[i] is not None and prev[i].dot(q) < 0: q.negate()
            prev[i] = q; b.rotation_mode = "QUATERNION"; b.rotation_quaternion = q; b.location = (B[i].T@h[f]).tolist() if i == 0 else (0,0,0); b.keyframe_insert("rotation_quaternion",frame=f); b.keyframe_insert("location",frame=f)
    sc.frame_start, sc.frame_end = 0, len(Q)-1; bpy.ops.object.select_all(action="DESELECT"); rig.select_set(True); bpy.context.view_layer.objects.active = rig; os.makedirs(out,exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(out,clip+".fbx"),use_selection=True,object_types={"ARMATURE"},add_leaf_bones=False,bake_anim=True,bake_anim_use_all_actions=False,bake_anim_use_nla_strips=False,bake_anim_force_startend_keying=True,bake_anim_simplify_factor=0,mesh_smooth_type="OFF",use_tspace=False,primary_bone_axis="Y",secondary_bone_axis="X",axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_NONE")
if __name__ == "__main__":
    import bake, rig as R
    who, out = sys.argv[1:3]; only = sys.argv[3].split(",") if len(sys.argv) > 3 else None; A = R.Actor(who); C = bake.load(who); sc, r = rig_of(A.path); assert [b.name for b in r.data.bones][0] == A.names[0]
    for n, c in C.items():
        if n != "Idle" and (not only or n in only): write(sc,r,A.names,f"AN_{A.name}_{n}",c["q"],c["h"],out); print(A.name,n,len(c["q"]),flush=True)
    json.dump(dict(name=A.name,clips=[dict({k:v for k, v in c.items() if k not in "qh"},name=n) for n, c in C.items() if n != "Idle"]),open(os.path.join(out,f"{A.name}_Moves.json"),"w"),indent=1)
