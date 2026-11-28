# identity/ : is the behaviour exactly the same?

`compare_builds.sh OLD_BUILD [NEW_BUILD=build-release] [MATCH_END_FRAME=30000]` feeds two
builds the same pad word on every frame from boot and compares what the game wrote, frame by
frame. It also runs the new build with the "Easier dive" option off, mild and generous.
Last line: `IDENTITY PASS` or `IDENTITY FAIL`. About 6 minutes, ports 4380-4382.

| File | Use |
|---|---|
| `ident.sh BUILD LABEL SCRIPT LO HI [PORT]` | one deterministic run; fingerprints of frames LO..HI to `$POYPOY_SCRATCH/identity/fp-LABEL.json` |
| `fp.py` | loads the input script into the debug server's frame-indexed input route and collects the fingerprints |
| `fpcmp.py A.json B.json` | compares two runs; exit status 1 on any differing frame |
| `normal.script` | Practice arena: walk, turn, pick up, throw, duck, jumps, one ordinary dive |
| `control.script` | the same plus one input that only the option turns into a dive |
| `match.script` | a whole scripted Iceberg match against three computer players |

Script lines are `FRAME BUTTONS` (`-` releases everything). Make the old-build copy before
you change anything: `cp -r build-release build-base`.
