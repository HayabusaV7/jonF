# Jon F patch notes

Built from `Data/patch_notes.json`. Do not edit by hand.

## 0.1.37: Two visitors from far away
_2027-01-02_

**Added**

- The Singer: a deep-sea alien with violet skin, fin ears and jelly tendrils for hair. She sings in the tavern.
- The Seer: a star-born alien with indigo skin full of stars, four horns, a tail and hair that ends in fire. She tells fortunes and sells stolen goods.
- Both have their own voices: 75 lines. They greet you, joke, argue with the others, and answer the Brawler, the Smith and the Scout.
- Both live in the tavern: they walk, sit, wave, laugh, yawn, get hurt and die like the rest. The Singer loves her runway walk.
- The Smith's new lines for being hurt and being touched.

**Changed**

- Blue and violet skin keeps its color under warm lamps.

**Notes for AI models**

- Tools/singer. 115 parts, 112,677 triangles drawn. Glow in the fins.
- Tools/seer. Her feet are sculpted in heels, see step in Tools/anim/rig.py.
- Tools/singer/voice.json and Tools/seer/voice.json. New answers answer_Seer and answer_Singer for the others.
- 20 or 21 clips each from Tools/anim/acts.py. FJfMind::PickStride. Start places in import_tavern.py.
- Kinds hurt, pat, shy, pull, tickle, answer_Singer.
- TONE and the parameter Tone in import_unreal.py. Only changes what is more blue than red and green.

## 0.1.36: A hand that can touch, wounds that stay open
_2027-01-02_

**Added**

- The hand has two ways now. Touch: it is drawn to her like a magnet, follows her shape and slides over her. Rip: it takes fabric and armor as before. Key Tab, or 3 again, switches.
- Every place feels different. A pat on the head or the cheek makes her blush and smile, a belly rub tickles, pulling an ear or the tail makes her angry. On the chest, seat and lap the hand does not stay: she starts, blushes and pushes it away, and the second time she is angry.
- Heavy slashes have a depth. A short hold splits the skin or takes off an arm, a longer one a leg, and only a full bar goes through everything. Quick slashes scratch bare skin.
- Split wounds gape, show flesh, bleed down and the lower edge hangs loose and swings as she moves. Clothes over them open only at the front.
- Nobody just shuts down any more unless the blow kills. Badly hurt, they bend over, hold the wound, limp, wince and keep talking. Losing an arm or a tail is survived. Without a leg she sits on the floor, propped up on one arm, and still talks.
- Crouch: C switches it, left Ctrl holds it. He goes down halfway, fits under things and can cut at the legs.
- 18 new lines for being hurt and being touched, for the Brawler and the Scout. The Smith's are written and get recorded next.

**Changed**

- Clothes and gear on the floor melt away after 10 seconds, so they cost nothing any more. What a hand holds stays.

**Fixed**

- Blood from a small cut, such as a lost horn, no longer draws a stripe across the whole head. A cut tail no longer opens the trousers all the way round.
- The lunge also aims at a badly hurt person and no longer runs past her to the next one.

**Notes for AI models**

- AJfPlayer::MoveTouch in JfHand.cpp looks along his view for her surface, FJfCloud of her. It never reaches out to chest, seat or lap by itself.
- JfTouch.cpp: ZoneAt names the place, Touch answers it. Voice kinds pat, tickle, shy, pull, hurt. Parameters Blush, CheekL, CheekR of the face material.
- AJfPlayer::PowerOf gives square centimeters of flesh, JfCutter::Cut compares them with every lump in the way and returns FJfSplit for what it did not get through.
- Up to three per person. GASH in import_unreal.py moves and paints the skin, AJfFighter::Split and LiveGash keep the wound on her.
- bMaimed, bLegless, Hurt() and OnFloor() in AJfFighter. Clips Limp, HurtIdle and FloorHurt from Tools/anim/acts.py.
- AJfPlayer::LiveCrouch.
- Kinds hurt, pat, shy, pull, tickle. ElevenLabs.
- JfMelt in JfWear.cpp, materials MI_<Who>_<Slot>_Fade. Parts of a body stay.
- Radius in WET follows the size of the cut. FLump::bThin in JfCutter.
- JfSword.cpp uses IsAlive instead of IsWhole.

## 0.1.35: Combat, blood and deaths
_2027-01-01_

**Added**

- 45 new lines for the Brawler, the Smith and the Scout: in a fight, when they are hurt, screams, dying, last words, and what they say when a friend falls.
- They can be killed without being cut apart. A stab hurts: three in the body are deadly, one in the head or neck is enough.
- Four acted deaths: to the knees and forward, onto the back, to the side, and sinking down where she stands. Where she was hit and how much room there is decides which one.
- Bodies that were cut go down in four ways instead of one: both knees, one knee first, stiff like a plank, or staggering backward.
- Blood splatters on floors, walls and furniture, runs down walls, spreads in pools under the fallen, and soaks clothes and skin around a wound.
- Two new walks for everyone: an everyday walk and a runway walk. They pick one for every trip. Key J: both, only everyday, only runway.

**Changed**

- Blood is on from the start. Key B still turns it off, and the game remembers that.

**Fixed**

