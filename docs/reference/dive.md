# The dive: the game's rule, the port fix and the "Easier dive" option

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

headless on private build copies (`build-d0`, `build-dmild`, `build-dgenerous`, ports 4380-4383).

Wording: **Observed** = measured in the running game with scripted, frame-exact input.
**Read** = taken from the disassembly of `SLUS_004.86` or the runtime source, not exercised
separately. **Unverified** = neither.

## 1. Diagnosis

### 1.1 The rule in the game code (Read, then Observed)

`Player_Update` (0x800296E8) runs once per player per game tick and calls the action-state
handler with the held and the newly-pressed pad words. `PlayerState_00` (0x800299B4, free
hands), at 0x80029A08-0x80029A80:

```
if (held & 0xF000) {                                   // any D-pad direction
    target = Dpad_ToAngle(held);                       // table 0x80010904[held >> 12] - camera yaw
    chr->want_angle = target;
    if (obj->facing != target &&                       // not facing it yet
        (pressed & jump_row[player]) &&                // jump NEWLY pressed this tick
        !(chr->status & 0x100))
        return Player_StartDodge(obj, chr);            // states 15..18
    obj->facing = Angle_StepToward(target, obj->facing, 0x100);   // turn 22.5 degrees per tick
    ... walk ...
}
... pick up / duck ...
if (pressed & jump_row[player]) state = 14;            // plain jump
```

- **Buttons:** the jump row (`0x800DB0A8 + 2*player`): Triangle, Circle or Square with the stock
  layout. It must be a new press on that tick (edge, not held).
- **Direction:** any D-pad direction, compared with the character's *facing* (the camera yaw is
  subtracted from the D-pad angle first; it was 0 in every sample). "Away from the facing" is not
  required: any direction the character is not exactly facing counts.
- **Same tick or held:** the direction only has to be *held* on the tick of the jump press. It may
  have been pressed earlier, but only as long as the character is still turning towards it.
- **The turn is the window.** The facing moves 0x100 (22.5 degrees) per tick towards the D-pad,
  so the dive is possible for 2 ticks after a 45-degree change, 4 after 90, 6 after 135, 8 after
  180, and never for the direction already faced. The turning that was suspected at the outset is exactly
  what closes the window.
- **Jump first never works:** a jump press with no direction, or with the faced direction, starts
  state 14. State 14 never calls `Player_StartDodge` (its only caller is state 0). During the
  jump's wind-up a held direction only makes it a forward jump (0x8002AF44).
- **Variants** (`Player_StartDodge`, 0x8002B050), chosen by a per-character byte
  (`0x80078CDC[character id]`) and `rel = (facing - target) & 0xFFF`:
  - byte 0: state 18, animation 0x38, the character turns to the direction and dives forward;
  - byte 2 and `rel` in 0x501..0xAFF (direction roughly behind): state 17, animation 0x37, back hop;
  - otherwise `rel >= 0x800`: state 15 (animation 0x35, facing = target - 0x400), else state 16
    (animation 0x36, facing = target + 0x400): a side hop towards the direction.
  The eight selectable characters have ids 0, 1, 2, 3, 4, 9, 11, 13 (Observed, PLAYER ENTRY); ids 2
  and 9 have byte 0, the other six byte 1. Byte 2 (ids 6, 7, 17) is not selectable in Exhibition,
  so state 17 was never produced: **Read only**.
- **Logic rate:** the main loop (0x80011A0C) decodes the pad once per pass
  (`PadHandler_*`, 0x800132EC...) and waits until the VBlank callback (0x80011EA0) has counted at
  least 2 VBlanks. Observed: 0.5000 ticks per guest frame in Practice and 0.4998-0.5001 in the
  three rounds of a four-player Iceberg match, i.e. 30 ticks per second, never slower.

Observed (`scripts/dv.py variants`, stock code, jump on the same frame as the direction, facing up):

| Character | up | up+right | right | down+right | down | down+left | left | up+left |
|---|---|---|---|---|---|---|---|---|
| id 0 (byte 1) | jump | 15 | 15 | 15 | 15 | 16 | 16 | 16 |
| id 2 (byte 0) | jump | 18 | 18 | 18 | 18 | 18 | 18 | 18 |

