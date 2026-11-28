# generated/ : the game's program, translated to C by a machine

Everything in this folder except this file was written by the PSXRecomp
recompiler. Nobody wrote it by hand and nobody should edit it by hand.

## What it is

`SLUS_004.86` is the program file on the Poy Poy (USA) disc: about 580 KB of
MIPS R3000A machine code. The recompiler reads that file and writes the same
program again as C, one C function per original function:

| File | Content |
|---|---|
| `SLUS_004.86_full_00.c` ... `_full_125.c` | the translated functions, split into 126 "shards" so they compile in parallel (about 4.76 million lines) |
| `SLUS_004.86_dispatch.c` | the table from original addresses to C functions (2558 entries), used for calls through pointers |
| `SLUS_004.86_decls.h` | declarations of all of the above |

The C looks like assembly written in C (`cpu->gpr[4] = ...`), because that is
what it is. Function names are `func_<address>`; readable names for the same
addresses are in `symbols.toml` / `psx_symbols.h` at the top of the repository.

The folder is committed so that the game can be built without the game data,
and so that every build compiles exactly the same code.

## How to regenerate it

Only needed after changing `seeds/ghidra_funcs.txt` (the list of function
entry points) or the `[recompiler]` section of `game.toml` (for example the
list of hook sites for the optional game changes):

```sh
POYPOY_DISC=/path/to/poypoy.cue ./scripts/build.sh --regen
```

This needs your own game data (docs/BUILDING.md). Regenerating without such a
change rewrites the same bytes. If you ever need different behaviour, change
the seeds, the configuration or the recompiler, then regenerate: a hand edit
would be lost at the next regeneration and would make the build differ from
the original program without any record of why.

## Legal status

This folder is a mechanical translation of Konami's program. It is derived
from the game and remains the property of Konami (Poy Poy, (c) 1997 Konami).
The MIT licence of this repository does **not** cover it and grants no rights
in it; see `NOTICE`. It contains program code only: no graphics, sound, video
or other game data, which stay on the disc and are never part of this
repository.