- Cut pieces no longer fall through the floor into the cellar.
- Lines are no longer cut off by the short stop when the sword lands.

**Notes for AI models**

- Kinds fight, hit, scream, dying, last and fallen in Tools/<who>/voice.json. FJfVoice::Die says scream, dying and last one after the other, as far as the time allows.
- AJfFighter::Wound and Die, 100 life. A light slash on bare skin costs about 16. R puts everybody back.
- Clips Die_Knees, Die_Back, Die_Side, Die_Slump from Tools/anim/acts.py. The Scout has no Die_Back, because of the map tubes on her back.
- FJfGait::EEnd in JfLife. Room() looks for a free way first, so nobody falls through a table.
- AJfGore paints decals with M_JF_Blood_Stain, at most about 260, the oldest goes first. Blood on her is part of her own materials (WET in import_unreal.py), six wounds each. No measurable cost: 11.5 ms with it, 11.6 without.
- Tools/anim/trace_walk.py measured both in reference videos and wrote gaits.json. FJfMind::PickStride. The old walks are gone.
- UJfSettings::Made, so older saved settings switch over once.
- Came with the cellar in 0.1.34. AJfPiece::Tick checks the way of her middle against the floor.
- The voice clock uses real time now, not world time divided by its speed.

## 0.1.34: The whole house
_2027-01-01_

**Added**

- The Two Moons has an upstairs: a hallway in the moonlight and four bedrooms, for the Brawler, the Smith, the Scout and Jon F. Each one shows who lives there.
- New rooms on the ground floor: a stair hall, a snug with a second fireplace, books and a card table, a kitchen behind the bar, and a bunk room for travelers.
- A cellar under it all: a wine cellar, a fight pit with a ring and benches, and a crystal cave with a hot spring.
- Two flights of stairs that walk smoothly.

**Changed**

- Lamps in parts of the house you cannot see are switched off, so the bigger house stays fast.

**Fixed**

- Moonbeams in the hall end at the floor.

**Notes for AI models**

- Tools/world/tavern_wing.py, run by tavern.py after the hall. Floors at -3.2, 0 and 3.2 m. Each piece is separate, labeled and names what holds it up.
- Two walls of the hall became doorways at x -4 and 4. Three barrels and a sack moved out of the way. Nothing else in the hall changed.
- M_JF_Water is see-through, ripples and reflects through Lumen (GFX-6). M_JF_Steam is a few painted sheets.
- SM_Stair_Ramp is an unseen ramp over the steps. -JfTour=walk walks through the house with real collision and reports every place where it gets stuck. -JfTour=rooms takes pictures of all rooms.
- AJfRoom::Zones, filled by ZONES in Tools/unreal/import_tavern.py (PRF-1). They fade, so it does not show.
- beam() in tavern.py. They would have shown in the cellar.

## 0.1.33: Tavern light on everyone
_2027-01-01_

**Added**

- The six candles on tables and shelves give their own warm, flickering light.
- Key K turns ray traced light on or off. The choice is remembered.

**Changed**

- Characters are lit by the tavern itself. Fire, lamps, candles and moonlight color their skin, hair and clothes, and shadows fall on them.

**Notes for AI models**

- Tools/unreal/import_unreal.py toon(): character materials are Default Lit. Real = 0 keeps the painted light (test yard), Real = 1 uses the room. Self = share of painted light that stays, higher on Face and Mask. AJfRoom sets both, AJfFighter::SetLight passes them on.
- Tools/unreal/import_tavern.py CANDLES. Attached to the candle, no shadows. Chandelier candles share the chandelier's lamp.
- UJfSettings::bRays and Apply(), AJfPlayer::ToggleRays. -JfRays turns it on for a test run. Half of GFX-1: a baked version does not exist yet, because r.AllowStaticLighting is off in the project.

## 0.1.32: Moonfall and a free hand
_2027-01-01_

**Added**

- A new sword, Moonfall: fourteen separate parts, a guard shaped like a moon, and glowing ore in the blade.
- Three attacks with first person arms. Light: click, three in a row. Heavy: hold and let go. Stab: V or the mouse wheel button.
- A short step toward whoever you attack, a moment of weight when the blade bites, and sparks on stone and wood.
- Key 3: a free hand. Move it with the mouse, hold the click on fabric to pull it. Pull harder and it tears, thread by thread, until a piece comes off.
- Four frames with test cloth in the yard. Pull, tear, cut or walk through them. R hangs up new ones.
- Sword and fabric sounds, made in code, so they are free to sell.

**Fixed**

- Underwear no longer shows through clothes after a cut, and never has holes.

**Notes for AI models**

- Tools/weapons/sword.py, parts SM_Moonfall_*. Every part is closed. Waiting for the owner's approval (WPN-1).
- Paths of the blade in Tools/weapons/moves.py, baked to Moonfall_Moves.txt. Arms follow by themselves: JfArms.cpp and Tools/weapons/grip.py do the same sums. JfSword.cpp has the feel.
- AJfPlayer::Lunge needs line of sight and walks, so never through walls (WPN-4). Reach went from 240 to 200 cm because the step makes up for it.
- JfHand.cpp. AJfFighter::Pull turns a worn garment into soft cloth, FJfCloth::Strain tears links, AJfGarment::Torn opens the mesh and lets pieces go. Layers with order 0 (underwear) and skin can never be held (SAFE-2).
- AJfRack, Tools/weapons/rack.py, Tools/unreal/import_weapons.py. Level Slash_Test.
- Tools/audio/forge.py
- Cut pieces were drawn 2 cm closer like loose clothes (UV1 + 4, now + 8). JfLayers::Prepare mixed up the torn versions of a garment with the worn one, so some underwear was never uncovered.

