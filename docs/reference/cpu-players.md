# How the game's computer players work

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

built, recompiled or run, nothing outside `notes/npc-ai/` was written, nothing was committed.

Companion files: `AI_PSEUDOCODE.md` (routines with addresses), `DATA.md` (structs and tables),
`HOOK_DESIGN.md` (custom-NPC mod proposal), `scripts/` (section 8).

Evidence marks used throughout:

- **read in full** — every instruction of the routine was read (listings in `work/`; `nop` lines hidden).
- **skimmed** — only the cited instructions or a call/store outline were read.
- **inferred** — my interpretation of what was read; could be wrong.
- **earlier note** — taken from another report in `notes/` without re-reading the code.

Names are the guessed names in `symbols.toml`.

## Short answers

1. A slot is human when the s16 at `ctl+6` is −1 (`ctl` = 0x800DCC84 + 0x14·player). Otherwise
   `Player_Update` calls `Cpu_UpdateInput(ctl, player)` (0x800353EC), which writes a **synthetic held word and
   pressed word** into `ctl+0x0C` / `ctl+0x10`. `Player_Update` then passes those two words to the same
   player state handler a human's pad words go to. The AI does not change player state directly.
2. A 15-state plan machine (`ctl+6`, table 0x800793B8) re-planned by `Cpu_Think` (0x800354C0) whenever the
   plan timer runs out or the player is knocked back. Randomness is BIOS `rand()`. Difficulty is one level
   byte `ctl+4` (0..255) plus handicap bits `ctl+5`, a "pick on player 1" byte for the Cup, and two
   per-character percentage tables.
3. Narrowest hook: replace `Cpu_UpdateInput` at its entry (a0 = ctl, a1 = player index; write two words;
   return). Alternative: an instruction site at 0x80029814 right after the call. Design in `HOOK_DESIGN.md`.
4. Character 0x0E is the King. It bypasses the pad path completely: `Player_Update` calls a separate
   10-entry state table (0x80079094) whose handlers move and animate the actor directly.
5. The attract demo is live AI: all four slots are set to computer control at level 64 and the normal match
   code runs. No input recording was found.

## 1. Human or computer, and where computer input comes from

**Read in full: `Player_Update` 0x800296E8.**

```
29760 lb   v1,0x1ae9(a0)      ; STAT[i].char_id
29764 ori  v0,zero,0xe
29768 bne  v1,v0,0x800297a8   ; char 0x0E takes the other table (section 4)
...
297A8 lhu  v1,[0x800DB0CC]    ; match phase
297B4 bne  v1,v0(=1),0x80029850   ; not "play": held = pressed = 0
297BC lh   v1,6(s1)           ; ctl+6
297C0 addiu v0,zero,-1
297C4 bne  v1,v0,0x8002980c   ; not -1 -> computer
297CC lbu  v1,0x1c44(v0)      ; human: pad slot of this player
297E8 lw   s0,0x284(v0)       ;   held    from the decoded pad table
297EC lw   s1,0x290(v0)       ;   pressed
...
2980C jal  0x800353ec         ; computer: Cpu_UpdateInput
29810 move a0,s1              ;   a0 = ctl   (a1 still = player index)
29814 lw   s0,0xc(s1)         ;   held    = ctl+0x0C
29818 lw   s1,0x10(s1)        ;   pressed = ctl+0x10
...
2985C lh   v0,0x42(s3)        ; chr.state
2987C jalr v0                 ; 0x80078FE8[state](P, chr, held, pressed)
```

**Read in full: `Cpu_UpdateInput` 0x800353EC** — zeroes both words [3540C, 35410], returns at once when the
mode byte 0x800DCCDC is 0xFF [35414..35420], calls `Cpu_Think` when `ctl+6 == 0` [35438], calls the plan
handler `0x800793B8[ctl+6](ctl, player)` [35460], decrements `ctl+8` and resets `ctl+6` to 0 when it goes
negative or the player's `chr+0x42` is 6 (knocked back) [35468..354A0].

So:

- The decision "human or computer" is `ctl+6 == −1`. It is set from the menus (PLAYER SET UP), at boot
  (player 0 human, 1..3 computer) and by the demo (all computer); writers listed in `DATA.md` §1
  (fragments read, the menu logic around them not).
- Computer input is a **synthesised pad word pair in the per-player controller record**, not in the pad
  table humans use (0x800CE530) and not direct state changes. From `Player_Update` on, the path is identical
  for humans and computers, including the per-player button-mask rows at 0x800DB090: the AI always builds its
  presses from `W + row + 2·player`, never from fixed buttons.
