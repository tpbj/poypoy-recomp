# Slice 3 (0x80040000..0x80058323) — globals, tables, struct layouts

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

Everything here was read from the disassembly of `disc/SLUS_004.86`. Nothing was run.
"Read" = taken directly from instructions; "inferred" = my interpretation. Items already
established by `sdk-symbols.md`, `input-and-throw.md` or `STATUS.md` are marked (known).

`W` = 0x800DB090 (match/world struct), `g` = 0x800CE2AC (system struct), as in the earlier reports.

## 1. Drawing globals used by every 2D routine in the slice

| Address | Meaning | Evidence |
|---|---|---|
| 0x800CE6CC | Next free GPU primitive (bump pointer). Every draw routine loads it, builds prims, stores it back. | Read: all `Gfx_*`, `Hud_*`, `Menu_*` functions |
| 0x800CE644 | Current draw-buffer index (0/1). Used as `base + index*0x14`. | Read |
| 0x8010E9C8 / 0x8010E9CC / 0x8010E9F0 / 0x8010E9F4 (+ index*0x14) | Per-buffer pointers to ordering tables (two OT sets: `…CC`/`…C8` and `…F4`/`…F0`). HUD uses `[0x8010E9CC + idx*0x14] + 4/8/0xC`. Which set is "front" was not determined. | Read (Hud_Draw 0x80053B58..0x80053B7C) |
| 0x800CE624 | Global frame counter (blink/animation phase in HUD and menus). | Read: `andi …,0x18`, `andi …,0x10` blink tests |
| 0x800CE2B2 | Scene brightness / fade level (u16), scaled into light colours and sprite shade. | Read: Lobby_Run, Studio_DrawScene, Gfx_DrawSpriteList |
| 0x800CE62C, 0x800CE630, 0x800CE634, 0x800CE638, 0x800CE63C, 0x800CE640 | Scene id, scene-done flag, **scene step**, (unused here), step timer/sub-step, step flag. `func_8001205C(id)` sets the id and zeroes the rest. | Read; scene id/done (known) |
| 0x800CE530 / 0x800CE53C | Pad 0 held / pressed (known). Menus and the lobby read these directly. | Read |
| 0x800CE4A8.. | `GsRVIEW2` camera record passed to `GsSetRefView2`. 0x800CE4D8/0x800CE4F0/0x800CE508: three `GsF_LIGHT` records. | Read |
| 0x800CE520 | `GsDOBJ2` of the current stage / room model (sorted by `GsSortObject4`). | Read |
| 0x800EB348 (32 x 8 bytes), index 0x8009DCF0 | Ring of queued `RECT`s for ClearImage (`func_80013B40`). | Read: 0x8005604C, 0x80056120 |
| 0x800CE65C | s16; the HUD tag of panel `value-1` blinks, the others are steady. Meaning not determined (highlighted player). | Read 0x800549E4 |

Screen is 512 x 240 in a match (panel strips span x 0..0x200, y up to 0xF0).

## 2. Per-player stats record `S = 0x800DCB64 + player*0x18` (W+0x1AD4)

| Offset | Type | Meaning | Evidence |
|---|---|---|---|
| +0x02 | s16 | Heart value maximum | Read: HUD heart fill = 18*S[4]/S[2]; heal stops at S[2] |
| +0x04 | s16 | Heart value current (0 = out) | Read: HUD, PickupEffect_Heal, explosion tail subtracts 3 |
| +0x06 | s16 | Displayed heart value; moves 1 per frame toward +0x04 | Read 0x800546D0..0x800546FC |
| +0x0A | s16 | Lift strength (known, gameplay report) | — |
| +0x0C | s16 | PSY gauge maximum | Read: Hud_DrawPsyGauge, PickupEffect_RestorePsy |
| +0x0E | s16 | PSY gauge current; a glove special subtracts `cost[type][level]` (u16 table 0x80078ACA, 10 bytes per type) | Read: func_8002D778, func_8002C24C |
| +0x12 | u8 | HUD panel state: 1 = clut cycle from table 0x80078A84, 2 = blink, 4 = healing (adds 1 to +0x04 per frame until +0x02) | Read 0x80053FFC..0x80054230 |
| +0x13 | u8 | Counter for +0x12 | Read |
| +0x14 | u8 | Status timer (pickup effects write 180 / 240; explosion code writes 0x5A) | Read |
| +0x15 | s8 | Character id. 0x0E switches the HUD to a 2-panel layout (x 0x190). Portrait clut = 0x1F0 + id. | Read |
| +0x16 | u8 | Glove type = the player state it triggers (0x19..0x2A) | Read: func_8002D778 stores it into actor+0x42 |
| +0x17 | u8 | Glove level (0..2) | Read: cost lookup, Glove_SelectMenu |

