"""Builds CHANGELOG.md from Data/patch_notes.json. Run from anywhere."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TYPES = [("added", "Added"), ("changed", "Changed"), ("fixed", "Fixed"), ("removed", "Removed")]


def build():
    data = json.loads((ROOT / "Data/patch_notes.json").read_text(encoding="utf-8"))
    out = [f"# {data['game']} patch notes", "", "Built from `Data/patch_notes.json`. Do not edit by hand.", ""]
    for e in data["entries"]:
        out += [f"## {e['version']}: {e['title']}", f"_{e['date']}_", ""]
        for key, name in TYPES:
            items = [c for c in e["changes"] if c["type"] == key]
            if items:
                out += [f"**{name}**", ""] + [f"- {c['text']}" for c in items] + [""]
        notes = [c["for_ai"] for c in e["changes"] if c.get("for_ai")]
        if notes:
            out += ["**Notes for AI models**", ""] + [f"- {n}" for n in notes] + [""]
    return "\n".join(out).rstrip() + "\n"


if __name__ == "__main__":
    (ROOT / "CHANGELOG.md").write_text(build(), encoding="utf-8", newline="\n")
    print("CHANGELOG.md updated")
