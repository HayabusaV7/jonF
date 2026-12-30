# Jon F in Unreal

Unreal 5.8.4, C++. The project is `E:\Game Dev\JonF\JonF.uproject` on the owner's PC. This folder holds its source code. Meshes, materials and levels are made by `Tools/unreal` and stay on the PC.

## Play the sword test
- **Without the editor:** double-click `Play_Slash_Test.bat` in `E:\Game Dev\JonF`. Alt+F4 closes it.
- **In the editor:** open the project and press Play. Shift+F1 gives the mouse back, Esc stops.

| Key | What it does |
|---|---|
| Left click | Slash. Move the mouse as you click to choose the direction |
| Hold right click | Slow down and turn the cutting line, then left click |
| 1 / 2 | Sword / foam ball |
| T | Plain or textured |
| F | Slow motion |
| H / G | Hop / stretch the arms |
| R | Put everyone back together |
| WASD, Space | Move, jump |

## Code
| File | What it does |
|---|---|
| `JfCutter` | Cuts a character or a piece of one anywhere, and paints the cut face. Same rules as `Tools/slicing/slicer.py` |
| `JfFighter` | A test target (`AJfFighter`) and the pieces she falls into (`AJfPiece`) |
| `JfSoft` | Live movement of the chest and backside. All feel numbers are in `FJfSoftTune` at the top of `JfSoft.h`. `Tools/shared/soft_spring.py` does the same sums and tests them |
| `JfPlayer` | First-person sword and foam ball, on-screen help, and the self-test |

Tuning numbers sit at the top of `JfPlayer.cpp`: reach, swing time and field of view.

## Compile
`D:\UE_5.8\Engine\Build\BatchFiles\Build.bat JonFEditor Win64 Development -Project="E:\Game Dev\JonF\JonF.uproject" -WaitMutex` with the editor closed. It takes about 20 seconds.

If it says it cannot find `NetFxSDK`, install Microsoft's ".NET Framework 4.8 Developer Pack". Until then, set the variable `UE_SDKS_ROOT` to `E:\Game Dev\Jon F\Exports\Unreal_Build\sdk` for that one command.

After editing, run `clang-format -i *.cpp *.h`. The style file is next to the code.

## Test
Add `-game -RenderOffscreen -JfTest` and it plays by itself and saves pictures in `Saved/JfTest`. Lines with `JonF soft` in the log show how far each soft part is from rest, in cm, after a landing, a knock and a ball.
