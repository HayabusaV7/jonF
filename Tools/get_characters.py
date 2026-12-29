"""Downloads the OpenGame characters the tavern uses into Clay/assets/opengame.
They are free to use in our game but may not be redistributed, so they are never committed.
License: https://github.com/opengamehq/game-character-database/blob/main/LICENSE.md"""
import json
import urllib.request
from pathlib import Path

CAST = ["qorath-belm", "kethra-vool", "lukas-brenner"]
OUT = Path(__file__).resolve().parent.parent / "Clay/assets/opengame"


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(request, timeout=120).read()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name in CAST:
        info = json.loads(get(f"https://characters.opengame.io/v1/characters/{name}"))
        data = get(info["model_with_animations"]["glb"])
        if data[:4] != b"glTF":
            raise SystemExit(f"{name}: not a model file")
        (OUT / f"{name}.glb").write_bytes(data)
        print(name, len(data) // 1_000_000, "MB")
