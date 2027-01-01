"""Brings the sword, Jon's arms, the cloth frame and their sounds into Unreal, and hangs test cloth in the yard.
UnrealEditor.exe JonF.uproject -ExecutePythonScript="import_weapons.py"      with JONF_SRC=<folder that holds import_unreal.py, import_tavern.py and a folder weapons (fbx, sounds, *.json, Moonfall_Moves.txt)>. JONF_ONLY=level only builds materials and hangs the cloth, JONF_ONLY=data only copies the moves and sounds"""
import unreal, os, sys, json, shutil, traceback
_O = os.environ.get("JONF_ONLY",""); os.environ["JONF_ONLY"] = "level"; _S = os.environ["JONF_SRC"]; exec(open(os.path.join(_S,"import_tavern.py"),encoding="utf-8").read().split("def specials()")[0]); ONLY = _O                 # the same helpers: say, fetch, mat, X, custom, inst, glow
WP = os.path.join(SRC,"weapons"); WD = G+"/Weapons"; WM = WD+"/Materials"; SW = json.load(open(os.path.join(WP,"Moonfall.json"))); AR = json.load(open(os.path.join(WP,"Jon_Arms.json"))); MD = WM
def master():
    """The painted material of the world, but it may also sit on something that bends."""
    p = WM+"/M_JF_Weapon"
    if not EA.does_asset_exist(p): EA.duplicate_asset(W+"/Materials/M_JF_World",p)
    m = EA.load_asset(p); ME.set_material_usage(m,unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH); ME.recompile_material(m); EA.save_loaded_asset(m); return m
def looks():
    a = master(); M = {}
    for k, v in SW["mats"].items(): M[k] = inst("MI_Weapon_"+k,a,dict(Rough=v[4],Metal=v[5],Deep={"Wood":.8,"Plaster":.25,"Metal":.5,"Cloth":.7 if k.startswith("Cloth_") or k == "Leather" else .22}[v[0]],Shine=.5 if v[4] < .4 else .35,Worn=0. if k.startswith("Cloth_") or k == "Leather" else .65),dict(Dark=v[1],Light=v[2],Edge=v[3]),dict(Paint=tex("T_World_"+v[0]),Bump=tex(f"T_World_{v[0]}_N")))
    c = EA.load_asset(W+"/Materials/M_JF_Crystal"); M["@Crystal"] = c
    uv = lambda m: (X(m,unreal.MaterialExpressionTextureCoordinate,-900,0),"")
    glow("M_JF_Slash","float a=saturate(1-A.x); return lerp(float3(.25,1.5,1.7),float3(2.4,3.0,3.2),pow(A.y,6))*a;",lambda m: {"A":uv(m)},BM.BLEND_ADDITIVE,"float a=pow(saturate(1-A.x),1.7); return a*(.10*A.y*A.y+.55*pow(A.y,7));",True); glow("M_JF_Spark","return float3(9,4.6,1.2);",lambda m: {"A":uv(m)},two=True); return M
def option(skin):
    o = unreal.FbxImportUI(); K = unreal.FBXImportType.FBXIT_SKELETAL_MESH if skin else unreal.FBXImportType.FBXIT_STATIC_MESH
    for k, v in (("automated_import_should_detect_type",False),("mesh_type_to_import",K),("original_import_type",K),("import_as_skeletal",skin),("import_mesh",True),("import_animations",False),("import_materials",False),("import_textures",False),("create_physics_asset",False)): o.set_editor_property(k,v)
    d = o.get_editor_property("skeletal_mesh_import_data" if skin else "static_mesh_import_data"); d.set_editor_property("normal_import_method",unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS); d.set_editor_property("vertex_color_import_option",unreal.VertexColorImportOption.REPLACE)
    if not skin: d.set_editor_property("auto_generate_collision",False); d.set_editor_property("combine_meshes",True)
    else: d.set_editor_property("use_t0_as_ref_pose",False)
    return o
def meshes(M):
    F = os.path.join(WP,"fbx")
    for f in sorted(os.listdir(F)):
        n = f[:-4]; skin = n.startswith("SK_"); dest = WD+("/Arms" if skin else "/Cloth_Rack" if "Rack" in n else "/Moonfall"); r = fetch(os.path.join(F,f),dest,option(skin)); a = next((EA.load_asset(p) for p in r if isinstance(EA.load_asset(p),(unreal.SkeletalMesh,unreal.StaticMesh))),None)
        if not a: say("NO MESH",f); continue
        if skin:
            L = list(a.get_editor_property("materials")); say("slots",[str(s.get_editor_property("imported_material_slot_name")) for s in L])
            for s in L: k = str(s.get_editor_property("imported_material_slot_name")).replace("M_Weapon_",""); s.set_editor_property("material_interface",M.get(k) or M["Skin"])
            a.set_editor_property("materials",L)
        else:
            k = SW["parts"].get(n) or ("Oak" if "Frame" in n else "Dark_Steel"); a.set_material(0,M[k])
            if "Rack_Frame" in n: a.get_editor_property("body_setup").set_editor_property("collision_trace_flag",unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        EA.save_loaded_asset(a); say(n,dest)
def data():
    d = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()),"JonF","Data"); shutil.copy2(os.path.join(WP,"Moonfall_Moves.txt"),d); F = os.path.join(WP,"sounds"); [fetch(os.path.join(F,f),G+"/Sounds") for f in sorted(os.listdir(F)) if f.endswith(".wav")]; say("moves and sounds")
def racks(M):
    LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); AS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not LS.load_level(G+"/Maps/Slash_Test"): raise RuntimeError("no test yard")
    [AS.destroy_actor(a) for a in AS.get_all_level_actors() if str(a.get_actor_label()).startswith("Cloth_Rack")]; V = unreal.Vector
    for i, (x, y, yaw, k) in enumerate(((60,-430,0,"Cloth_Linen"),(60,430,180,"Cloth_Red"),(-210,0,90,"Cloth_Teal"),(300,-430,0,"Leather"))):
        a = AS.spawn_actor_from_class(unreal.load_class(None,"/Script/JonF.JfRack"),V(x,y,0),unreal.Rotator(yaw=yaw)); a.set_actor_label(f"Cloth_Rack_{i+1:02d}"); a.set_folder_path("Cloth_Racks"); a.set_editor_property("look",M[k]); a.set_editor_property("bLeather",k == "Leather"); c = a.get_editor_property("frame"); c.set_static_mesh(EA.load_asset(WD+"/Cloth_Rack/SM_Cloth_Rack_Frame"))
        h = AS.spawn_actor_from_object(EA.load_asset(WD+"/Cloth_Rack/SM_Cloth_Rack_Hooks"),V(x,y,0),unreal.Rotator(yaw=yaw)); h.set_actor_label(f"Cloth_Rack_{i+1:02d}_Hooks"); h.set_folder_path("Cloth_Racks"); h.static_mesh_component.set_collision_profile_name("NoCollision"); h.attach_to_actor(a,"",unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,unreal.AttachmentRule.KEEP_WORLD,False)
    say("cloth racks, level saved",LS.save_current_level())
try:
    data()
    if ONLY != "data":
        M = looks()
        if ONLY != "level": meshes(M)
        racks(M); EA.save_directory(WD,False,True)
    say("ALL DONE")
except Exception: say("FAILED",traceback.format_exc())
LOG.close(); os.environ.get("JONF_KEEP") or unreal.SystemLibrary.quit_editor()
