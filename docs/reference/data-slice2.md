# Slice 2 data notes (0x80029000..0x8003FFFF) — globals, tables, struct layouts

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

Everything here is **read from the disassembly** (static). Nothing was run. Where a row repeats a fact that
`input-and-throw.md` observed at run time, it says "observed there". Offsets I only saw being copied or
cleared, without understanding them, are marked "?".

Names used: `P` = object record, `chr` = actor, `STAT[p]` = player record, `ctl` = CPU controller record,
`W` = 0x800DB090 (match struct), `g` = 0x800CE2AC.

## 1. Object record `P` (0x80 bytes)

Arrays: players `0x800DB164 + 0x80*i` (i = 0..3, count in byte `0x800DB0C9`), items/effects/hazards
`0x800DB364 + 0x80*j` (j = 0..47; `Item_UpdateAll` and `Item_FindFreeSlot` both loop 0x30 slots), plus one fixed
record at `0x800DCAE4` (item dropper). `Obj_Destroy` clears exactly 0x80 bytes and keeps `+0x60`.

| off | type | meaning | evidence |
|---|---|---|---|
| +0x00 | u32 | GsCOORDINATE2 flag word (set to 0 = "matrix dirty" after every update) | `Player_Update`, `Item_UpdateAll` store 0 after the handler; record is passed to `GsInitCoordinate2` |
| +0x04 | MATRIX | local rotation matrix | every `RotMatrix(P+0x58, P+4)` |
| +0x18/+0x1C/+0x20 | s32 | local position X/Y/Z (integer units, Y negative = up) | written from `chr+0x1A/+0x1E/+0x22`; observed in input-and-throw.md |
| +0x48 | ptr | parent coordinate system (non-zero while carried) | `Item_AttachToCarrier` → `GsInitCoordinate2(carrier, item)`; tested as "is carried" in many loops |
| +0x50 | ptr | model header: byte 0 part count?, bytes 1/2 collision radius/height units, then per-animation 8-byte rows (`+4` = animation data) | `Obj_CreateFromModel`, `Obj_SetAnimLocal`, `Obj_SetHitboxPreset` |
| +0x54 | ptr | first actor `chr` | everywhere |
| +0x58/+0x5A/+0x5C | s16 | rotation X/Y/Z; `+0x5A` = yaw 0..0xFFF | `RotMatrix(P+0x58, …)`; yaw observed in input-and-throw.md |
| +0x60 | u8 | own index in its array | preserved by `Obj_Destroy`; used to index `STAT[]`, the button rows, `0x800DCBB4[]` |
| +0x61 | u8 | current animation id | `Player_SetAnim`, `Obj_SetAnimLocal` |
| +0x62 | u8 | number of actors in the chain (`chr+4` = next) | loops in `Obj_SetScale`, `Obj_Destroy`, `Obj_AllocActor` sets 1 |
| +0x63 | u8 | per-type byte from `0x80078864[type]`; players copy `chr+0x31`; set to 0 when hidden (shadow size, inferred) | `Item_InitByType`, `Player_InitStatsFromCharacter` |
| +0x64/+0x66/+0x68 | s16 | collision extents (two horizontal, one vertical; exact axis order not decoded) | `Obj_TestOverlap`, tables `0x800788B4/B6/B8[type]`, `Obj_SetHitboxPreset` |
| +0x6A | s16 | non-zero selects the rotated-box overlap test | `Obj_TestOverlap` → `Obj_TestOverlapRotated` |
| +0x6C | u8 | index of the last object this one overlapped (written by the overlap test into the *second* argument) | `Obj_TestOverlap`; read by dodge states, CPU AI, hazards |
| +0x6D | u8 | thrower/owner index (+1?) of a flying item; skipped by its own collision test | `Item_DetachFromCarrier`, `Item_FlyStepHitPlayers` (`== 1` compare not fully decoded) |
| +0x6E | u8 | second owner byte, copied to spawned sub-objects and to the struck player | `Item_DetachFromCarrier`, `Item_FlyStep`, `Npc0E_SpawnShot` |
| +0x70 | s32 | items: horizontal speed (16.16-like, e.g. 0x1000000 / 0x1200000 in `Item_Launch`) | `Item_Launch`, all `ItemSpecial*_Launch` |
| +0x74 | s32 | items: heading angle; players: walk heading being eased | `Item_Launch`, `PlayerState_00` (`Angle_StepToward` on `P+0x74`) |
| +0x78 | ptr | players: carried object; items: carrier | observed in input-and-throw.md |
| +0x7C | s32 | players: walk-acceleration frame counter (0..15); state 23: captor object; item specials: target player index | `PlayerState_00/03`, `Player_BeginCaptured`, `ItemSpecial38_Launch` |

