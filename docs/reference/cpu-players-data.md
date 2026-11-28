# Poy Poy (SLUS-00486) — data used by the computer players

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

Static reading of `disc/SLUS_004.86`; nothing was run. Marks: **R** = read from the instructions cited,
**E** = taken from an earlier note without re-reading (source named), **I** = my interpretation.
"Observed" is only used for facts seen at run time in an earlier investigation (input-and-throw.md).

## 1. CPU controller record `ctl` = 0x800DCC84 + 0x14·player (`W+0x1BF4`), 4 records

| off | type | meaning | evidence |
|---|---|---|---|
| +0x00 | ptr | current target object (player, item, pickup, or the incoming object while ducking); the King uses it for its item target | R: `Cpu_Think` 35568/355C4/35640/3564C, `Cpu_DodgeIncoming` 369D4, `Npc0E_State0_Seek` 36D10 |
| +0x04 | u8 | **level** `L`, 0..255 (section 4) | R: writers 49B2C, 1F448, 4CCFC; readers in every AI routine |
| +0x05 | u8 | **flags** `F`: 0x01 alert (dodging allowed; re-rolled at every re-aim), 0x08 never grab players, 0x10 never dodge, 0x20 never use the glove special, 0x40 never jump-dodge, 0x80 no close-range slam/suplex | R: 361E4..361FC, 3583C/35914, 3690C..36918 (word test 0x1100), 35B4C, 36A08, 36ABC; set by `Cup_SetupOpponents` 4CBFC..4CCAC |
| +0x06 | s16 | **AI state** 0..14 (index into 0x800793B8); **−1 = human-controlled slot** | R: `Player_Update` 297BC..297C4, `Cpu_UpdateInput` 35428..35464 |
| +0x08 | s16 | plan timer, −1 per tick; below 0 the AI state returns to 0 | R: 35468..354A0 |
| +0x0A | s16 | cadence counter: re-aim countdown while walking, mash accumulator in states 3/8, frame stamp in state 10 | R: 36188..361C8, 35A0C..35A30, 36C6C..36C78 |
| +0x0C | u32 | **synthetic "held" pad word** (active-high, same bit layout as the decoded pad table) | R: cleared 35410, loaded by `Player_Update` 29814; values observed changing in a match (input-and-throw.md §2.2) |
| +0x10 | u32 | **synthetic "newly pressed" pad word** | R: cleared 3540C, loaded 29818 |

Who writes `ctl+6`:

| writer | value | evidence |
|---|---|---|
| `Scene00_Boot_Run` 0x80022B30..22B40 | player 0 = −1, players 1..3 = 0 | R |
| `Setup_Step01_PlayerSetup` 0x80049690..4969C (really the MODE SELECT branch for the Cup) | player 0 = −1 | R (fragment) |
| `Setup_Step02_PlayerEntry` 0x8004998C..4999C / 499B8..499D4, 49A8C | per slot 0 or −1 from the PLAYER SET UP choices | R (fragments; the menu logic around them was not read) |
| `Match_SetupDefaults` 0x8001F440 (attract demo) | all four = 0 | R |
| `Scene_06_Handler` 0x80012354 (demo exit) | player 0 = −1 | R |
| `MatchIntro_Step2_SetupStage` 0x8001A680..1A6A0 | for every slot that is not −1: state, timer, cadence, held, pressed = 0 at match start | R |

Nothing except `Player_Update` reads `ctl+0xC` / `ctl+0x10` (address scan with `notes/symbols/scripts/xrefs.py`
over 0x800DCC84..0x800DCCD3; a computed access would not be seen).

## 2. Bits of the pad words (E: input-and-throw.md §2.1, observed there)

L2 0x0001, R2 0x0002, L1 0x0004, R1 0x0008, Triangle 0x0010, Circle 0x0020, Cross 0x0040, Square 0x0080,
Select 0x0100, Start 0x0800, Up 0x1000, Right 0x2000, Down 0x4000, Left 0x8000.

Button rows `W + off + 2·player` (u16). CPU slots get the ROM values from 0x80078124
(R: `Setup_Step07_FillButtonMasks` 0x8004B0DC..4B13C, `Match_SetupDefaults` 1F4A4..1F4F4):

