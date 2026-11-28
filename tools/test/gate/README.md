# gate/ : the regression gate

`gate.sh [PORT=4377]` copies `build-release/` (or `GATE_BUILD=dir`) to `build-gate/`, gives
it the complete save as its only save, starts one headless instance and runs `gate.py`:
boot, title, an Exhibition match played by the bot until player 1 fires a glove special,
soft reset, PoyPoy Cup CHARACTER SELECT (must show CLASS KING), lobby, save at the terminal.
Dispatch misses, unknown dispatches and interpreted instructions must be zero and the saved
file must check out. About 5 minutes. Last line: `GATE PASS` or `GATE FAIL`.

Needs the game data (`POYPOY_DISC`). Screenshots and `gate_sheet.png` go to `$OUT` (default
`$POYPOY_SCRATCH/fx/gate`): look at the sheet.

`run.sh` starts the instance (also usable on its own: `run.sh PORT [SECONDS] [SAVE_DIR]`,
build folder from `FX_BUILD`).
