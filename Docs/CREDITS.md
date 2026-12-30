# Credits

Work by other people that Jon F learned from or uses.

## OpenOPPAI
By **NyxYujin**. https://openoppai.com, https://x.com/NyxYujin, https://www.nyxyujin.com. MIT license.

A small browser toy with a very good feel for soft shapes. We read its `physics.js` and wrote our own code for 3D bodies. No file of it is in this repo. A few formulas are close to the original, so the license is kept here in full.

| What we took from it | Where we use it | What we changed |
|---|---|---|
| One damped spring per soft part, in steps of 4 ms at most | `JfSoft.cpp`, `soft_spring.py` | 3D, and driven by the real movement of her body |
| Bigger is slower: spring divided by size squared, damper divided by size | the same, and `size` in `jelly.py` | Size comes from the body dials |
| No wobble while something presses, only after it lets go | the same, and `calm` in `jelly.py` | Evened out over neighboring skin points |
| Constant volume: longer is slimmer, shorter is wider | `JfSoft.cpp`, `soft_spring.py` | Measured on her real skin, because the ribs do not move along |
| A low rim around a press, `1.24*exp(-16d) - .24*exp(-4d)` | `patch()` in `jelly.py`, `WAVE` in `import_unreal.py` | `4/3` and `1/3`, which holds the volume exactly on a surface |
| Several touches in one field, and smooth limits with `tanh` instead of hard stops | all of the above | |
| A hit on one side moves the other by .13 and pushes both slightly apart | `JfSoft.cpp` | |

### License
```
MIT License

Copyright (c) 2026 NyxYujin

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and
associated documentation files (the "Software"), to deal in the Software without restriction, including
without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the
following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial
portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT
LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO
EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE
USE OR OTHER DEALINGS IN THE SOFTWARE.
```
