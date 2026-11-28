# Poy Poy (SLUS-00486) — stock computer-player AI, pseudocode

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

Static reading of `disc/SLUS_004.86`. Every routine below was read instruction by instruction
(listings: `work/cpu_main.txt`, `work/cpu_states.txt`, `work/cpu_helpers1.txt`, `work/cpu_helpers2.txt`;
regenerate with `scripts/d.py`). Nothing was run. Names are the guessed names from `symbols.toml`; where
my reading contradicts a name, the heading says so. Addresses in brackets are the instructions that show
the step.

Symbols used:

- `W` = 0x800DB090, `P` = `obj[i]` = 0x800DB164 + 0x80·i (player object), `chr` = `*(P+0x54)`,
  `STAT[i]` = 0x800DCB64 + 0x18·i, `ctl` = 0x800DCC84 + 0x14·i (layouts in `DATA.md`).
- `ROW(off)` = u16 at `W + off + 2·i`: the button mask of one action for player i
  (0x00 pickup, 0x08 throw, 0x10 duck, 0x18 jump, 0x28 special; CPU values 0x40, 0x80, 0x40, 0xB0, 0x18).
- `L` = `ctl.level` (u8 at ctl+4, 0..255), `F` = `ctl.flags` (u8 at ctl+5).
- `press(m)` = `ctl.held = ctl.pressed = m` (the AI always writes both words with the same mask).
- `walk(a)` = `ctl.held |= Angle_ToDpadBits(a)`.
- `rand()` = BIOS `rand` (A0:2F) through 0x800586C8; one shared stream for the whole game.
- `mode` = byte 0x800DCCDC (`W+0x1C4C`); `p1_alive` = `STAT[0].hearts (s16 0x800DCB68) != 0`.
- `d2(a,b)` = squared XZ distance from the integer positions `+0x18` / `+0x20`.
- A "tick" is one call of `Match_Phase1_Play`.

Direction convention (needed to read the steering): a player moving with heading θ moves by
(−sin θ, −cos θ) (`PlayerState_03` 0x8002A700..0x8002A750, same as `Item_Launch` in input-and-throw.md).
`Obj_AngleTo(a, b)` (0x8002BBB8) = `ratan2(a.x − b.x, a.z − b.z) & 0xFFF`, so **`Obj_AngleTo(self, t)` is the
heading that walks self toward t**, and adding 0x800 walks away. "Toward/away" below rests on that
derivation (inferred from two read facts, not observed).

## 1. Caller: `Player_Update(i)` 0x800296E8 (read in full)

```
P = obj[i]; chr = P->chr; S = STAT[i]; ctl = &CTL[i]
S.psy += S.psy_refill                                     [29738..29748]
if S.char_id == 0x0E:                                     [29760..29768]
    if chr: NPC_TABLE_0x80079094[chr.state](P, chr)       [29778..2979C]   # King: no pad words at all
    pressed = 0; goto tail
held = 0; pressed = 0
if W.phase (u16 0x800DB0CC) == 1:                         [297A8..297B4]
    if ctl.ai_state (s16 ctl+6) == -1:                    # HUMAN
        slot = W.pad_index[i] (u8 W+0x1C44+i)
        held = g.pad[slot].held; pressed = g.pad[slot].pressed      [297CC..297EC]
        if held & 0x0004 (L1): Player_DrawGroundSprite(i)
    else:                                                 # COMPUTER
        Cpu_UpdateInput(ctl /*a0*/, i /*a1*/)             [2980C jal, 29810 move a0,s1]
        held = ctl.held (ctl+0xC); pressed = ctl.pressed (ctl+0x10)  [29814, 29818]
    if (held & 0xF000) == 0 and (chr.flagsA & 0x200):     # "confused" status
        held |= Angle_ToDpadBits(chr.heading /*chr+0x5C*/)           [29828..2984C]
PLAYER_STATE_TABLE_0x80078FE8[chr.state](P, chr, held, pressed)      [2985C..29880]
tail:
  status sparkle, PSY clamp, status countdown S+0x14 (clears chr.flagsA & 0x2F00 at 0)
  if pressed & 0x0100 (Select): W.camera_mode (W+0x1CDC) = camera_mode % 3 + 1   [29954..29988]
  P+0x00 = 0
```

