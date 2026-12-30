# Guild smith (SK_Smith)

A tall, strong enchanter with small horns. Original design, adult. She uses the `strong` body type, seed 5, with the dials in `smith.json`.

| File | What it does |
|---|---|
| `smith.json` | Her body dials |
| `body.py` | Loads that body and adds hair bones |
| `smith.py` | Outfit, horns, hair and colors. Run it to write `smith.npz` |
| `versions.json`, `versions/`, `faces/` | Her history, texts and extra faces for the character sheet: `python Tools/shared/model_sheet.py sheet Tools/smith out.png` |

The trousers come from `trousers()` in `Tools/brawler/kit.py`. The build stops if underwear shows. After a change to clothes, also run `python Tools/shared/check_cover.py Tools/smith/smith.npz` for the poses.

Face, skin and underwear come from `Tools/brawler/kit.py` and `paint.py`. Hair comes from `Tools/shared/hair.py`. Render with `Tools/shared/character_render.py`.