## 0.1.31: They found their voices
_2027-01-01_

**Added**

- The Brawler, the Smith and the Scout can talk: 83 recorded lines. The Brawler is a cheeky London pit fighter, the Smith is dry and deadpan, the Scout is a sly Irish guide.
- They greet you, get bored, comment on what they do, and talk to each other. One asks, the other answers.
- They react out loud when you hit, miss, poke or tear something. A deadly cut stops the voice at once.
- Lips follow the recorded words, and the words show on the screen when you are near.
- Voices get quieter and duller with distance, and muffled behind walls.

**Notes for AI models**

- Texts and ElevenLabs voices in Tools/<who>/voice.json. Recorded with eleven_v4, several lines in one take, cut with Tools/audio/voices.py. Sounds S_<Who>_VO_<Id> are not in the repo.
- JfVoice.h/.cpp. Kinds: acts of JfFace (notice, close, swing, clothes, touch, ball, friend, hop, bored, back), clip names (Yawn, SitStool...), talk for key Q, ask_<Name> and answer_<Name>. FJfMind::Choose starts talks up to 8 m away.
- FJfFace::Heard calls FJfVoice::React. Must-lines interrupt, the others wait for a quiet moment (JfQuietUntil is shared by everyone).
- FJfFace::Lips with the mouths from <Who>_Voice.txt. Voices and lips stay at normal speed in slow motion (FJfFace::Pace).
- JfAttenuation in JfVoice.cpp: SND-1, SND-2. Set by numbers, not judged by ear yet.

## 0.1.30: The tavern comes alive
_2027-01-01_

**Added**

- The walks, habits and faces now play in the Unreal tavern. Everyone picks where to go and what to do: stools, fire, windows, rug and bar.
- The folder for your own animations is on the PC, in the project folder under Animations.
- A film mode that follows people around, and a test that cuts them while they are busy.

**Changed**

- The converter is about twice as fast.

**Fixed**

- Nobody reaches into the stone of the fireplace any more when warming her hands.

**Notes for AI models**

- All 46 clips imported with import_clips.py. 17 AJfSpot places from tavern_spots.json. Seven minutes of game time without anyone getting stuck: -JfTour=mind.
- Self-contained: Animations/Converter has its own copy of the tools, because Tools in that folder is older and other models may be using it. Update Converter from this repo after changing drop.py.
- -JfTour=life with -JfSeconds, and -JfTour=mind -JfCuts: 82 swings in two runs, all landed, no crash. Films now run with -benchmark -UseFixedTimeStep -FPS=30, otherwise the game runs in real time while pictures count 1/30 s.
- Spots moved back 20 cm.
- spread() in drop.py looks at fewer points.

## 0.1.29: Things to do
_2027-01-01_

**Added**

- Everyone has her own walk: the Brawler struts, the Smith is heavy and steady, the Scout is light and quick.
- They find things to do by themselves: yawn, look around, wave, scratch their head, fold their arms, talk, laugh, warm their hands at the fire, sit on the floor or on a stool, kneel, and look for something on the floor. The Brawler throws punches at the air, the Smith wipes her brow, the Scout shades her eyes.
- Their faces go with what they do.
- One movement now melts into the next instead of jumping.
- A folder to drop your own animations into: Actor 1 is the NPC, Actor 2 is the player.
- Key M: everyone stops moving around, or starts again.

**Notes for AI models**

- Tools/anim/acts.py, GAIT and walk(). Feet slide less than 1 mm per picture at the speed in the moves list.
- 16 clips for the Brawler and the Smith, 14 for the Scout. bake.py works them out, check.py measures them, export_clips.py writes them. AJfSpot marks places in a level, tavern_spots.json has those of level 0. Playing in Unreal since 0.1.30.
- Faces are listed per clip in acts.py and shown with FJfFace::Calmly. New moods Yawn and Relaxed need no new pictures.
- UJfSoftMesh::Fade and Mix, called through AJfFighter::Blend.
- Animations/README.md is the handoff note. Tools/anim/drop.py converts FBX, BVH and GLB, tested with Mixamo files, a motion capture file and a file with two people.
- FJfMind::bOn. The test yard has it off from the start, bWander on AJfFighter.

## 0.1.28: She has not noticed yet
_2026-12-31_

**Added**

- After a deadly slice the rest of the body keeps doing what it was doing. After 1 to 4 seconds it slows down, stumbles, drops to its knees and falls over. It does no damage.
- Losing only an arm is not deadly: she goes on standing and moving.

**Changed**

- The heaviest cuts now take up to 49 ms instead of 26 ms, one short hitch. A body that goes on costs about 3 to 4 ms per frame. Her tail stays stiff once she lies down.