State 15 / 16 last 52 guest frames and move about 1500-2100 units sideways; state 18 lasts 36
frames and moves 1232 units in the pressed direction.

### 1.2 Measured window, stock code (Observed)

`scripts/dv.py table` / `wide`: character id 0, Practice stage, direction held 30 frames, jump
(Triangle) held 6 frames, offset = guest frames from the direction press to the jump press
(negative = jump first). `par` shifts both presses by one frame against the 2-frame game tick.
J = plain jump, Dnn = dive state nn. Full files: `data/table-stock.txt`, `data/table-stock-wide.txt`.

```
facing -> press        par   -6   -5   -4   -3   -2   -1    0    1    2    3    4    5    6
up -> up (0)            0     J    J    J    J    J    J    J    J    J    J    J    J    J
up -> up (0)            1     J    J    J    J    J    J    J    J    J    J    J    J    J
up -> up+right (45)     0     J    J    J    J    J    J  D15  D15  D15  D15    J    J    J
up -> up+right (45)     1     J    J    J    J    J  D15  D15  D15  D15    J    J    J    J
up -> right (90)        0     J    J    J    J    J    J  D15  D15  D15  D15  D15  D15  D15
up -> right (90)        1     J    J    J    J    J  D15  D15  D15  D15  D15  D15  D15  D15
up -> down+right (135)  0     J    J    J    J    J    J  D15  D15  D15  D15  D15  D15  D15
up -> down+right (135)  1     J    J    J    J    J  D15  D15  D15  D15  D15  D15  D15  D15
up -> down (180)        0     J    J    J    J    J    J  D15  D15  D16  D16  D16  D16  D16
up -> down (180)        1     J    J    J    J    J  D15  D15  D16  D16  D16  D16  D16  D16
left -> right (180)     0     J    J    J    J    J    J  D15  D15  D16  D16  D16  D16  D16
left -> right (180)     1     J    J    J    J    J  D15  D15  D16  D16  D16  D16  D16  D16
right -> down (90)      0     J    J    J    J    J    J  D15  D15  D15  D15  D15  D15  D15
right -> down (90)      1     J    J    J    J    J  D15  D15  D15  D15  D15  D15  D15  D15

facing -> press        par  -12  -10   -8   -6   -4   -2    0    2    4    6    8   10   12   14   16   18   20
up -> up (0)            0     J    J    J    J    J    J    J    J    J    J    J    J    J    J    J    J    J
up -> up+right (45)     0     J    J    J    J    J    J  D15  D15    J    J    J    J    J    J    J    J    J
up -> right (90)        0     J    J    J    J    J    J  D15  D15  D15  D15    J    J    J    J    J    J    J
up -> down (180)        0     J    J    J    J    J    J  D15  D16  D16  D16  D16  D16  D16  D16    J    J    J
```

So, in guest frames (60 per second): 0 for the faced direction, 4 frames (45), 8 (90), 16
(180), starting at the direction press; one frame before it only when both land on the same
tick; anything earlier is a plain jump. This matches the code reading exactly.

### 1.3 Is the port harder than the original?

| Question | Finding | Basis |
|---|---|---|
| How does the runtime sample the keyboard / gamepad? | Once per guest VBlank, the instantaneous device state after the event pump (`sample_pad_into_sio`, `psxrecomp/runtime/src/main.cpp`). A PlayStation also polls the pad once per VBlank, and the game looks at the latest sample once per tick, so both see 60 samples and use 30 per second. | Read (port and game) |
| Added latency before the game sees a press | A pad word applied at VBlank N is in the game's decoded "held" word on frame N or N+1, depending on tick parity. No extra buffering. | Observed (`dv.py latency`, debug-injected words: they enter at the same per-VBlank pad slot as device samples; real key presses cannot be tested headless) |
| Can a very short press be lost? | Yes, if it is shorter than a tick (33 ms) the game can miss it, shorter than a frame (17 ms) always. Same on the console. | Read |
| Can two keys pressed "together" land on different ticks? | Yes: any gap can straddle a VBlank and a tick boundary. Same on the console. This is the main cause of the inconsistency (1.1: jump first = no dive). | Observed (table: offsets -1 and 0 differ by parity) |
| Multitap path | Same timing with the multitap on (pad map `00 01 02 03`) and off (`00 04 05 06`): press visible on frame N or N+1 in both, same dive results. | Observed |
| Opposite directions | **Port defect.** Left+Right or Up+Down held together reached the game unfiltered. The game's D-pad table returns -1 for those, state 0 then turns the character 22.5 degrees per tick towards angle 0xFFF ("down") and walks it there, and a jump pressed in that moment dives towards "down" instead of the new direction. A real D-pad cannot produce the state; a keyboard does it on every hurried change-over, which is exactly the turn-around dive. | Observed (`data/opposites.txt`, "raw" rows) + Read |
| Diagonals | Passed through unchanged, as on a pad. | Read |
| Keyboard ghosting | Whether a particular keyboard reports direction + direction + jump key together is hardware; nothing in the runtime drops keys. | Unverified |
| Game speed | The port holds 30 ticks per second in a four-player match. Whether a real console dropped below that under load (which would have made every window longer in real time) is **unknown**: no console or cycle-exact emulator run was made. | Observed (port) / Unverified (console) |

