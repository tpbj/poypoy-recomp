# Game internals

What is known about Poy Poy's own program (USA, SLUS-00486), gathered while porting and
testing. This is the organised summary; the research notes with every detail are in
[reference/](reference/).

## How far to trust this

Each fact below carries one of three marks.

| Mark | Meaning |
|---|---|
| **observed** | Something was changed or driven in the running game and the result was seen (a value, a screenshot, a write trace). |
| **read** | Taken from the disassembly of the program and not exercised separately. Usually right, sometimes subtly wrong. |
| **inferred** | An interpretation of what was read. Could be wrong. |

Function **names** are the ones in `symbols.toml`. For the game's own functions they are
informed guesses from static reading (status `guessed`); only the 554 SDK library functions
are confirmed by signature match. Three names are known to say the opposite of what the code
does ([reference/cpu-players.md](reference/cpu-players.md), quirk 5). Addresses, on the other
hand, are exact.

All game code is in the boot executable. Nothing has ever been seen running from code loaded
later from the disc (observed: zero interpreted instructions in every run).

## The program file

| | |
|---|---|
| File | `SLUS_004.86`, 583,680 bytes, sha256 `ea28b243d4102f2248e3768f4a0fc7d39d1e54282fa9d4117bf004f3b31ef578` |
| Load address / entry / text size | `0x80010000` / `0x8005832C` / `0x8E000` |
| `$gp` | `0x8009DCC8` |
| Functions | 1518: 554 PsyQ SDK (version 3.4 libraries) and BIOS thunks, 964 game functions |
| Game code ranges | `0x80011A0C..0x80028FFF` system, threads, graphics, match flow; `0x80029000..0x8003FFFF` players, items, gloves, computer players; `0x80040000..0x80058323` menus, lobby, shops, save, 2D drawing |
| Disc | one data track; `.bin` 274,497,216 bytes, sha1 `a8afa738bc4772b921a09572baf020476864d694`, crc32 `4944fdae` |

## Memory map highlights

| Address | What | Mark |
|---|---|---|
| `0x800CE2AC` | **System struct `g`** (0x4D8 bytes): draw / display environments, camera, lights, pad table, thread lists, scene machine, CD request ring | read |
| `0x800CE530 + 20·slot` | Decoded pad table (`g+0x284`). slot = port·4 + multitap sub-port. `+0` held, `+4` previous, `+0xC` newly pressed, `+0x10` released; active-high | observed |
| `0x800CE624` | Game tick counter (`g+0x378`) | observed |
| `0x800CE62C / 630 / 634 / 63C` | Scene id / scene-finished flag / step / sub-step | observed |
| `0x800CE4CC` | Camera yaw (`g+0x220`); D-pad input is rotated by it | read |
| `0x800DAFE4` | Config / save block, 0x94 bytes: two button layouts, screen offset, options, saved Cup record | read |
| `0x800DB090` | **Match struct `W`**: button rows at `+0`, phase at `+0x3C`, clock at `+0x48`, stage at `+0x50` | observed |
| `0x800DB164 + 0x80·i` | **Objects**, 52 of them: 0..3 players, 4..51 items, hazards, scenery (`W+0xD4`) | observed |
| `0x800DCB64 + 0x18·p` | Per-player stats `STAT[p]` (`W+0x1AD4`): hearts at `+4`, character id at `+0x15` | read, hearts observed |
| `0x800DCC84 + 0x14·p` | Per-player controller record `ctl` (`W+0x1BF4`): `+6` = −1 for a human; computer players' held / pressed words at `+0xC` / `+0x10` | observed values, read meaning |
| `0x800DCCD4[p]` | Player → pad slot | read |
| `0x800DCCDC` | Cup id (0 Junior, 1 Senior, 2 Master); `0xFF` in Practice | observed |
| `0x800DCCDD` | Cup stage counter 0..5; 6 = King fight | observed |
| `0x800DCCFC` | **Cup profile**, 0x18 bytes: what the save file stores | observed |
| `0x800DCEAC`, `0x800DCECE` | Raw pad buffers of ports 1 and 2 (0x22 bytes each) | observed |
| `0x800DE87C`, `0x800DEAFC` | Save file load / save buffers (0x200 bytes each) | read |
| `0x8010D570` | Thread (coroutine) pool, 4 nodes of 0x424 bytes; loaders run as threads | read |
| `0x80170000` | Lobby data file while in the lobby (messages, shop catalogue) | read |
| `0x8007A0F0` | Glove names, 75 entries of 12 bytes | observed |