**Fixed**

- Cut clothes no longer take the inside of an object for the floor.

**Notes for AI models**

- JfLife.h and JfLife.cpp. FJfGait is the timing and the steps, FJfLife bends the hidden skeleton and moves the cut mesh along. AJfPiece::Live starts it, AJfPiece::Drop hands it to the physics.
- bEndless in FJfGait. SpawnPieces calls a cut deadly when head, neck and trunk no longer hang together.
- bFindInitialOverlaps = false in AJfGarment::Tick.
- -JfStress: 101 cuts, 11 of them over 30 ms, waited 0. FJfLife::Begin takes 6 to 10 ms and could move to the background.

## 0.1.27: Hands that work
_2026-12-31_

**Added**

- Edits no longer rebuild a whole character. Only the parts that change are swapped in.

**Changed**

- Wrists and forearms stay within what a real arm can do, and the forearm turns with the hand.
- New standing poses: the Brawler has a real fist and a hand on her hip, the Smith and the Scout let their arms hang naturally.

**Fixed**

- All hands were built backwards: the palm was on the outside, so fingers bent the wrong way. Palms now face the body, fingers close toward them, and the thumb closes across the palm.

**Notes for AI models**

- The sign of S.hn in H() of Tools/female/female_base.py. The hand itself is new too: separate fingers and two pads in the palm.
- Tools/shared/hands.py. Two new helper bones per forearm, ForeArmTwist1 and 2. POSE in brawler_motion.py now also has a palm direction.
- rest_hand.py found the hands on hip and pouch.
- JONF_ONLY and kept() in Tools/brawler/kit.py, and Tools/shared/patch.py. Rule TEAM-8.

## 0.1.26: Level 0: The Two Moons
_2026-12-31_

**Added**

- The first real place in the game: a small tavern with a fireplace, a bar, a round moon window and moonlight falling through the windows. The Brawler, the Smith and the Scout are in it.
- Characters take on the light around them: warm by the fire, cool in the moonlight. Fire and lanterns flicker.
- Ink lines and softer light steps on the whole room, so it matches the characters.
- Press L to go to the next level. For now that is the tavern and the test yard.
- A tour camera that takes pictures of a level and measures its speed. The tavern runs at about 110 frames per second at 1600x900 on the owner's PC.

**Notes for AI models**

- Tools/world/tavern.py makes 106 meshes and places 385, each with a label and what holds it up. Tools/unreal/import_tavern.py builds /Game/JonF/Maps/L00_Tavern. Start it with Play_Tavern.bat.
- AJfRoom sets KeyWay, KeyTint and FillTint on the toon materials. Put one in every level that has its own light.
- M_JF_Ink_Pass, made by toon_pass() in import_tavern.py.
- AJfPlayer::NextLevel. This is the start of the level menu (DEV-1), not the menu itself.
- -JfTour=stills, film or check. 7.5 to 9 ms on the graphics card. Light is live (Lumen). A baked version (GFX-1) is not made yet.

## 0.1.25: Getting into a pose
_2026-12-31_

**Added**

- The Brawler walks to a marked spot and gets down by herself: kneeling, and sitting with one knee up. In Blender only, as an example for the other seven poses.

**Notes for AI models**

- Tools/slicing/floor_moves.py. Feet, body and hands have their own keys, and clean() keeps everything out of the floor. Render it with Blender on a PC with a graphics card, it takes about 1.3 seconds a frame. Known: the belt pouch dips into her lap while she crouches.

## 0.1.24: Nine floor poses, first look
_2026-12-31_

**Added**

- Nine poses on the floor, shown on the Brawler: two kinds of kneeling, crawling, a low crawl, lying down, lying with the feet up, and three ways of sitting. In Blender only, not in the game yet.

**Notes for AI models**

- Tools/slicing/floor_poses.py. Knees bend up to 154 degrees, which plain bones in Unreal cannot do well. They need shape keys like the ones in arm_keys.py first. On the Smith the apron and knee plates still go wrong.

## 0.1.23: Walls, pressure and a physics film
_2026-12-31_

**Added**

- Bodies and clothes now flatten against a wall or anything flat that presses on them, and swing back when it lets go.
- A physics film that records itself: jumps, balls, pressure, walls, cut clothes and cut bodies.

**Fixed**

- Cut clothes no longer break into black shards when she jumps. They travel with her now.
- Pieces that were cut off no longer shoot up into the air.
- Thin pieces get proper collision, so they rest on the floor as they should.

**Notes for AI models**

- AJfFighter::SetWall every frame, NoWall at the end. The materials do the flattening (WALL in import_unreal.py), UJfSoftMesh::Press holds the soft parts. Only a test wall and a test pad use it so far, not level walls.
- Start the game with -JfTest -JfFilm=Brawler. -JfPart=<word> films one part. Pictures go to Saved/JfFilm. See JfFilm.cpp.
- JfCarry in JfDrape.cpp, CARRY in Tools/slicing/drape.py. The skin under a cloth point is carried along until it is looked up again.
- AJfPiece limits rise and spin for .7 s after Release.
- JfSolid in JfShape.cpp. A -JfStress run had 101 cuts, slowest 26 ms, waited 0, no convex warnings.

