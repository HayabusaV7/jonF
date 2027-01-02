"""Brings voice lines into Unreal. Run inside the editor:
UnrealEditor.exe JonF.uproject -ExecutePythonScript="import_voices.py <folder>"      folder: what Tools/audio/voices.py wrote
Sounds go to /Game/JonF/Characters/<Name>/Voice, the lists with the text and the mouths to Content/JonF/Data/<Name>_Voice.txt."""
import unreal, sys, os, json, glob, shutil, traceback
SRC = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("JONF_SRC",""); LOG = open(os.path.join(SRC,"import_log.txt"),"w"); EA = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools()
DATA = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()),"JonF","Data"); os.makedirs(DATA,exist_ok=True)
def say(*a): t = " ".join(str(x) for x in a); LOG.write(t+"\n"); LOG.flush(); unreal.log("JonF "+t)
try:
    for p in sorted(glob.glob(os.path.join(SRC,"*_Voice.json"))):
        with open(p,encoding="utf-8") as f: J = json.load(f)
        w = J["name"]; n = 0
        for l in J["lines"]:
            if not os.path.exists(os.path.join(SRC,l["sound"]+".wav")) and EA.does_asset_exist(f"/Game/JonF/Characters/{w}/Voice/{l['sound']}"): n += 1; continue          # only the new ones need to be in the folder
            t = unreal.AssetImportTask(); t.filename = os.path.join(SRC,l["sound"]+".wav"); t.destination_path = f"/Game/JonF/Characters/{w}/Voice"; t.automated = True; t.replace_existing = True; t.save = True; AT.import_asset_tasks([t]); a = EA.load_asset(f"{t.destination_path}/{l['sound']}")
            if not isinstance(a,unreal.SoundWave): say("NOT IMPORTED",l["sound"]); continue
            a.set_editor_property("looping",False)
            try: a.set_editor_property("sound_class_object",EA.load_asset("/Engine/EngineSounds/Voice") or a.get_editor_property("sound_class_object"))
            except Exception as e: say("no sound class",e)
            EA.save_loaded_asset(a); n += 1
        out = os.path.join(DATA,w+"_Voice.txt"); new = {l["id"] for l in J["lines"]}                                   # lines that were there before stay
        if os.path.exists(out):
            with open(out,encoding="utf-8") as f: J["lines"] = [l for l in json.load(f)["lines"] if l["id"] not in new]+J["lines"]
        with open(out,"w",encoding="utf-8") as f: json.dump(J,f,indent=1,ensure_ascii=False)
        say(w,n,"of",len(J["lines"]),"lines")
    say("ALL DONE")
except Exception: say("FAILED",traceback.format_exc())
LOG.close(); os.environ.get("JONF_KEEP") or unreal.SystemLibrary.quit_editor()