- The per-player AI state block is the 20-byte `ctl` record: target pointer, level, flags, plan state, plan
  timer, cadence counter, held, pressed (`DATA.md` §1, all fields read).
- Run-time support from an earlier note: input-and-throw.md saw `ctl+0x0C` / `+0x10` take values such as 0x0040,
  0xC080, 0x30B0 during a real match.

The few things the AI writes besides its own record (read): `chr+0x5C` (desired heading; the state handlers
also write it from the D-pad), `P+0x6C` (cleared), and the scratch words 0x800CE6DC / 0x800CE6E0.

## 2. Decision logic

Full pseudocode with addresses: `AI_PSEUDOCODE.md`. **Read in full**: `Cpu_Think`, the 15 plan handlers,
`Cpu_WalkToTarget`, `Cpu_SteerToTarget`, `Cpu_FindNearestItem`, `Cpu_FindNearestType7`,
`Cpu_PickPlayerTarget`, `Cpu_PickRandomPlayer`, `Cpu_FindIncomingObject`, `Cpu_DodgeIncoming`,
`Cpu_AimAndThrow`, `Obj_AngleTo`, `Angle_ToDpadBits`, `Dpad_ToAngle`, `Player_CanUseGlove`,
`Player_FindGrabTarget2`, and on the receiving side `PlayerState_03`, `PlayerState_04`, `Player_BeginThrow`.
**Skimmed**: `PlayerState_00` (input tests only). **Not read**: `Player_FindGrabTarget`, `Player_StartDodge`,
`Player_TryGloveSpecial`, `PlayerState_01`, `PlayerState_09`.

Summary of behaviour:

- **Target selection (hands free).** Plan 1 or 2 at random (walk to the target and grab anything in reach,
  or only the target). Target: nearest pickup of kind 0 or 5 if one exists (characters 5, 9, 12, 13 skip
  this); otherwise roll the per-character item percentage (50–98 %): nearest grabbable resting item within
  3500 units, else a player. Player choice: in the Cup, player 0 with probability `p1_bias`/256 while alive;
  otherwise a random living, non-carried player other than itself.
- **Movement.** Heading toward the target, re-computed every `(256 − level) >> 3` ticks, converted to one of
  8 camera-relative D-pad directions. If it bumped into something since the last re-aim: 3 in 4 a random
  heading for the next ticks, 1 in 4 press jump.
- **Pick up.** Presses the pickup row for one tick when `Player_FindGrabTarget2` (item) reports something in
  reach; for a *player* in reach only with probability level/256 per tick and never with flag 0x08. Then
  mashes pickup while the player is in the grab-struggle state; mash rate grows with level.
- **Carrying.** Either decides at once (probability (level+256)/512, always when carrying a player) or first
  walks to within 3000 units, then randomly decides or backs away. Deciding = glove special if affordable,
  the item allows it, the per-character percentage (20–40 %) hits and flag 0x20 is clear; otherwise a throw.
- **Charge.** Throw button pressed, then kept held only while the target is more than 6000 units away, at
  most 24 further ticks. No aiming computation beyond walking toward the target while charging (in the
  charge state the D-pad turns the player).
- **Close range.** While carrying, if a living player is within 1000 units (see quirk 2): in front → throw
  then pickup = slam; behind with an item → turn its back and hold throw+pickup = suplex. Disabled by flag 0x80.
- **Dodge / duck.** Only in plans 1, 2 and 12, only while the alert bit is set (rolled with probability
  (level+256)/512 at each re-aim) and flag 0x10 is clear. An object counts as incoming when it is moving,
  not carried, not its own throw, and either aimed within ±22.5° at the player or within 1500 units. Falling,
  live objects → hold duck until the object rests. Otherwise sidestep at 90°, with a jump-row press (= dodge)
  inside 1500 units unless flag 0x40, and straight away inside 900 units.
- **Being carried.** Mashes all four D-pad bits at the level-dependent rate.
- **Slowed, forced to duck or shrunk.** Runs away from a (random or player-0) player at ±45°.
- **Hesitation.** With probability max(0, 63 − level)/128 + 1/256 a think produces "only dodge" (hands free)
  or "only the close-range check" (carrying) for up to 30 ticks. In the Cup this is skipped once player 0 is
  out, and dodging stops too.
- **Randomness.** Only BIOS `rand()` (A0:2F via 0x800586C8), shared with items, hazards and effects. No
  `srand` symbol exists in `symbols.toml`; whether the seed is ever set was not investigated.