`Match_Phase1_Play` (0x80019F0C) calls `Player_Update` for players 0..count−1 when bit 0 of the frame
counter 0x800CE624 is set and count−1..0 otherwise [19F9C..1A008], then `Item_UpdateAll`,
`Match_UpdateCollisions`, `Match_ClampPlayersToArena`, `Camera_Update`, `Effects_UpdateAll`.
The three match-end steps also call `Player_Update`, but there `W.phase != 1`, so both words are 0.

## 2. `Cpu_UpdateInput(ctl, i)` 0x800353EC (read in full) — the whole AI entry

```
ctl.pressed = 0; ctl.held = 0                              [3540C, 35410]
if mode == 0xFF: return                                    [35414..35420]   # practice: CPUs stand still
if ctl.ai_state == 0: Cpu_Think(ctl, i)                    [35428..35438]
AI_STATE_TABLE_0x800793B8[ctl.ai_state](ctl, i)            [35440..35464]
ctl.timer (s16 ctl+8) -= 1
if ctl.timer < 0 or obj[i].chr.state == 6 /*knocked back*/: ctl.ai_state = 0   [35468..354A0]
```

So a plan lives at most `timer+1` ticks, and being hit always forces a re-think.

## 3. `Cpu_Think(ctl, i)` 0x800354C0 (read in full) — picks the next plan

```
P = obj[i]; chr = P->chr; char = STAT[i].char_id
P.last_overlap (P+0x6C) = 0; ctl.cadence (ctl+0xA) = 0     [35508, 35514]
st = chr.state

if st == 9 /*being carried*/:  ctl.ai_state = 8; ctl.timer = 150; return        [35518..35534]

if (chr.flagsA & 0x900) or chr.scale (u8 chr+0x30) < 0x10:   # slowed / forced duck / shrunk
    ctl.target = Cpu_PickPlayerTarget(P); ctl.ai_state = 14; ctl.timer = 30; return   [35538..3557C]

if st == 0 /*free hands*/:                                                         [35580]
    ctl.ai_state = 1 + (rand() & 1); ctl.timer = 30                                [35588..355A0]
    if ((0x3220 >> char) & 1) == 0:  ctl.target = Cpu_FindNearestType7(P)   # good pickups first
    else:                            ctl.target = 0                               [355A4..355C8]
    if ctl.target == 0:
        if rand() % 100 < ITEM_PCT_0x80080490[char]: ctl.target = Cpu_FindNearestItem(P)
        else:                                        ctl.target = Cpu_PickPlayerTarget(P)   [355DC..3564C]
    # hesitation roll
    if !(L < (rand() & 0x7F) - 0x40) and (rand() & 0xFF) != 0 and ctl.target != 0: return   [35650..35690]
    if !(mode & 0x80) and !p1_alive: return            # Cup, human already out: never hesitate
    ctl.ai_state = 12 /*only dodge*/; ctl.timer = (ctl.target ? 30 : 1)            [35694..356D8]
    return

if st == 3 /*carrying*/:                                                           [356DC]
    carried = P.held (P+0x78)        # read through the caller's $s4, see REPORT.md "quirks"
    if (rand() & 0x1FF) - 0x100 < L or carried < 0x800DB364 /*carrying a player*/:
        ctl.ai_state = 4            # decide now
    else:
        ctl.ai_state = 6            # walk closer first                              [356E8..3571C]
    ctl.timer = 30
    ctl.target = Cpu_PickPlayerTarget(P)
    Cpu_AimAndThrow(ctl, i)          # may override with state 10                    [35728..3573C]
    if !(L < (rand() & 0x7F) - 0x40) and (rand() & 0xFF) != 0: return                [35740..35770]
    if !(mode & 0x80) and !p1_alive: return
    ctl.ai_state = 13 /*stand, only the close-range throw check*/; ctl.timer = 30   [35774..357A8]
    return

ctl.timer = 0        # any other player state (lifting, charging, jumping, special...): do nothing this tick  [357AC]
```

