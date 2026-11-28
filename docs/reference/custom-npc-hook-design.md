# Custom in-game NPC — hook design (proposal only, nothing built or tested)

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

Goal: let a mod supply the decisions of one or more computer-controlled players while every other part of
the game (player state machine, items, collisions, HUD, other CPUs) keeps running its original code.

Facts this rests on are in `REPORT.md` §1 and `AI_PSEUDOCODE.md` §1–2 (all read in full, none run).

## 1. Where the stock AI meets the rest of the game

```
Match_Phase1_Play (0x80019F0C), once per game tick
  └─ Player_Update(i) (0x800296E8)             for each player, order alternates by frame-counter bit 0
        ├─ human:    held/pressed <- pad table
        ├─ computer: jal Cpu_UpdateInput(ctl, i)      0x8002980C   <── the only call site
        │            held    = *(ctl+0x0C)            0x80029814   lw s0,0xC(s1)
        │            pressed = *(ctl+0x10)            0x80029818   lw s1,0x10(s1)
        └─ player state handler(P, chr, held, pressed)             0x8002987C
```

The AI's entire output is two 32-bit words in the controller record. It makes no direct state change to the
player (it does write three scratch fields: `chr+0x5C` desired heading, `P+0x6C` last-overlap byte,
`ctl+5` bit 0). So replacing the AI = producing those two words.

## 2. Recommended hook: replace `Cpu_UpdateInput` (0x800353EC)

| | |
|---|---|
| Mechanism | `psx_mod_set_function_replacement(0x800353EC, cb)` (`psxrecomp/docs/MOD_FUNCTION_REPLACEMENTS.md`) |
| Build change | add `mod_function_entry_funcs = ["0x800353EC"]` under `[recompiler]` in `game.toml`, then `./scripts/build.sh --regen`. Regeneration changes the generated-code signature, so existing savestates stop loading (documented framework behaviour) |
| Calling convention | MIPS o32. `$a0` (`cpu->gpr[4]`) = guest address of the controller record = 0x800DCC84 + 0x14·i. `$a1` (`cpu->gpr[5]`) = player index i (0..3). Return value unused. Caller is always `Player_Update`, whose `$s4` = P, `$s3` = chr, `$s2` = STAT[i], `$s1` = ctl |
| When | once per game tick per computer slot, only while match phase `u16 0x800DB0CC == 1`, **before** that player's state handler in the same tick, before `Item_UpdateAll` and collisions. Players earlier in this tick's order have already moved. Never called for a human slot (`ctl+6 == −1`), for character 0x0E (King), or in the intro / end phases |
| Must write | `u32 ctl+0x0C` = held mask, `u32 ctl+0x10` = newly-pressed mask (bits in `DATA.md` §2). Both every call (the stock routine zeroes them first) |
| Must not | set Select (0x0100) in *pressed* (cycles the shared camera mode); write −1 to `ctl+6` (turns the slot into a human slot); change `$s0..$s7`, `$sp` (the caller keeps live values there) |
| Return | non-zero after writing the words (the dispatcher returns to `$ra`); **zero without touching anything** to let the stock AI run for this player this tick |

Why this point and not a wider or narrower one:

- It is the single funnel: one caller, one call site, and the two words are read nowhere else.
- Returning 0 gives a per-player, per-tick fallback to the stock AI for free (e.g. custom brain for slot 3 only).
- Hooking further in (`Cpu_Think`, the 15 state handlers) would keep the stock plan structure, which is what a
  custom NPC wants to get rid of. Hooking further out (`Player_Update`) would also take over humans and the King.

### Callback outline (pseudocode, not code in the tree)

```
int npc_update_input(cpu, address):
    ctl = cpu->gpr[4]; i = cpu->gpr[5]
    if i > 3 or ctl != 0x800DCC84 + 20*i: return 0            # unexpected caller: leave stock behaviour
    if !(slot_mask & (1 << i)): return 0                      # this slot stays on the stock AI
    if read_byte(0x800DCCDC) == 0xFF and !active_in_practice: # stock: computer players idle in practice
        write_word(ctl+0x0C, 0); write_word(ctl+0x10, 0); return 1
    obs  = gather(i)                                          # section 4
    held = brain(obs)                                         # 16-bit mask built from the player's own rows
    prev = read_half(ctl+0x0A)                                # see "state" below
    write_word(ctl+0x0C, held)
    write_word(ctl+0x10, held & ~prev)
    write_half(ctl+0x0A, held)
    return 1
```

