# Slice 2 naming report — game functions 0x80029000..0x8003FFFF

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

Static analysis only. No build, recompiler or game run. Nothing outside `notes/symbols-game/slice2/` was written;
nothing was committed. **Every name is a guess** (`status = "guessed"`), and the notes say what it rests on.

## 1. Counts

| | count |
|---|---|
| Analyzer function starts in the slice (first is 0x80029400) | 300 |
| Already named in `symbols.toml` (not re-declared) | 48 |
| Unnamed, to be covered | 252 |
| Entries in `proposed_symbols.toml` | **252** (missing: 0) |

`scripts/build_proposed.py` checked: every pc is an analyzer function start in the slice and absent from
`symbols.toml`; names are C identifiers, unique, and do not collide with the 730 existing names; the TOML parses.

By subsystem (proposed entries):

| prefix | count | content |
|---|---|---|
| `ItemSpecialNN_*` | 59 | glove-special launch and flight handlers and their level variants |
| `Hazard06/08/32/34/35_*`, `Hazard06Shot_*` | 37 | stage creatures and machines |
| `Item_*`, `ItemTrail_*`, `ItemGroundSprite_*`, `ItemDropper_*`, `Actor_Integrate` | 36 | item pool, carrying, launch, flight, collisions, the item dropper |
| `Cpu_*`, `CpuState_NN_*` | 26 | CPU player AI |
| `Obj_*` | 25 | object/actor/model/animation/collision primitives |
| `Player_*`, `PlayerState_Unused_*` | 24 | helpers of the player state machine |
| `Npc0E_*`, `Match_SetupNpc0EStage` | 17 | the character-0x0E opponent with its own state table |
| `Stage_*`, `Stage2/6_Spawn*` | 12 | stage init table, backdrop link, two hazard spawners |
| `Camera_*` | 9 | camera modes |
| `Sound_*`, `Cd_*`, `Angle_*`, `Match_UpdateCollisions`, `Record_*` | 7 | misc |

## 2. How the names were derived

1. `scripts/digest.py` produces, per function, an ordered list of events from one linear pass over the code: calls
   with the constant/argument-derived values in a0..a3, stores (`W base+off=value`), first-time loads, and compare
   immediates, with bases expressed relative to the entry arguments (`A0`, `*A0+54`, absolute globals).
   **It does not follow control flow**, so a value shown in a store can belong to a different branch than the
   condition printed before it.
2. All 300 functions of the slice were read as digests, together with callers, callees and table membership
   (`scripts/s2lib.py`, tables taken from `indirect-calls.md`).
3. Full disassembly was read only for: `Player_BeginThrow`, `Item_UpdateAll`, `Item_Launch`, `Player_StartDodge`,
   the tail of `PlayerState_03` (action selection), parts of `PlayerState_00` and `Player_Update`, the head of
   `Player_ApplyDamage`, and the four small functions at 0x80029400..0x800296E4.
4. `scripts/state_setters.py` lists which functions store which constant into `chr+0x42`; that is how entry points
   of states 20/21/23/24 and the item states were found.

So: names of dispatchers, table handlers and widely used primitives rest on structure (table index, caller set,
SDK callees) and are fairly solid; the one-line behaviour descriptions of long handlers rest on digests and can be
wrong in detail.

## 3. The 43 player state handlers (table 0x80078FE8) — proposed renames

These pcs are already in `symbols.toml` as `PlayerState_NN` (two with a suffix), so they are **not** in
`proposed_symbols.toml`. Proposed names and the evidence:

