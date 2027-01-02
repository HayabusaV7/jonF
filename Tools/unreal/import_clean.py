"""Brings the covered version of a character's mesh in next to the one the game uses, as /Game/JonF/Clean/<Name>/SK_<Name>. The game takes it when it is started with -JfClean.
Claude tests and films with it, so it never depends on which version is switched on in the project, and never touches that one.
UnrealEditor.exe JonF.uproject -ExecutePythonScript="import_clean.py"      JONF_SRC: a folder with SK_<Name>.fbx from export_fbx.py"""
import unreal, sys, os, glob, traceback
SRC = os.environ.get("JONF_SRC",""); G = "/Game/JonF"; LOG = open(os.path.join(SRC,"import_log.txt"),"w"); EA = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
def say(*a): t = " ".join(str(x) for x in a); LOG.write(t+"\n"); LOG.flush(); unreal.log("JonF "+t)
def fetch(path, dest, opts=None, name=None):
    t = unreal.AssetImportTask(); t.filename = path; t.destination_path = dest; t.automated = True; t.replace_existing = True; t.replace_existing_settings = True; t.save = True
    if name: t.destination_name = name
    if opts: t.options = opts
    AT.import_asset_tasks([t]); return [str(p) for p in t.get_editor_property("imported_object_paths")]
def clean(who):
    own = EA.load_asset(f"{G}/Characters/{who}/SK_{who}"); d = f"{G}/Clean/{who}"
    o = unreal.FbxImportUI(); o.set_editor_property("automated_import_should_detect_type",False); o.set_editor_property("mesh_type_to_import",unreal.FBXImportType.FBXIT_SKELETAL_MESH); o.set_editor_property("original_import_type",unreal.FBXImportType.FBXIT_SKELETAL_MESH); o.set_editor_property("import_as_skeletal",True); o.set_editor_property("import_mesh",True); o.set_editor_property("import_animations",False); o.set_editor_property("import_materials",False); o.set_editor_property("import_textures",False); o.set_editor_property("create_physics_asset",False); s = o.get_editor_property("skeletal_mesh_import_data"); s.set_editor_property("normal_import_method",unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS); s.set_editor_property("import_morph_targets",True); s.set_editor_property("use_t0_as_ref_pose",False)
    o.set_editor_property("skeleton",own.get_editor_property("skeleton")); r = fetch(os.path.join(SRC,f"SK_{who}.fbx"),d,o); say(who,"mesh",r); mesh = next(EA.load_asset(p) for p in r if isinstance(EA.load_asset(p),unreal.SkeletalMesh)); sk = mesh.get_editor_property("skeleton")
    ed = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem); b = ed.get_lod_build_settings(mesh,0); [b.set_editor_property(k,v) for k, v in (("use_full_precision_u_vs",True),("recompute_normals",False),("recompute_tangents",False),("remove_degenerates",False))]
    for k, v in (("use_high_precision_skin_weights",True),("morph_threshold_position",.01)):            # finer than usual, so the shape keys fit the skin weights. .01 cm is what arm_keys.py leaves out as well
        try: b.set_editor_property(k,v)
        except Exception as e: say("build setting",k,e)
    ed.set_lod_build_settings(mesh,0,b)
    try: say(who,"arm shape keys",len([n for n in mesh.get_all_morph_target_names() if str(n).startswith("Arm_")]),"of 72")
    except Exception as e: say("shape key names",e)
    try: ed.set_lod_cpu_access(mesh,0,True)
    except Exception as e: say("cpu access by property:",e)
    try:
        L = mesh.get_editor_property("lod_info"); L[0].set_editor_property("allow_cpu_access",True); mesh.set_editor_property("lod_info",L)
    except Exception as e: say("lod info",e)
    N = []
    for q in mesh.get_editor_property("materials"):
        n = str(q.get_editor_property("material_slot_name")); k = next(z for z in ("Skin","Face","Cloth","Hair","Metal","Glow","Mask","Hidden") if z in n); q.set_editor_property("material_interface",EA.load_asset(f"{G}/Characters/{who}/MI_{who}_{k}")); q.set_editor_property("material_slot_name",k); N.append(q)
    mesh.set_editor_property("materials",N); EA.save_loaded_asset(mesh); say(who,"is in",mesh.get_path_name(),[str(q.get_editor_property("material_slot_name")) for q in N])
try:
    for p in sorted(glob.glob(os.path.join(SRC,"SK_*.fbx"))): clean(os.path.basename(p)[3:-4])
    say("ALL DONE")
except Exception: say("FAILED",traceback.format_exc())
LOG.close(); unreal.SystemLibrary.quit_editor()