Build the action bits from the player's own button rows (`u16 W + off + 2·i`: 0x00 pickup, 0x08 throw,
0x10 duck, 0x18 jump, 0x28 special) rather than fixed buttons, so the NPC keeps working if another mod changes
the rows. Any single bit of a row is enough (the handlers AND the word with the row). Rows 0x20 (slam) and
0x30 (suplex) are 0 for computer slots; the stock AI reaches those moves through the combinations described
in `AI_PSEUDOCODE.md` §5 (throw then pickup newly pressed = slam; throw + pickup held = suplex when the
layout bit in 0x800DCCFB is set). A mod could instead fill rows 0x20 / 0x30 for its slots at the existing
hook site 0x8004B21C and press them directly.

### State the callback may keep

Keep per-NPC memory in guest RAM so savestates, rewind and netplay rollback carry it. With the stock AI
bypassed for a slot, these fields of its record are unused by anything else and are zeroed at match start by
`MatchIntro_Step2_SetupStage` (0x8001A690..0x8001A6A0): `ctl+0x08` (s16), `ctl+0x0A` (s16), and `ctl+0x00`
(u32, not zeroed there). Before handing a slot back to the stock AI set `ctl+6 = 0`, `ctl+8 = 0`,
`ctl+0x0A = 0`, `ctl+0 = 0` so `Cpu_Think` starts clean. Anything larger: `psx_mod_alloc_guest_memory`.
Do not keep decision state only in host statics.

### Things a replacement changes besides the decisions

- **RNG stream.** The stock AI calls BIOS `rand()` 1–7 times per think and in most state handlers; the same
  stream drives item drops, hazards and effects. A replacement that calls `rand()` a different number of times
  changes later item/hazard randomness compared with a stock run. Harmless for play, but stock-vs-mod runs
  stop being comparable frame by frame.
- **`ctl+5` bit 0 and `P+0x6C`.** The stock walk routine clears `P+0x6C` (last overlapped object) every tick.
  Other readers of that byte exist (dodge states, hazards per slice 2 notes); I did not check whether leaving
  it uncleared matters. Cheapest safe choice: have the callback write `P+0x6C = 0` like the stock code.
- **Confusion status** still works: `Player_Update` ORs a D-pad direction into *held* after the hook when the
  NPC supplies no direction and `chr+0x0E & 0x200` is set.

## 3. Alternative hook: instruction site 0x80029814 (post-process the stock AI)

