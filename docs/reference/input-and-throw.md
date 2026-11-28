# Controller input, button rows and the throw charge

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

`462091e`), headless, debug port 4371. Three runs of up to 15 minutes each.

Everything below is in the **boot EXE** (`SLUS_004.86`, text 0x80010000–0x8009E000). During a
real match the runtime reported `dirty_ram_stats.blocks_run = 0`, `unknown_dispatch_log.total = 0`
and `dispatch_stats.miss_total = 0`, and `build-re/overlay_captures.json.d` holds only a capture
at 0x8000A000 (kernel area). So no gameplay code was seen running from a disc-loaded overlay.

Wording used here:

- **Observed** — I changed something in the running game and saw the result (value, screenshot or write trace).
- **Read** — taken from the disassembly, not exercised separately.
- **Inferred** — my interpretation; could be wrong.

## 1. Route to a match (observed, screenshots)

All waits are guest frames. Buttons are held 6 frames. Script: `scripts/to_practice.py`.

| Step | Input | Screen reached |
|---|---|---|
| 1 | wait for frame ≥ 1300 | Title "PRESS START" |
| 2 | Start | MODE SELECT (Exhibition / PoyPoy Cup / Options) |
| 3 | Cross | PLAYER SET UP (1P human, 2P–4P CPU, cursor on OK) |
| 4 | Cross | PLAYER ENTRY (character select) |
| 5 | Cross | GLOVE SET UP |
| 6 | Cross | STAGE SELECT, "PRACTICE" preselected |
| 7a | Cross, Cross | "PRACTICE STAGE / ROUND 1" card, then the practice arena. P1 is controllable, the three CPUs stand still, no timer. Best place for experiments. Start returns to the title. |
| 7b | Down, Cross, Cross | "ICEBERG STAGE / ROUND 1", then a real match: timer, hearts HUD, CPUs fight, players end with "RETIRE!". |

Screenshots (copies in `notes/gameplay/shots/`):

- `shots/m1.png` — title, mode select, player set up, player entry, glove set up.
- `shots/m_06.png` — stage select, round card, practice arena.
- `shots/m_s0.png` — stage select on ICEBERG, round card, three frames of the real match.
- `shots/m_rest.png` — more match frames (P1 later "RETIRE!").
- `shots/m_mv.png` — P1 after Right / Left / Up (movement check).
- `shots/m_pk.png` — before and after picking up a rock.
- `shots/m_ch.png` — holding Cross with the rock, then the rock flying after release.
- `shots/m_opt0.png` — Options screen: Round, Sound, Camera, COM Lv, Strength. No key config screen exists.
- `shots/m_x0.png` — Start in practice returns to the title.

No BIOS-service error or crash occurred in any run.

## 2. Controller input

### 2.1 RAM

| Address | What | How confirmed |
|---|---|---|
| 0x800DCEAC | Raw pad buffer, port 1 (PsyQ `InitPAD` buffer, 0x22 bytes). Byte 0 status, byte 1 id (0x41), bytes 2–3 buttons active-low. Port 2 buffer at 0x800DCECE. | Observed: held L2 / R2 / L1 / L2+R2 / nothing; the 16-bit value at 0x800DCEAE equalled the injected mask every time (`scripts/find_pad.py`). Buffer registration read at 0x800126EC. |
| 0x800CE2AC | Base of a system struct; pad table is at +0x284. | Read (0x800132EC, 0x800296E8). |
| 0x800CE530 + 20·slot | Decoded pad table, one 20-byte entry per slot. slot = port·4 + multitap sub-port, so port 1 = slot 0, port 2 = slot 4. `+0x00` held, `+0x04` previous held, `+0x0C` newly pressed, `+0x10` newly released. Active-high, low 16 bits valid (upper 16 are garbage 0xFFFF). | Observed: same test as above, value = byte-swapped inverse of the mask. Write trace shows the writer is 0x800132EC (pc 0x80013374–0x80013398) every frame. |

Bit layout of the decoded word (active-high): L2 0x0001, R2 0x0002, L1 0x0004, R1 0x0008,
Triangle 0x0010, Circle 0x0020, Cross 0x0040, Square 0x0080, Select 0x0100, Start 0x0800,
Up 0x1000, Right 0x2000, Down 0x4000, Left 0x8000.

### 2.2 Functions

