# headless/ : a private game instance without a window

| File | Use |
|---|---|
| `run_headless.sh [PORT=4372] [SECONDS=900] [BUILD_DIR=build-re]` | start one instance as a background job (ports 4372-4379; refuses `build-release`); log in `$POYPOY_SCRATCH/perf/headless-PORT.log` |
| `stop_headless.sh PORT...` | kill exactly the instance on that port, by process id |
| `to_match.py PORT OUT NAME` | boot to an Exhibition match, waiting on the game's own scene numbers; screenshots in OUT |
| `mt.py status | match N | isolate N NAME` | one to four human seats through the multitap |
| `mc.py info FILE` and others | decode a save file; save / load probes for the memory-card edge cases |
| `mm.py`, `nav.py`, `faketap.py` | helper modules used by the scripts above and by the gate |

Make the private copy first, while nothing is being built: `cp -r build-release build-re`.
Then drive the instance with `tools/drive.py`, `tools/dbg.py` or `python3 -m bot`
(docs/TESTING.md).