| st | pc | proposed name | evidence (static unless marked) |
|---|---|---|---|
| 0 | 0x800299B4 | `PlayerState_00_FreeMove` (current `_Normal` is fine) | walk with D-pad, grab via `Player_FindGrabTarget*` → state 1, duck row → 7, jump row → 14, jump row + direction change → `Player_StartDodge` |
| 1 | 0x80029F88 | **`PlayerState_01_GrabStruggle`** — the current name `PlayerState_01_CarryThrow` is wrong | reads the pickup row on held and pressed, accumulates effort in `chr+0x50`, grace counter `chr+0x52`, calls `Player_TryLift(P, target)`; success → state 2, giving up → state 0. Nothing is carried or thrown here. input-and-throw.md calls it "reaching for an item" |
| 2 | 0x8002A2C8 | `PlayerState_02_LiftUp` | `Item_AttachToCarrier` on animation frame 1, state 3 at animation end, back to 0 if the target left |
| 3 | 0x8002A3C8 | `PlayerState_03_Carry` | walking with the object; selects throw (→4, charge 0), slam (→4, charge −1), glove special, suplex (→19 item / →12 player). Observed in input-and-throw.md |
| 4 | 0x8002A934 | `PlayerState_04_ChargeThrow` | observed in input-and-throw.md; increments `chr+0x50` while the throw row is held, else `Player_BeginThrow` |
| 5 | 0x8002AAB0 | `PlayerState_05_ThrowRelease` | sets anim 5 when the charge `chr+0x50` is negative (slam), else anim 9; state 0 at animation end; the item itself launches from `Item_State1_Carried` |
| 6 | 0x8002C714 | `PlayerState_06_Knockback` | entered only through `Player_ApplyHit`/landing states; ballistic move, hit-box preset 2, `Player_SpawnHitDrop`, restores scale, ends in state 0 with `STAT+0x14 = 15` |
| 7 | 0x8002AB50 | `PlayerState_07_Duck` | observed in input-and-throw.md; hit-box preset 1, anims 0x26/0x27/0x34, can crawl-turn |
| 8 | 0x8002C9C4 | `PlayerState_08_Grabbed` | set on the *target* player by state 0 of the grabber; anim 0x28, timer 150, faces the holder, falls back to 0 or takes a hit when the holder is gone |
| 9 | 0x8002CB24 | `PlayerState_09_Carried` | uses `P+0x78` (carrier); struggle counter `chr+0x50`; exits to 11 (thrown, `Player_BeginThrownFlight`), 13 (escape, sound 0x1008) or 10 (dropped) |
| 10 | 0x8002CDF8 | `PlayerState_10_DroppedFall` | set by `Player_DropCarried` on a carried player; ballistic fall, then `Player_ApplyHit(0, self)` |
| 11 | 0x8002CF08 | `PlayerState_11_ThrownFlight` | set by `Player_BeginThrownFlight`; ballistic, on landing anim 0x1D and state 6 |
| 12 | 0x8002AD88 | `PlayerState_12_SuplexPlayer` | set by state 3 on the suplex row when the carried object is one of the four players (anim 6); phases on animation frame 7, changes `STAT+0x0E` |
| 13 | 0x8002CFA0 | `PlayerState_13_BreakFree` | set by state 9; at animation end steps away along `chr+0x5C`, anim 0x20, state 6 phase 1 |
| 14 | 0x8002AE84 | `PlayerState_14_Jump` | observed in input-and-throw.md; vertical speed −0xE00000, hit-box preset 3, sound 0x100D |
| 15 | 0x8002B184 | `PlayerState_15_DodgeSideA` | set by `Player_StartDodge` with anim 0x35 (facing turned −0x400) |
| 16 | 0x8002B28C | `PlayerState_16_DodgeSideB` | set by `Player_StartDodge` with anim 0x36; same code shape as 15 with other frame limits |
| 17 | 0x8002B394 | `PlayerState_17_DodgeBack` | set by `Player_StartDodge` with anim 0x37 (facing turned 0x800); reads the jump row to chain another hop |
| 18 | 0x8002B4D4 | `PlayerState_18_DodgeForward` | set by `Player_StartDodge` with anim 0x38 |
| 19 | 0x8002B5C0 | `PlayerState_19_SuplexItem` | observed number in input-and-throw.md (Circle with an item); anim 6, state 0 at animation end |
| 20 | 0x8002F000 | `PlayerState_20_Giant` | entered by `Player_BeginGiant`; `Player_GrowStep` to scale 0x20, enlarged extents, walks, `Player_ApplyHitLaunch` on players it touches, sound 0x10C3 at the end, then `Player_RestoreScaleStep` |
| 21 | 0x8002ECEC | `PlayerState_21_Shrunk` | entered by `Player_BeginShrunk`; `Player_ShrinkStep` to scale 8, walks, timer, then restores scale |
| 22 | 0x8002B660 | `PlayerState_22_Nop` | empty function; state 22 is set on the thrower by `ItemSpecial31_LaunchA` and the item code moves the player |
| 23 | 0x8002D300 | `PlayerState_23_Captured` | entered by `Player_BeginCaptured`; follows the captor in `P+0x7C` with random jitter, then `Player_ApplyHitLaunch`-style release |
| 24 | 0x8002D588 | `PlayerState_24_HazardStun` | entered by `Player_BeginHazardStun` (Hazard08); timer 90, then state 0 |
| 25 | 0x8002D904 | `PlayerState_25_GloveSpecial` | all of 25..42: turn toward `chr+0x5C`, timed events on `chr+0x3C`, effect call 0x80044230(P, colour, n), state 0 with anim 0x1B at animation end. 25: hop (vy −0x1680000), sound 0x1017 on frame 20 |
| 26 | 0x8002DA6C | `PlayerState_26_GloveSpecial` | hop vy −0x1E00000, sound 0x1017 on frame 19 |
| 27, 29, 40 | 0x8002DBD4 | `PlayerState_27_GloveSpecialPlain` (shared) | no movement, effect on frame 1 |
| 28 | 0x8002DC60 | `PlayerState_28_GloveSpecial` | hop vy −0x2000000, sound 0x1017 on frame 18, no effect call |
| 30 | 0x8002DDB8 | `PlayerState_30_GloveSpecial` | sound 0x1067 on frame 1 |
| 31 | 0x8002DE50 | `PlayerState_31_GloveSpecial` | sound 0x106E, effect colour from 0x80078CD4[level] |
| 32 | 0x8002DF1C | `PlayerState_32_GloveSpecial` | hop vy −0x1800000, level test (< 2) |
| 33 | 0x8002E0B8 | `PlayerState_33_GloveSpecial` | forward slide speed 0x300000, sound 0x1087 |
| 34 | 0x8002E1C8 | `PlayerState_34_GloveSpecial` | sound 0x1094, level test (< 3) |
| 35 | 0x8002E298 | `PlayerState_35_GloveSpecialRecoil` | moves backward (speed −0x800000) and ends in state 6 phase 1 instead of 0; sound by level from rodata 0x80010944 |
| 36 | 0x8002E424 | `PlayerState_36_GloveSpecial` | hop vy −0xC00000, no sound or effect call |
| 37 | 0x8002E574 | `PlayerState_37_GloveSpecial` | three-phase hop, sound 0x1017 |
| 38 | 0x8002E6D8 | `PlayerState_38_GloveSpecial` | sound 0x105C, level test (< 3) |
| 39 | 0x8002E948 | `PlayerState_39_GloveSpecialSelfLaunch` | 6 phases via jump table 0x80010954; rises, calls `Item_Launch` itself, blinks, sets camera mode 4 and a stage flag; sound 0x10B8 |
| 41 | 0x8002EB8C | `PlayerState_41_GloveSpecial` | sound 0x10C1 on frame 1 |
| 42 | 0x8002E7A4 | `PlayerState_42_GloveSpecialRise` | 4 phases; turns to face the arena centre (`ratan2` of own position), rises, camera mode 4, sound 0x10C6, effect 0x80044E34(P, 0xF9, 3) |