| Address | Role | Confidence |
|---|---|---|
| 0x800126EC | Pad init: registers the two raw buffers. | Read, high |
| 0x80078E18 | Table of per-controller-type handlers: 0x800133AC, 0x800133CC, **0x800132EC** (digital pad), 0x800133EC (multitap), 0x800134E4 (clear slot). | Read, high |
| 0x800132EC | `pad_decode_digital(sys, port)`: inverts and byte-swaps the raw buttons, computes pressed/released edges, stores the table entry. | Observed (write trace) + read, high |
| 0x800133EC | Multitap variant, fills 4 slots. | Read, medium |
| 0x80013738 | `pad_test(slot, mode, mask)`: mode 1 tests held, otherwise newly pressed. | Read, high |
| 0x80013600 | Per-slot Select+Start hold counter (60 frames → soft reset path). | Read, medium |
| **0x800296E8** | `player_update(player_index)`: fetches held and pressed words for this player and calls the action-state handler. Human: slot = byte at 0x800DCCD4 + player, words from the pad table. CPU: calls the AI at 0x800353EC, which writes synthetic held/pressed words into the player's control struct (+0x0C / +0x10). Inputs are forced to 0 unless the u16 at 0x800DB0CC is 1 (match running). | Read; AI words observed changing in a real match (values such as 0x0040, 0xC080, 0x30B0), high |
| 0x80078FE8 | Table of player action-state handlers, indexed by the s16 at `chr+0x42`. Called as `handler(obj, chr, held, pressed)` from 0x8002987C. | Read + observed state numbers, high |
| 0x8004B0A4 | Match start: fills the per-player button-mask rows (section 2.3). | Observed (write trace at match start), high |
| 0x80013070 | Boot: fills the two default button layouts at 0x800DAFE4 from ROM. | Observed (boot write trace, frame 7), high |
| 0x8002B668 | D-pad bits → facing angle (0–0xFFF) or −1. | Read, medium |
| 0x8002F6C0 | `set_anim(obj, id)`: writes the byte at `obj+0x61`. | Observed (write trace), high |

### 2.3 Button-to-action table (the key finding for remapping)

The game does not test fixed buttons for actions. Each action has a row of four u16 masks, one
per player, in the game-state struct `G = 0x800DB090`. Rows are 8 bytes apart; player N uses
`row + 2·N`.

| Row | Action | P1 value | CPU value | Used by |
|---|---|---|---|---|
| G+0x00 (0x800DB090) | Pick up | 0x0040 Cross | 0x0040 | states 0, 1, 2, 3, 4; AI |
| G+0x08 (0x800DB098) | Forward throw (hold = charge) | 0x0040 Cross | 0x0080 Square | states 3, 4; AI |
| G+0x10 (0x800DB0A0) | Duck (empty hands) | 0x0040 Cross | 0x0040 | states 0, 7; AI |
| G+0x18 (0x800DB0A8) | Jump (empty hands) | 0x00B0 Triangle+Circle+Square | 0x00B0 | states 0, 17; AI |
| G+0x20 (0x800DB0B0) | Slam | 0x0080 Square | 0 | state 3 |
| G+0x28 (0x800DB0B8) | Special / lethal throw | 0x0018 Triangle+R1 | 0x0018 | state 3 |
| G+0x30 (0x800DB0C0) | Suplex (backward throw) | 0x0020 Circle | 0 | state 3 |

- **Observed:** values read in practice and in a real match; written once per match by 0x8004B0A4.
- **Observed (`scripts/remap_test.py`):** stock, Triangle / Circle / Square each give action state 14
  (jump, peak height −1008). After writing 0x0010 to 0x800DB0A8, only Triangle jumps; Circle and
  Square do nothing. Restoring 0x00B0 restores all three.
- **Read:** row meanings for slam, special and suplex come from the carry handler 0x8002A3C8.
  **Observed:** with an item held, Circle → state 19, Square → state 4 with timer −1 then 5,
  Triangle → state 27 (`scripts/carry_actions.py`).
- Sources copied by 0x8004B0A4: CPU players get the ROM table at 0x80078124. Humans get one of two
  layouts stored at 0x800DAFE4 (layout A, rows +0x00..+0x30) and 0x800DB01C (layout B, same row
  order), chosen per player by bit N of the byte at 0x800DCCFB (bit set → A). In my runs the byte
  was 0x0E, so P1 used layout B. Layout A equals the CPU values; with it, throw+pickup held
  together gives the suplex. **I do not know what sets that byte** (not investigated).

### 2.4 Action states (s16 at `chr+0x42`)