Hesitation probability: `(rand & 0x7F) − 0x40` is uniform in −64..63, so `L < r` happens with probability
`max(0, 63 − L) / 128`; plus a flat 1/256. With `L ≥ 63` (every Exhibition level except COM LV setting 0)
the CPU practically never hesitates.

## 4. AI state handlers, table 0x800793B8, `handler(ctl, i)`

| # | pc | what it does (my reading) | symbols.toml name |
|---|---|---|---|
| 0 | 0x800357D8 | nothing | `CpuState_00_Idle` |
| 1 | 0x800357E0 | walk to target, grab **anything** in reach | `CpuState_01_SeekItem` (misleading) |
| 2 | 0x800358B0 | walk to target, grab **only the target** | `CpuState_02_SeekPlayer` (misleading) |
| 3 | 0x80035990 | mash pickup while the player is in "grab struggle" | `CpuState_03_Lifting` |
| 4 | 0x80035A68 | carrying: glove special or start a throw | `CpuState_04_CarryDecide` |
| 5 | 0x80035BE8 | hold the throw button while the target is far | `CpuState_05_ChargeThrow` |
| 6 | 0x80035CA4 | carrying: walk toward the target until within 3000 | `CpuState_06_CarryApproach` |
| 7 | 0x80035D60 | carrying: back **away** from the target | `CpuState_07_CarryChase` (misleading) |
| 8 | 0x80035DA0 | being carried: mash all four D-pad bits | `CpuState_08_Struggle` |
| 9 | 0x80035E54 | hold duck while the incoming object is live | `CpuState_09_Duck` |
| 10 | 0x80035F30 | close-range attack follow-up: hold throw+pickup | `CpuState_10_AimThrow` |
| 11 | 0x80035FD8 | wait for the glove special to finish | `CpuState_11_WaitSpecial` |
| 12 | 0x8003601C | only `Cpu_DodgeIncoming` | `CpuState_12_Dodge` |
| 13 | 0x80036048 | only `Cpu_AimAndThrow` | `CpuState_13_Aim` |
| 14 | 0x80036068 | run **away** from the target (while slowed / shrunk) | `CpuState_14_WalkToward` (misleading) |

```
State 1 (0x800357E0):
    Cpu_WalkToTarget(ctl, i)
    t = Player_FindGrabTarget(P)                  # a grabbable player in reach
    if t and (rand() & 0xFF) < L and !(F & 0x08):  grab = true          [35810..3584C]
    else: grab = Player_FindGrabTarget2(P, 0) != 0  # a grabbable item in reach   [35850..35858]
    if grab: press(ROW(0x00)); ctl.ai_state = 3; ctl.timer = 45          [35860..35884]
    Cpu_DodgeIncoming(ctl, P)                                             [35888]

State 2 (0x800358B0):   same, but both tests require the found object == ctl.target, and timer = 30
                                                                          [358F0, 35930, 35954]

State 3 (0x80035990):
    if chr.state != 1 /*grab struggle*/: ctl.ai_state = 0; return         [359C4..359D8]
    ctl.cadence += ((L + 1) * 15 >> 8) + (rand() & 7)                     [359DC..35A28]
    if ctl.cadence >= 30: ctl.cadence -= 30; press(ROW(0x00))             [35A2C..35A48]

State 4 (0x80035A68):
    S = STAT[i]; carried = P.held
    if Player_CanUseGlove(S)                       # PSY >= cost[glove type][glove level]
       and carried >= 0x800DB364                   # an item, not a player
       and !(carried.chr.flagsA & 0x1000)          # item accepts glove specials
       and rand() % 100 < GLOVE_PCT_0x80080480[S.char_id]
       and !(F & 0x20):                                                   [35AB8..35B58]
        press(ROW(0x28)); Cpu_WalkToTarget(ctl, i); ctl.ai_state = 11; ctl.timer = 1
    else:
        press(ROW(0x08)); Cpu_WalkToTarget(ctl, i); ctl.ai_state = 5; ctl.timer = 24   [35B88..35BBC]

State 5 (0x80035BE8):
    if d2(P, ctl.target) > 0x02255100 /*6000^2*/: press(ROW(0x08))        [35C0C..35C64]
    Cpu_WalkToTarget(ctl, i)                       # in player state 4 the D-pad only turns
    if chr.state != 4 /*charging*/: ctl.ai_state = 2                      [35C70..35C88]
```

