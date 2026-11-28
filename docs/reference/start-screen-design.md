# Start screen: design and test notes

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

Branch `launcher` in the game repository, in `psxrecomp/` and in `recomp-ui/`. Nothing was
pushed. Everything below marked **observed** was seen in an off-screen run on this machine
(screenshots in `shots/`); nothing was seen in a real window.

## 1. What a player sees

The program now opens on a small start screen instead of going straight into the game.

- **PLAY** is selected already. Enter, or the bottom button of a controller, starts the game.
- **Your saves**: a list of named saves. The marked one ("IN USE") is what the game loads.
  Each line shows class, money and gloves read from the Poy Poy save, and the date.
  Buttons: New save, Import..., Export..., Rename, Delete.
- **Included with the game**: "Complete game (100%)", read-only, with *Add to my saves*.
- **Controls** (top right): controllers found, the button table, who plays with what, a test.
- **Advanced** (top right): the framework's full launcher (video, sound, mods, card slots,
  disc details). Nothing was removed from it.
- **Skip this screen next time** (bottom left), with a note on how to get the screen back.

### First run: the exact path

A. Disc image in the same folder as the program (or in a `disc` folder there, or beside the
   AppImage): **1 press**. The screen says "Found your disc image next to the program. Press
   PLAY." and PLAY is selected. (`04b`)

B. Disc image somewhere else, mouse or keyboard:
   1. Prompt "Choose your Poy Poy (USA) disc image" appears by itself; *Choose disc image...*
      is selected: press Enter or click. (`01`)
   2. The desktop's normal file window opens: pick the `.cue`, `.bin` or `.chd` file.
   3. Back on the start screen, PLAY is selected: press Enter. (`04`)

C. The same with a controller alone (**observed** with a virtual controller, `02`, `04`,
   `21`): 6 presses of the bottom button when the disc image is in the first folder shown
   (prompt, open folder, open folder, pick file, confirm, PLAY); D-pad to move in between
   otherwise. A controller cannot operate the desktop's file window, so a request made with a
   controller opens the framework's own in-app file browser instead, starting in the home
   folder.

From the second start on: 1 press (PLAY), or none with "Skip this screen next time".

Done for the player without asking: a first save ("New save") is created and marked, or an
existing `saves/card1.mcd` is copied in as "My save" (`20`); a controller that is plugged in
is given to the first free player, Player 1 first (`18`, `19`); the disc choice, the marked
save and the controller seats are remembered.

A wrong file is refused in the same prompt, which stays open (`03`, `03b`):
- another game: "It is a different game or version (disc code SLUS-99999). This program
  needs disc code SLUS-00486."
- not a disc: "It is not a PlayStation disc image this program can read. Pick the .cue or
  .bin file of the disc, or a .chd file."

What could not be made simpler:
- The player has to point at the disc image once unless it lies beside the program. The
  program does not search the whole computer (slow, and intrusive).
- With a controller, the in-app browser starts in the home folder; a disc image deep in
  Downloads needs several D-pad moves. There is no "recent places" list.
- "Disc code SLUS-00486" is the one technical term left in the wrong-disc message; it is the
  only thing that identifies the right disc for someone comparing files.
- The in-app browser shows `.bin` before `.cue`; either works.
- The file browser's own buttons ("Up", "Home", path boxes) are framework wording.

## 2. Design