Glove id (0..74, names at 0x8007A0F0, 12 bytes each) = level*14 + base, and
`type = table 0x80078CF0[base]` (Read in Glove_SelectMenu 0x8004A944..0x8004AC38):

Base name → type (player state) → effect index k = type - 25, in table order: BOMB 0x1C (k3), KNIFE 0x23 (k10), SEEKER 0x26 (k13), CRUSH 0x1E (k5), HOP 0x1F (k6),
THUNDER 0x20 (k7), CHASE 0x1B (k2), HUNTER 0x21 (k8), SHOUT 0x19 (k0), HURRICANE 0x22 (k9),
HAIL 0x25 (k12), STAR 0x1A (k1), MAGIC 0x24 (k11), POISON 0x1D (k4). Table bytes 14..17 are
0x27..0x2A (k14..k17); which of the 32 named special gloves (ids 42..73) use them was not traced.
The name ↔ effect pairing is derived from two tables, not observed in play.

## 3. Objects and actors (extends the known layout)

- Object array 0x800DB164, 0x80 bytes each: 0..3 players (known), **4..51 = 48 item slots at 0x800DB364**
  (Read: loop bound 0x30 in func_80037E18, func_80038FC8).
- `obj+0x54` → actor ("chr") node, 0xCC bytes, from the node pool (`func_80013BF8(list)` alloc,
  `func_80013C90` free; list heads at 0x800EAD00 + list*0xCC; free list 0x8010ED2C). List 0 = object actors,
  **list 3 = effects** (head 0x800EAF64).
- Object fields read in this slice: `+0x48` parent/carrier (known), `+0x58/5A/5C` rotation, `+0x60` index,
  `+0x61` anim (known), `+0x62` actor count, `+0x63` shadow/collision radius (0 = no shadow, Read in
  Match_DrawShadows), `+0x64/66/68` collision extents (table 0x800788B4, 6 bytes per type), `+0x6A` per-type
  constant set by the `ItemTypeNN_Init` stubs (meaning not determined), `+0x70` speed (16.16),
  `+0x74` heading / lobby zone id, `+0x78` held item / carrier (known) / save-terminal state for the lobby NPC.
- Actor fields: `+0x0C` **item type** (u16), `+0x0E` flags, `+0x18..0x20` position, `+0x24..0x2C` velocity (known),
  `+0x30/+0x31` lifetime/alpha (pickups), `+0x38` animation script pointer, `+0x3C` script index,
  `+0x42` state, `+0x44` sub-phase, `+0x50/+0x52` timers (known), `+0x5C` glove level / owner,
  `+0x64` pickup kind, `+0x68` model attribute (bit 31 = hidden, toggled by func_8002F7D0).
- Effect nodes (list 3): `+0x0C` effect type 1..8, `+0x4C` owner object, `+0x50/+0x52` timers.

### Item dispatch (Read in func_80037E18, func_80038D44, func_800387A8)

| Table | Indexed by | Content |
|---|---|---|
| 0x800790BC (33 entries) | item type | `ItemTypeNN_Init(obj, chr)`; default 0x800380A8 |
| 0x80079140 (39 entries) | item type, while state < 6 (type 0 uses entry 0) | `ItemTypeNN_Update(obj, chr)` |
| — | state == 6 | `Item_State6_Explosion` (0x80042650) for every type |
| 0x800791DC (18 entries) | thrower state - 25 | `GloveFxNN_Launch(item, chr, thrower, angle, level)`; item state becomes k+7 |
| 0x80079224 (18 entries) = 0x80079208 + state*4 | item state - 7 | `GloveFxNN_Update(obj, chr, chr+0x5C)` |
| 0x80079280 / 0x80079294 / 0x800792A8 (5 each) | state | types 3 / 4 / 5: 0 idle, 1 carried/thrown, 2 flying, 3 landed, 4 (0x80037F3C) |
| 0x800792BC, 0x800792D0 (6 each) | state | types 10,11,12 / 13 |
| 0x800792E4 (+1..+3) | state | type 6 (dispatcher func_800322EC, slice 2) |
| 0x80079318 (6) | chr+0x64 | pickup (type 7) behaviour modes |
| 0x80079330 (6) | chr+0x64 | pickup effects on collection: heal, status 0x100, status 0x200, PSY +50 %, heal, counter W+0x1C5C[p] |
| 0x800792F4 (9) | effect node type | `Effect_UpdateTypeN` |
| 0x80079438 (5) | 0x800DB104 | lighting phases of stage object type 34 |

Inferred item identities: types 3 and 4 explode on landing (bombs); type 5 breaks and spawns pickups
(live count in byte 0x800DCD6B); type 7 = pickup; types 34, 36, 38 are stage-specific objects spawned by stage
init handlers (models 0x80181F78, 0x8017CC70). Other types were only numbered.