| off | action | CPU mask | how the player state machine tests it |
|---|---|---|---|
| 0x00 | pick up | 0x0040 | **held**, state 0 [29D68..29D74]; mash = pressed/held in state 1 |
| 0x08 | throw / charge | 0x0080 | **held**, states 3 and 4 [2A7D0, 2AA2C] |
| 0x10 | duck | 0x0040 | **held**, state 0, only when nothing was grabbed [29EEC] |
| 0x18 | jump / dodge | 0x00B0 | **pressed**, state 0 [29F28]; pressed + D-pad heading ≠ facing = dodge [29A2C..29A78] |
| 0x20 | slam | 0 | held, state 3 [2A880] |
| 0x28 | glove special | 0x0018 | held, state 3 [2A844] |
| 0x30 | suplex | 0 | held, state 3 [2A8B8] |

Extra rules read in `PlayerState_03` / `PlayerState_04`:

- State 3 ignores every action until the pickup row has been seen released once (`chr+0x4A |= 0x200`) [2A41C..2A43C, 2A7A8].
- State 3, throw + pickup held together and bit `player` of byte 0x800DCCFB set → suplex (state 19 item / 12 player) [2A7E4..2A82C].
- State 4, pickup row **newly pressed** → charge = −1 (slam) [2AA00..2AA18]; throw row not held, or charge < 0 → `Player_BeginThrow` [2AA2C..2AA50].
- `pressed & 0x0100` (Select) cycles the camera-mode byte `W+0x1CDC` for everyone [29954..29988]. An NPC must never set it.

## 3. D-pad ↔ heading (R: 0x8002B668, 0x8002B730)

`Dpad_ToAngle(bits)` = `T16[(bits & 0xF000) >> 12] − cam_yaw`, −1 when no usable direction.
`T16` (s16 ×16 at 0x80010904): index = Up 1, Right 2, Down 4, Left 8 →
`−1, 0x800, 0xC00, 0xA00, 0x000, −1, 0xE00, −1, 0x400, 0x600, −1, −1, 0x200, −1, −1, −1`.

`Angle_ToDpadBits(a)` = `T8[((a + cam_yaw + 0x100) & 0xFFF) >> 9]`, `T8` (u32 ×8 at 0x80010924) =
`0x4000 D, 0xC000 D+L, 0x8000 L, 0x9000 L+U, 0x1000 U, 0x3000 U+R, 0x2000 R, 0x6000 R+D`.

`cam_yaw` = u16 at 0x800CE4CC. So movement through the pad words is camera-relative and limited to 8 headings.
World heading θ moves by (−sin θ, −cos θ)·speed (R: `PlayerState_03` 2A700..2A750; facing 0x400 = left,
0x800 = up, 0xC00 = right was observed in input-and-throw.md §3).

## 4. Difficulty inputs