Struct layouts field by field: [reference/data-slice1.md](reference/data-slice1.md) (`g`,
`W`, threads, CD, config), [data-slice2.md](reference/data-slice2.md) (objects, actors,
`STAT`, items), [data-slice3.md](reference/data-slice3.md) (2D drawing, lobby, shops, save).

### Objects and actors

An object record is 0x80 bytes. The fields used most (observed unless marked):

| Offset | Field |
|---|---|
| `+0x18 / +0x1C / +0x20` | position X / Y / Z (s32). Right = +X, "up the screen" = +Z, up in the air = −Y |
| `+0x38..+0x40` | world position (differs from the local one while carried) |
| `+0x48` | parent object while carried |
| `+0x54` | pointer to the object's actor `chr` (heap; changes between runs, always read it) |
| `+0x5A` | facing angle 0..0xFFF: 0 down, 0x400 left, 0x800 up, 0xC00 right |
| `+0x60` | own index |
| `+0x61` | animation id |
| `+0x78` | held item (on a player) or carrier (on an item) |

Actor `chr`: `+0x0E` status flags, `+0x18..` position 16.16, `+0x24..` velocity per tick,
`+0x42` **action state**, `+0x44` phase inside the state, `+0x50` state timer (the throw
charge in state 4), `+0x5C` wanted heading.

## Timing

One game tick is two video frames: 30 ticks per second (observed). The round clock
(`W+0x48`) counts ticks and starts at 3600 = 2:00. Player updates, the computer players and
the throw charge all run once per tick.

## Scene machine

`g+0x380` is the scene, `g+0x388` the step inside it; each scene has a step table.

| Id | Scene | Id | Scene |
|---|---|---|---|
| 0 | boot | 9 | Cup pre-match (roulette, glove set up) |
| 1 | title | 10 | continue |
| 2 | options | 11 | Cup VS screen |
| 3 | setup (player set up, entry, gloves, stage select) | 12 | Cup result |
| 4 | pass | 13 | King ending |
| 5 | **match** | 14 | ending |
| 6 | attract demo | 15 | still |
| 7 | **lobby** | 16 | unused debug scene |
| 8 | studio intro | | |

Scene ids observed by the bot on every route it walked; step names are inferred from strings
and screens ([reference/data-slice3.md](reference/data-slice3.md), section 5). Inside a
match, `W+0x3C` is the phase: 0 intro / between rounds, 1 play (players accept input),
2 round over.

Arena ids (`W+0x50`, observed): 0 Practice, 1 Flat Land, 2 Moai Land, 3 Park, 4 Robots,
5 Desert, 6 Iceberg, 7 King's stage.

## Controller input and the button rows

