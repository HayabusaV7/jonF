# Audio memory

One dated line per lesson. Facts and lessons only, newest last.

- 2026-12-28: ElevenLabs is on the free plan with 10,000 credits a month. Check commercial rights before shipping its audio.
- 2026-12-29: Pistol sounds are placeholders made in code (`Clay/src/core/sound.ts`). Replace with ElevenLabs.
- 2027-01-01: Record 13 or 14 lines in one take with `[long pause]` between them, one take per call. `Tools/audio/voices.py` cuts them by the word times that come with the take, and guesses them from the pauses when none come (checked against five takes: every line cut right, ends within 0.6 s).
- 2027-01-01: The free plan makes one thing at a time. A second one waits or is refused. Nothing is charged for a refusal.
- 2027-01-01: Every character keeps her voice: the id is in `Tools/<who>/voice.json`. New line: add it there, record, cut, run `Tools/unreal/import_voices.py`. No code needed unless it is a new kind.
- 2027-01-01: Films run without sound. `Tools/audio/mix.py` puts the voices under them from the log lines `JonF says`.
- 2027-01-01: Recordings made on the free plan may not be sold. Record again, or check the terms, on a paid plan before Steam.
- 2027-01-01: Cries are written as sounds with a hint in brackets, such as [screams]. voices.py gives them an open mouth.
- 2027-01-01: import_voices.py only needs the new recordings in the folder. Lines that are already in the project stay.
