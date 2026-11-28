# Poy Poy for PC

![The start screen](docs/images/start-screen.png)

**Poy Poy**, Konami's 1997 four-player party brawler, as a program that runs directly on a
Windows or Linux PC. It was made from the original game (USA release) by automatic
translation of the game's program into a PC program, so it plays like the original: same
arenas, same gloves, same PoyPoy Cup. It adds a start screen with named saves, controller
support for up to four players, and a few optional comforts that are switched off unless you
turn them on.

This is an unofficial fan project. It is not affiliated with or endorsed by Konami, it is
free of charge, and **it does not contain the game**: you bring one file made from your own
copy of Poy Poy (see [What you need to bring](#what-you-need-to-bring)).

> **State of testing (version 0.1.0).** The whole game has been played through by automated
> test runs on Linux. The Windows installer and the portable version have each been tried on
> one real Windows PC. If something does not work for you, please
> [tell us](#reporting-a-problem).

| A match | Settings | Controls |
|---|---|---|
| ![A match on Flat Land](docs/images/match.png) | ![The Settings page](docs/images/settings.png) | ![The Controls page](docs/images/controls.png) |

## Download

| Your computer | File | What it is |
|---|---|---|
| Windows 10 / 11 (64-bit) | [PoyPoy-windows-x64-setup.exe](https://github.com/tpbj/poypoy-recomp/releases/latest/download/PoyPoy-windows-x64-setup.exe) | Installer. The simplest choice. |
| Windows 10 / 11 (64-bit) | [PoyPoy-windows-x64-portable.zip](https://github.com/tpbj/poypoy-recomp/releases/latest/download/PoyPoy-windows-x64-portable.zip) | No installation: unzip anywhere and run. |
| Linux (64-bit, 2022 or newer) | [PoyPoy-linux-x86_64.AppImage](https://github.com/tpbj/poypoy-recomp/releases/latest/download/PoyPoy-linux-x86_64.AppImage) | One file that runs on most distributions. |

These links always point at the newest release. Each file has a `.sha256` file beside it on
the [releases page](https://github.com/tpbj/poypoy-recomp/releases) if you want to check your
download. There is no Mac version and no console version (but see
[Playing on a TV or an Xbox](#playing-on-a-tv-or-an-xbox)).

## What you need to bring

The downloads contain the program, not the game's graphics, sound and video. Those come from
**one file that you make from your own Poy Poy disc**. You do this once.

**Which disc:** Poy Poy, USA release, for the PlayStation. The code printed on the disc and
the case spine is **SLUS-00486**. The European and Japanese releases are different programs
and are refused.

**Which file the game accepts:**

- `poypoy.chd` (about 155 MB), or
- a `.cue` + `.bin` pair (the `.bin` is about 274 MB; the `.cue` is a tiny text file that
  must stay beside it). Any file name is fine.

A lone `.iso` file does not work.

**This project does not provide that file, will not send it on request, and it must not be
posted or linked in issues or discussions.** It is Konami's game. Making a copy of a disc you
own for your own use is your responsibility under the law where you live.

### Making the file from your disc, on Windows

You need a CD or DVD drive (an external USB drive works).

1. Download and install **ImgBurn** from <https://www.imgburn.com> (free). During
   installation choose the custom option and decline any extra software it offers.
2. Put the Poy Poy disc into the drive and start ImgBurn.
3. Click **Create image file from disc**.
4. Under *Destination*, click the folder icon, choose where to save, type the name `poypoy`,
   and set *Save as type* to **BIN**.
5. Click the large **Read** button and wait a few minutes.
6. You now have `poypoy.bin` and `poypoy.cue` in that folder. Keep the two together. They are
   your game data.

### Making the file from your disc, on Linux

1. Install the reading tool: `sudo apt install cdrdao` (Debian, Ubuntu, Mint; other
   distributions have a package of the same name).
2. Put the disc into the drive, open a terminal in the folder where the files should go, and
   run (your drive is usually `/dev/sr0`):

   ```sh
   cdrdao read-cd --read-raw --datafile poypoy.bin --device /dev/sr0 --driver generic-mmc-raw poypoy.toc
   toc2cue poypoy.toc poypoy.cue
   ```

3. You now have `poypoy.bin` and `poypoy.cue`. Keep the two together.

### Checking your file

The `.bin` of a good copy is **274,497,216 bytes** and has this SHA-1 fingerprint:

```
a8afa738bc4772b921a09572baf020476864d694
```

Windows (PowerShell): `Get-FileHash poypoy.bin -Algorithm SHA1` &nbsp; Linux:
`sha1sum poypoy.bin`

A copy with a different fingerprint may still work (drives differ in small ways); the game
checks the disc itself and tells you if it cannot use the file.

### Optional: one small file instead of two

`chdman`, a free tool from the MAME project, packs the pair into a single `poypoy.chd` of
about 155 MB:

```sh
chdman createcd -i poypoy.cue -o poypoy.chd
```

Windows: `chdman.exe` is inside the MAME download at <https://www.mamedev.org/release.html>.
Linux: `sudo apt install mame-tools`.

## How to add it

The first time you start the game it tells you that the file is missing and where to put it:

![The "Game data is missing" message](docs/images/data-missing.png)

### Windows, installer

1. Run `PoyPoy-windows-x64-setup.exe`. Windows will probably warn you first; see
   [The first start on Windows](#the-first-start-on-windows). It installs for your user only
   and asks for no administrator password.
2. Start **Poy Poy** from the Start menu or the desktop.
3. The game says **Game data is missing**. Press **Open that folder**: a folder named
   `gamedata` opens. (It is
   `C:\Users\<you>\AppData\Local\Programs\Poy Poy\gamedata`.)
4. Copy your `poypoy.chd`, or your `.cue` and `.bin` together, into that folder.
5. Back in the game, press **Try again**.

If you would rather leave the file where it is, press **Choose the file...** instead and pick
your `.chd`, `.cue` or `.bin`; the game remembers the place.

### Windows, portable ZIP

1. Unzip `PoyPoy-windows-x64-portable.zip` anywhere (right-click, *Extract All*). You get a
   folder named `PoyPoy`.
2. Run `PoyPoy_Recompiled.exe` in the `PoyPoy` folder.
3. The game says **Game data is missing**. Press **Open that folder**: the folder
   `PoyPoy\gamedata` is created and opened.
4. Copy your file (or your pair) into it and press **Try again**.

You can also make the `gamedata` folder yourself before the first start; then nothing is
asked.

### Linux, AppImage

1. Make the file executable: right-click it, *Properties*, *Permissions*, tick "allow
   executing as a program"; or in a terminal: `chmod +x PoyPoy-linux-x86_64.AppImage`
2. Double-click the AppImage (or run `./PoyPoy-linux-x86_64.AppImage`).
3. The game says **Game data is missing** and names a folder called `gamedata` **beside the
   AppImage file**. Press **Open that folder** (it is created for you), copy your file (or
   your pair) into it, and press **Try again**.

You can also make that `gamedata` folder yourself before the first start; then nothing is
asked. If double-clicking does nothing, run it from a terminal as
`./PoyPoy-linux-x86_64.AppImage --appimage-extract-and-run`.

## The first start on Windows

The program is not digitally signed (a signature costs money every year), so Windows
SmartScreen shows a blue box: **Windows protected your PC**. Click **More info**, then
**Run anyway**. Your browser may also ask whether to keep the download.

On some Windows 11 PCs a stricter feature, **Smart App Control**, is switched on. It blocks
unsigned programs with no "Run anyway" button. The only ways round it are to switch Smart App
Control off in Windows Security (it cannot be switched back on without reinstalling Windows)
or to use another PC.

## Playing

The game opens on a start screen with **PLAY** already selected: press Enter, or the bottom
button of a controller. Everything on the start screen can be done with a controller alone.
The game starts in fullscreen.

In the game's own menus the bottom button (Cross) confirms. To save your progress, use the
computer terminal in the PoyPoy Cup lobby.

### Controls

Controllers are mapped by position, not by the letter printed on the button, so the bottom
button always does the same thing. The left stick works as the D-pad.

| In Poy Poy | PlayStation pad | Xbox pad | Switch pad | Keyboard, player 1 | Keyboard, player 2 |
|---|---|---|---|---|---|
| Move; choose in menus | D-pad | D-pad or left stick | D-pad or left stick | Arrow keys or W A S D | Number pad 8 5 4 6 |
| Pick up, throw (hold = farther), duck; confirm | Cross (bottom) | A | B | K or X | Number pad 1 |
| Jump; while carrying: throw backwards | Circle (right) | B | A | L or C | Number pad 2 |
| Jump; while carrying: slam | Square (left) | X | Y | J or Z | Number pad 0 |
| Jump; while carrying: glove special | Triangle (top) | Y | X | I or V | Number pad 3 |
| While carrying: glove special | R1 | RB | R | E | Number pad 9 |
| Pause; start on the title screen | Start | Menu | + | Enter or Space | Number pad Enter |
| Camera; with Start: back to the title | Select | View | - | Backspace or Right Shift | Number pad + |

A dive is a direction and a jump button pressed together.

Keys that work at any time:

| Key | What it does |
|---|---|
| Esc | Pause menu: Resume, Fullscreen, Volume, Start screen, Quit game. On a controller: press both sticks in together, or the Home / Guide button |
| F11 or Alt+Enter | Switch between fullscreen and a window |

The **Controls** page of the start screen shows this table with your own keys, lists the
controllers it has found and which player each one drives, and has **Test my controls**,
where pressing anything lights up the matching button. **Change bindings...** changes any key
or button.

### Two, three and four players

Up to four people can play. Two can share one keyboard (the two key sets above); players
three and four each need a controller, and four controllers is the comfortable way. A
controller you plug in is given to the first free player; the Controls page shows who has
which and lets you change it. Then, in the game, choose who is human on the PLAYER SET UP
screen (Left / Right on a player's row).

### Saves

The start screen lists your saves by name, with class, money and number of gloves. The marked
one is the save the game uses.

- **New save**, **Rename**, **Delete** (asks first; the file is moved to a `Deleted` folder,
  not destroyed).
- **Complete game (100%)** is included with the program: **Add to my saves** gives you the
  finished game (class KING, all 74 gloves) without touching your own saves.
- **Open saves folder** shows the files themselves. Each save is one `.sav` file; copy it
  somewhere to keep it safe or to give it to a friend. **Export...** does the same from
  inside the program.
- **Import...** takes a save file from anywhere, including a memory-card file from a
  PlayStation emulator (`.mcd`, `.mcr`, `.srm`, `.gme`, `.mcs`, `.psv` and similar): if it
  holds a Poy Poy (USA) save, it appears in your list.

Updating the game does not touch your saves or settings. Uninstalling on Windows keeps them
unless you tick the box that removes them.

### Optional settings

**Settings** on the start screen: fullscreen or window, smooth picture, volume, picture
quality, and three optional game changes. All three are **off** unless you turn them on, and
with them off the game plays exactly as the original.

| Option | What it does |
|---|---|
| **Easier dive** | The original only dives if the jump follows the direction within a fraction of a second. This gives your fingers a little more time ("A little easier" or "Much easier"). |
| **Throw power bar** | Shows a bar that fills while you hold the throw button: the fuller, the farther the throw. |
| **Button layout** | "Separate buttons" gives each action its own button: Cross picks up and throws, Circle throws backwards, Triangle jumps, Square slams, R1 uses the glove. |

A change takes effect the next time you press PLAY.

## Playing on a TV or an Xbox

There is no Xbox download and no console version. What works is **streaming**: the game runs
on a PC and an Xbox in the same home shows the picture and passes its controllers back.

- Simplest: Microsoft's free **Wireless Display** app on the Xbox, then Windows key + K on the
  PC and choose the console.
- Built for games, a few more steps: **Moonlight** on the Xbox with **Sunshine** on the PC.

Neither has been tried with this game yet, so treat it as a suggestion. A PC connected to the
TV with an HDMI cable and a couple of controllers does the same job with nothing to set up.

## If something does not work

| What you see | What to do |
|---|---|
| "Windows protected your PC" | **More info**, then **Run anyway** ([details](#the-first-start-on-windows)). |
| "Game data is missing" although you copied the file | The file must be directly inside the `gamedata` folder (not in a sub-folder), and a `.cue` needs its `.bin` beside it. Press **Open that folder** to see the right place, then **Try again**. |
| "That file cannot be used ... not the game data this program needs" | The file is from a different release (it must be the USA disc, SLUS-00486), is incomplete, or is a different game. [Check your file](#checking-your-file). |
| The picture is slow or stutters | Settings, *Picture quality*: choose **Sharp** or **Original**. |
| A controller does nothing | Open **Controls**: is it listed, and which player does it drive? Use **Test my controls**. Plug it in before pressing PLAY if in doubt. |
| No way out of fullscreen | F11 or Alt+Enter; Esc opens the pause menu with **Quit game**. |
| The Linux AppImage does not start | `chmod +x` it; if it still does not start, run it from a terminal with `--appimage-extract-and-run` and read what it prints. |
| The game's own messages talk about a "Memory card" | That is the original game's wording for your save. With a save marked on the start screen, saving and loading simply work. |

### Reporting a problem

Open an issue at <https://github.com/tpbj/poypoy-recomp/issues>. Say which download you
used, your system (for example "Windows 11, GeForce GTX 1060"), what you did and what
happened. A photo of the screen helps. Please do not attach or link game data.

---

## For developers and the curious

Everything below is for people who want to build the program themselves or see how it works.

### Building from source (Linux)

Tested on Debian 12 with GCC 12. You need git, a C/C++ compiler, CMake 3.24 or newer, Ninja,
Python 3.11 or newer and the SDL3 / OpenGL development packages;
`scripts/install-system-deps.sh` installs all of that on Debian and Ubuntu.

```sh
git clone --recursive https://github.com/tpbj/poypoy-recomp.git
cd poypoy-recomp
./scripts/install-system-deps.sh     # once; asks for the administrator password
./scripts/build.sh                   # builds build-release/PoyPoy_Recompiled
```

The build needs no game data: the translated game code is in the repository. To run what you
built, put your `poypoy.chd` (or `.cue` + `.bin`) into `build-release/gamedata/` and start it
with `./scripts/build.sh --run`. Details, the Windows cross-build and packaging:
[docs/BUILDING.md](docs/BUILDING.md).

### How the port is made

The game's program file (580 KB of MIPS machine code from the disc) is translated once, by a
tool, into about 4.7 million lines of C (`generated/`). That C is compiled together with a
runtime that stands in for the PlayStation's hardware (graphics, sound, CD drive, controllers,
memory cards) and an open-source replacement for the console's built-in system software. The
result is an ordinary program that reads graphics, sound and video from your game data file
while it runs. The recompiler and the runtime are the
[PSXRecomp](https://github.com/mstan/psxrecomp) framework; this repository is the Poy Poy
part: configuration, function names, the start screen, tests, packaging and the optional game
changes. More: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

### What is where

| Folder / file | Content |
|---|---|
| `generated/` | The game's program translated to C. Machine output; never edited by hand. Derived from the game (see Licence). |
| `psxrecomp/`, `recomp-ui/` | The framework (recompiler, runtime) and its start-screen toolkit, as git submodules pointing at this project's forks. |
| `game.toml` | The one configuration file: recompiler, build and run-time settings. |
| `seeds/`, `symbols.toml`, `psx_symbols.h` | Function entry points, and names for all 1518 functions (554 confirmed library names, the rest informed guesses). |
| `launcher/` | The Poy Poy part of the start screen. |
| `mods/` | The three optional game changes. |
| `config/keybinds.ini` | The default keyboard layout. |
| `bot/` | A Python package that plays the game through the debug interface; used to play the whole game for testing. |
| `completion/` | The complete (100%) save, five earlier checkpoints, and the log of the automated play-through. |
| `tools/` | Debug client, small drivers, and `tools/test/`: the regression gate, start-screen tests, package checks. |
| `scripts/`, `packaging/` | Build and packaging scripts; installer and AppImage definitions. |
| `docs/` | Documentation; start at [docs/README.md](docs/README.md). |

### Documentation

[docs/README.md](docs/README.md) is the index: architecture, building and packaging, game
internals (memory map, save format, state machines, glove tables), how the computer players
decide and where a custom one could hook in, testing, the optional game changes, releasing.
[docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) is the short guide for contributors and
automated agents, with the rules and the traps.

### Licence and credits

- **This project's own files** (tools, scripts, tests, the Poy Poy side of the start screen,
  the optional game changes, the automated player, documentation) are under the **MIT
  licence**: see [LICENSE](LICENSE). [NOTICE](NOTICE) lists exactly what that covers.
- **The framework is not MIT.** [PSXRecomp](https://github.com/mstan/psxrecomp) by Matthew
  Stanley and contributors is under the **PolyForm Noncommercial License 1.0.0** with
  additional permissions (`psxrecomp/LICENSE`, `psxrecomp/PERMISSIONS.md`). Everything built
  with it, including this port and its downloads, may be used and shared for noncommercial
  purposes only and must stay free of charge.
  [recomp-ui](https://github.com/RetroPortingToolKit/recomp-ui) is MIT. The bundled
  open-source system software is OpenBIOS from the PCSX-Redux project (MIT). The start screen
  is drawn with Dear ImGui and SDL3. Their licence texts ship in the `licenses` folder of
  every download.
- **The game is Konami's.** Poy Poy is (c) 1997 Konami. The translated game code in
  `generated/`, the function names that describe it, the save files and the screenshots are
  derived from the game and remain Konami's; no licence is granted for them. The game data is
  not in this repository and not in any download. "PlayStation" is a trademark of Sony
  Interactive Entertainment. This project is not affiliated with or endorsed by Konami or
  Sony.