Raw pad → `pad_decode_digital` (`0x800132EC`) → pad table (observed by write trace). Decoded
bits, active-high: L2 `0x0001`, R2 `0x0002`, L1 `0x0004`, R1 `0x0008`, Triangle `0x0010`,
Circle `0x0020`, Cross `0x0040`, Square `0x0080`, Select `0x0100`, Start `0x0800`, Up
`0x1000`, Right `0x2000`, Down `0x4000`, Left `0x8000`. (The debug interface's pad words are
the console's raw format instead: active-low, different bit order; see TESTING.md.)

The game never tests fixed buttons for actions. Each action has a row of four u16 masks, one
per player, at the start of `W`; rows are 8 bytes apart and player N uses `row + 2·N`
(**observed**: rewriting a row changes which button does it).

| Row | Action | Human default | Computer players |
|---|---|---|---|
| `W+0x00` | pick up | Cross | Cross |
| `W+0x08` | forward throw, hold = charge | Cross | Square |
| `W+0x10` | duck (empty hands, nothing in reach) | Cross | Cross |
| `W+0x18` | jump (empty hands) | Triangle, Circle, Square | same |
| `W+0x20` | slam (carrying) | Square | none |
| `W+0x28` | glove special (carrying) | Triangle, R1 | same |
| `W+0x30` | backward throw / suplex (carrying) | Circle | none |

The rows are filled at every match start by `0x8004B0A4` from two layouts stored in the
config block (`0x800DAFE4` layout A = the computer players' values, `0x800DB01C` layout B),
chosen per player by a bit in `0x800DCCFB`; the ROM source of both is `0x80078124` (read).
What sets that bit is not known. Pick up, throw, duck and the carry actions test **held**
buttons; jump tests a **new press**. With empty hands pick up wins over duck, duck over jump.
While carrying, nothing happens until the pick-up button has been released once; the carry
state never looks at the jump row, so nothing can make a player jump while carrying.

## Player state machine

`Player_Update` (`0x800296E8`) runs once per player per tick, fetches the held and
newly-pressed words (pad table for a human, `ctl` for a computer player) and calls
`0x80078FE8[state](obj, chr, held, pressed)`.

| State | Handler | Meaning | Mark |
|---|---|---|---|
| 0 | `0x800299B4` | free hands: move, pick up, duck, jump, dive | observed |
| 1 | `0x80029F88` | reaching for an item / grabbing | read |
| 2 | `0x8002A2C8` | lifting | read |
| 3 | `0x8002A3C8` | carrying: decides throw / slam / special / suplex | observed |
| 4 | `0x8002A934` | charging the throw | observed |
| 5 | `0x8002AAB0` | throw animation | observed |
| 6 | `0x8002C714` | knocked back | observed (bot) |
| 7 | `0x8002AB50` | duck | observed |
| 8 | | grabbed by another player | observed (bot) |
| 9 | `0x8002CB24` | being carried | read |
| 12 | | suplex while carrying a player | read |
| 14 | `0x8002AE84` | jump | observed |
| 15..18 | | dive variants (see below) | observed |
| 19 | `0x8002B5C0` | suplex | observed |
| 25..42 | `0x8002D904`... | glove specials | observed numbers; per-glove table in reference/gloves-tested.md |

Transitions as read from the code: [reference/data-slice2.md](reference/data-slice2.md),
section 4. Character `0x0E` (King) bypasses all of this and uses a separate 10-entry table at
`0x80079094`.

Item states: 0 at rest, 1 carried, 2 thrown, 3 dropped, 6 exploding, 7+ glove special in
flight (observed by the bot).

## The throw charge (observed, formula read and matching every measurement)

1. Cross near an item: state 0 → 3.
2. Cross again: state 4; `chr+0x50` is reset to 0 and grows by 1 per tick while the throw
   button stays held.
3. On release it is clamped to **24** and the throw animation starts; about 22 frames later
   `item_launch` (`0x800387A8`) gives the item its velocity.

With `c` the charge and `k = max(c − 2, 0)`: horizontal speed is fixed (288, or 256 for items
with flag `chr+0x0E & 8`); the upward velocity is `+64 − k·224/22` (or `−(32 + k·256/22)`).
So charging does not throw harder, it throws **higher**, and the longer flight gives the
distance. Full charge is 24 ticks = 0.8 s; the first 2 ticks add nothing. Gravity adds 28 per
tick; each bounce halves the horizontal speed. A slam sets `c = −1`: speed 192, straight
down. Details and the measurement table: [reference/input-and-throw.md](reference/input-and-throw.md).

## The dive rule (read, then measured frame by frame)

In state 0, on one tick: a D-pad direction is **held**, the jump button is **newly pressed**,
and the character is **not yet facing** that direction → `Player_StartDodge` (`0x8002B050`),
states 15 to 18 depending on the character and the angle. Otherwise a new jump press starts
a plain jump (state 14).

The facing turns 22.5° per tick towards the D-pad, and that turn is the whole timing window:
2 ticks for a 45° change, 4 for 90°, 8 for 180°, none at all for the direction already
faced. A jump pressed even one tick *before* the direction is a plain jump. That is the
original game, not a port defect. What the port did add (and fixed) was a keyboard holding
two opposite directions at once. The optional "Easier dive" widens the window by editing the
inputs of the stock handler ([MODS.md](MODS.md)). Everything: [reference/dive.md](reference/dive.md).

## Save format

A save is a standard 128 KB memory-card image (the `.sav` files of this port are exactly
that) holding one file, `BASLUS-00486PoyPoy`, one 8 KB block.

| Where | What | Mark |
|---|---|---|
| card `+0x00` | `MC` header | observed |
| card `+ i·128`, i = 1..15 | directory frame: state `0x51` = first block of a file, file name at `+0x0A` | observed |
| card `+ i·8192` | data block i: `SC` at +0, title "Poy Poy" | observed |
| block `+0x100` | payload: the 0x94-byte config block (`0x800DAFE4`) including button layouts, screen offset, sound option | read |
| block `+0x194` | **Cup profile**, 0x18 bytes (below) | observed |
| block `+0x1FF` | checksum: low byte of the sum of bytes 0..0x1FE; the game refuses a save that fails it | observed |

Cup profile:

| Offset | Field | Mark |
|---|---|---|
| `+0x00` u32 | money, in thousands of dollars | observed |
| `+0x04` u32 | bits 0-1 class (0 Junior, 1 Senior, 2 Master, 3 King); bits 2-15 locked-character mask, cleared by the first cup win | observed |
| `+0x06` u16 ×6 | owned gloves, 14 bits per word; glove id = word·14 + bit | observed |
| `+0x14` u8 | owned count (recounted by the game) | read |

Readers in this repository: `launcher/poypoy_launcher.c` (the start screen's one-line
summary), `bot/card.py`, `tools/test/headless/mc.py`. The game reads the save at boot;
Select on CHARACTER SELECT or PLAYER SET UP re-reads it.

## Gloves

75 names in the table; ids 0..73 can be owned, 74 is `COMMON` (no glove). 14 families × 5
tiers = 70, plus METEOR (70) and DWARF, GIANT, DEATH (71..73).

| Ids | Tier | How obtained (observed in the play-through) |
|---|---|---|
| 0..41 | levels 1, 2, 3 | Glove Shop, any of them directly |
| 42..55 | tune-up tier 1 | Tune-Up Shop (appears at class SENIOR): tune a level-3 glove; **the tuned glove is consumed** (N becomes N+14) |
| 56..69 | tune-up tier 2 | tune a tier-1 glove |
| 71..73 | DWARF, GIANT, DEATH | Shady Guy (appears at class MASTER), flat price, he chooses |
| 70 | METEOR | beat King after a Master Cup won without a continue |

Names, prices and the exact rules: [completion/GLOVES.md](../completion/GLOVES.md). What each
id does when fired (action state, item state, cost, whether computer players use it):
[reference/gloves-tested.md](reference/gloves-tested.md). Glove handler table for launches:
`0x800791DC`.

## Lobby

Lobby player object = object 0 (`+0x18` x, `+0x20` z, `+0x66` room, `+0x74` zone). A trigger
zone fires only while the player is inside its circle **and** facing within ±512 (of 4096)
of the zone's angle (read in `0x80052F28` / `0x80053204`; observed by walking). Zone tables:
`0x80010CB8` (x, z, radius, flag), `0x80010D08` (facing), `0x80010D14` (usher room). Lobby
state table `0x80078EE8`, 14 steps. The save terminal is a 13-state machine at `0x8007944C`.
The Tune-Up counter must be approached along the corridor at x ≈ 200.

## Sound, video, CD

Read only, see [reference/data-slice1.md](reference/data-slice1.md) sections 5, 9 and 10: a
CD request ring served by a loader thread, sound requests posted by loader threads and
executed by the main thread, XA streaming for music, MDEC for the boot film.

## Open questions

- What sets the layout-select bit in `0x800DCCFB`.
- Whether `srand` is ever called (the computer players use BIOS `rand()`).
- States 10, 11, 13, 20..24 and most glove states beyond their numbers.
- 3 of the 112 indirect call sites remain unresolved, 12 are "suspected"
  ([reference/indirect-calls.md](reference/indirect-calls.md)).
- Whether an Exhibition visit before saving changes the saved gloves (level-1 bits appeared
  in RAM once after Exhibition GLOVE SET UP).