- **Difficulty scaling** (`DATA.md` §4, `AI_PSEUDOCODE.md` §6, read): Options COM Lv value 0..2 →
  Exhibition level 32 / 96 / 160; Cup level 48·COM + 32·(cup+1) + 8·round − (32 unless cup 2), with handicap
  flags in the early rounds of cups 0 and 1 and stronger gloves in later rounds; demo level 64. `p1_bias`
  starts at 0 (cup 0) or 24·COM + 24 and moves up after a round when the byte `W+0x1C54` is 0 and down
  otherwise or on a continue (fragments read; that `W+0x1C54 == 0` means "player 0 won the round" is inferred).
  Per-character parameters used by the AI are only the two percentage tables, the pickup mask, and the
  ordinary stats every player has (walk speed, lift strength, default glove).

### Quirks found (all read; consequences inferred)

1. `Cpu_Think` loads the carried object with `lw s4,0x78(s4)` at 0x800356E4 without setting `$s4` first. It
   works because `$s4` still holds `P` from `Player_Update` (0x80029708) and `Cpu_UpdateInput` does not touch
   `$s4`. Anything that calls `Cpu_Think` from another context gets a wrong pointer.
2. `Cpu_AimAndThrow` compares register `$v1` with 1000² [36BC4..36BD0]; `$v1` holds the distance of the last
   candidate examined, not of the nearest one kept in `$t1`. With several opponents the range test can use
   the wrong player.
3. `CpuState_10` compares the s16 `ctl+0x0A` with the full 32-bit frame counter [35F68..35F78]; once the
   counter exceeds 0x7FFF they can never be equal. Whether the counter gets that high in a session was not
   checked.
4. `Cpu_FindIncomingObject` scans slots 0..46 only (bound 0x2F at 368BC); `Cpu_FindNearestItem` scans all 48.
5. Three guessed names describe the opposite of what the code does (plan 7 "CarryChase" and plan 14
   "WalkToward" move away; plans 1/2 are not item-vs-player). The direction reading depends on the heading
   convention derived in `AI_PSEUDOCODE.md`; it is inferred, not observed.
6. Item flag `chr+0x0E & 0x40` means "cannot be grabbed" (both `Cpu_FindNearestItem` and
   `Player_FindGrabTarget2` skip items that have it); slice 2 DATA lists it as "may be picked up".

## 3. What a replacement needs

See `HOOK_DESIGN.md`. In short (read in full for the code facts, untested for the framework side):

- Hook point: entry of `Cpu_UpdateInput`, 0x800353EC (first word 0x27BDFFE0). One caller (0x8002980C).
  `$a0` = ctl address, `$a1` = player index. Must write u32 `ctl+0x0C` (held) and u32 `ctl+0x10` (newly
  pressed) and return; called once per tick per computer slot during match phase 1, immediately before that
  player's state handler.
- Framework mechanism: `mod_function_entry_funcs` + `psx_mod_set_function_replacement` (returning 0 falls
  through to the stock AI). Alternative with the mechanism this repo already uses: instruction site
  0x80029814 (word 0x8E30000C), after the stock AI ran.
- Observation data: player objects, `chr`, `STAT`, the 48 item slots, arena bounds, camera yaw — `DATA.md` §5.

## 4. King and character 0x0E

- **Read in full**: the `Player_Update` branch [29760..297A4]: when `STAT+0x15 == 0x0E` it calls
  `0x80079094[chr+0x42](P, chr)` with no pad words and skips the normal handler; `Npc0E_State0_Seek`,
  `State2_Lift`, `State3_TurnToPlayer0`, `State4_Throw`; `Match_SetupNpc0EStage` 0x80037714.
  **Skimmed**: `Npc0E_OnHit`, `State1_Knocked`, `State5`, `State6_Shoot`, `State8`, `State9`.
  **Not read**: `Npc0E_SpawnShot`, `Npc0E_SpawnClone`, `Npc0E_PickRandomItem`, `Npc0E_Scatter`.
- That 0x0E is the King: `Match_SetupNpc0EStage` sets player 1's character to 0x0E, player count 2, stage 7
  and spawns `LoadThread_KingVoice` [3773C..37828]; earlier notes tie character 0x0E to the voice bank used
  with the "I'm the King! Show me what you're made of!" intro step and to the two-panel HUD. I did not trace
  which game flow reaches it (the call comes from scene 12 step 5, earlier note); a second place,
  `Setup_Step02_PlayerEntry` [49B3C..49B5C], also sets count 2 and character 0x0E when the player count is 1
  (fragment read, condition not understood).