## 0.1.22: Brawler and Smith, rebuilt
_2026-12-31_

**Added**

- Both talk with nine mouth shapes, show 13 moods, tear in two steps and have bones inside. The Smith's shoulder plate dents and cracks, and her apron burns and splits.
- The Superbot folder on GitHub, with a page for its notes.

**Changed**

- The Brawler is rebuilt from her own drawings: body, face, hair and outfit. Violet eyes, a small fang in her grin, and a golden ponytail that fades to orange-red.
- The Smith is rebuilt the same way: strong body, bigger awake eyes, layered teal hair with burnt orange tips, forge apron, steel shoulder plate and wrapped boots.

**Fixed**

- Slashing the same person many times in a row no longer makes the game stutter. The slowest cut went from 487 ms to 27 ms.

**Notes for AI models**

- Tools/brawler. Read its README. Hair locks come from locks.py and trace_hair.py. She has her own outline in anime_head.py.
- Tools/smith. Head size and eyes follow design.webp, not the body and face sheets.
- Same tools as the Scout: speech.py, damage.py, extras.finish().
- The blade lands when the sums are done and never waits. Shreds under 4.5 cm are dropped in FJfJob::Work. Start the game with -JfStress to measure it again.
- Claude does not enter it (TEAM-7).

## 0.1.21: Torn, talking and lighter
_2026-12-30_

**Added**

- The Scout's clothes tear in two steps, from first rips to badly torn. Underwear always stays whole.
- The Scout talks. Her mouth follows the words with nine shapes, in every mood.
- She has bones inside. A heavy cut leaves a short clean end of bone standing out.

**Changed**

- The Scout has half the triangles and looks the same. Her arms, hands and ears now match her drawings, and her hair tips are fuller.

**Fixed**

- The Scout's cloak now comes off with a light slash, and the short hitch on light slashes is gone.
- Broken ink lines on her straps and hood.

**Notes for AI models**

- Tools/shared/damage.py makes the parts, "damage" in Parts.json lists them. AJfFighter::Harm and Batter switch the state. N tears everything in the test. No weapon uses Batter yet.
- FJfFace::Say. Mouths and lines are in Face.json, made by Tools/shared/speech.py. Q in the test. No voice yet.
- Tools/shared/skeleton_parts.py makes 12 closed parts, asleep in the game. JfStubs in JfShape.cpp makes the bone end from the bone line, so characters without bone parts have none. X shows the bones in the test.
- kit.TRIS holds the triangle budget per kind of part. arm_len in the fit of scout.json.
- Light slashes on her went from 47 to about 16 ms. Unused states and bones are dropped from the pose before cutting.
- Tools/shared/ink.py.

## 0.1.20: The Scout
_2026-12-30_

**Added**

- Third character: the Scout, a moth-winged pathfinder and mapmaker. She has her own slim body, a teal wing cloak, map tubes, a compass and feathery antennae. Every piece comes off and can be cut.
- The Scout has smooth painted eyes and hair instead of strong pixels, 13 moods, and her own reactions.
- A new way to build characters: reference sheets and turning videos first, then the 3D model is measured against them.

**Changed**

- The self-test now also cuts the Scout and shows three characters.

**Fixed**

- Characters looked past you. Their eyes aimed up to 13 cm too high. Now they look you in the eye.

**Notes for AI models**

- Tools/scout. The approved drawing is reference.webp there. Her body, head and hair are fitted to sheets, so do not swap in the shared base or chin.
- "fine": true in the parts list gives smooth textures and quieter shadow colors. import_unreal.py now reads the size of every texture, so sheets can be any size up to 4096.
- Skills/reference-to-model/SKILL.md. Use it for body, face and hair.
- export_fbx.py takes the eye height from the finished mesh. Before, it came from the head before its final size.
- JfPlayer.cpp AutoTest, pictures 40 to 44. -JfFace runs every character.

## 0.1.19: Eyes and faces
_2026-12-30_

**Added**

- Characters look at you. Their eyes move first, then the head follows. They also watch flying balls and friends who get hurt, blink, and look away now and then.
- 13 moods for the Brawler and the Smith, such as angry, surprised, bored and winking. They react to swings, cut clothes, the ball, a slash at a friend and you coming close. Each of them in her own way.
- Press E to see every face in turn.

**Notes for AI models**

- JfFace.h and JfFace.cpp, AJfFighter::LiveFace, UJfSoftMesh::Nod for the head.
- Tools/shared/expressions.py --game paints T_<Name>_Faces.png. MOODS and ACTS are there, Tools/<name>/temper.json changes the reactions of one character. export_fbx.py puts them into the parts list.

## 0.1.18: Smooth cuts
_2026-12-30_

**Changed**

- The game no longer stutters when a cut lands, also when you cut pieces that are already on the ground.

**Notes for AI models**

- New JfShape.h and JfShape.cpp: FJfJob does the cut, judges the clothes and makes the finished shapes on other threads. AJfFighter::Ready starts the jobs and Slash places the results. Measured in the self-test: 5 to 23 ms per slash that cuts, was 57 to 237.

## 0.1.17: Clothes and armor come apart on their own
_2026-12-30_

**Added**