| Question | Decision | Why |
|---|---|---|
| New toolkit or the framework's? | The framework's launcher (recomp-ui, Dear ImGui) with two new views in front of its dashboard | Rebinding, mods, settings, disc check, file picker and gamepad navigation already exist there |
| Where do saves live? | `<saves folder>/profiles/<name>.mcd`, one standard 128 KB card per save | Any emulator or card tool can read them; a name is just a file name |
| How does the game get the marked save? | The runtime's own slot-1 path: `settings.toml` `[memcard] card1 = "saves/profiles/<name>.mcd"` | No copying over a shared `card1.mcd`; what the game writes goes straight into the profile |
| Second card | Unchanged, one shared `saves/card2.mcd` | As asked |
| Delete | Moves the file to `profiles/Deleted/<name> <date-time>.mcd` after a confirmation; deleting the last save creates a fresh "New save" | Nothing a player deletes is lost |
| Writes | Temporary file in the same folder, then rename; a name that exists is never reused silently (imports become "name 2"); export over an existing file asks first | No half-written or overwritten saves |
| Bundled 100% save | `completion/06-complete.mcd` compiled into the executable (`launcher/bin2c.cmake`) | The release tool refuses loose save files in a package; an embedded copy cannot go missing. `completion/` stays its home in the source |
| Title-specific content | A new framework hook: `LAUNCHER_SETUP_SOURCES` in `psxrecomp_add_game_runtime` names a title file defining `psx_game_launcher_setup(gi)` | Keeps Poy Poy parsing and wording out of the framework |
| Other titles | The simple home is opt-in (`GameInfo.simple_home`); without it the dashboard opens as before | No behaviour change for other games |

### Title side (game repository)
- `launcher/poypoy_launcher.c`: reads class / money / gloves from a save; the embedded 100%
  save and its description; the "what it does in Poy Poy" column; notes; disc prompt wording.
- `launcher/bin2c.cmake`, `CMakeLists.txt`: embed the save, register the hook.
- `packaging/linux/poypoy.desktop`, `scripts/make_linux_installers.sh`: a right-click entry
  "Open the start screen (saves and controls)" that passes `--launcher`.
- `scripts/build.sh`: `--run` opens the start screen, `--play` goes straight to the game.
- `notes/launcher/scripts/`: off-screen test scripts.

### Framework side
recomp-ui:
- `src/common/save_profiles.h/.cpp` + `tests/save_profiles_test.cpp`: list, create, import
  (whole cards `.mcd .mcr .mc .srm`, DexDrive `.gme`, single saves `.mcs .psv` and raw),
  export, rename, delete-to-folder, name cleaning (Windows-reserved names included).
- `src/common/backends/imgui/launcher_simple_home.inc`: the saves page, the controls page,
  the first-run disc prompt, disc auto-detection, controller auto-assignment.
- `launcher_imgui.cpp`: wiring; the in-app file browser made usable with a controller.
- `launcher_model.c/.h`, `recomp_launcher.h`: two views, the opt-in struct.
- `launcher_input.c/.h`: axis values and label family (Xbox / PlayStation / Nintendo).
- `launcher_debug.c/.h`: script commands for tests (virtual gamepad, key hold, scroll, views).

psxrecomp: `runtime/runtime.cmake` (`LAUNCHER_SETUP_SOURCES`), `runtime/src/main.cpp` (calls
the hook, passes the profiles folder).

## 3. Controls page

- **Controllers found**: live list with name, label family, which player it drives, and
  buttons to give it to Player 1-4. Plugging and unplugging updates it without restarting.
- **Buttons**: PlayStation | Xbox pad | Switch pad | keys player 1 | keys player 2 | in the
  game. Keys are the ones currently bound, not a fixed text. Below it: controllers are mapped
  by position; Switch pads have A/B and X/Y swapped compared with Xbox pads.
- **Players**: device per player, with a plain note (controller connected or not, keys work).
- **Test my controls**: pressing keys or controller buttons lights the PlayStation button.
  Controller buttons light at any time; the keyboard needs the test switched on, because the
  keys otherwise move around the page. Escape ends the test.
- **Change bindings...**: the framework's existing rebinding page, with Back returning here.

## 4. Test results

Method: SDL "offscreen" video driver with `DISPLAY` / `WAYLAND_DISPLAY` unset, software or EGL
rendering into a hidden surface, the launcher's script interpreter for input (clicks, typed
text, keys, an SDL virtual gamepad), screenshots read back. Each run used a private copy of
the build under `<scratch>/lt/`. Game checks used the debug port 4384-4386.

Observed:

| What | Result | Shot |
|---|---|---|
| First run, no disc: prompt | shown, button focused | `01_first_run_prompt` |
| Controller alone through the in-app browser | disc chosen, PLAY focused | `02_gamepad_file_browser`, `04_disc_accepted_play_focused` |
| Controller alone, PLAY | game booted, "opened controller for slot 1: Xbox Test Pad" | `21_gamepad_only_before_play`, `21_gamepad_only_game_started.log` |
| Another game's disc (a copy of the disc with its code changed) | refused with the two codes | `03_wrong_disc` |
| A text file named `.cue` | refused | `03b_not_a_disc` |
| Disc remembered at next start | no prompt | - |
| Disc image beside the program | found, no prompt | `04b_disc_found_beside_program` |
| No saves: one created and marked | `saves/profiles/New save.mcd`, `card1` set | `01`, `18` |
| Existing `saves/card1.mcd` | copied to `profiles/My save.mcd`, marked, original unchanged | `20_first_run_existing_card_kept` |
| New save (named) | created | `06_new_save` |
| Rename | file renamed, setting follows | - |
| Delete, cancel and confirm | moved to `Deleted/` with time stamp | `07_delete_confirm` |
| Delete the last save | warned in the confirmation; old file in `Deleted/`, a fresh "New save" marked | - |
| Import a whole card | added, original untouched | - |
| Import a single save (`.mcs`) | added; game showed KING, $25,058,000, 3 gloves | `16_game_imported_single_save` |
| Export | byte-identical to the source; existing target asks before replacing | `08_export_replace_confirm` |
| Add the bundled 100% save | `Complete game (100%).mcd` in profiles | `05_saves` |
| Mark a save, restart | same save marked | - |
| Game loads the marked save | CLASS KING, $9,667,000, 74 gloves (bundled); CLASS MASTER (other save) | `14_...`, `15_...` |
| `--no-launcher` | straight into the game with the marked save | (all game checks) |
| Virtual controller plugged in | listed; given to Player 1; a second one to Player 2 | `18`, `19` |
| Controller button and stick | Cross and Left light up | `09_controls_pad_cross_left` |
| Keyboard test | Start and Cross light up for Enter and K | `10_controls_test_keys_start_cross` |
| Unplug | "No controller found"; player note changes | `12_controls_unplugged`, `11_controls_players` |
| Change bindings, Advanced, back | reachable, return works | `13_advanced` |
| Skip this screen next time | after confirming, `skip_launcher = true`; the next start with no arguments went straight into the game; `--launcher` showed the start screen again | `17_skip_confirm` |
| File-operation unit test | `save_profiles_test: all passed` | - |

Not tested:
- A real window on the desktop (rendering through the real compositor, sizes on a real
  monitor, high-DPI scaling).
- Real controllers of any kind. In particular: that a real Switch or PlayStation pad is
  recognised as such (the "Nintendo-style / PlayStation-style labels" text), real hot-plug,
  Bluetooth pads, two identical pads (they share an identifier).
- Real key presses (keys were injected).
- The desktop's own file window (GTK / KDE portal); tests used the in-app browser.
- The right-click desktop entry "Open the start screen" (the files were edited, no package
  was built).
- A release package built with this screen (AppImage, .deb), and the auto-detection of a disc
  beside an AppImage.
- Gamepad use of every dialog (new-save name entry needs typing: with a controller only, the
  name stays "New save" unless the system offers an on-screen keyboard).
- Steam Deck Game Mode: the framework skips its launcher there once a disc is known.
- Windows: nothing could be built or run.

## 6. Known limits

- The save summary reads the first Poy Poy save on a card (what the game loads at start).
- The framework's optional memory-card manager is not used: its writable backend is
  Windows-only at this version. The profile list replaces it for this game.
- "Advanced" still lets a player point card 1 at any file; the saves page then says so
  ("The game is set to use a save file that is not in this list") and marking a save fixes it.
- In the game, the framework prints "Replay not recorded: a multitap is attached" to the log;
  whether it also appears on screen in a real window was not checked.
- `scripts/build.sh --run` now opens the start screen. Use `--play` for the old behaviour.
- Framework changes sit on local branches; they are candidates for upstream but nothing was
  sent anywhere. The game repository pins them, so a fresh clone needs these branches.
