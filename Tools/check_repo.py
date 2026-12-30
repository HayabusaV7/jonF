"""Checks labels, databases, patch notes, rule IDs and secrets. Exits 1 on a problem."""
import csv
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_changelog import ROOT, TYPES, build

LABEL = re.compile(r"^(SK|SM|M|MI|T|NS|PA|BP|AN|AM|LS|S|L)_[A-Za-z0-9]+(_[A-Za-z0-9]+)*$")
RULE = re.compile(r"\b(?:TEAM|ART|CHR|PHY|WPN|CIN|WLD|PRP|GFX|PRF|SND|DEV|SAFE|SUG)-\d+\b")
SECRET = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|\bsk[-_][A-Za-z0-9_-]{20,}|BEGIN [A-Z ]*PRIVATE KEY)")
CATEGORIES = {"locomotion", "melee", "gun", "death", "cutscene", "cinematic", "world", "face"}
SUPPORT = re.compile(r"^(floor|wall|ceiling|prop:.+)$")


def read(name):
    with open(ROOT / "Data" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def files(top):
    """Every file under top. Never enters a private Superbot folder (TEAM-7)."""
    for folder, dirs, names in os.walk(top):
        dirs[:] = [d for d in dirs if "superbot" not in d.lower() and d != ".git"]
        for name in names:
            if "superbot" not in name.lower():
                yield Path(folder) / name


def main():
    bad = []
    for name in ("assets.csv", "animation_database.csv"):
        seen = set()
        for n, row in enumerate(read(name), 2):
            label = row["label"]
            if not LABEL.match(label):
                bad.append(f"{name} line {n}: bad label '{label}'")
            if label in seen:
                bad.append(f"{name} line {n}: duplicate label '{label}'")
            seen.add(label)
            if name == "animation_database.csv" and row["category"] not in CATEGORIES:
                bad.append(f"{name} line {n}: unknown category '{row['category']}'")
            if name == "assets.csv" and row["sector"] == "world" and not SUPPORT.match(row["support"] or ""):
                bad.append(f"{name} line {n}: '{label}' does not say what holds it up")

    notes = json.loads((ROOT / "Data/patch_notes.json").read_text(encoding="utf-8"))
    for e in notes["entries"]:
        for c in e["changes"]:
            if c["type"] not in dict(TYPES):
                bad.append(f"patch_notes.json {e['version']}: unknown type '{c['type']}'")
    log = ROOT / "CHANGELOG.md"
    if not log.exists() or log.read_text(encoding="utf-8") != build():
        bad.append("CHANGELOG.md is out of date: run Tools/build_changelog.py")

    rules = set(re.findall(r"^- \*\*([A-Z]+-\d+)\*\*", (ROOT / "Docs/RULEBOOK.md").read_text(encoding="utf-8"), re.M))
    skip = {".git", "Blender", "Exports", "Audio", "Unreal"}
    for p in files(ROOT):
        rel = p.relative_to(ROOT)
        if not p.is_file() or rel.parts[0] in skip or p.suffix not in {".md", ".json", ".csv", ".py", ".txt", ".ini"}:
            continue
        text = p.read_text(encoding="utf-8")
        if SECRET.search(text):
            bad.append(f"{rel}: looks like it contains a secret key")
        for rid in set(RULE.findall(text)) - rules:
            bad.append(f"{rel}: rule {rid} does not exist")

    print("\n".join(bad) if bad else f"All checks passed ({len(rules)} rules)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