Answer: **the timing rule is the original's, unchanged by the port** (same code, same sampling
grain, no added buffering: yes/no question "is the port's timing tighter" = **no**, with the
console-slowdown caveat **unknown**). **The port was harder in one respect: yes**, the
opposite-direction state on keyboards, fixed below.

## 2. Fixes

### 2.1 Opposite directions (bug fix, always on)

`pad_resolve_opposites` in `psxrecomp/runtime/src/main.cpp` (submodule commit `4084d160`,
exported as `patches/0004-local-pads-opposite-directions.patch`): per seat and per axis, when
both directions are down the one pressed most recently wins; when it is released the other
takes over again; two opposites arriving in the same sample cancel. It sits in
`apply_pad_slot_to_sio`, the one place local device samples (keyboard, controller, the debug
server's virtual host gamepad) are handed to the emulated pads. The debug server's plain
`set_input` / `input_route_*` words stay raw on purpose. `PSX_PAD_RAW_OPPOSITES=1` disables it.

Observed (`scripts/opposites.sh`, `data/opposites.txt`; "host" = through the device path):

| Input (facing up) | raw word (old behaviour) | through the device path (now) |
|---|---|---|
| Left+Right held 12 frames | character spins from up to "down" (0xFFF) and walks 211,-200 | game sees no direction, nothing moves |
| run Right, add Left, press jump while both are down, release Right | game sees Left+Right+jump: dive to the **right/down** (+1463,-1061) | game sees Left+jump: dive to the **left** (state 16) |
| Right, +Left, -Left, then Up+Down, Down, +Up | - | Right, Left, Right, nothing, Down, Up (last pressed wins) |

Not tested: a real keyboard or controller (no window allowed); the code path from the device
sample to this function was read, not driven by SDL events.

### 2.2 "Easier dive" (optional mod, default off)

Plugin `poypoy.revival.dive` in `mods/src/poypoy_revival.c`, feature `easier-dive` of the
existing package, option `window` = `mild` | `generous`. One new hook site, 0x8002985C in
`Player_Update` (the `lh $v0, 0x42($s3)` that loads the action state just before the handler is
called; held word in `$s0`, pressed word in `$s1`).

**Rule.** Per human player and per tick, a *fresh direction* is a tick on which the D-pad gives
a valid direction that differs from the previous tick's D-pad state (including "nothing held").

- **A, direction first:** the player is in state 0, the jump button is newly pressed, a direction
  is held, the character already faces it (so stock would only jump), and the last fresh
  direction is at most `N` ticks old. Then the dive happens, with the variant chosen from the
  facing the character had when that direction arrived (as if both had been pressed together).
- **B, jump first:** a plain jump was started from state 0 at most `M` ticks ago, it is still in
  its wind-up on the ground (state 14, phase <= 2: no movement, no sound yet), and a fresh
  direction arrives. Then the jump becomes the dive.
- `mild`: N = 3, M = 2. `generous`: N = 6, M = 3. (Stock is "N = turn time, M = none".)

Why these numbers: stock already gives 4 ticks after a quarter turn and 8 after a turn-around,
and players do not complain about those. `mild` gives every direction the quarter-turn window;
`generous` gives nearly the turn-around window. M is bounded by the jump's wind-up; 3 ticks was
still on the ground in every trial.

**How it acts.** The hook does not perform a dive itself. It edits the inputs of the stock
state-0 handler for that one tick: for A it sets the facing (which `Player_StartDodge`
overwrites) so that "not facing it yet" is true; for B it also sets the state back to 0 and
puts a jump-row bit into the pressed word. The game's own code then starts the dive. Observed
(`scripts/same_dive.py`): an assisted dive has the same state, duration (52 frames), distance
(2082 / 1065,970 / 31,-2031 units), final facing and hit box as the stock dive from the same
spot (rule B; for rule A the character has walked for the ticks before the jump, otherwise equal).

**Why it cannot fire during ordinary movement.** Both rules need a fresh direction within N
(or M) ticks of a jump *press*. Therefore:

- plain jump, no direction held: no direction, neither rule applies;
- walking, turning, stopping: no jump press;
- running in a held direction and jumping: the direction is older than N ticks, A does not
  apply; B needs a D-pad change after the jump;
- pick up, throw, duck, carrying: other states and other button rows; A needs state 0 and the
  jump row, B needs a jump in progress;
- status effects that steer the character (status bits 0x100 / 0x200): the hook stays out;
- computer players: skipped by the human check (`0x800DCC84 + 20*p + 6 == -1`);
- anything inside the stock window: the stock branch fires on its own, the hook changes nothing.

**What it does change, on purpose (the false positives to judge):**

1. *Start moving and jump at once*: from standing, press a direction (even the faced one) and
   jump within N ticks: stock = jump, assist = dive.
2. *Steer and jump*: change the D-pad (also releasing one half of a diagonal) and jump within N
   ticks: stock dives only inside the turn time (2 ticks for 45 degrees), assist for N ticks.
   Jumping right after a **turn-around** while running is a dive in stock too (8 ticks), so
   `mild` adds nothing there and `generous` nothing either (6 < 8).
3. *Jump, then steer within M ticks*: stock = forward jump in the new direction, assist = dive.
4. For the six side-hop characters a "dive" in the faced direction is a side hop forwards that
   ends turned a quarter (state 16); the two diving characters (ids 2, 9) dive straight.

### 2.3 Windows before and after (Observed)

Character id 0; `data/table-{stock,mild,generous}.txt` (every frame, -6..+6) and `*-wide.txt`
(every second frame, both parities, -12..+20). Dive window in guest frames relative to the
direction press (negative = jump first):

| Change of direction | stock | mild | generous |
|---|---|---|---|
| 0 degrees (faced direction) | none | -4/-5 .. +7 | -6/-7 .. +13 |
| 45 degrees | 0 .. +3 | -4/-5 .. +7 | -6/-7 .. +13 |
| 90 degrees | 0 .. +7 | -4/-5 .. +7 | -6/-7 .. +13 |
| 135 degrees (measured -6..+6 only; upper ends Read) | 0 .. +11 | -4/-5 .. +11 | -6/-7 .. +13 |
| 180 degrees | 0 .. +15 | -4/-5 .. +15 | -6/-7 .. +15 |

(The two numbers on the jump-first side are the two tick parities; a jump one frame early can
also share the tick in stock.) In time: stock 0 / 67 / 133 / 267 ms after the direction and
nothing before it; mild 133 ms after and 67-83 ms before; generous 233 ms after and 100-117 ms
before.

```
mild                   par  -12  -10   -8   -6   -4   -2    0    2    4    6    8   10   12   14   16   18   20
up -> up (0)            0     J    J    J    J  D16  D16  D16  D16  D16  D16    J    J    J    J    J    J    J
up -> up+right (45)     0     J    J    J    J  D15  D15  D15  D15  D15  D15    J    J    J    J    J    J    J
up -> right (90)        0     J    J    J    J  D15  D15  D15  D15  D15  D15    J    J    J    J    J    J    J
up -> down (180)        0     J    J    J    J  D15  D15  D15  D16  D16  D16  D16  D16  D16  D16    J    J    J
generous
up -> up (0)            0     J    J    J  D16  D16  D16  D16  D16  D16  D16  D16  D16  D16    J    J    J    J
up -> up+right (45)     0     J    J    J  D15  D15  D15  D15  D15  D15  D15  D15  D15  D15    J    J    J    J
up -> right (90)        0     J    J    J  D15  D15  D15  D15  D15  D15  D15  D15  D15  D15    J    J    J    J
up -> down (180)        0     J    J    J  D15  D15  D15  D15  D16  D16  D16  D16  D16  D16  D16    J    J    J
```

## 3. Proof that nothing else changed (Observed)

Method (`scripts/ident.sh`, `fp.py`, `fpcmp.py`): a fresh instance gets the same pad word on
every VBlank from boot through the debug server's input route (started at an exact frame), then
the runtime's per-frame guest-write fingerprints (cycle counter, RAM write count and sum,
device-register and scratchpad hashes) are compared frame by frame, together with every write
to player 1's action-state field. Result file: `data/identity.txt`.

