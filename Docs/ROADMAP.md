# Roadmap

Finish each stage and get the owner's approval before starting the next.

| Stage | What gets built | Done when |
|---|---|---|
| 0 Foundation | Repo, rules, agents, connections | The repo is live and every model can read it |
| 1 Test room | Playable character, dev menu, small gray room | You can move, jump, spawn a prop and load a level from the menu |
| 2 Style proof | One character and one prop, from concept art | The owner approves the look in Unreal, not only in Blender |
| 3 Body proof | Layers, damage states, jiggle, cloth on that character | Armor breaks to shirt to underwear with no clipping |
| 4 First weapon | One gun, with full reload, sound and aim feel | The owner says it feels satisfying |
| 5 Sword and slicing | Lunge lock-on, slow motion, cut-anywhere prototype | An enemy splits along the blade path and falls apart correctly |
| 6 First level | One complete level with lighting, sound and a cutscene | It plays start to finish at a steady frame rate |
| 7 The rest | Weapons and levels one at a time, dungeons, character maker | About 12 finished levels |
| 8 Steam | Store page, content survey, builds, testing | Release |

## Hardest parts, tested early
1. **Cut-anywhere slicing** together with separate clothing layers. Unreal has the mesh-cutting tools, but not a finished system for this.
2. **Soft bodies, cloth and slicing at the same time** on an 8 GB card. Expect a limit on how many full-detail characters are on screen.
3. **Baked and dynamic lighting in one game.** Hand-built levels can use baked light. Procedural dungeons cannot, because they do not exist until the game runs. Choose per level.
4. **Planar reflections** draw the scene again. Use at most one at a time and cheaper reflections elsewhere.

## Waiting on the owner
- [x] Style references for the characters (2026-12-28)
- [ ] How visible the pixels are, and where outlines go (`Docs/ART_GUIDE.md`)
- [ ] First person or third person?
- [ ] Who is Jon F, and where does the game take place?
- [ ] Solo or multiplayer?
- [ ] Which weapon comes first?
- [ ] Approve or reject the suggestions in rulebook section 13
