# packages/ : checking the built packages

`verify_packages.sh [DIST_DIR]` runs everything below on the six packages (about 15 minutes)
and prints PASS / FAIL / INFO lines. Look at the screenshots it names. "PASS under Wine"
means exactly that; nothing here is a test on Windows.

| File | Use |
|---|---|
| `verify_packages.sh` | checksums, exe structure, installers, start screens, games to a match, home-folder leak check |
| `privacy_scan.py [--user N] [--host N] PATH...` | search an unpacked package or any tree for the build machine's user name, home path, host name, local e-mail forms, disc images and save files |
| `wine_test_installer.sh SETUP.exe` | silent install, shortcuts, registry, uninstall keeps saves |
| `wine_run_game.sh FOLDER PORT [SECONDS]`, `wine_stop_game.sh PORT` | the Windows program headless under Wine |
| `wine_xvfb_run.sh FOLDER "script" [SECONDS]` | the Windows program with its window on a private virtual screen |
| `wine8_boot_check.sh` | second opinion with a different Wine version |
| `appimage_run.sh IMAGE PORT [SECONDS]`, `appimage_stop.sh PORT` | an AppImage headless in a pretend home |

Tools expected under `$POYPOY_PKG_WORK` (default `pkg-work/` beside the repository):
`wine/wine-env.sh` with a Wine build, `xvfb/`, `mingw/` (for `objdump`). All Wine use goes
through `wine-env.sh`, which keeps Wine away from the real home folder and desktop.