| item | where | values | evidence |
|---|---|---|---|
| `com_lv` | s16 0x800DB054 (config +0x70) | 0..2, default 1 | R: `CardCheck_Step1_Menu` 22104..22128, 221DC..221FC; default at 13188. "COM Lv 1..3" label: I |
| `ctl.level`, Exhibition | `Setup_Step02_PlayerEntry` | 32 + 64·com_lv → 32 / 96 / 160 (written to all four records) | R: 49B14..49B2C |
| `ctl.level`, demo | `Match_SetupDefaults` | 64 | R: 1F43C..1F448 |
| `ctl.level`, Cup | `Cup_SetupOpponents` | 48·com_lv + 32·(cup+1) + 8·round − (cup == 2 ? 0 : 32), clamped 0..255 | R: 4CB4C..4CB68, 4CCB0..4CCFC |
| `ctl.flags`, Cup | `Cup_SetupOpponents` | see AI_PSEUDOCODE.md §6 | R: 4CBFC..4CCAC |
| `ctl.flags`, Exhibition / demo | — | **no writer found**; bit 0 is rewritten by `Cpu_WalkToTarget`. Whether bits left by a Cup match survive into Exhibition is unverified | absence in the scan |
| `p1_bias` | u8 0x800DCD5C (`W+0x1CCC`) | chance/256 that a CPU picks player 0 as its target; used only when `mode` bit 0x80 is clear | R: 36508..36534; writers 4C5E4, 1C420..1C47C, 1E3C8..1E3F0 |
| `mode` | u8 0x800DCCDC (`W+0x1C4C`) | 0xFF: CPUs get no input at all (practice, E: slice 1/3). Bit 0x80: set by the MODE SELECT Exhibition branch [4965C] and by the demo [1F3A0]; the AI then treats player 0 like anyone else. Otherwise the value is the Cup class 0..2 used by `Cup_SetupOpponents` | R for the writes and tests; "Cup class" naming: I |
| per-character odds | 0x80080490[char] u8 | % chance to go for an item instead of a player when hands are free: 70, 75, 65, 80, 70, 65, 50, 70, 95, 50, 98, 85, 60, 65 (chars 0..13) | R: 355DC..3562C; bytes dumped by `scripts/tables.py` |
| | 0x80080480[char] u8 | % chance to use the glove special instead of a throw when it is affordable: 33, 40, 30, 25, 40, 25, 20, 40, 35, 33, 20, 40, 33, 28 | R: 35AF0..35B44 |
| | mask 0x3220 | characters 5, 9, 12, 13 never go for pickups (type 7) first | R: 355A4..355C8 |
| | 0x80078B3C[char] u8 | glove type given to a CPU of that character: 0x1B, 0x20, 0x24, 0x19, 0x21, 0x1C, 0x25, 0x1A, 0x23, 0x22, 0x26, 0x1E, 0x1D, 0x1F, (0x0E:) 0x27 | R: 4CB74..4CB88, 1F45C..1F474 |
| | 0x80078AE8[char] s16 | walk speed: 70, 80, 58, 64, 72, 88, 76, 90, 55, 66, 54, 74, 78, 84, (0x0E:) 80 | E: slice 2 DATA §3 for the meaning; values dumped |
| | 0x80078AC8[char] s16 | lift strength: 1400, 1100, 1400, 2000, 1200, 1800, 1200, 1500, 1000, 2500, 1996, 1700, 1600, 1333, (0x0E:) 3000 | E + dumped |

Which character id is which named character was not established.

How `L` enters the decisions (all R, see AI_PSEUDOCODE.md):

| decision | formula | L = 32 | L = 96 | L = 160 |
|---|---|---|---|---|
| hesitate instead of acting (per think) | max(0, 63 − L)/128 + 1/256 | 24.6 % | 0.4 % | 0.4 % |
| carrying: decide immediately instead of approaching | (L + 256)/512 | 56 % | 69 % | 81 % |
| grab an adjacent player (per tick, while seeking) | L/256 | 12.5 % | 37.5 % | 62.5 % |
| re-aim interval while walking | (256 − L) >> 3 ticks | 28 | 20 | 12 |
| alert bit set at a re-aim (enables dodging until the next) | (L + 256)/512 | 56 % | 69 % | 81 % |
| mash step per tick in struggle states (press at ≥ 30) | ((L+1)·15 >> 8) + rand 0..7 | 1 + r | 5 + r | 9 + r |

The percentages are my arithmetic from the masks and compares, assuming `rand()` is uniform.

## 5. Observation data available to an NPC

### Players — `P = 0x800DB164 + 0x80·i`, i = 0..3 (count: u8 0x800DB0C9)

| field | meaning | source |
|---|---|---|
| P+0x18 / +0x1C / +0x20 (s32) | position X / Y / Z, integer units (Y negative = up) | E: input-and-throw.md §3 (observed); used as such by every AI distance test (R) |
| P+0x48 | parent object, non-zero while carried | R: target filters 36168, 366D8, 36B58 |
| P+0x54 | `chr` pointer (heap; read it every time) | E observed |
| P+0x5A (s16) | facing 0..0xFFF | R: 36BE0 |
| P+0x60 (u8) | own index | R |
| P+0x68 (s16) | collision extent used as radius | R: 35EC0, grab test 2B9EC |
| P+0x6C (u8) | index of the last object overlapped; the AI clears it and uses non-zero as "blocked" | R: 35508, 36200, 362A4 |
| P+0x78 | carried object (players) | R: 356E4, 35AB4, 36AE0 |
| chr+0x0E (u16) | status flags: 0x100 slowed, 0x200 confused, 0x800 forced duck, 0x2000 timed status | R for the tests 35538..35544, 29828; meanings E: slice 2 DATA §2 |
| chr+0x30 (u8) | scale, 0x10 normal (< 0x10 = shrunk) | R: 3554C..35558; meaning E |
| chr+0x42 (s16) | action state (0 free, 1 grab struggle, 3 carrying, 4 charging, 6 knocked back, 7 duck, 9 carried, 14 jump, ≥ 25 glove special) | E: input-and-throw.md, slice 2; AI tests 0, 1, 3, 4, 6, 9 (R) |
| chr+0x50 (s16) | state timer / throw charge | E observed |
| chr+0x5C (s32) | desired heading; written by the state handlers from the D-pad and by the AI | R: 29A28, 36234, 36C4C |
| STAT[i]+0x04 (s16) | hearts, 0 = out | R: 0x800DCB68 tests |
| STAT[i]+0x0C / +0x0E | PSY max / current | E: slice 3 DATA §2; `Player_CanUseGlove` 0x8002C24C compares +0x0E with the cost table 0x80078ACA[type·10 + level·2] (R) |
| STAT[i]+0x15 / +0x16 / +0x17 | character id / glove type / glove level | R |