Other W fields read here: `W+0x39` player count (known), `W+0x3A` (0x800DB0CA) loader-thread handle/busy,
`W+0x48` match time left in ticks (30 per second), `W+0x4C` (0x800DB0DC), `W+0x50` (0x800DB0E0) **stage id**
(6 = practice), `W+0x54` (0x800DB0E4) match frame counter, `W+0x58..0x66` sky gradient colours,
`W+0x68` (0x800DB0F8) set to 30 when type-6 items land, `W+0x6C..6E` colour bytes, `W+0x70` (0x800DB100)
pointer to the stage object, `W+0x74` (0x800DB104) stage-object phase, `W+0x1C4C/4D/4E` Cup id / round /
roulette index, `W+0x1C48` node pointer, `W+0x1C54`, `W+0x1C5C[p]` pickup counter,
`W+0x1CD6[p]` (0x800DCD66) per-player glove-use counter (func_80039DA8), `W+0x1CE1..1CE4` dialog choice
count / cursor, 0x800DCCDC / 0x800DCCDD / 0x800DCCDE mode and stage bytes (0x800DCCDC == 0xFF: Hud_Draw draws only a taller strip
with two sprite lists and skips panels and timer, and the PSY gauge is refilled; practice mode by inference).

## 4. Cup profile / save data

| Address | Meaning | Evidence |
|---|---|---|
| 0x800DCCFC (W+0x1C6C), 0x18 bytes | Cup profile: `+0x00` u32 money (inferred: printed by Lobby_PrintMoney, changed by shop code), `+0x06` six u16 owned-glove masks (14 bits each, glove id = row*14 + bit), `+0x14` owned count (func_8002C28C) | Read |
| 0x800DB060..0x800DB074 | Working copy of the six profile words (Lobby_Run copies 0x800DCCFC → here every frame) | Read 0x8004E8B4 |
| 0x800DAFE4 (0x25 words) | Key layouts A/B (known) — saved together with the profile | Read: SaveTerm_State06_WriteFile |
| 0x800DE87C (0x200) / 0x800DEAFC (0x200) | Load buffer / save buffer for file `bu00:BASLUS-00486PoyPoy`; last byte = checksum (func_80019E40 over 0x1FF bytes) | Read |
| 0x80077C0A/0B | Port/slot digits inside the filename string (patched before use) | Read |
| 0x8007944C (13 entries) | Save-terminal state machine, state in NPC `obj+0x78`, run by 0x80051E2C | Read |

Lobby data file loaded at 0x80170000: words at +0x00..0x0C texture/model offsets, +0x20..0x30 room data,
`[+0x34]` message-offset table, `[+0x38]` choice-text table (15 bytes per entry), `[+0x40]` shop catalogue,
`+0x44` model. Zone tables: 0x80010CB8 (x, z, radius, flag per zone), 0x80010D08 (facing per zone),
0x80010D14 (usher room) (known, STATUS.md).

## 5. Scene step tables in this slice

| Scene (handler) | Body | Step table | Steps |
|---|---|---|---|
| 3 | Setup_Run 0x800491E4 | 0x80078E70 (11) | init, player set up, player entry, card load, stats, glove set up, stage select, fill button masks, card character view, card character glove, card access |
| 7 | Lobby_Run 0x8004E8B4 | 0x80078EE8 (14) | init, enter, walk (2), approach zone, zone dialog, leave zone, back door, enter usher room, usher-room walk (8), approach usher, usher dialog, gate, leave to Cup, exit door |
| 8 | StudioIntro_Run 0x8004C53C | 0x80078FD8 (4) | init, wait load, play, exit |
| 9 | CupPrematch_Run 0x8004D994 | switch | init, wait load, stage roulette, glove set up |
| 11 | CupVs_Run 0x8004E168 | 0x80078F20 / 0x80078F2C (3 each, chosen by 0x800DCCDC) | pick opponents, slide in, show |

Step names are inferred from strings, sprite positions and the screens listed in STATUS.md; only lobby
steps 2 and 8 (free walk) and the terminal/shop behaviour are backed by runtime notes.

## 6. Sprite record formats (Read)

- `Gfx_DrawSpriteList` (0x80045618): 10-byte records `{s16 x, y; u16 w?, h?; u8 u, v …}` walked with stride 10.
- `Gfx_DrawSprite` (0x80045A94): 8-byte record `{u16 a, b; u8 c, d, e, f}` (fields at +0,+2,+4..+7) plus x, y, clut args.
- Window rectangles for `Menu_DrawWindowBox`: table copied from 0x80010A58 (8 bytes per window, indexes 0..5).
Field meanings inside the records were not worked out.