| Runs compared | Input | Frames | Differing frames | P1 state writes |
|---|---|---|---|---|
| off vs off (A/A, determinism) | `normal.script` | 1301 | 0 | equal (16) |
| build made before this work (copy of the main tree's build) vs off | `normal.script` | 1301 | 0 | equal |
| off vs mild | `normal.script` | 1301 | 0 | equal |
| off vs generous | `normal.script` | 1301 | 0 | equal |
| off vs off (A/A) | `match.script` | 27401 | 0 | equal (102) |
| before-this-work build vs off | `match.script` | 13401 | 0 | equal (85) |
| off vs mild | `match.script` | 27401 | 0 | equal |
| off vs generous | `match.script` | 27401 | 0 | equal |
| off vs mild, **control** with one assisted input added | `control.script` | 1361 | 116, first at the assisted press | differ (14 -> 14, 0, 16) |

- `normal.script` (Practice): walk, pick up (states 1, 2, 3), charged throw (4, 5), duck (7),
  plain jump standing (14), jump while running, turning through four directions, jump on a
  second jump button, and one dive stock performs itself (15). State sequence in all builds:
  `1 2 3 4 5 0 7 0 14 0 14 0 14 0 15 0` at identical frames.
- `match.script` (Exhibition, Iceberg, three computer players, the same kind of inputs repeated):
  the whole match is bit-identical with the assist on, so the **computer players are
  unaffected** (their dives, jumps and everything else). The **match completes**: three rounds
  (frames 2600-4890, 6002-10067, 11426-14148, won by players 3, 2 and 4), the match scene is
  left for the title at frame 15999 and the attract demo follows, with `generous` on (scene and
  phase values sampled while it ran, `data/match-generous.txt`; no screenshot of the result
  screen was taken). `poypoy.dive.*` counters stayed at 0 in these runs.
- The comparison with the build from before this work shows that **off is the stock game**: the
  extra hook site and the opposite-direction code change no guest behaviour for these inputs.
- The control shows the method sees the assist when it does fire.
- Dispatch misses 0, unknown dispatches 0 in every run (`dispatch_stats`, `unknown_dispatch_log`).

## 4. Unverified / limits

- Real key presses and real controllers (window not allowed): the keyboard path into
  `apply_pad_slot_to_sio` is read from code; the opposite-direction fix was driven through the
  debug server's virtual host gamepad, which uses the same function.
- The launcher's Mods page showing the new option (not opened). `tools/mods.py dive ...` was used
  for every assisted run.
- Console behaviour under load (possible slowdown below 30 ticks per second), keyboard ghosting.
- State 17 (back hop) and characters with style byte 2: read only. Dive tables were measured with
  character id 0; ids 2, 4, 1, 11 only for the variant list.
- The assist with a second human player (seats 2-4) and with the `revival` button layout: the code
  is per player and reads the jump row, but only player 1 with the stock layout was driven.
- Camera yaw other than 0 (the plugin subtracts it as the game does; it never left 0).
- Identity was shown for the two scripts above, not for all possible input; the argument for
  other input is the rule in 2.2.
- `--input-script` was not usable with `--headless` here: the instance ran at roughly 1500
  frames per second and was not on the expected screen when sampled (not investigated; an
  earlier note says the scripted capture mode does not run headless). The scripts use the debug
  server's input route instead.
