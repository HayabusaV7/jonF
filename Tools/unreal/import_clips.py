"""Brings clips into Unreal without touching meshes, materials or levels. Takes seconds. Run inside the editor:
UnrealEditor.exe JonF.uproject -ExecutePythonScript="import_clips.py <folder>"      folder: what export_clips.py wrote, or Animations/Ready
From export_clips.py: AN_<Name>_*.fbx and <Name>_Moves.json go to /Game/JonF/Characters/<Name>.
From Animations/Ready: the owner's own clips go to /Game/JonF/Characters/<Name>/Drop, and the player's to /Game/JonF/Characters/Player/Drop. The list the game reads is Content/JonF/Data/<Name>_Drop.txt."""
import unreal, sys, os, json, glob, shutil, traceback
SRC = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("JONF_SRC",""); LOG = open(os.path.join(SRC,"import_log.txt"),"w"); G = "/Game/JonF/Characters"; EA = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
DATA = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()),"JonF","Data"); os.makedirs(DATA,exist_ok=True)
def say(*a): t = " ".join(str(x) for x in a); LOG.write(t+"\n"); LOG.flush(); unreal.log("JonF "+t)
def clip(path, dest, who):
    mesh = EA.load_asset(f"{G}/{who}/SK_{who}")
    if not mesh: say("NO MESH for",who,"import her first"); return None
    o = unreal.FbxImportUI(); [o.set_editor_property(a,b) for a, b in (("automated_import_should_detect_type",False),("mesh_type_to_import",unreal.FBXImportType.FBXIT_ANIMATION),("original_import_type",unreal.FBXImportType.FBXIT_ANIMATION),("import_mesh",False),("import_animations",True),("skeleton",mesh.get_editor_property("skeleton")))]
    t = unreal.AssetImportTask(); t.filename = path; t.destination_path = dest; t.automated = True; t.replace_existing = True; t.replace_existing_settings = True; t.save = True; t.options = o; AT.import_asset_tasks([t]); q = [EA.load_asset(str(p)) for p in t.get_editor_property("imported_object_paths")]; a = next((z for z in q if isinstance(z,unreal.AnimSequence)),None)
    if not a: say("NOT IMPORTED",path); return None
    EA.save_loaded_asset(a) or say("NOT SAVED",a.get_path_name()); say(a.get_path_name(),round(a.get_play_length(),2),"s"); return a
try:
    ready = os.path.join(SRC,"Ready.json")
    if os.path.exists(ready):
        with open(ready,encoding="utf-8") as f: R = json.load(f)
        L = {}
        for v in R.values():
            w = v["who"]; a = clip(os.path.join(SRC,v["file"]),f"{G}/{w}/Drop","Brawler" if w == "Player" else w)
            if a: L.setdefault(w,[]).append(dict(name=v["name"],seconds=v["seconds"],loop=v["loop"],speed=v["speed"],near=1.0,likes=1.0,faces=[],pair=v.get("pair")))
        for w, c in L.items():
            with open(os.path.join(DATA,w+"_Drop.txt"),"w",encoding="utf-8") as f: json.dump(dict(name=w,clips=c),f,indent=1)
    for p in sorted(glob.glob(os.path.join(SRC,"*_Moves.json"))):
        with open(p,encoding="utf-8") as f: J = json.load(f)
        w = J["name"]; n = 0
        for c in J["clips"]:
            q = os.path.join(SRC,f"AN_{w}_{c['name']}.fbx"); n += bool(os.path.exists(q) and clip(q,f"{G}/{w}",w))
        shutil.copy2(p,os.path.join(DATA,w+"_Moves.txt")); say(w,n,"of",len(J["clips"]),"clips")
    say("ALL DONE")
except Exception: say("FAILED",traceback.format_exc())
LOG.close(); os.environ.get("JONF_KEEP") or unreal.SystemLibrary.quit_editor()