## 2. Actor `chr` (heap, from allocator 0x80013BF8)

| off | type | meaning | evidence |
|---|---|---|---|
| +0x04 | ptr | next actor of the same object | chain loops |
| +0x08..+0x0B | u8 | sprite/colour bytes (`+9/+A/+B` = RGB, faded by `Obj_FadeOut`) | sprite set-up in `Hazard06_SpawnShot`, `Item_SpawnTrailSprite` |
| +0x0C | s16 | object type (index into per-type update table `0x80079140` and the per-type data tables) | `Item_UpdateAll`, `Item_InitByType` |
| +0x0E | u16 | flag word A. Bits seen: 0x0001 item can hit / is "live", 0x0002 airborne-or-untouchable (set on hit, cleared on recovery; overlap loops skip it), 0x0004 ?, 0x0008 item flight class (speed 256 vs 288 in `Item_Launch`), 0x0040 item may be picked up, 0x0080 update even in state 0, 0x0100 player: movement slowed/odd-turn flag, 0x0200 player: confused (walk direction replaced via `Angle_ToDpadBits`), 0x0400 ?, 0x0800 player: forced duck, 0x1000 item refuses glove specials, 0x2000 player: timed status with sound 0x10AA at expiry. `Player_Update` clears mask 0x2F00 when `STAT+0x14` runs out | `Player_Update`, `PlayerState_00/03/07`, `Item_Launch`, `Cpu_FindNearestItem` |
| +0x10..+0x16 | s16 | sprite u/v/tpage fields (sprite actors only) | `GetTPage` result stored at +0x12 |
| +0x18/+0x1C/+0x20 | s32 | position, 16.16 (high halves at +0x1A/+0x1E/+0x22 are copied to `P`) | `Actor_Integrate` |
| +0x24/+0x28/+0x2C | s32 | velocity X/Y/Z, 16.16. Players in ballistic states reuse +0x24 as scalar speed along `chr+0x5C` | `Actor_Integrate`, `Player_MoveBallistic` |
| +0x30/+0x31 | u8 | model scale (0x10 normal, 0x20 giant, 8 shrunk; items grow in from small values) — inferred | `Obj_SetScale`, `Player_GrowStep`, `Player_ShrinkStep` |
| +0x34 | ptr | sprite image pointer (sprite actors) | `Hazard06_SpawnShot` |
| +0x38 | ptr | animation data pointer | `Player_SetAnim` |
| +0x3C | s16 | animation frame counter (handlers compare it with small constants for timed events) | reset by `Player_SetAnim`; `Obj_SetAnimFrame` |
| +0x42 | s16 | state id (players: section 4; items: section 5) | observed in input-and-throw.md |
| +0x44 | s16 | sub-state / phase | all handlers |
| +0x46 | s16 | second phase counter (hazards, trail sprites) | `Hazard06_Sub6/7`, `ItemTrail_Update` |
| +0x4A | u16 | flag word B. 0x0100 = immovable / being held (not pushed by `Obj_PushApart`), 0x0200 = "pickup button released since grab" (cleared on grab, tested before a throw is accepted), 0x2000 = animation finished (tested by nearly every handler before leaving a state), 0x4000 = item collides with players at rest | `Obj_PushApart`, `PlayerState_00/01/03`, `Item_FlyStep` |
| +0x4C | ptr | back-pointer to `P` | `Obj_CreateFromModel` |
| +0x50 | s16 | state timer; in state 4 the throw charge (observed in input-and-throw.md); in state 1 the lift-effort counter | |
| +0x52 | s16 | second timer (state 1: release-grace counter; items: bounce/aux timer 0x40 after launch) | `PlayerState_01`, `Item_Launch` |
| +0x5C | s32 | players: desired heading from the D-pad / knock-back heading; items in special flight: glove level (third argument of the flight handler) | `Dpad_ToAngle` result stored here; `Item_Launch` stores `STAT+0x17` |
| +0x60/+0x64 | s32 | type-specific (dropper: target Z, item type to drop; specials: timers) | `ItemDropper_*` |
| +0x68 | u32 | GsDOBJ attribute; 0x80000000 = not displayed | `Obj_ToggleDisplayBit`, `ItemSpecial35_LaunchHigh` |
| +0x6C | ptr | GsDOBJ coordinate pointer | `Obj_CreateFromModel` |
| +0x78 | ptr | GsDOBJ super = `P` | `Obj_CreateFromModel` |

