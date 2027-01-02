# Decisions

| Date | Decision | Why |
|---|---|---|
| 2026-12-28 | Unreal project is named `JonF`; players see "Jon F" | Unreal does not allow spaces in project names |
| 2026-12-28 | Repo is public, without game files for now | Owner asked for public; game files are large and would be exposed |
| 2026-12-28 | Patch notes live in one JSON file | The game and GitHub always match |
| 2026-12-28 | Ray tracing stays supported, as an option | Owner rule GFX-1 |
| 2026-12-28 | First-person game | Owner |
| 2026-12-28 | First weapon is a pistol | Owner |
| 2026-12-28 | Strong pixel look to start | Owner; comparison renders requested |
| 2026-12-28 | "Jon F" is a placeholder name, with a Duke Nukem style attitude | Owner. Attitude only: own lines, voice and design |
| 2026-12-29 | Clay Engine first, Unreal kept as a backup | Owner asked to use Clay for the cel-shaded look. Final choice after the test room |
| 2026-12-29 | Clay project lives in `E:\Game Dev\Jon F\Clay` | Owner did not pick; safest option, easy to move |
| 2026-12-29 | OpenGame characters are used for townsfolk and test animations only | Their clothes are fused to the body, which breaks CHR-1, and the files may not be shared |
| 2026-12-29 | Added the 28 `blender-*` skills to `Skills/` | Owner approved. MIT license; code scanned before adding |
| 2026-12-29 | One measured head shape for every character, in `Docs/HEAD_GUIDE.md` (ART-9) | Owner sent a reference sheet for this chin and all future chins |
| 2026-12-29 | One measured female base body, 6.5 heads tall, petite adult (ART-10) | Owner sent body sheets and asked for chin-level quality. Shape needs approval |
| 2026-12-29 | The base body is a skill with body types, dials and seeded random bodies | Owner asked for a body skill with room for upgrades and different character styles |
| 2026-12-29 | Cut faces are clean cartoon rings with no blood, for now | Claude's choice for the first test. The owner has not ruled on blood yet |
| 2026-12-29 | Every model we make can be sliced anywhere, and the check is built into each build | Owner: "anything can be sliced. Not just specific parts" and "ensure all models have that built into them" |
| 2026-12-29 | Slicing tests use only models we make or the owner uploads | Owner asked. The three OpenGame characters are not part of the slicing work |
| 2026-12-29 | Hair becomes a skill. The second new character is a horned guild smith | Owner sent four hair sheets and asked for a character different from the mouse. Design needs approval |
| 2026-12-29 | Bust sizes and shapes come from three sheets, proportions only. The sheets are not saved in the repo or on the PC | Owner asked for shapes, sizes and variation, no explicit parts, no character designs |
| 2026-12-29 | Female models first, male base later | Owner: females are harder to get right |
| 2026-12-29 | Two soft-body feels: HUMAN (chest and backside only, realistic) and SLIME (whole body, jello) | Owner: jello is for a slime enemy, not for people |
| 2026-12-29 | Use agents: one builds, another checks | Owner: "Ensure we are using agents please" |
| 2026-12-29 | Natural chest shape is shown in a thin opaque bodysuit with no support, not bare or censored | Claude's choice. Underwear is the last layer (SAFE-2). The owner can judge shape and droop through it |
| 2026-12-29 | **The game is made in Unreal, models in Blender.** Clay is retired. No phone or web version, not even for demos | Owner: "No phone demo, no phone at all, this is a steam game built on unreal and models built in blender" |
| 2026-12-29 | Our own cutter in C++ instead of Unreal's slicing plugins | It keeps clothes, hair and gear as separate parts and paints clean cut faces. Same rules as the Python version |
| 2026-12-29 | The test sword is a test prop, not a game weapon | WPN-1: weapons are approved one at a time |
| 2026-12-29 | Light hits cut only armor and clothes. Heavy hits go through everything | Owner picked it |
| 2026-12-29 | Clothes and armor that come off stay on the ground until the player leaves the level | Owner picked it |
| 2026-12-29 | Blood on cuts is a setting, on or off. The default is off until the owner says otherwise | Owner picked the setting. The default is Claude's choice |
| 2026-12-29 | Nedo and the Venice AI skills are part of the toolbox. Venice pictures are references, not finished game art, and paid jobs need a price and a yes first | Owner asked for both. The limits are Claude's choice |
| 2026-12-29 | Every finished character gets a character sheet, whatever tool made it (ART-12) | Owner sent two example sheets. We use the method only. The pictures are other people's work and are not saved here |
| 2026-12-29 | Sheets show only the head of the first three Brawler versions | Their body was about 5 heads tall, under our limit of 6 (SAFE-1) |
| 2026-12-29 | Claude never enters anything labeled Superbot (TEAM-7) | Owner's rule. It holds private assets |
| 2026-12-30 | The Scout matches her Venice reference sheet closely, body and chin included. She has her own body shape and head outline, not the shared ones. Do not "correct" her | Owner: "use a body base more close to the ref image. Same with chin." All other women keep the shared base and chin |
| 2026-12-30 | Characters are built reference first: design sheet, then body, face and hair sheets and 360 videos, then fit the model to the outlines and measure it. See `Skills/reference-to-model/SKILL.md` | Owner asked for it for body, face and hair, and said "Let's turn this into a skill as I like the results" |
| 2026-12-30 | Revamp: the Brawler and the Smith get new design sheets and are rebuilt with `Skills/reference-to-model`, hair included. Smooth paint like the Scout replaces strong pixels on characters | Owner: "redo the current models to be more like so with ref sheets and videos. Same with hair. We are revamping." |
| 2026-12-30 | The new design sheets of the Brawler and the Smith are approved: `Tools/brawler/references/design.webp` and `Tools/smith/references/design.webp`. Both are rebuilt from their sheets: body, face, hair, then clothes | Owner: "Yes you may" |
| 2026-12-31 | The tavern `L00_Tavern` is level 0 and the test room for now | Owner |
| 2026-12-31 | Level 0 uses live light (Lumen). A baked version comes later | Claude's choice. GFX-1 asks for both |
| 2026-12-31 | After a deadly slice the main body keeps doing its animation for a random 1 to 4 seconds, slows down, stumbles, then the knees give out. Every deadly slice, and it does no damage | Owner: "To replicate the body not realizing it died" |
| 2026-12-31 | Claude's Unreal copy lives in `D:\JonF_Claude`, and its editor may stay open while Claude works. Only one Unreal of Claude's at a time, because another agent has its own open | Owner picked both to save time |
| 2026-12-31 | Tests are shown rough and early. Characters and levels get full polish first. Several helpers at once only for big jobs | Owner picked it |
| 2026-12-31 | Edits only redo the parts that need it, never a whole character (TEAM-8) | Owner |
| 2026-12-31 | An arm alone is not a deadly loss: she goes on moving | Claude's choice, the owner only decided on deadly slices |
| 2027-01-01 | Characters walk around and do random things by themselves: poses, yawns, faces and more | Owner: "Give them stuff to do" |
| 2027-01-01 | The owner drops his own animations in `Animations/Drop`. Actor 1 is always the NPC, Actor 2 is always the player | Owner |
| 2027-01-01 | In the test yard they stand still at first, so cutting tests stay the same. Key M turns it on or off | Claude's choice |
| 2027-01-01 | The Brawler, the Smith and the Scout talk, with their own personality. Brawler: cheeky London pit fighter. Smith: deep, dry, deadpan German accent. Scout: sly Irish guide | Owner: "Add voice lines to them using eleven labs please, give them personality". Claude picked the voices and wrote the lines, not approved yet |
| 2027-01-01 | Voices stay at normal speed and pitch in slow motion | Claude's choice, so lines stay clear |
| 2027-01-01 | The sword comes before the pistol and has a light attack, a heavy attack and a stab | Owner: "add a more detailed sword with proper animation like skyrim" |
| 2027-01-01 | A hand mode that moves freely, pulls fabric and tears it, for cloth tests. Underwear and skin cannot be held | Owner asked for the hand. The limit is SAFE-2 |
| 2027-01-01 | The player gets no body model, only hands and forearms | Owner: "player doesnt' need to be modeled" |
| 2027-01-01 | The tavern uses live light (Lumen). Ray tracing is an option on key K. A baked version is still missing, so GFX-1 is only half done | Owner asked that the tavern follows the lighting rules |
| 2027-01-01 | Characters take the real light of the room, and faces keep a bit more painted light so they stay readable | Owner: "also effects lighting on characters models, to really make it immersive" |
| 2027-01-01 | The tavern gets a basement, an upstairs and more rooms with beds. The open roof of the hall stays, so the new rooms are in a wing behind the fireplace wall | Owner: "Enhance tavern, add a basement, and an upstairs, also a few more rooms with beds and whatever you think would be cool" |
| 2027-01-01 | Own bedrooms for the Brawler, the Smith, the Scout and Jon F, a fight pit and a hot spring cave | Claude's choice, not approved yet |
| 2027-01-01 | Blood is on from the start and can be turned off | Owner, on a question card |
| 2027-01-01 | There is a second version of the models with a filter. Claude works only on the version without it and leaves the other alone | Owner: "You are only working on the version that doesn't have those aspects" |
| 2027-01-01 | Everybody gets both walks, everyday and runway, and picks one for each trip | Owner: "I want both" |
| 2027-01-01 | Three stabs in the body kill, one in the head or neck | Claude's choice, easy to change in AJfFighter::Wound |
| 2027-01-01 | The hand touches or rips, with one key to switch. On skin it holds like a magnet | Owner: "It acts like a magnet when on skin" |
| 2027-01-01 | On chest, seat and lap the hand does not stay. She blushes and pushes it away, the second time she is angry | Claude's choice, keeps it safe for work. The owner asked for a blush when the chest is touched by accident |
| 2027-01-01 | A heavy slash goes only as deep as it was charged. Only a blow that kills stops her from talking and moving | Owner: "unless a character is directly killed they shouldn't just close their eyes and stop moving / talking" |
| 2027-01-01 | Fabric and gear on the ground fade after 10 seconds | Owner: "should fade away after 10 seconds to save rendering space" |
| 2027-01-01 | Two alien women, the Singer (deep sea) and the Seer (star-born), both clearly bustier than the others, still slim | Owner: "let's do two characters actually" |
| 2027-01-02 | Tests and films load covered meshes of their own with -JfClean | The project can be switched to other versions of the characters, and Claude works only on the covered one |
