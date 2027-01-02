# Devtools memory

One dated line per lesson. Facts and lessons only, newest last.
- 2026-12-29: Unreal builds: the project is on a slow USB drive, so shared precompiled headers are off. A build takes about 20 seconds. With them on it stalled for many minutes.
- 2026-12-29: Unreal can run headless: `-ExecutePythonScript` to import, `-game -JfTest` to play itself and save pictures. No need to click in the editor.
- 2026-12-29: A JSON file inside `Content` makes the editor ask to import it. Parts lists are saved as `.txt` for that reason.
- 2026-12-29: To test-compile while the owner has Unreal open, build the plain game target (`JonF Win64 Development`) in a copy of the project. The editor target is locked by Live Coding.
- 2027-01-02: FJfCloud::Closest finds nothing when the surface is more than about 9 cm away. Go on along the line, do not stop.