### Items, pickups, hazards — 48 slots `0x800DB364 + 0x80·j` (object indexes 4..51)

Same object layout. Fields the stock AI reads (R unless marked):

| field | use |
|---|---|
| slot+0x54 → chr; chr == 0 means the slot is empty | all scans |
| chr+0x0C (u16) type | 7 = pickup, 0x21 = hazard shot, 6 and 0x24 ignored by the dodge scan. Other type numbers: E, slice 2 DATA §5 and slice 3 DATA §3 |
| chr+0x0E flags | 0x01 "live" (can hit), 0x04 ignored by the dodge scan, **0x40 = cannot be grabbed** (skipped by `Cpu_FindNearestItem` 363AC..363B8 and by `Player_FindGrabTarget2` 2B9A0..2B9AC; slice 2 DATA has this bit the other way round), 0x1000 refuses glove specials |
| chr+0x42 state | 0 resting, 1 carried, 2 thrown, 4 being delivered by the dropper, 6 explosion, ≥ 7 glove-special flight (E: slice 2 DATA §5) |
| chr+0x28 (s32) | vertical velocity (≥ 0 = descending) |
| chr+0x60 (s32) | explosion radius term used by AI state 9 [35EC4] (meaning I) |
| chr+0x64 | pickup kind: the AI only goes for 0 and 5 [36470..36480]. Kinds per slice 3 DATA §3 (E): 0 heal, 1 status 0x100, 2 status 0x200, 3 PSY, 4 heal, 5 counter |
| slot+0x48 | carrier (non-zero = being carried) |
| slot+0x66 / +0x68 (s16) | collision extents |
| slot+0x6D (u8) | thrower index + 1 |
| slot+0x70 (s32) | horizontal speed (16.16-like), slot+0x74 heading |
| slot+0x78 | carrier pointer |

Hazards are ordinary slots with their own types (6, 8, 32, 34, 35, 36, 38, shots 33); their state machines are
in slice 2/3 notes and were **not re-read here**. The stock AI has no hazard-specific logic beyond the dodge
scan above.

### Stage and match

| what | where | source |
|---|---|---|
| arena bounds | `W+0x54` (0x800DB0E4) bit 0 set: circle of radius 0x1770 around the origin; clear: rectangle ±0x1388 (X) by ±0x1D4C (Z) | E: `Stage_IsOutsideArena` / `Match_ClampPlayersToArena` notes in symbols.toml |
| slippery floor | `W+0x54` bit 1 | E: slice 2 DATA §7 |
| stage id | `W+0x50` (0x800DB0E0) | E |
| match phase | u16 0x800DB0CC: 0 intro, 1 play, 2 end | R: 297A8 |
| time left | s32 0x800DB0D8, −1 per tick | R: 19F20..19F2C |
| frame counter | u32 0x800CE624 | R |
| camera yaw | u16 0x800CE4CC | R |
| incoming-object scratch | 0x800CE6DC (angle or distance), 0x800CE6E0 (distance²) — overwritten by several routines | R |

## 6. Function-pointer tables

| table | entries | indexed by | call |
|---|---|---|---|
| 0x800793B8 | 15 | `ctl+6` | `handler(ctl, player)` from 0x80035460 |
| 0x80078FE8 | 43 | `chr+0x42` | `handler(P, chr, held, pressed)` from 0x8002987C |
| 0x80079094 | 10 | `chr+0x42` when `STAT+0x15 == 0x0E` | `handler(P, chr)` from 0x80029798 |

Contents of the first and third are printed by `scripts/tables.py` and checked by `scripts/verify.py`.
