# Roadmap

Finish each stage and get the owner's approval before starting the next.

| Stage | What gets built | Done when |
|---|---|---|
| 0 Foundation | Repo, rules, agents, connections | The repo is live and every model can read it |
| 1 Test room | First-person player with visible arms and body, dev menu, small gray room | You can move, jump, spawn a prop and load a level from the menu |
| 2 Style proof | One character and one prop, from concept art | The owner approves the look in Unreal, not only in Blender |
| 3 Body proof | Layers, damage states, jiggle, cloth on that character | Armor breaks to shirt to underwear with no clipping |
| 4 First weapon | The pistol, with full reload, sound and aim feel | The owner says it feels satisfying |
| 5 Sword and slicing | Lunge lock-on, slow motion, cut-anywhere prototype | An enemy splits along the blade path and falls apart correctly |
| 6 First level | One complete level with lighting, sound and a cutscene | It plays start to finish at a steady frame rate |
| 7 The rest | Weapons and levels one at a time, dungeons, character maker | About 12 finished levels |
| 8 Steam | Store page, content survey, builds, testing | Release |

## Enemy ideas
- **Slime:** the owner likes the full-body jello from the first soft-body test. Keep it as a slime enemy you can fight. The feel is saved as `SLIME` in `Tools/shared/jelly.py`, and `Tools/slicing/jelly_show.py` shows it. The design is not started.

## Hardest parts, tested early
1. **Cut-anywhere slicing** together with separate clothing layers. Unreal has the mesh-cutting tools, but not a finished system for this.
2. **Soft bodies, cloth and slicing at the same time** on an 8 GB card. Expect a limit on how many full-detail characters are on screen.
3. **Baked and dynamic lighting in one game.** Hand-built levels can use baked light. Procedural dungeons cannot, because they do not exist until the game runs. Choose per level.
4. **Planar reflections** draw the scene again. Use at most one at a time and cheaper reflections elsewhere.

## Waiting on the owner
- [x] Style references for the characters (2026-12-28)
- [x] Strong pixels to start (2026-12-28). Comparison renders to confirm
- [ ] Outlines on everything, or characters only?
- [x] First person (2026-12-28)
- [x] Jon F is a placeholder name for the main character: Duke Nukem style attitude (2026-12-28)
- [x] An alien planet with aliens and humans, medieval guilds and taverns (2026-12-29)
- [x] The pistol is a sleek sci-fi sidearm (2026-12-29)
- [ ] Approve the pistol design and feel
- [ ] Approve the girl, version 2
- [ ] Stay in Clay Engine, or go back to Unreal?
- [ ] Final name for the main character
- [ ] Solo or multiplayer?
- [x] The pistol comes first (2026-12-28)
- [ ] Approve or reject the suggestions in rulebook section 13

## Clay Engine: what it covers
Checked against Clay 0.5.14 on 2026-12-29.

| Rule | In Clay |
|---|---|
| Cel shading, ink lines, pixels | Working |
| Light shafts, fog, color grade | Working |
| Slow motion, spring bones for hair and soft bodies | Working |
| Depth of field, bloom, water and flat mirrors, baked lightmaps | Built in, not used yet |
| Slicing with capped cuts | Built in for solid models. Cutting an animated character still needs a prototype |
| Procedural levels, saved games, Steam builds, controllers | Supported |
| Ragdolls | Physics joints exist. The ragdoll itself has to be built |
| Cloth | Nothing in the docs. Spring bones can fake capes and skirts |
| Ray tracing | Nothing in the docs |