- Clothes and armor are separate layers when cut. Cut a strap and the part that still holds hangs and folds, while the loose part falls and stays on the ground.
- Quick click is a light slash that cuts only clothes and armor. Hold and let go for a heavy one that cuts through everything.
- Blood on cuts can be turned on or off with B. It starts off.
- An automatic check looks at every character from 60 sides in 17 poses and reports underwear that shows.

**Changed**

- A cut is worked out while the sword is still swinging, so the game stops for a much shorter moment when it lands.

**Fixed**

- Slanted cuts through the chest no longer leave a character in one piece.
- The Smith's trousers have a proper seam and clean shadows from behind, and no underwear shows. The Brawler's trousers got the same cut, and her bra straps no longer peek out.

**Notes for AI models**

- Rule CHR-10. Unreal/Source/JonF/JfLayers, JfDrape, JfGarment, JfWear. Python version in Tools/slicing/layers.py and drape.py. Data from Tools/unreal/layer_data.py.
- AJfFighter::Ready, IsReady and Slash. FJfCap::Bake makes the texture on the game thread.
- trousers(), seam_y(), pants_w() and pants_part() in Tools/brawler/kit.py. Rebuild both .npz files and export them to Unreal again.
- Tools/shared/cover.py stops a build, check_cover.py does the poses. Known note: deep squat and run with plain bone weights only.

## 0.1.16: Superbot's folder is private
_2026-12-29_

**Added**

- New team rule: Claude stays out of everything labeled Superbot.

**Notes for AI models**

- Rule TEAM-7 and AGENTS.md rule 12. Tools/check_repo.py skips the folder. Any new script that walks folders must skip it too.

## 0.1.15: Live jiggle, character sheets and new faces
_2026-12-29_

**Added**

- Soft parts now move live in the game. They react to hops, landings, foam balls and near misses, and bigger shapes wobble slower.
- Every finished character now has a character sheet with all angles, versions, fixes and faces.
- The Brawler and the Smith have seven new faces each: blink, happy, surprised, angry, sad, wink and deadpan. They are not in the game yet.
- A page that tells every AI helper where programs and projects are.

**Notes for AI models**

- Unreal/Source/JonF/JfSoft.*. Same sums in Tools/shared/soft_spring.py. Ideas from OpenOPPAI (MIT), see Docs/CREDITS.md.
- Rule ART-12, Docs/CHARACTER_SHEET.md, Skills/character-sheet, Tools/shared/model_sheet.py.
- Tools/shared/expressions.py, pictures in Tools/<name>/faces.
- Docs/WHERE_THINGS_ARE.md, linked from AGENTS.md and README.md.

## 0.1.14: Cleaner poses and new tools
_2026-12-29_

**Added**

- New helper tools for the team: a cloth simulator for cutscenes, and Venice AI for concept art, sounds and drafts.

**Fixed**

- Raised arms now look right in every leg pose too, and the running pose has one smooth backside shape.
- Cuts close to a raised arm always close cleanly.

**Notes for AI models**

- Tools/slicing/hip_figure.py and dressed.py now use Tools/shared/shoulder.py. Softer lift in Tools/shared/hips.py.
- Loops where skin folds over itself, in Tools/slicing/slicer.py. test_cut.py now has 15 cuts.
- Skills/bake-cloth-nedo and Skills/venice-*. House rules for Venice are in Skills/README.md.

## 0.1.13: Playable sword test in Unreal
_2026-12-29_

**Added**

- Playable sword test in Unreal. The Brawler and the Smith stand in a round yard and can be cut anywhere, plain or textured. There is a foam ball to throw, slow motion, and a key that puts them back together.
- Both characters are now in Unreal with their parts, textures, outlines and soft spots.
- Butt sizes from small to extra large, with different shapes, and better thighs, knees and calves.
- The butt moves like the chest does. It reacts to walking, sitting, walls, balls, touch and cuts.

**Changed**

- The game is made in Unreal from now on, with models from Blender. The old Clay test room is retired.

**Fixed**

- Armpits no longer stretch into a web, and upper arms no longer swell, when the arms go up.

**Notes for AI models**

- Level /Game/JonF/Maps/Slash_Test. Code in Unreal/Source/JonF, controls and compile steps in Unreal/README.md.
- Tools/unreal/export_fbx.py, export_props.py, import_unreal.py. Skill: Skills/unreal-character.
- glutes, glute_drop, glute_width, glute_out and glute_top in Tools/female/body_shape.py. All 11 body types have values.
- Tools/shared/hips.py. Tests: Tools/slicing/hip_show.py and leg_sheet.py.
- Tools/shared/shoulder.py, and Tools/unreal/arm_keys.py for the game (72 shape keys per character, driven in AJfFighter::DriveArms). Press G in the sword test.
- See Memory/DECISIONS.md. Do not build on Clay/.

## 0.1.12: Realistic bodies, more shapes, and a slime idea
_2026-12-29_

**Added**

- Skin presses in under a blade before it gives way.
- Soft areas react to gravity, crossed arms, raised arms, walls and floors.
- Five new body types: slim, leggy, hourglass, pear and lean.
- Saved the full jello body for a future slime enemy.

**Changed**

