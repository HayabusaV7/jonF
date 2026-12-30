"""Says how each part of an outfit is worn, so a blade can take a character's clothes apart layer by layer (CHR-10).
python layer_data.py <character.npz> <Name_Parts.json>      adds the layer fields to a parts list that already exists. export_fbx.py does the same on every export
Each clothing part gets four words, and each garment one row in "layers":
  garment   the piece of clothing it belongs to, such as Top. Empty for skin, hair, ears and other things that are part of the body
  role      cloth: bends, or stays stiff if the garment is a plate   strap: holds the garment up   ride: small hard bit that rides along, such as a buckle
  on        for a ride: the part it is fixed to, by number   (the spot is found where the two touch)
  layers    name, stuff (cloth, leather, plate), layer (0 is underwear, higher lies further out), under (a belt that presses it against her), clips (where a plate is fixed)
A new character works by itself if her parts use these names. For anything else, put garment, role and on (a part name) into the part's own entry, and layers into the npz "meta"."""
import json, re, sys, numpy as np
#    garment name, parts that belong to it. First match wins
GARMENT = (("Under",r"Underwear"),("Top",r"Top_"),("Shirt",r"Shirt"),("Dress",r"Dress"),("Pants",r"Pants|Knee_|Shorts|Skirt"),("Apron",r"Apron"),("Jacket",r"Jacket|Coat|Vest"),("Belt",r"Belt|Pouch|Hammer|Holster|Sheath"),("Choker",r"Choker|Necklace|Scarf"),
           (r"Boot_\1",r"Boot_([LR])"),(r"Glove_\1",r"Glove_([LR])"),(r"Wrap_\1",r"Wrap_([LR])"),(r"Pauldron_\1",r"Pauldron_([LR])"),("Chestplate",r"Chestplate|Breastplate"),("Harness",r"Harness|Map_"),("Cape",r"Cape"))
LAYER = {"Under":0,"Top":1,"Shirt":1,"Dress":1,"Pants":1,"Apron":2,"Jacket":3,"Belt":3,"Choker":1,"Boot":2,"Glove":2,"Wrap":1,"Pauldron":4,"Chestplate":4,"Harness":3,"Cape":4}
STUFF = {"Apron":"leather","Belt":"leather","Choker":"leather","Boot":"plate","Glove":"leather","Pauldron":"plate","Chestplate":"plate","Harness":"leather"}          # everything else is cloth. A boot keeps its shape, so it counts as a plate
UNDER = {"Apron":"Belt"}; CLIPS = {"Pauldron":["front","back"],"Chestplate":["left","right"]}
STRAP = r"Strap(s|_[LR])?$"; NOT_STRAP = r"^(Boot|Glove|Belt_Compass)"; RIDE = r"Pocket|Stud|Buckle|Pouch|Charm|Knee|Rivet|Rune|Hammer|Ridge|Button|Badge|Compass|Clasp|Map_"
#    what a ride is fixed to. First match that exists wins, else the garment's main part
ON = ((r"(.*Pocket_[LR])_Flap",r"\1"),(r"(.*Pocket_[LR])_Stud",r"\1_Flap"),(r"(Pouch_\d+)_Flap",r"\1"),(r"(Pouch_\d+)_Stud",r"\1_Flap"),(r"(Belt_Buckle)_.*",r"\1"),(r"(Choker_Charm)_.*",r"\1"),(r"(Knee_[LR])_.*",r"\1"),(r"(Apron_Rune)_.*",r"\1"),
      (r"Hammer_Head_.*","Hammer_Head"),(r"Hammer_Head$","Hammer_Handle"),(r"Hammer_Handle","Hammer_Loop"),
      (r"(Pouch_\d+)_(Rib_[AB]|Loop)",r"\1"),(r"(Belt_Compass)_.*",r"\1"),(r"(Belt_Compass|Belt_Buckle|Pouch_\d+)$","Belt"),(r"(Harness_Buckle_\d+)_Pin",r"\1"),(r"(Cape_Clasp)_.*",r"\1"),(r"Cape_Clasp$","Cape_Hood"),
      (r"(Map_Tube_\d+)_.*",r"\1"),(r"Map_Tube_2","Map_Tube_1"),(r"(Map_Band_\d+_Buckle)_.*",r"\1"),(r"(Map_Band_\d+)_.*",r"\1"),(r"Map_Band_Tail","Map_Band_2"),(r"Map_Band_\d+","Map_Tube_1"))
def layers(parts, extra=None):
    """parts: dicts with a name, and garment, role, on if the builder already set them. Returns the fields for every part, and the garments."""
    names = [p["name"] for p in parts]; out = []; seen = {}
    for p in parts:
        n = p["name"]; g = p.get("garment"); m = None
        if g is None:
            for k, pat in GARMENT:
                m = re.match(pat,n)
                if m: g = m.expand(k) if "\\" in k else k; break
        out.append(dict(garment=g or "",role=p.get("role") or ("" if not g else "strap" if re.search(STRAP,n) and not re.match(NOT_STRAP,n) else "ride" if re.search(RIDE,n) else "cloth"),on=-1)); g and seen.setdefault(g,[]).append(n)
    for p, o in zip(parts,out):
        if o["role"] != "ride": continue
        want = [p["on"]] if p.get("on") else [m.expand(r) for a, r in ON for m in [re.match(a,p["name"])] if m]; main = next((n for n in seen[o["garment"]] if out[names.index(n)]["role"] == "cloth"),None); o["on"] = names.index(next((n for n in want+[main] if n in names and n != p["name"]),p["name"]))
        if names[o["on"]] == p["name"]: o["on"] = -1; o["role"] = "cloth"          # nothing to sit on, so it is a garment of its own
    rows = {}
    for g in seen: k = g.split("_")[0]; rows[g] = dict(name=g,stuff=STUFF.get(k,"cloth"),layer=LAYER.get(k,2),under=UNDER.get(k,"") if UNDER.get(k) in seen else "",clips=CLIPS.get(k,[]))
    for r in extra or []: rows.setdefault(r["name"],dict(name=r["name"],stuff="cloth",layer=2,under="",clips=[])).update(r)
    return out, list(rows.values())
if __name__ == "__main__":
    M = json.loads(bytes(np.load(sys.argv[1])["meta"]).decode()); J = json.load(open(sys.argv[2])); add, rows = layers(M["parts"],M.get("layers")); assert [p["name"] for p in J["parts"]] == [p["name"] for p in M["parts"]], "the parts list belongs to another character"
    for p, a in zip(J["parts"],add): p.update(a)
    J["layers"] = rows; json.dump(J,open(sys.argv[2],"w"),indent=1)
    for r in rows: print(r["name"],r["stuff"],r["layer"],r["under"],r["clips"],[(p["name"],p["role"],J["parts"][p["on"]]["name"] if p["on"] >= 0 else "") for p in J["parts"] if p["garment"] == r["name"]])