| State | Handler | Meaning | Basis |
|---|---|---|---|
| 0 | 0x800299B4 | Free hands: move, pick up, duck, jump | Observed |
| 1 | 0x80029F88 | Reaching for an item | Read |
| 2 | 0x8002A2C8 | Lifting | Read |
| 3 | 0x8002A3C8 | Carrying; decides throw / slam / special / suplex | Observed |
| 4 | 0x8002A934 | **Charging the throw** | Observed |
| 5 | 0x8002AAB0 | Throw animation (anim 9 normal, 5 slam) | Observed |
| 6 | 0x8002C714 | Seen after P1 was hit in the match | Inferred |
| 7 | 0x8002AB50 | Duck | Observed |
| 9 | 0x8002CB24 | Being carried by another player | Read |
| 14 | 0x8002AE84 | Jump | Observed |
| 19 | 0x8002B5C0 | Suplex | Observed |
| ≥ 25 | 0x8002D904… | Glove specials (Triangle gave 27) | Observed number, meaning inferred |

In state 3 a throw button only counts after the pickup button has been released once
(flag 0x0200 in `chr+0x4A`). Read at 0x8002A400–0x8002A43C.

## 3. Objects and players

| Address | What | How confirmed |
|---|---|---|
| 0x800DB164 + 0x80·i | Object array (G+0xD4). i = 0–3 are the players, 4+ are items and stage objects. | Observed: P1 position fields follow the D-pad; items listed match the arena. |
| obj+0x18 / +0x1C / +0x20 | Local position X / Y / Z (s32). Right = +X, Up = +Z, up in the air = −Y. | Observed: X −4061 → −2591 after 40 frames Right, back with Left; Z changed only with Up. |
| obj+0x38 / +0x3C / +0x40 | World position (differs from local while carried). | Observed |
| obj+0x48 | Parent object while carried (item → carrier). | Observed on pickup |
| obj+0x54 | Pointer to the object's "chr" struct (heap, e.g. 0x80110118; **changes between runs**, always read it). | Observed |
| obj+0x5A | Facing angle, 0–0xFFF (0x400 = left, 0x800 = up, 0xC00 = right). | Observed |
| obj+0x60 | Object index (byte). | Observed |
| obj+0x61 | Animation id (0x3F idle, 0x08 carrying, 0x00 charging, 0x09 throwing). | Observed |
| obj+0x78 | Held item pointer on a player; carrier pointer on an item. 0 when none. | Observed: 0 → 0x800DB764 on pickup, cleared at release by 0x800383C4. |
| chr+0x18 / +0x1C / +0x20 | Position, 16.16 fixed. | Observed |
| chr+0x24 / +0x28 / +0x2C | Velocity X / Y / Z, 16.16 fixed, per game tick. | Observed on thrown items |
| chr+0x42 | Action state (section 2.4). | Observed |
| **chr+0x50** | s16 state timer. In state 4 it is the **throw charge**. Other states reuse it (lift timer, duck timer). | Observed |
| 0x800DCB64 + 24·player | Per-player stats (G+0x1AD4). +0x0A is used as lift strength. | Read |
| 0x800DCC84 + 20·player | Per-player control struct (G+0x1BF4). s16 at +6 is −1 for a human. CPU held/pressed words at +0x0C / +0x10. | Observed values, read meaning |

## 4. Throw charge

### 4.1 What happens (observed)

Script `scripts/trace_throw.py`, practice arena and real match:

1. Cross near an item: state 0 → 3 (carrying), `obj+0x78` set.
2. Cross pressed again: state 4, anim 0, `chr+0x50` reset to 0 (write at 0x8002A874).
3. While Cross stays held, `chr+0x50` grows by 1 per game tick (write at 0x8002AA88). One tick is
   two video frames: 108 after 219 frames. The counter itself does not stop.
4. On release: state 5, anim 9. The counter is clamped to 24 at that moment (0x8002BC84).
5. About 22 frames later the item leaves the hands (0x800383C4 clears the pointers) and gets its velocity.
6. State returns to 0.

Counter versus launch velocity (measured, item chr+0x24..+0x2C):

| Hold | Counter | Launch speed (horizontal) | Launch vy | Predicted vy |
|---|---|---|---|---|
| 40 frames | 18 | 256 | −218.0 | −218.2 |
| 80 frames | 39 → 24 | 256 | −288.0 | −288 |
| 50 frames | 24 | 288 | −160.0 | −160 |
| 30 frames (real match) | 14 | 288 | −58.0 | −58.2 |
| 6 frames, counter **poked to 24** | 24 | 288 | −160.0 | −160 |
| 6 frames, counter **poked to 10** | 10 | 288 | −17.0 | −17.5 |

The two poke rows show the counter alone sets the throw: same 6-frame hold, landing distance
6118 versus 2771 units.

### 4.2 Formula (read from 0x800387A8, matches every measurement above)

`item_launch(item, item_chr, thrower)` at **0x800387A8**; `c` is the thrower's `chr+0x50`:

- `c < 0` (slam; state 3 sets −1): speed 192, vy = +256 (downwards).
- Thrower state 19 (suplex): direction = facing + 0x800, speed 192, vy = +256.
- Thrower state ≥ 25: glove handler table at 0x800791DC.
- Otherwise, with `k = max(c − 2, 0)` and `c ≤ 24`:
  - item flag `item_chr+0x0E & 8` set: speed 256, vy = −(32 + k·256/22)
  - flag clear: speed 288, vy = +64 − k·224/22
- vx = −sin(facing)·speed, vz = −cos(facing)·speed.

So the charge does not change horizontal speed. It raises the launch angle, and the longer
flight gives the distance. Full charge is 24 ticks = 48 frames = 0.8 s; the first 2 ticks add nothing.

Flight (observed in `trace_throw.py`): vy increases by 28 per tick. The item is released about
957 units above its resting height. On each ground hit horizontal speed halves and it bounces
(vy 288 → −158, 178 → −103), until it stops.

The same charge value is used when a carried *player* is thrown (0x8002CCE8 in 0x8002CB24, read only).

### 4.3 Functions

| Address | Role | Confidence |
|---|---|---|
| 0x8002A3C8 | Carry handler (state 3). Starts the charge at 0x8002A870–0x8002A87C; slam at 0x8002A894; suplex at 0x8002A8B8. | Observed write + read, high |
| **0x8002A934** | Charge handler (state 4). Increments `chr+0x50` while the throw-row button is held; otherwise calls 0x8002BC64. Also turns the player with the D-pad. | Observed write + read, high |
| 0x8002BC64 | Throw start: clamps the counter to 24, sets state 5. | Read; clamp observed, high |
| 0x8002AAB0 | Throw animation handler (state 5). | Observed states, high |
| 0x80038294 | Detaches the item from the carrier, returns the facing angle. | Observed write, high |
| **0x800387A8** | Sets the item's launch velocity from the charge. | Read; numbers observed, high |
| 0x8002BD94 | Lift check: strength + timer·100 against the target's weight. | Read, medium |

## 5. How the two mods could hook in (assessment, nothing built)

**Button split.** No code change is needed. Write new masks into the seven rows for the human
player after 0x8004B0A4 has run, or into the layout at 0x800DB01C (and 0x800DAFE4) after boot.
Example: jump row 0x0010 (Triangle only), suplex row 0x0020 (Circle), throw row 0x0040 (Cross).
Options:

- A trusted plugin with a VBlank callback (`psx_mod_register_vblank_plugin`, gated on
  `psx_mod_game_started()`) that rewrites the rows with `psx_mod_write_half`. Simple, and the
  mapping can come from mod options.
- A declarative `[[patch]]` on `main_exe` cannot change the RAM rows directly (they are filled at
  run time), but it can change the ROM defaults that 0x80013070 copies at boot. I did not locate
  the ROM source of layout B, only the CPU table at 0x80078124.
- Limits: the pickup and duck rows share Cross by design (duck is what Cross does when nothing is
  in reach). CPU players read the same rows through their AI, so leave their columns alone.
  "Dive" (D-pad + jump) was not examined.

**Charge indicator.** The data is: player N is charging when `chr+0x42 == 4`; charge fraction is
`clamp(chr+0x50, 0, 24) / 24` (or `max(c−2, 0)/22` to match the real effect). `chr` =
word at `0x800DB164 + 0x80·N + 0x54`. Predicted first landing point can be computed from
section 4.2 plus gravity 28 per tick and the 957-unit release height. Drawing is the open part:

- A VBlank plugin can read the values, but I did not find a ready-made host overlay drawing call
  for plugins; `docs/HOST_GPU_DRAW.md` describes injecting GPU packets, which looks usable for a bar.
- Alternative: a function-entry hook or replacement (`mod_function_entry_funcs` +
  `psx_mod_set_function_replacement`) on 0x8002A934, which runs once per tick only while
  charging, to drive the drawing. This needs a regenerate.
- I did not locate the game's own HUD drawing code (hearts, timer), so drawing through the game's
  primitives is unexplored.

## 6. Not verified

- Meaning of the layout-select byte 0x800DCCFB and whether any menu changes it.
- States 1, 2, 6, 9–13, 15–18, 20+ beyond what the table says.
- Two-player input (port 2 = slot 4) was read from code only.
- Item flag `item_chr+0x0E & 8` (which items are "256" versus "288") — I only saw both cases happen.
- Lethal throw via R1: only Triangle was pressed.
- PoyPoy Cup mode was not entered. Only the Practice and Iceberg stages were played.
- The three `jalr` sites that use these tables are still "unresolved" in `analysis/indirect.json`:
  0x8002987C (table 0x80078FE8), 0x80029798 (table 0x80079094), 0x80038858 (table 0x800791DC).
  I did not edit seeds.