- On people, only the chest and backside are soft now, and they move in a realistic way. The rest of the body stays firm.

**Fixed**

- Long hair no longer swings through shoulders and arms (a rare light touch is left). Underarms no longer stretch when the arms go out. Underwear covers fully on every body.

**Notes for AI models**

- Tools/shared/jelly.py HUMAN and human_softness(). Test: Tools/slicing/soft_show.py. Blender only, not in Clay yet.
- Jelly.dent() and hit().
- Jelly.gravity, keep_volume, middle, press_limb, press_wall. Tests: pose_sheet.py, squeeze_show.py, suit_body.py.
- TYPES in Tools/female/body_shape.py. JONF_SUPPORT=none gives the shape without a bra.
- Arm and back blockers in brawler_motion.py, arm weights in female_base.py, d_under().
- SLIME in jelly.py, Docs/ROADMAP.md. Not designed yet.

## 0.1.11: New torso shapes and jelly physics
_2026-12-29_

**Added**

- Added jelly physics: flesh dents when pressed, ripples when hit and wobbles around a blade.

**Changed**

- Rebuilt the female torso and bust. Five sizes and four shape controls now vary from character to character.
- The Brawler and the guild smith now use the new torso.

**Notes for AI models**

- Tools/female/female_base.py (BUST, d_bust, BUST_LOW), body_shape.py dials bust_drop, bust_spread, bust_top, bust_out. Docs/BODY_GUIDE.md.
- Tools/shared/jelly.py, Tools/slicing/jelly_show.py. Blender test only, not in Clay yet.
- Rebuilt brawler.npz and smith.npz. Tops follow BUST_LOW.

## 0.1.10: The smith, layered hair, and cut anything
_2026-12-29_

**Added**

- Added the guild smith: a tall, strong enchanter with small horns, glowing marks and a hammer.
- Added a hair builder with four styles, buns, tails and braids.
- A model that cannot be sliced now stops its own build.

**Changed**

- Slicing now works on everything we make, anywhere and at any angle, not only on characters.
- Skin tone can now be set for any character.

**Notes for AI models**

- Tools/smith, Blender/Smith.blend. 156 separate parts, about 132,000 triangles. Not in Clay yet.
- Tools/shared/hair.py, Docs/HAIR_GUIDE.md, Skills/hair, rule ART-11.
- Tools/slicing/test_anywhere.py. Tested on our characters, the pistol and the tavern pieces. Still a Blender prototype.
- Tools/shared/slice_ready.py, called by the brawler, smith and female base builds. Weapons and level pieces are checked with test_anywhere.py.
- tone() in Tools/brawler/paint.py.

## 0.1.9: Body types and slicing
_2026-12-29_

**Added**

- Added six body types for women and a randomizer. The same seed always gives the same woman.
- Clothes now follow the body. The Brawler's outfit was tested on petite, curvy, tall and strong.
- Added a slot for glowing marks and other skin layers, ready for enchantments.
- First slicing test: outfits come off in layers, limbs detach, and a blade can cut through anywhere.

**Fixed**

- Bra straps now go over the shoulders, and underwear covers fully on every body.

**Notes for AI models**

- Tools/female/body_shape.py and Skills/female-body. Set JONF_BODY, for example curvy:12. Default output is still the approved base.
- fit() in female_base.py, sm_part in Tools/brawler/kit.py.
- LAYERS in body_shape.py, JONF_LAYERS. Two examples included.
- Tools/slicing and Skills/slice-and-detach. Blender prototype only, not in Clay.
- export_base.py and kit.py. Female_Base.blend and Brawler.blend on the PC still have the older straps until they are rebuilt.

## 0.1.8: The Brawler, rebuilt
_2026-12-29_

**Changed**

- Rebuilt the Brawler on the new petite female base, fully textured, with every garment refitted.

**Fixed**

- Her tail now grows out of her back, her straps go over her shoulders, and nothing shows through her trousers when she crouches.
- Smoothed a dent low on the back of the female base.

**Notes for AI models**

- Tools/brawler, Blender/Brawler.blend. 92 separate parts, about 111,000 triangles. Not in Clay yet.
- See body.py, kit.py and brawler.py in Tools/brawler.
- d_trunk in Tools/female/female_base.py. Blender/Female_Base.blend still shows the old dent until it is rebuilt.

## 0.1.7: A proper female base
_2026-12-29_

**Added**

- Built one base body for every woman in the game, measured from the owner's anime body sheets.
- Added five balanced standing poses.

**Notes for AI models**

- Tools/female, Docs/BODY_GUIDE.md, rule ART-10, Blender/Female_Base.blend. Rigged, 17 separate parts. Not yet used by any character.
- STANCES in Tools/female/female_blender.py.

## 0.1.6: One family of faces
_2026-12-29_

**Added**

- Added a head and chin skill and an automatic check so future characters match.

**Changed**

- The tavern adventurer, Thief and Ranger now have the same approved chin as the Brawler, each with her own expression.

**Fixed**

- Fixed an underwear strap showing on the Thief and specks on the Ranger's suit.

**Notes for AI models**