Effect of states 4+5: the throw button is pressed on the first tick; after that it stays held only while
the target is more than 6000 units away, for at most 24 more ticks (the full charge of 24 from
input-and-throw.md §4). A target inside 6000 units gets the button released on the second tick, so the charge
counter is still at its starting value (the lowest, flattest throw). The resulting counter values are my
arithmetic from the two handlers, not an observation.

```
State 6 (0x80035CA4):
    if d2(P, ctl.target) > 0x0089543F /*~3000^2*/: Cpu_WalkToTarget(ctl, i)
    else: ctl.ai_state = (rand() & 1) ? 4 : 7                             [35CCC..35D38]
    Cpu_AimAndThrow(ctl, i)

State 7 (0x80035D60):  Cpu_SteerToTarget(ctl, i)   # heading = angle to target + 0x800
                       Cpu_AimAndThrow(ctl, i)

State 8 (0x80035DA0):
    if chr.state != 9: ctl.ai_state = 0; return
    ctl.cadence += ((L + 1) * 15 >> 8) + (rand() & 7)
    if ctl.cadence >= 30: ctl.cadence -= 30; press(0xF000)                [35DD4..35E38]

State 9 (0x80035E54):                      # ctl.target = the incoming object (set by Cpu_DodgeIncoming)
    o = ctl.target; oc = o.chr
    if oc == 0 or oc.state == 0: ctl.ai_state = 0                         [35E98..35EB0, 35EE4]
    elif oc.state == 6 /*explosion*/ and d2(P, o) > (P.extent68 + oc[+0x60])^2: ctl.ai_state = 0   [35EB4..35EE8]
    else: press(ROW(0x10)); ctl.timer = 1                                 [35EEC..35F08]
    if chr.state == 3: ctl.ai_state = 0                                   [35F0C..35F24]

State 10 (0x80035F30):
    if chr.state == 0: ctl.ai_state = 0; return
    if (s16)ctl.cadence != frame_counter (u32 0x800CE624): press(ROW(0x08) | ROW(0x00))   [35F68..35F9C]
    walk(chr.heading)                                                     [35FA0..35FBC]

State 11 (0x80035FD8):  if chr.state in (0, 3): ctl.ai_state = 0  else: ctl.timer = 1
State 12 (0x8003601C):  Cpu_DodgeIncoming(ctl, P)
State 13 (0x80036048):  Cpu_AimAndThrow(ctl, i)

State 14 (0x80036068):
    ctl.cadence -= 1
    if ctl.cadence <= 0:
        ctl.cadence = (0x100 - L) >> 3
        a = Obj_AngleTo(ctl.target, P)             # note the argument order: heading AWAY from the target
        a += (rand() & 1) ? +0x200 : -0x200        # 45 degrees off, random side
        chr.heading = (s16)a                                              [360A8..360F4]
    else: a = chr.heading
    walk(a)
```

## 5. Helpers

