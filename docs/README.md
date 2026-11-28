# Documentation

Start here. The front page for players is the [README](../README.md) at the top of the
repository; everything in this folder is for people who build, test, change or study the port.

| Document | What it answers |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | How disc, recompiler, generated C, runtime and start screen fit together. What each top-level folder is. What is generated. How the two framework forks relate to upstream and what this project changed in them. |
| [BUILDING.md](BUILDING.md) | Building on Linux, the Windows cross-build, and making the download packages. |
| [TESTING.md](TESTING.md) | Driving the game without a window, the debug interface, the regression gate, the start-screen tests, package checks, measured speeds, traps. |
| [GAME_INTERNALS.md](GAME_INTERNALS.md) | What is known about the game's own program: memory map, save format, scene and player state machines, the throw charge, the dive rule, gloves, button masks, with a confidence level for each. |
| [AI_AND_BOT.md](AI_AND_BOT.md) | The `bot/` package that plays the game, how the game's computer players decide, and where a custom computer player could be hooked in. |
| [MODS.md](MODS.md) | The three optional game changes, their hook sites, and how to add another. |
| [CONTRIBUTING.md](CONTRIBUTING.md) | The short guide for contributors and automated agents: the commands, the hard rules, the traps that have already cost time. |
| [RELEASING.md](RELEASING.md) | Making a release: the publish export, pushing, attaching the files, signing facts, the toolkit-site listing, the Xbox position. |
| [ci/](ci/README.md) | A proposed GitHub Actions workflow. Not active; never run. |
| [reference/](reference/) | The detailed research notes behind the documents above (see below). |

Related files elsewhere: [STATUS.md](../STATUS.md) (what works, what nobody has checked, short history),
[generated/README.md](../generated/README.md), [bot/README.md](../bot/README.md),
[completion/](../completion/) (the complete save, its checkpoints and how they were earned),
[tools/test/README.md](../tools/test/README.md).

## reference/

Working notes from the bring-up and test phases, kept nearly as written because a later
bot / NPC project and a readable-source effort will want the detail. They are research notes,
not polished documents: each carries a banner saying so, they sometimes speak in the first
person, and the one-off scripts and screenshots they mention are not in the public tree.
Where a note and a document above disagree, the document above is newer. Paths of the form
`notes/<topic>/` in them name the working folders the notes were written in, which no longer
exist; `notes/symbols-game/sliceN` became `naming-sliceN.md` and `data-sliceN.md`.

| File | Content |
|---|---|
| `input-and-throw.md` | Pad decoding, the per-player button rows, action states, the throw charge and its launch formula (largely *observed*) |
| `dive.md`, `dive-tables/` | The dive rule read from the code and measured frame by frame; the opposite-direction fix; the Easier-dive option and its identity proof |
| `gloves-tested.md` | Every glove id fired once as player and as computer player: states, cost, verdict |
| `cpu-players.md`, `cpu-players-pseudocode.md`, `cpu-players-data.md` | How the computer players decide (static reading), routine by routine, with the data layouts |
| `custom-npc-hook-design.md` | Design for replacing a computer player's decisions (not built) |
| `data-slice1.md` .. `data-slice3.md` | Structs, globals and tables found while naming the game's functions |
| `naming-slice1.md` .. `naming-slice3.md` | How the game functions were named, per address range, with what is not verified |
| `sdk-symbols.md`, `sdk_address_map.tsv` | Identification of the PsyQ SDK libraries inside the program |
| `indirect-calls.md` | Every indirect call site and every function-pointer table of the program |
| `modes-options-multiplayer.md` | Test checklist of modes, options, multiplayer seats, memory-card cases, long runs |
| `runtime-fixes.md` | The multitap, memory-card and memory-growth findings behind three framework fixes |
| `mods-design.md` | Evidence and limits of the optional game changes |
| `start-screen-design.md` | Design and test notes of the start screen |
| `headless-speed.md` | Where time goes in headless runs; measured speeds |