## 3. Player record `STAT[p]` = 0x800DCB64 + 0x18*p

| off | type | meaning | evidence |
|---|---|---|---|
| +0x00 | s16 | from table 0x80078AA8[char] (unknown stat) | `Player_InitStatsFromCharacter` |
| +0x02, +0x04, +0x06 | s16 | hit points: all three initialised from 0x80078B08[char]; `+4` is the live value lowered by `Player_ApplyDamage` and tested as "player still in" by target loops; `+2`/`+6` look like round-start/max copies | `Player_ApplyDamage`, `Player_FindNearestOther`, `Npc0E_SpawnClone` writes +2 = +6 = 1 |
| +0x08 | s16 | walk speed (multiplied into rsin/rcos in states 0, 3, 20, 21) | 0x80078AE8[char] |
| +0x0A | s16 | lift strength (observed use in input-and-throw.md) | 0x80078AC8[char] |
| +0x0C | s16 | glove power maximum | `Player_Update` clamps `+0xE` to it |
| +0x0E | s16 | glove power, refilled each frame by `+0x10`, spent by `Player_TryGloveSpecial`; also changed by states 4, 12, 19 | `Player_Update` |
| +0x10 | s16 | glove power refill rate (0x80078B6C[level]) | |
| +0x12, +0x13 | u8 | hit-flash flag and counter (set to 1 and 10 on damage) | `Player_ApplyDamage` |
| +0x14 | u8 | status-effect countdown; at 0 `Player_Update` clears `chr+0x0E & 0x2F00`; also set to 15 at the end of state 6 | |
| +0x15 | s8 | character id; 0x0E selects the NPC state table 0x80079094 | `Player_Update` |
| +0x16 | u8 | glove type = the player state entered by the special (25..42); 0x27 is special-cased | `Player_TryGloveSpecial` |
| +0x17 | u8 | glove level (1..4), copied to the launched item's `chr+0x5C` | `Item_Launch` |

Other per-player data:

| address | what | evidence |
|---|---|---|
| 0x800DCBB4 + 4*idx | per-object s16 pair: `+0` weight (compared with lift strength; used in `Item_CollideItem`), `+2` second value (0x14..0x28) | `Player_TryLift`, `Item_InitByType` copies 4 bytes from 0x800789A0[type] |
| 0x800DCC84 + 0x14*p | CPU controller record `ctl`: `+0` target object ptr, `+4` level byte, `+5` flag byte, `+6` AI state (index into 0x800793B8, -1 = human), `+8` state timer, `+0xA` cadence counter, `+0xC` synthetic held, `+0x10` synthetic pressed | `Cpu_UpdateInput`, `CpuState_*` |
| 0x800DCCDC | byte: 0xFF or bit 0x80 change damage/AI behaviour (debug/handicap switch, not understood) | `Player_ApplyDamage`, `Cpu_PickPlayerTarget` |
| 0x800DCCFB | per-player bit: button layout A/B (see input-and-throw.md) | read in states 1 and 3 |
| 0x800DCD5C | CPU level byte | `Cpu_PickPlayerTarget` |
| 0x800DCD66 + type | byte counters of live items of types 1..4 | `Item_DecTypeCount`, `ItemDropper_State01_Fly` |
| 0x800DCD6C | camera mode (index into 0x800793F4); states 39 and 42 set it to 4 | `Camera_Update` |
| 0x800DCD6F | byte read at stage init (sub-case 1 / <2) | `Stage_Init` |

## 4. Player state table 0x80078FE8 (index = `chr+0x42`), call `handler(P, chr, held, pressed)`

The functions are already in `symbols.toml` as `PlayerState_NN`; proposed descriptive names are in REPORT.md §3.
Transitions seen in code (static):

- 0 → 1 (grab target found, `P+0x78` = target; a grabbed *player* is put in state 8), 0 → 7 (duck row, or flag 0x800),
  0 → 14 (jump row pressed, no direction change), 0 → 15/16/17/18 (`Player_StartDodge`: jump row pressed while the
  D-pad points away from the facing).
