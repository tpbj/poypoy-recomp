# The optional game changes: design, evidence, limits

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

Wording: **Observed** = seen in a running game (RAM value, counter or screenshot);
**Read** = from the disassembly only; **Inferred** = my conclusion.

## What was built

- `mods/src/poypoy_revival.c` (trusted plugin, compiled into the game), `mods/src/poypoy_layouts.h`
  (layout table), package `mods/preloaded/packages/poypoy.revival/1.0.0/manifest.toml`
  with two default-off features, `tools/mods.py` (command-line switch).
- `game.toml`: `mod_instruction_sites = ["0x8004B21C", "0x80011D58"]`. Regenerating changed two
  shards (`generated/SLUS_004.86_full_00.c`, `_69.c`): each site gained a
  `psx_mod_instruction(...)` call (plus `psx_mod_memory_address` on the store at 0x8004B21C).
  Both return at once when no enabled mod registered a hook there.
- No framework (submodule) change and no new patch.

## Checks of the earlier gameplay report (before relying on it)

- **Observed:** the seven rows at 0x800DB090 (+8 each, player N at +2N) hold in an Iceberg match
  `0040 / 0040,0080.. / 0040 / 00B0 / 0080,0.. / 0018 / 0020,0..` exactly as reported.
- **Read (0x8004B0A4):** the loop copies, per player, ROM table 0x80078124 for CPUs and layout
  A/B at 0x800DAFE4 (+0x38) for humans; ROM index 4 goes to row +0x28 and 5 to +0x20.
- **Read (0x800299B4, empty hands):** pickup row tested on *held* buttons first; if nothing was
  picked up, duck row on *held*; otherwise jump row on a *fresh press*.
- **Read (0x8002A3C8, carrying):** nothing fires until the pickup button was released once
  (flag 0x200). Then, on *held* buttons: throw row -> charge (state 4, counter 0); else special
  row -> glove special, falling back to a normal throw; else slam row -> state 4 with counter -1;
  else suplex row -> state 19. **The jump row is never read here: the game has no jump while
  carrying.**
- **Read (0x8002A934, charging):** counter +1 per tick while the throw row is held; a fresh press
  of the pickup row sets it to -1 (slam). So pickup and throw should stay on the same button.
- **Read:** the byte 0x800DCCFB (layout A/B select) gets a bit for every non-human player
  (0x8004A0D0) and is seeded from the settings byte 0x800DB05B, which boot sets to 0. Humans
  therefore normally use layout B. No menu for it was found.

## Button layout mod

Hook: instruction site 0x8004B21C, the first instruction after the row-filling loop (runs at
match start, `$a0` = 0x800DB090). For every human player (s16 at 0x800DCC84+20N+6 == -1) the
seven masks of the chosen preset are written. Preset `stock` writes nothing.

Observed with `revival` (scripts `layout_test.py`, `m.py rows`):

| Check | Result |
|---|---|
| Rows in Practice, Iceberg (Exhibition) and a Junior Cup match | P1 column: jump 0010, special 0008, rest stock; P2-P4 (CPU) columns unchanged |
| Empty hands: Square, Circle, R1, L1 | no jump (state stays 0) |
| Empty hands: Triangle | jump (state 14) |
| Carrying: Triangle | nothing (state stays 3, item still held) |
| Carrying: Circle | suplex (state 19), item launched backwards |
| Carrying: Square | slam (state 4 with counter -1, then 5) |
| Carrying: R1 | glove special (state 28) |
| Carrying: Cross | normal charged throw (state 4 -> 5) |
| Counter `poypoy.buttons.applied` | 1 per human per match start |

Observed with the mod off (same build): rows stock, Square / Circle / Triangle all jump.

## Charge indicator mod

How the game draws: the end-of-frame function 0x80011CA8 calls `DrawOTag` twice; the second
list (head pointer table 0x8010E9D8, one per draw buffer) is the main ordering table and
holds world polygons and then the HUD (observed by walking it: the last primitives are the
panel sprites at y = 198..226 on a 512x240 screen, panel N at x = 8 + 128 N). Both lists end
in a shared static terminator node at 0x80096624.

Hook: instruction site 0x80011D58 (that second `jal DrawOTag`). When a match is running
(u16 0x800DB0CC == 1) and a shown player is in state 4 with counter >= 0, the plugin writes
four flat rectangles per bar (GP0 0x60: white frame, black edge, grey track, coloured fill)
into its own packet memory (`psx_mod_alloc_gpu_dma_memory`, allocated only when the feature
is on) and links them between the list's last game node and the terminator, so they are
drawn after the HUD. The game's own primitives are not changed; the one link word it rewrites
is put back at the next frame of a match in which no bar is shown (and the node it lives in is rebuilt by the game every frame anyway).

Fill = max(counter - 2, 0) / 22 of 80 pixels, counter clamped at 24: this is exactly the
quantity the launch code (0x800387A8) uses. Green below half, orange from half, blinking
red/white at 24 or more.

Observed (screenshots in `shots/`, counter read from RAM beside each shot):

| Shot | Situation | Counter | Bar |
|---|---|---|---|
| `on_match_ice_carry.png` | Iceberg, P1 carrying, not charging | - | none |
| `on_match_ice_0.png` | P1 charging | 9 | short, green |
| `on_match_ice_1.png` | P1 charging | 19 | about 3/4, orange |
| `on_match_ice_6.png` | P1 still holding | 55 | full, red/white |
| `on_practice_charge17.png` | Practice | 17 | about 2/3, orange |
| `on_all_players_cpu4.png` | option "all players", 4P (CPU) charging | 24 | bar above the 4P panel |
| `off_match_charging19.png` | **mod off**, P1 charging | 19 | none |
| `on_sheet.png` | contact sheet of the above sequence | | bar gone after the throw |

A screenshot shows the frame built one or two ticks before the RAM read, so the bar can be a
few pixels behind the listed counter.

## "Off is the stock game"

- With both features off the log has no `poypoy.revival` line, `mod_counters` lists no
  `poypoy.*` counter, the rows are stock, no bar is drawn and no packet memory is allocated
  (observed).
- The only code difference to the previous build with mods off is the early-out hook call at
  the two sites (read from `git diff generated/`). It does not change guest registers, memory
  or timing.
- **Not done:** a frame-exact comparison against the previous build. The debug server has no
  frame stepping and the runtime's scripted capture mode does not run with `--headless`.

## Not verified

- **Anything in the OpenGL window.** All tests used the headless software renderer. The bar is
  plain GPU rectangles in the game's own list, the same route as the game's HUD, so it should
  look the same; nobody has seen it. `--headless-opengl` (hidden GL context) exists in the
  runtime and could test this without a visible window, but it was outside my instructions.
- The launcher's Mods page (needs a window). The switches were exercised through
  `mods/state.toml`, the file the launcher writes.
- Charge bar in PoyPoy Cup: the match was reached and the button rows were applied there, but
  P1 was knocked out before a charge could be captured. Same draw function, so expected to work.
- Human players 2-4 (only P1 was driven); stages other than Practice, Iceberg and one Cup stage.
- Throwing a carried *player* (uses the same state and counter by reading; not exercised).
- Save states taken while a bar is visible, widescreen, netplay.
- Speed cost is not measurable headless: Iceberg match 38 fps with mods off and 42 fps with both
  on (different moments of a match; the software renderer dominates). Not measured in a window.