```
Cpu_WalkToTarget(ctl, i)  0x80036140
    t = ctl.target
    if t == 0 or t.parent (t+0x48) != 0 /*someone carries it*/: ctl.ai_state = 0; return   [3615C..36184]
    ctl.cadence -= 1
    if ctl.cadence <= 0:                                   # re-aim
        a = Obj_AngleTo(P, t)                              # toward the target
        ctl.cadence = (0x100 - L) >> 3                     # L=32: 28 ticks, 96: 20, 160: 12, 255: every tick
        if (rand() & 0x1FF) - 0x100 < L: F |= 0x01 else F &= ~0x01    # "alert" bit, enables dodging
        if P.last_overlap (P+0x6C) != 0:                   # bumped into something since the last re-aim
            if (rand() & 3) != 0: chr.heading = rand() & 0xFFF; ctl.timer += 5   # wander off next ticks
            else: press(ROW(0x18)[P.index])                # jump over it
    else:
        a = chr.heading                                    # keep the heading the state handler stored last tick
    walk(a); P.last_overlap = 0                                            [36288..362A4]

Cpu_SteerToTarget(ctl, i)  0x800362C4
    same target checks; on re-aim a = Obj_AngleTo(P, t) + 0x800 (away), cadence = (0x100 - L) >> 3;
    otherwise a = chr.heading; walk(a).  No overlap handling, no alert roll.

Cpu_FindNearestItem(P)  0x80036384  -> item object or 0
    best = 0x00BAEB91 (3500^2); for the 48 slots at 0x800DB364:
        c = slot.chr; skip if (c.flagsA & 0x40) or c.state != 0 or c == 0
        if d2(P, slot) < best: best = d2; result = slot

Cpu_FindNearestType7(P)  0x80036428  -> pickup object or 0
    nearest slot (no distance limit) with c.type (u16 chr+0x0C) == 7 and c.kind (chr+0x64) in (0, 5)

Cpu_PickPlayerTarget(P)  0x800364DC  -> player object
    if !(mode & 0x80) and (rand() & 0xFF) < p1_bias (u8 0x800DCD5C) and p1_alive: return obj[0]
    return Cpu_PickRandomPlayer(P)

Cpu_PickRandomPlayer(P)  0x8003661C
    k = rand() % W.player_count; up to 4 tries, k wrapping to 0 after 3:
        c = obj[k]; accept if c != P and c.chr != 0 and STAT[c.index].hearts != 0 and c.parent == 0
    (if nothing is accepted the pointer after the last candidate is returned unchecked)

Cpu_FindIncomingObject(P)  0x8003670C  -> object or 0; leaves angle in 0x800CE6DC and d2 in 0x800CE6E0
    for slots 0..46 at 0x800DB364:                         # loop bound is 0x2F, the last slot is not scanned
        c = slot.chr
        skip if c == 0, c.state == 0, c.state == 4, (c.flagsA & 4), slot.parent != 0
        skip if slot.owner (u8 +0x6D) == P.index + 1 and !(c.flagsA & 1)   # my own throw
        skip if c.type in (6, 0x24) or (c.flagsA & 0x40)
        skip if (slot.speed (+0x70) >> 12) == 0 or slot.extent66 == 0
        a = Obj_AngleTo(slot, P)                           # heading that would carry the object to me
        d = d2(P, slot)
        if ((a - slot.heading (+0x74) + 0x100) & 0xFFF) < 0x200 or d <= 0x0022550F (1500^2):
            *0x800CE6DC = (s16)a; *0x800CE6E0 = d; return slot
        if c.type in (7, 0x21) and d <= 0x007E9000 (2880^2):
            *0x800CE6DC = 0; *0x800CE6E0 = 0; return slot
    return 0

Cpu_DodgeIncoming(ctl, P)  0x800368F8
    if (F & 0x11) != 0x01: return                          # needs the alert bit, and not the "no dodge" bit  [3690C..36918]
    if !(mode & 0x80) and !p1_alive: return
    o = Cpu_FindIncomingObject(P); if o == 0: return
    d = *0x800CE6E0; oc = o.chr
    if (oc.vy (chr+0x28) >= 0 and (oc.flagsA & 1) and oc.state < 7) or d == 0:
        press(ROW(0x10)[P.index]); ctl.ai_state = 9; ctl.target = o; ctl.timer = 1; return   [369AC..369E4]
    a = (u16)*0x800CE6DC; rel = (a - o.heading) & 0xFFF
    if d <= 0x0022550F (1500^2) and !(F & 0x40): press(ROW(0x18)[P.index])     # jump row -> dodge
    if d > 0x000C5C10 (900^2): a += (rel < 0x800) ? +0x400 : -0x400            # sidestep
    walk(a)                                                # d <= 900^2: straight away from the object

Cpu_AimAndThrow(ctl, i)  0x80036AA0      (really "close-range attack check")
    if F & 0x80: return
    carried = P.held; if carried == 0: ctl.ai_state = 0; return
    if carried.chr.flagsA & 1: return
    scan obj[0..3] except P, with chr != 0, hearts != 0, parent == 0 -> nearest n
    dist = the d2 computed for the LAST candidate that passed the filters (register v1), not the minimum
    *0x800CE6DC = dist
    if n == 0 or dist > 0x000F423F (1000^2): return                            [36BC0..36BD0]
    a = Obj_AngleTo(P, n)
    if ((P.facing (+0x5A) - a + 0x400) & 0xFFF) < 0x801       # n is within +-90 degrees of my facing
       or carried < 0x800DB364 /*carrying a player*/:
        press(ROW(0x08))                                                       [36C14..36C30]
    else:
        a = (a + 0x800) & 0xFFF                                # turn my back to n
    chr.heading = a; walk(a)
    ctl.ai_state = 10; ctl.timer = 30; ctl.cadence = (u16)frame_counter        [36C3C..36C78]
```

