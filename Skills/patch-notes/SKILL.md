---
name: patch-notes
description: Write a Jon F patch note after any change to the game, assets or rules.
---

# Patch notes

1. Add an entry at the top of `entries` in `Data/patch_notes.json`: `version`, `date`, `title`, `changes`.
2. Each change has a `type` (`added`, `changed`, `fixed`, `removed`), a `text` and optional `for_ai` notes.
3. `text` is for players: short, plain, no file names. `for_ai` is for models: labels, paths, rule IDs and anything left unfinished.
4. Raise the last number for fixes, the middle number for new features.
5. Run `python Tools/build_changelog.py`. Never edit `CHANGELOG.md` by hand.