- 1 → 2 (`Player_TryLift` success), 1 → 0 (button released too long, or target lost).
- 2 → 3 at animation end (item attached on animation frame 1), 2 → 0 if the target went away.
- 3 → 4 with `chr+0x50 = 0` (throw row), 3 → 4 with `chr+0x50 = -1` (slam row W+0x20), 3 → glove state
  (special row W+0x28 through `Player_TryGloveSpecial`), 3 → 19 (suplex row W+0x30 while carrying an item) or
  3 → 12 (same row while carrying a player; the test is `P+0x78 < 0x800DB364`).
- 4 → 5 (`Player_BeginThrow`), 5 → 0 at animation end.
- any → 6 through `Player_ApplyHit`; 6 → 0.
- 8 (grabbed) → 9 is set by the lifter side (`Item_AttachToCarrier` writes state 1 for items; for players the
  carried state 9 is entered in code I did not trace), 9 → 11 (`Player_BeginThrownFlight`), 9 → 13 (escape,
  anim 0x2A, sound 0x1008), 9 → 10 (carrier lost it), 10/11/13 → 6.
- 20, 21, 23, 24 are entered from outside the table: `Player_BeginGiant`, `Player_BeginShrunk`,
  `Player_BeginCaptured`, `Player_BeginHazardStun`. 22 is entered by `ItemSpecial31_LaunchA`.

## 5. Item states and tables

`Item_UpdateAll` (0x80037E18) per slot: skip when state 0 and flag 0x80 clear; type 0 → `0x80079140[0]`; state 6 →
`0x80042650`; state ≥ 7 → `0x80079208[state](P, chr, chr+0x5C)`; else `0x80079140[type](P, chr)`.

Generic item states (table 0x8007926C, used by types 1, 2, 38):

| state | handler | meaning |
|---|---|---|
| 0 | `Item_State0_Rest` | on the ground (also grow-in and removal countdown) |
| 1 | `Item_State1_Carried` | attached to a carrier; calls `Item_Launch` at release |
| 2 | `Item_State2_Thrown` | ballistic flight with bounces |
| 3 | `Item_State3_Dropped` | falling after the carrier was hit |
| 4 | `Item_State4_Delivered` | being lowered by the item dropper |
| 5 | (set by `Item_FlyStep`, hazards) | knocked away / sliding; handler is in the next slice (0x80042xxx) |
| 6 | 0x80042650 | not in this slice |
| 7..24 | `0x80079208[state]` | glove-special flight, = thrower state − 18 |

**The glove-special tables overlap.** `0x800791DC` is indexed by `thrower state − 25` and really has 18 launch
entries (0x800791DC..0x80079220); `0x80079208` is indexed by the *item* state 7..24, so its used part is
0x80079224..0x80079268. `indirect-calls.md` lists them as an 11-entry and a 25-entry table; the 36
pointers are the same, only the split differs.

| thrower state | launch `(item, chr, thrower, angle)` | item state | flight `(item, chr, level)` |
|---|---|---|---|
| 25 | 0x8003EC98 | 7 | 0x8003ED40 |
| 26 | 0x80040270 * | 8 | 0x80040388 * |
| 27 | 0x8003D500 | 9 | 0x8003D824 |
| 28 | 0x8003AB80 | 10 | 0x8003ACA8 |
| 29 | 0x80041194 * | 11 | 0x8004127C * |
| 30 | 0x8003C068 | 12 | 0x8003C128 |
| 31 | 0x8003C458 | 13 | 0x8003C574 |
| 32 | 0x8003CD84 | 14 | 0x8003CEA4 |
| 33 | 0x8003E104 | 15 | 0x8003E210 |
| 34 | 0x8003F3CC | 16 | 0x8003F518 |
| 35 | 0x8003B2AC | 17 | 0x8003B3EC |
| 36 | 0x80040B94 * | 18 | 0x80040CA4 * |
| 37 | 0x8003FBF8 | 19 | 0x8003FD5C |
| 38 | 0x8003B76C | 20 | 0x8003B898 |
| 39 | 0x80041588 * | 21 | 0x800415DC * |
| 40 | 0x80041A14 * | 22 | 0x80041B64 * |
| 41 | 0x80041D90 * | 23 | 0x80041E30 * |
| 42 | 0x80041EA0 * | 24 | 0x80041F54 * |

`*` = outside this slice (0x80040000+). Note 0x80041B64 calls `Player_BeginShrunk` and 0x80041D90 calls
`Player_BeginGiant`, so glove states 40 and 41 are probably the shrink and giant gloves (inferred from callers only).