What the state-10 follow-up produces in the player state machine (from `PlayerState_03` 0x8002A7A8..0x8002A8FC
and `PlayerState_04` 0x8002A9E8..0x8002AA88, both read in full):

- Target in front: tick 1 holds throw → player state 4 with charge 0. Tick 2 has throw+pickup in *pressed*;
  state 4 sets the charge to −1 when the pickup row is newly pressed [2AA0C..2AA18] and then starts the throw
  because the charge is negative [2AA40..2AA50] → a **slam**.
- Target behind, carrying an item: tick 1 only turns the back to the target. From tick 2 throw+pickup are held
  in player state 3; with the layout-A bit of byte 0x800DCCFB set for this player that is the **suplex**
  (state 19, or 12 when a player is carried) [2A7D0..2A82C], which throws backwards, i.e. at the target.
  If that bit were clear the same input would start a normal charge and slam it on the next tick.

## 6. What sets the difficulty inputs (read in full unless marked)

```
Exhibition  Setup_Step02_PlayerEntry 0x80049774 [49B14..49B2C]:   ctl.level = 32 + 64 * com_lv      # 32 / 96 / 160
Demo        Match_SetupDefaults      0x8001F344 [1F43C..1F448]:   ctl.level = 64, ctl.ai_state = 0 for all 4
Cup         Cup_SetupOpponents(W, slot, char) 0x8004CAE4:
    cup = W+0x1C4C (0, 1, 2); round = W+0x1C4D
    level = com_lv*48 + (cup+1)*32 + round*8 - (cup == 2 ? 0 : 32), clamped to 0..255      [4CB4C..4CB68, 4CCB0..4CCFC]
    STAT.glove_type  = DEFAULT_GLOVE_0x80078B3C[char]
    STAT.glove_level = cup == 0 ? (round >= 5) : cup == 1 ? (round < 5 ? 1 : 2) : 2 + rand() % 3
    flags = 0
    if cup == 0 and round == 0: flags |= 0x20      # no glove special
    if cup == 0 and round <  3: flags |= 0x10      # no dodging
    if (cup == 0 and round < 4) or (cup == 1 and round < 2): flags |= 0x08     # never grabs players
    if cup == 0 or (cup == 1 and round == 0):       flags |= 0x40     # sidesteps but never jump-dodges
    if cup == 0 or (cup == 1 and round <  2):       flags |= 0x80     # no close-range slam / suplex
    ctl.flags = flags; ctl.level = level
p1_bias (0x800DCD5C):
    StudioIntro_Step0_Init 0x8004C5A0:  = (W+0x1C4C != 0) ? com_lv*24 + 24 : 0
    MatchEnd_Step5_ResultsTally [1C3EC..1C47C] (fragment read): if byte W+0x1C54 == 0: += com_lv*2 + (4 or 8), cap 255
                                                                 else: -= 6, floor 0
    Continue_Step2_Countdown [1E3C8..1E3F0] (fragment read): -= 24, floor 0
```

`com_lv` = s16 at 0x800DB054 (config +0x70), values 0..2, default 1; it is the fourth row of the Options
screen (`CardCheck_Step1_Menu` 0x80021F34, Right/Left jump tables 0x800100F8 / 0x80010110, entries
0x80022104 / 0x800221DC). That the row is labelled "COM Lv" and shown as 1..3 is inferred from the row order
listed in input-and-throw.md, not read from the drawing code.