I did not identify which named glove each of 25..42 is. Hints from callers only: the flight handler of state 40
calls `Player_BeginShrunk` and the launch handler of state 41 calls `Player_BeginGiant` (both in slice 3).

Other corrections to existing guessed names/notes in this slice:

- `Player_FindGrabTarget2` (0x8002B834): it scans the **item** slots (0x800DB364.., flag 0x40) in front of the
  player using the D-pad direction table; `Player_FindGrabTarget` (0x8002BA4C) scans the other **players**
  (skips state 6, states ≥ 25, state 20, character 0x0E, flag 0x400). Suggested: `Player_FindGrabItem` /
  `Player_FindGrabPlayer`.
- Table 0x80079094 is described in `sdk-symbols.md` as "player absent/out states". `Player_Update`
  selects it when `STAT+0x15 == 0x0E` (character id), and its handlers walk, lift, throw, shoot and split, so it is
  the state table of a non-standard opponent (named `Npc0E_*` here). Which game mode uses it was not established;
  `Match_SetupNpc0EStage` is called from the scene-12 body 0x8001F56C.
- Tables 0x800791DC / 0x80079208 are split differently from the indirect-calls report (18 launch + 18 flight
  handlers, see DATA.md §5). The proven target set is unchanged.

## 4. Subsystem overview

- **0x80029400–0x800296E4** sound/CD helpers that happen to sit before `Player_Update`.
- **0x800296E8–0x8002F3D0** player update, the 43 state handlers and their helpers (dodge, lift, hit, damage,
  drop, scale effects).
- **0x8002F3D4–0x8002FB4C** object primitives: scale, model/actor creation, animation selection, hit-box presets,
  destroy.
- **0x8002FB50–0x80030A08** collision: overlap tests (axis-aligned and rotated), push-apart, player/item loops.
- **0x80030A0C–0x800321DC** stage init table (8 stages).
- **0x800321E0–0x80034AF8** stage hazards: type 6 (roaming creature that charges and shoots), type 32 + 8 (large
  spinning object with an attached part that stuns), type 34 (chaser that grabs a player; dispatcher is in slice 3),
  type 35 (burrowing/emerging creature).
