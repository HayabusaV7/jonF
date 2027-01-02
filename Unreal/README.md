# Jon F in Unreal

Unreal 5.8.4, C++. The project is `E:\Game Dev\JonF\JonF.uproject` on the owner's PC. This folder holds its source code. Meshes, materials and levels are made by `Tools/unreal` and stay on the PC.

## Play the sword test
- **Level 0, the tavern:** double-click `Play_Tavern.bat`.
- **Without the editor:** double-click `Play_Slash_Test.bat` in `E:\Game Dev\JonF`. Alt+F4 closes it.
- **In the editor:** open the project and press Play. Shift+F1 gives the mouse back, Esc stops.

| Key | What it does |
|---|---|
| Left click | Light slash: cuts clothes and armor, never through the body. On bare skin it bleeds. Move the mouse as you click to choose the direction |
| Hold left click 0.35 s, let go | Heavy slash. The longer the hold, the deeper: a split wound or an arm first, then a leg, and after a full second through everything |
| Hold right click | Slow down and turn the cutting line, then left click for a heavy cut |
| 1 / 2 | Sword / foam ball |
| 3, then Tab or 3 again | The free hand: touch her, or rip fabric and armor. The mouse moves it, the wheel brings it closer or takes it off her |
| C, or hold left Ctrl | Crouch |
| T | Plain or textured |
| F | Slow motion |
| E | Shows the next face |
| Q | They talk |
| N | Tears the clothes one step further |
| X | Shows only the bones, press again to go back |
| B | Blood on or off. On at first, and remembered |
| J | Which walk they use: both, everyday, runway |
| H / G | Hop / stretch the arms |
| R | Put everyone back together |
| M | They move around and do things, or stand still |
| L | Next level: tavern or test yard |
| WASD, Space | Move, jump |

## Code
**Covered meshes:** the project on the owner's PC can switch to other versions of the characters. Start with `-JfClean` to test with the covered ones from `Tools/unreal/import_clean.py`, whichever version is on. Every test and film by Claude does that.

| File | What it does |
|---|---|
| `JfCutter` | Cuts a character or a piece of one anywhere, and paints the cut face. Same rules as `Tools/slicing/slicer.py` |
| `JfFighter` | A test target (`AJfFighter`) and the pieces she falls into (`AJfPiece`) |
| `JfSoft` | Live movement of the chest and backside. All feel numbers are in `FJfSoftTune` at the top of `JfSoft.h`. `Tools/shared/soft_spring.py` does the same sums and tests them |
| `JfLayers` | Which clothes still hold after a cut, and which come loose. Same rules as `Tools/slicing/layers.py` |
| `JfDrape` | Soft cloth for cut clothes. Same rules as `Tools/slicing/drape.py` |
| `JfGarment`, `JfWear.cpp` | A cut garment on her, on a piece of her or on the floor, and the code that hangs it there |
| `JfShape` | Everything a slash needs, worked out in the background: the cut, the clothes and the finished shapes |
| `JfFace` | Eyes that follow things, blinking, head turns and moods. Moods and reactions come from her parts list, so new ones need no code |
| `JfRoom` | One per level with its own light: lights the painted characters with the lamps around them, flickers fire, puts a soft shadow under feet |
| `JfLife` | A cut body that has not noticed yet: it goes on with its clip for 1 to 4 seconds, slows down and stumbles, and then goes down in one of four ways |
| `JfMind` | What people do by themselves: walk to places, pick something to do, greet the player. `AJfSpot` marks a place, such as a stool. The list of things comes from `<Name>_Moves.txt` and `<Name>_Drop.txt` |
| `JfVoice` | Recorded lines: who says what and when, conversations, lips, distance and walls. The list comes from `<Name>_Voice.txt`, the sounds are not in this repo |
| `JfSword` | The attacks: paths from `Moonfall_Moves.txt`, step, weight, sparks, the streak of light |
| `JfArms` | The player's arms. They follow what the hands hold. Same sums as `Tools/weapons/grip.py` |
| `JfHand` | The free hand: touches her, or takes fabric, pulls it, tears it |
| `JfTouch` | What she makes of a hand on her, by place, and the split wounds on her |
| `JfRack` | A frame with test cloth. `JfArena` films by themselves: `-JfTour=sword`, `hand`, `touch` and `wound` |
| `JfTour`, `JfFilm` | Cameras that take pictures and films by themselves |
| `JfBlood` | The blood setting, drops that fly (`AJfSplash`), and stains, runs and pools (`AJfGore`) |
| `JfShow` | Films deaths (`-JfTour=fight`) and walks (`-JfTour=gaits`) |
| `JfPlayer` | First-person sword and foam ball, on-screen help, and the self-test |

Tuning numbers sit at the top of `JfPlayer.cpp`: reach, swing time and field of view.

## Compile
`D:\UE_5.8\Engine\Build\BatchFiles\Build.bat JonFEditor Win64 Development -Project="E:\Game Dev\JonF\JonF.uproject" -WaitMutex` with the editor closed. It takes about 20 seconds.

If it says it cannot find `NetFxSDK`, install Microsoft's ".NET Framework 4.8 Developer Pack". Until then, set the variable `UE_SDKS_ROOT` to `E:\Game Dev\Jon F\Exports\Unreal_Build\sdk` for that one command.

After editing, run `clang-format -i *.cpp *.h`. The style file is next to the code.

## Test
Add `-game -RenderOffscreen -JfTest` and it plays by itself and saves pictures in `Saved/JfTest`. Pictures 30 to 34 show clothes coming apart. Lines with `JonF layer` say what still held after each cut, and lines with `JonF cloth` give the points and milliseconds of each garment. Lines with `JonF soft` in the log show how far each soft part is from rest, in cm, after a landing, a knock and a ball.

Add `-JfFace` as well and it only tests eyes and faces, about 50 seconds. Every mood is shown close up, then the player walks round her.

Add `-JfFilm=Brawler` (or another name) for a physics film: one picture per frame in `Saved/JfFilm`, 30 per second, and `chapters.txt` with the start of each part. `-JfPart=wall` films only the parts with that word in their name. Test walls and pads are clear, so one sees what they do.

Start `L00_Tavern` with `-JfTour=stills` for ten pictures and the time per frame, `-JfTour=check` to look for things that float, or `-JfTour=film` for a flight through the room.

Add `-JfStress` for 14 quick slashes and five heavy cuts at each person before the normal test. Read the `JonF cut` lines after it: no cut should take the game longer than about 30 ms, and `waited` must stay 0.