- How it is driven (direct state changes, not inputs): state 0 picks an item (nearest or random, new choice
  every 20 ticks through `ctl+0` / `ctl+8` of its own slot), moves toward it at a fixed speed by calling
  `Player_MoveBallistic` itself, and when `Player_FindGrabTarget2` reports an item sets its own state to 2;
  state 2 attaches the item; states 3 and 4 turn toward **player 0** (hard-coded 0x800DB164 at 36F08 / 36F84)
  and finish the throw animation. Being hit goes through `Npc0E_OnHit` → state 1, after which it either
  recovers, shoots (`Npc0E_BeginShoot` → state 6, facing the nearest player) or spawns a clone while fewer
  than 4 player objects exist (skimmed). Clones are extra player objects with character 0x0E; a clone that
  finds nothing to grab merges back (state 9) when its timer ends (read in state 0, [36E14..36E44]).
- `Cpu_UpdateInput` is never called for it, so the hook of section 3 does not affect the King.

## 5. Attract demo

**Read in full**: `Scene06_Demo_Run` 0x8001F124, `Match_SetupDefaults` 0x8001F344.

- `Match_SetupDefaults` sets player count 4, mode byte 0x80, the next stage (`stage % 6 + 1`), and for each
  of the four slots `ctl+6 = 0` (computer) and `ctl+4 = 0x40`, a random character, that character's default
  glove, a random glove level `rand() % 5`, the computer button rows, and the layout bit [1F38C..1F510].
- `Scene06_Demo_Run` then runs `Match_RunPhase` (the ordinary match) every frame and only polls the eight pad
  slots' pressed words to leave (any button except bits 0x0600) [1F278..1F2B4]; it ends by itself when the
  match reaches end-phase step 2 [1F300..1F328].
- No table of recorded inputs is referenced by either function, and `Cpu_UpdateInput` has exactly one
  caller. So the demo is **live AI**, four computer players at level 64, different each time to the extent
  `rand()` differs (seeding not investigated).

## 6. Confidence

| question | confidence | basis |
|---|---|---|
| 1 input mechanism, human/computer flag | high | both routines read in full; synthetic words observed changing by input-and-throw.md |
| 2 decision logic | high for what the instructions do; medium for the tactical wording (toward/away, "slam", "suplex" outcomes) | read in full, nothing observed |
| 2 difficulty formulas | high for the arithmetic; medium for the labels (COM Lv row, cup class numbering, `p1_bias` meaning) | read; labels inferred |
| 3 hook point | high that it is the single funnel; medium that the framework service works as documented here | read / untested |
| 4 King | high that 0x0E uses its own table without pad words; medium on behaviour details | part read, part skimmed |
| 5 demo | high | both functions read in full |

## 7. Not verified

- Nothing in this report was confirmed at run time by me. No AI state, level byte, flag or table value was
  read from a running game.
- The proposed function replacement (or the instruction site) was not built or exercised.
- "Toward" / "away" for the steering routines rests on a derived heading convention.
- The outcome labels for the close-range sequence (slam, suplex) come from reading `PlayerState_03/04`; the
  suplex branch also needs bit `player` of 0x800DCCFB set, which input-and-throw.md observed as 0x0E in one
  Exhibition run; who sets it for computer slots outside the demo was not traced.
- `ctl+5` (handicap flags) has no writer in Exhibition setup that I could find; whether Cup flags can leak
  into a later Exhibition match is unknown.
- Options row ↔ "COM Lv" label, and that the screen shows 1..3 for the stored 0..2.
- Mode byte 0x800DCCDC values other than 0xFF and 0x80 (assumed to be the Cup class 0..2).
- `W+0x1C54 == 0` as "player 0 won"; the constant compared with the mode byte at 0x8001C40C (decides +4 or +8).
- Which character id is which named character; which glove each type number is (slice 3 has a table-derived list).
- RNG seeding; whether the frame counter 0x800CE624 can exceed 0x7FFF (quirk 3).
- Tick length (two video frames) is from input-and-throw.md.
- Hazard behaviour and struct details were not re-read; the stock AI treats hazards only through the generic
  incoming-object scan.
- King: clone spawning, shots, the scatter routine and the game flow that starts the fight.
- `Player_FindGrabTarget` (grab range for players), `Player_StartDodge` (which dodge a direction gives) and
  `Player_TryGloveSpecial` were not read.
- Address scans for readers/writers (`xrefs.py`, `g.py`) follow constants linearly and would miss computed
  accesses; "no other reader/writer" statements are limited by that.