`mod_instruction_sites` (already used by this repo's mod) with site `0x80029814`, expected word `0x8E30000C`
(`lw s0,0xC(s1)`). The callback runs right after `Cpu_UpdateInput` returned and right before the two loads,
only on the computer path (the human path jumps to 0x80029820). At that point `cpu->gpr[17]` (`$s1`) = ctl,
`$s4` = P, `$s3` = chr, `$s2` = STAT[i]; the player index is `(s1 − 0x800DCC84) / 20` (`$a1` is dead by then).
Overwrite or edit `ctl+0x0C` / `ctl+0x10`; the next two instructions pick the values up.

- Pro: same mechanism as the existing mod; the stock AI still runs, so the RNG stream and its scratch writes are
  unchanged; good for "stock AI plus corrections" (veto a throw, add a dodge, tune difficulty).
- Con: the stock plan state (`ctl+0`, `+6`, `+8`, `+0xA`) keeps evolving and may fight a full replacement;
  instruction callbacks may not re-enter guest code (`mod_plugins.h`), so guest helpers cannot be called.

Either hook needs a regenerate. A VBlank-only plugin cannot do it: `Cpu_UpdateInput` zeroes and rewrites both
words immediately before they are read.

Not recommended: turning the slot into a "human" (`ctl+6 = −1`) and feeding a fake pad slot. `ctl+6 == −1` is
tested in many other places (button-row fill at match start, setup and results screens, per the address scan
in `DATA.md` §1), so the side effects are wide and were not mapped.

## 4. Data in (observation available at the hook)

Everything is plain guest RAM, readable with `psx_mod_read_*`; layouts and evidence in `DATA.md` §5.

| need | read |
|---|---|
| self | `P = 0x800DB164 + 0x80·i`: position +0x18/+0x20 (and +0x1C height), facing +0x5A, carried object +0x78, carrier +0x48; `chr = *(P+0x54)`: state +0x42, timer/charge +0x50, status flags +0x0E, scale +0x30; `STAT[i]`: hearts +4, PSY +0x0E/+0x0C, glove +0x16/+0x17, character +0x15 |
| other players | the same for j ≠ i, j < `u8 0x800DB0C9`; skip `chr == 0`, hearts 0; `P+0x48 != 0` means being carried. Human or computer: `s16 0x800DCC84 + 0x14·j + 6` |
| items / pickups / hazards | 48 slots at 0x800DB364: `chr` +0x54 (0 = empty), type `chr+0x0C`, state `chr+0x42`, flags `chr+0x0E` (0x40 = cannot be grabbed, 0x01 = live), position, speed +0x70, heading +0x74, vertical velocity `chr+0x28`, thrower +0x6D |
| stage | bounds from `0x800DB0E4` bit 0 (circle r = 0x1770, else ±0x1388 × ±0x1D4C), stage id `0x800DB0E0`, time left `0x800DB0D8` |
| camera yaw | `u16 0x800CE4CC` — needed to turn a world heading into D-pad bits (`DATA.md` §3) |
| difficulty | `ctl+4` level and `ctl+5` flags are still filled by the setup code and can be honoured or ignored |

Movement is 8-way and camera-relative: `bits = T8[((heading + yaw + 0x100) & 0xFFF) >> 9]`. Throw physics
(charge → launch angle) are in input-and-throw.md §4.

Guest helpers that could be called from a function replacement with `psx_mod_call_guest` instead of being
reimplemented (all leaf or near-leaf; calling them this way is untested): `Obj_AngleTo` 0x8002BBB8,
`Angle_ToDpadBits` 0x8002B730, `Player_FindGrabTarget2(P, dpad)` 0x8002B834 (item in reach),
`Player_FindGrabTarget(P)` 0x8002BA4C (player in reach), `Cpu_FindNearestItem(P)` 0x80036384,
`Cpu_FindIncomingObject(P)` 0x8003670C (writes 0x800CE6DC/E0). Do **not** call `Cpu_Think` from anywhere but
inside the `Cpu_UpdateInput` call chain: it reads the carried object through the caller's `$s4`
(0x800356E4), which is only correct under `Player_Update`.

## 5. Data out

Two words, section 2. Reference of what each input does in which player state: `DATA.md` §2. Minimum
vocabulary for a useful NPC:

| intent | held | pressed |
|---|---|---|
| walk heading h | D-pad bits of h | — |
| pick up / grab what is in reach | pickup row (state 0) | — |
| win a grab struggle / break free | pickup row re-pressed every few ticks (player state 1); D-pad bits re-pressed (player state 9; the stock AI uses 0xF000). What states 1 and 9 do with the presses is from slice 2 notes, not re-read | same bits |
| throw with charge | throw row held: state 3 → 4, the charge grows by 1 per tick while held and the throw starts on release (clamped to 24). The pickup row must have been released once since the grab | — |
| slam | throw row, next tick add the pickup row | pickup row on that tick |
| suplex (computer rows) | throw + pickup rows together in state 3 | — |
| glove special | special row in state 3 | — |
| duck | duck row, hands free, nothing in reach | — |
| jump | — | jump row, no direction or direction = facing (the walking part of `PlayerState_00` between 0x80029AD8 and 0x80029CE4 was not read, so "direction = facing still jumps" is inferred) |
| dodge | D-pad bits of a heading ≠ facing | jump row |

## 6. Toggle

- New default-off feature in the existing package `mods/preloaded/packages/poypoy.revival/1.0.0/manifest.toml`
  (or its own package), e.g. `custom-npc`, plugin id `poypoy.revival.npc`, statically linked from `mods/src/`.
- Options (read once in the activation callback with `psx_mod_current_option_value`):
  `slots` = choice `all-computer` / `2p` / `3p` / `4p` (→ `slot_mask`), `practice` = boolean (act in practice
  mode), later `brain` = choice of behaviours.
- Activation callback: `psx_mod_set_function_replacement(0x800353EC, npc_update_input)`; session-reset
  callback clears the mask. With the feature off nothing is registered and the entry hook is inert, so the
  stock path is unchanged apart from the regenerated code.
- `tools/mods.py` gets a matching `npc on|off [slots]` verb; as with the other features a change needs a restart.
- Optional for testing against the external Python bot: a `psx_mod_register_command` verb to change
  `slot_mask` at run time through the debug server. I did not check how commands are reached from `tools/dbg.py`.
- Counters for verification, following the existing mod: `poypoy.npc.calls`, `poypoy.npc.declined`.

## 7. Out of scope of this hook

- **King (character 0x0E)** never reaches `Cpu_UpdateInput`. Its ten state handlers (table 0x80079094) change
  the actor directly; replacing its behaviour means replacing those handlers (ten function replacements, or
  patching table words), not feeding pad words. See `REPORT.md` §4.
- Adding a fifth player, or a computer player in a slot the menus mark human, needs setup changes
  (`ctl+6`, `STAT`, textures, button rows) that were not studied.

## 8. Untested assumptions in this design

- That `mod_function_entry_funcs` + `psx_mod_set_function_replacement` behave in this game build as the
  framework document says; the existing mod uses only instruction sites.
- That clobbering caller-saved registers (`$v0`, `$v1`, `$a0..$a3`, `$t*`) in the replacement is safe: read
  from `Player_Update`, which reloads everything it needs after the call (0x80029814 onward uses `$s1`, `$s3`,
  `$s4`, `$s2`, `$s5`).
- Tick rate (two video frames per tick) is taken from input-and-throw.md, not re-derived.
