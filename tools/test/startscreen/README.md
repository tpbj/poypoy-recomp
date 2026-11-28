# startscreen/ : the start screen and pause menu, off-screen

Set `POYPOY_CHD` to a **copy** of the game data as `.chd` (the scripts hard-link it into
their private copies). Everything runs in private copies of the build folder.

| File | Use |
|---|---|
| `all.sh [OUT] [BUILD]` | everything below plus the gate, one summary line each (about 10 minutes) |
| `walk.sh OUT [BUILD]` | every page and dialog: screenshot, text dump, and a search for console / emulation words; must end `banned-word lines: 0` |
| `functional.py OUT [BUILD]` | first start, game data messages, saves, import / export, settings, and that the game loads the marked save |
| `mkcopy.sh DEST [BUILD]` | slim private copy (`NO_DISC=1`: as a player first receives it) |
| `ui.sh COPY "script"` | run the start screen with a script of `wait: shot: dump: click: text: key: view: scroll: vpad: quit` commands |
| `game.sh COPY PORT [SECONDS]` | start the game headless the way a package starts |
| `which_save.py PORT OUT.png` | which save did the game load |
| `pause_menu.py PORT OUT [quit]` | pause menu on a headless instance |
| `persist.py COPY PORT OUT` | pause-menu settings survive a restart |
| `screenshots.sh OUT [BUILD]` | the start-screen pictures of the README, taken in a sandbox so that no real folder name is in them |
| `xvfb_keys.sh COPY OUT`, `xkey.c` | real window, real key presses, on a private virtual X screen inside a bubblewrap sandbox |

Nothing here can open a window on your desktop: the display variables are removed and SDL's
offscreen driver is used; the one test with a real window runs on its own virtual screen.