- Tools/girl/sculpt.py and Tools/mouse/body.py both use Tools/shared/anime_head.py. SK_Girl.glb updated in Clay; Blender scene SK_Girl_v4.
- Skills/head-and-chin, Tools/shared/check_chin.py, ART-9.
- body_parts(straps, thin) in Tools/mouse/kit.py.

## 0.1.5: The chin, done right
_2026-12-29_

**Added**

- Every future character will use the same head and chin standard.

**Changed**

- The Brawler's head and chin now follow the owner's anime reference sheet: full cheeks, a neat jaw corner by the mouth and a small sharp chin.

**Notes for AI models**

- Tools/shared/anime_head.py, used by Tools/mouse/body.py. Front outline within 0.4% of head height.
- Rule ART-9 and Docs/HEAD_GUIDE.md. SK_Girl, Thief and Ranger still have old heads.

## 0.1.4: Brawler, softer and sharper
_2026-12-29_

**Added**

- Added a plain gray body check with no outfit or textures.

**Changed**

- The Brawler has a more feminine face: soft cheeks, a small pointed chin, a clean jawline, lip color and a smaller smile.
- Reshaped her body: smooth tapered legs, real feet, softer hips and a more natural bust.

**Notes for AI models**

- _head() in Tools/mouse/body.py, make_face() in paint.py. Owner picked the Brawler look; new chin needs approval.
- d_trunk() and d_leg() in Tools/mouse/body.py. Thief and Ranger share this body but have not been re-rendered or refitted.
- v0() in variants.py, brawler_render.py, Blender/Mouse_Brawler.blend. Underwear stays on (SAFE-1 to SAFE-3).

## 0.1.3: The mouse woman
_2026-12-29_

**Added**

- New character concept: a mouse woman with big round ears, in three looks: Thief, Brawler and Ranger.
- First body-physics test, with springs on bust, hips, ears, hair and tail.

**Notes for AI models**

- Tools/mouse, Blender/Mouse_Concepts.blend. One shared body, SK_Mouse_* parts. Owner has not picked a look yet.
- SPRING and BLOCK in Tools/mouse/mouse_motion.py. Baked in Blender only; not in Clay yet. Ranger braid clips the chest during jumps.

## 0.1.2: Better Blender tools
_2026-12-29_

**Added**

- Added 28 Blender skills that help build, rig, animate and check models.

**Notes for AI models**

- Skills/blender-*, from EL4CTEO/blender-skills commit d26a132, MIT. Read Skills/README.md first.

## 0.1.1: A new face
_2026-12-29_

**Changed**

- The adventurer has a new anime face: larger green eyes, sharper lashes and brows, a tight pointed chin, a small nose and a smirk.
- Her bangs part to show her brows, her hair shine is smoother, and her goggles are smaller.

**Fixed**

- Her face now matches the skin tone of her body.

**Notes for AI models**

- Tools/girl/sculpt.py _head(), and lids(), face_c(), lid_rgba(), iris_rgba() in paint_export.py. Blender scene SK_Girl_v3; v2 is kept. Needs owner approval.
- bangs list and goggles in Tools/girl/build.py.
- Face tint in celShade(), Clay/src/core/toon.ts.

## 0.1.0: Welcome to the tavern
_2026-12-29_

**Added**

- First playable room: a guild tavern on an alien planet, with a bar, a notice board and practice targets.
- Your first weapon: a sleek sci-fi pistol you can fire, aim and reload.
- Red reticle aim help and slow motion.
- Meet the locals: an alien innkeeper, an alien patron and a guild warrior.

**Changed**

- The guild adventurer has a new, far more detailed anime look, and her hair and body now move.
- The game now has a cel-shaded anime style with ink outlines.

**Notes for AI models**

- Clay/src/world/tavern.ts. Every piece is a separate, labeled mesh.
- Clay/src/weapons. Slide, magazine, trigger, hammer, barrel and hands are separate groups. Awaiting owner approval before the next weapon (WPN-1).
- Numbers in Clay/src/settings.ts.
- OpenGame characters, local files only. Run Tools/get_characters.py. Never commit them.
- Tools/girl. 81 separate parts, 61 bones. Damage states, face shapes and slicing are not done.
- Clay/src/core/toon.ts and view.ts. ART-0.

## 0.0.2: First look at the style
_2026-12-28_

**Added**

- Built the first style-test character, shown with strong and subtle pixels.

**Changed**

- Jon F is now a first-person game, and the first weapon will be a pistol.

**Notes for AI models**

- Scene StyleTest_Girl in Blender/Jon F.blend, rebuilt by Tools/build_style_test.py. Style test only: unrigged, no damage states, body flesh is one mesh, no back view check. Not a final character.
- CHR-0, CHR-9, WPN-1 and Memory/DECISIONS.md.

## 0.0.1: The groundwork
_2026-12-28_

**Added**

- Set up the Jon F project and its rulebook.
- Set the art direction: early-2000s console anime with modern lighting and physics.
- Started the animation database, asset list and development tools plan.

**Notes for AI models**

- Read AGENTS.md first. Rules are numbered in Docs/RULEBOOK.md.
- Docs/ART_GUIDE.md. Pixel strength and outline scope are undecided.
- Animation rows are all status=planned. Nothing is built in Unreal yet; the project is a blank template.