- **0x80034AFC–0x800353E8** camera modes.
- **0x800353EC–0x80036C98** CPU AI: `Cpu_Think` chooses among 15 states that write synthetic held/pressed words
  using the same button-mask rows as humans.
- **0x80036C9C–0x80037D50** the character-0x0E opponent.
- **0x80037D54–0x8003A754** item pool: update loop, attach/detach, launch, integration, collisions, spawn, the item
  dropper (type 0).
- **0x8003A758–0x8003FFFF** generic item states, then the glove-special launch/flight handler pairs.

For the two planned mods: the throw path is `PlayerState_03_Carry` → `PlayerState_04_ChargeThrow` →
`Player_BeginThrow` → `PlayerState_05_ThrowRelease`, with the item side `Item_State1_Carried` → `Item_Launch` →
`Item_State2_Thrown` (`Item_FlyStep`, gravity argument 0x1C0000 = 28 per tick, which matches the measured value in
input-and-throw.md). The dodge ("dive") is `Player_StartDodge`, reached from state 0 when the jump row is pressed
together with a D-pad direction different from the facing.

## 5. Least certain names

- `Sound_GetCdStateClass`, `Sound_KeyOnFromTable`: purpose inferred from SDK callees and one shared state byte.
- `Record_CheckUnlockThreshold` (0x8002C28C), `Obj_PatchPartWord` (0x8002FAAC), `Obj_ChainClearAnimFlag`
  (0x8002F9A8): generic placeholders; the notes say what the code touches, not why.
- `Player_SpawnHitDrop`: I do not know what object type 7 is.
- `Player_CanUseGlove`: the predicate was inferred from its three callers, its arithmetic was not decoded.
- `Obj_SetScale` and the Giant/Shrunk reading of states 20/21: rests on the byte values 0x10/0x20/8 and on the
  hit-box changes; no model code was read to confirm `chr+0x30` is a scale.
- `Hazard*`: creature behaviour words (Wait, Dash, Shoot, Bite, Emerge, Flee…) are loose descriptions of
  sub-states; which stage each belongs to by name is unknown. `Stage_Init0..7` are numbered by table index only.
- `Camera_Mode*`: named from which objects they read; the mode numbers were not tied to game situations.
- `CpuState_NN_*`: the button rows they press are certain; the tactical labels are interpretation.
- `ItemSpecialNN_*`: the pairing with thrower states is certain (table arithmetic in `Item_Launch` and
  `Item_UpdateAll`). The flight variants `_FlyLv3/_FlyLv4` are selected by explicit `level == 3 / == 4` tests.
  The **launch** variants are named `_LaunchA/_LaunchB/_LaunchHigh` because I did not read which level selects
  which. Behaviour notes for these 59 functions come from digests only.
- `Npc0E_State9_Merge`, `Npc0E_State8_SpawnIn`: least clear of that table.
- Flag-bit meanings in DATA.md §2 (`chr+0x0E`, `chr+0x4A`) are partly inferred; 0x2000 "animation finished" and
  0x0200 "button released since grab" are the best supported.

## 6. Not done

- No run-time confirmation of anything in this slice.
- Glove names for states 25..42; which stage is which init index; which mode uses character 0x0E.
- Left/right assignment of dodge states 15 and 16.
- The exact return codes of `Obj_TestOverlap` (callers only compare with 4).
- How a grabbed player gets from state 8 to state 9 (the store was not found by the constant scan; it is probably
  a computed store or in another slice).
- `PlayerState_00`, `_01`, `_06`, `_09`, `_20` and the long `ItemSpecial*` handlers were not read
  instruction by instruction.
- Jump tables in rodata used by `PlayerState_14`, `PlayerState_39` and `Hazard32_CheckHits` were not decoded.
- Functions referenced from here but owned by other slices (0x80042458, 0x80042650, 0x80043F24, 0x80044004,
  0x80044230, 0x800446E8, 0x800448E0, 0x80044590, 0x8004510C, 0x8004524C, 0x80013BF8, 0x80013C90, 0x80016154,
  0x8001A2FC) are cited by address in the notes.

## 7. Process note

One `execute_code` call (a plain listing loop over the slice) was refused by the tool's approval gate with an
instruction not to retry it. I did not re-submit it; the function list was read from `analysis/functions.tsv`
instead, and the remaining work ran as script files through the terminal, where two heredoc commands were flagged
and auto-approved by the gate. The slice-2 directory is the only place written.