Per-type data tables (index = `chr+0x0C`): model pointers `0x80078710` (stage 6: `0x800787AC`), rest height s16
`0x800787C4`, carry height s16 `0x80078814`, shadow byte `0x80078864`, extents s16×3 at `0x800788B4` (stride 6),
weight record 4 bytes at `0x800789A0`. Types seen: 0 dropper, 1/2/38 generic items, 4 (no pitch in flight), 6
Hazard06, 7 (target of `Cpu_FindNearestType7`, spawned by `Player_SpawnHitDrop`), 8 Hazard08, 10 burst from special
28, 32 Hazard32, 33 Hazard06 shot, 34 Hazard34, 35 Hazard35.

## 6. Other tables in this slice

| table | indexed by | users |
|---|---|---|
| 0x80079094 (10) | `chr+0x42` of a player whose character id is 0x0E | `Player_Update`; handlers `Npc0E_State0..9`. The earlier report called this "player absent/out states"; the code selects it by `STAT+0x15 == 0x0E` |
| 0x80079418 (8) | stage id (0x800DB0E0) | `Stage_Init` |
| 0x800792E4 (4) + 0x80079354 (8) | `chr+0x42` / `chr+0x44` of type 6 | `Hazard06_Update` (0x800792E4 targets are in the next slice) |
| 0x80079374 (4) | `chr+0x44` of type 32 | `Hazard32_Update` |
| 0x80079384 (8) | `chr+0x44` of type 34 | `Hazard34_RunState` |
| 0x800793A4 (5) | `chr+0x44` of type 35 | `Hazard35_Update` |
| 0x800793B8 (15) | `ctl+6` | `Cpu_UpdateInput` |
| 0x800793F4 (9) | camera mode 0x800DCD6C | `Camera_Update` |
| 0x80079348 (3) | `chr+0x42` of type 0 | `ItemDropper_Update` |
| 0x80010904 (8 words) / 0x80010924 (8 words) | 8-way direction | `Dpad_ToAngle` / `Angle_ToDpadBits` |
| 0x80078CDC[char] | byte: dodge style (0 → forward dive only, 2 → back/side variants) | `Player_StartDodge` |
| 0x80078B0F[glove] | byte: animation id of the glove special | `Player_TryGloveSpecial` |
| 0x80080268[char] | u16 sound id of the hit voice | `Player_ApplyHit`, `PlayerState_09` |
| 0x80080480 / 0x80080490 | CPU odds by level | `CpuState_04_CarryDecide`, `Cpu_Think` |

## 7. Globals

| address | meaning | evidence |
|---|---|---|
| 0x800DB0C9 | number of player objects (the NPC stage changes it at run time) | loop bounds; `Npc0E_SpawnClone` increments, `Npc0E_State9_Merge` sets 2 |
| 0x800DB0CC | u16, 1 while the match accepts input (known) | |
| 0x800DB0D8 | frame counter used for "every Nth frame" tests | `Player_ShrinkStep` (&1), `Hazard35_Sub2_Roam` (&0x1F) |
| 0x800DB0E0 | stage id; start of the stage struct passed to the stage inits (`+4` = stage flag word 0x800DB0E4) | `Stage_Init` |
| 0x800DB0E4 | stage flag word: bit 1 slippery/ice-like walking (players use slower heading easing and items slide into state 5), bit 0 and bit 2 used by the dropper and camera | `PlayerState_00`, `Item_State3_Dropped`, `Camera_ModeFollowPlayers` |
| 0x800DB0F8 | camera shake countdown | `Camera_Update`, `ItemSpecial25_FlyHigh` sets 30 |
| 0x800DB100 / 0x800DB104 | Hazard32 object pointer / its phase bits | `Stage_Init4`, `Hazard32_*`, `Hazard08_Update` |
| 0x800CE4A8 | view/camera struct: `+0x0C/+0x10/+0x14` look-at position, `+0x20` pitch, `+0x24` yaw (0x800CE4CC, also read by the D-pad conversion), `+0x28` distance, `+0x2C` mode scratch | `Camera_Mode*` |
| 0x800CE624 | global tick counter (low bits used for cadences) | `Camera_Update`, `ItemTrail_Update` |
| 0x800CE6DC..0x800CE6E8 | scratch results of the overlap/penetration tests | `Obj_TestOverlapRotated` |
| gp+0x60, gp+0x7C | CD state byte and retry counter | `Cd_ControlWithRetry` |
