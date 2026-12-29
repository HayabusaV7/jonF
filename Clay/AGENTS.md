# Jon F in Clay Engine

Read the project rules first: `../AGENTS.md`. Then `.clay/AGENTS.md`, which Clay writes to match the installed version.

- Play: double-click `Play Jon F.bat`, or run `clay run` here.
- Check code: `clay check`. Test play: `clay test tests/play.ts`. Pictures: `clay test tests/look.ts --size 1280x720`.
- Tuning numbers are in `src/settings.ts`. Keep them there.
- `src/core/toon.ts` holds the cel-shading bands. `src/core/view.ts` holds ink lines, light shafts and color grade.
- Build hard-surface models with `clay/modeling`. Characters come in as GLB from `Tools/girl`.
- Every mesh needs a label. World pieces are placed by their underside, so they sit on what is below them.
- First-time setup on a new PC: run `clay new` in an empty folder, copy these files over it, then run `python ../Tools/get_characters.py`.
- Never use `clay publish --share-source`. It would license the code to everyone.
