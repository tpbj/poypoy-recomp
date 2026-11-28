# Every glove id fired once: results

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

renderer at 1x (plus one short 4x run). Nothing was built, committed or edited outside
`notes/gloves/`, `build-gl/` (run-time files only) and `<scratch>/gl/`.

Wording: **observed** = read from RAM / write trace / counters while the game ran, or seen by me
in a screenshot. **Read** = from the disassembly. **Inferred** = my interpretation.

## 1. Result

| verdict | count | ids |
|---|---|---|
| OK | 74 | 0..73 (all 70 family gloves and METEOR, DWARF, GIANT, DEATH) |
| suspect | 0 | — |
| broken | 0 | — |
| n/a | 1 | 74 "COMMON" — not a glove (section 2) |

Volume behind it: 75 practice matches (one per id), 2 x 74 real FLAT LAND matches and 18 extra
runs; P1 fired a special 396 times in real matches and CPU players 591 times, every
glove at least twice by P1 and at least twice by a CPU player. The two last instances'
cumulative counters at the final check (about 350 000 and 154 000 guest frames): `miss_total 0`,
`unknown total 0`, `dirty blocks_run 0`, `insns_run 0`; the earlier instances the same at every per-run snapshot. The run logs contain nothing but the start-up lines and the game's own
`ResetGraph:jtb=...` line at scene changes.

No glove froze the game, produced a log line, a dispatch miss, an unknown dispatch or an
interpreted (dirty-RAM) block. Every screenshot I looked at showed an effect of the kind the
player FAQ describes; I saw no garbage polygons, missing effects or wrong-looking colours.
What "OK" does and does not mean is in section 6: the port was **not** compared against the
original console or another emulator, so "looks right" rests on the FAQ text and on my reading
of 320x232 / 512x232 frames.

## 2. Which glove ids are real

The name table at 0x8007A0F0 has 75 entries (ids 0..74). The bytes after entry 74 are not
names (Read).

| ids | what | basis |
|---|---|---|
| 0..13, 14..27, 28..41 | the 14 families at level 0, 1, 2 (names end in 1 / 2 / 3; FAQ classes F / D / C) | observed: the menu stored level 0/1/2 and the family's type |
| 42..55 | the same 14 families at level 3 (FAQ class B): RAIL BOMB, KILL KNIFE, HOLY, ACID RAIN, ESCAPE, FINGER RAY, WIND ARROW, GUARD, EARTH, TORNADO, RED SHOCK, STAR FORCE, STEALTH, BLACK BALL | observed: level byte 3, same type byte as the family |
| 56..69 | the same 14 families at level 4 (class A): SUPER BOMB, FLASH WALL, HITMAN, CRACKER, GUARD HOP, RAINBOW, WAVE ARROW, FALCON, QUAKE, TWISTER, AURORA, SPEED STAR, GHOST, DARK ZONE | observed: level byte 4 |
| 70, 71, 72, 73 | the four secret gloves METEOR, DWARF, GIANT, DEATH = types (player states) 39, 40, 41, 42 | observed: the menu stored type 39..42 with level byte **0** (the static note guessed 5) |
| 74 "COMMON" | **not a glove.** The menu stores type 43, one past the last special state. Pressing the special runs the function at table slot 43 (0x80036C9C, the first word of the next table): P1 is flung forward as if thrown (states 43→9→11→6), nothing is launched, PSY "cost" is the out-of-table word 18038. No runtime failure. | observed (`shots/g74_COMMON_practice.png`); where the name is really used is unknown |

So 74 real gloves: 14 families x 5 levels + 4 secret. Family order inside each block of 14 and
type byte (table 0x80078CF0): BOMB 28, KNIFE 35, SEEKER 38, CRUSH 30, HOP 31, THUNDER 32, CHASE 27,
HUNTER 33, SHOUT 25, HURRICANE 34, HAIL 37, STAR 26, MAGIC 36, POISON 29. All 74 pairings of
name and effect in the earlier static notes are now observed, not derived.

## 3. Method

### 3.1 How a glove was equipped

The Exhibition GLOVE SET UP list is built from six 14-bit "owned" masks in the player's profile
(0x800DCCFC + player*0x18, +6; Read at 0x8002C28C, observed). Stock values for P1 were
`0x3FBF, 0x0040, 0, 0, 0, 0`: the level-1 gloves except CHASE1, plus CHASE2 (14 entries).

- **P1, every test:** while the GLOVE SET UP screen was open I wrote `0x3FFF x5, 0x001F` to P1's
  masks. The list then shows all 75 ids in id order (Left/Right = -/+14, Up/Down = -/+1). The glove
  was chosen with the D-pad and confirmed with Cross, so the game's own menu code wrote
  `stats+0x16` (type) and `stats+0x17` (level). The stored pair was read back for all 75 ids and
  matched the table above. Nothing else was written before the match.
- **CPU players (real-match runs only):** `stats+0x16/+0x17` of P2..P4 were written on the same
  screen, before the match was built (level byte 0 for the secret gloves, as the menu does for P1).
- **Control without any write:** two gloves that are in the stock list (CRUSH1, CHASE2) were run
  with no RAM write at all (`scripts/nopoke.py`); states, item states and PSY cost were the same
  as in the unlocked runs.

### 3.2 What was run

| pass | script | what | writes during the match |
|---|---|---|---|
| A. practice | `scripts/sweep.py` | one fresh Exhibition PRACTICE match per id (75). P1 picks up an item, turns to the nearest opponent, presses the special (Triangle on even ids, R1 on odd ids), 420 frames sampled about every 1-2 frames, 9 screenshots | **none** (practice refills PSY itself) |
| B. real match 1 | `scripts/msweep.py` → `match.py` | one FLAT LAND match per glove (74), 1800 frames, timer and damage on, P1 and the three CPU players all carry the glove; a simple bot makes P1 fetch an item and fire 3 times | health set to maximum when a player fell below half, PSY set to maximum when below the glove's cost; nothing else. DEATH runs: no writes |
| C. real match 2 | same, `--tag h` | same again (74), 1100 frames, with every opponent HP loss within 320 frames of a P1 special logged with its distance to the objects that special created | as B |
| D. extras | `match.py`, `sweep.py` | DWARF on Moai Land, GIANT walking into opponents, DEATH to the end of the round, CPU-only DEATH, HOLY vs HITMAN on Iceberg, METEOR vs QUAKE on Desert, late-frame re-runs of POISON2 / SUPER BOMB / DEATH, RAINBOW and METEOR on an instance rendering at 4x | as B |

Per run the script recorded: the (type, level) the menu stored, P1's state/phase/animation
sequence, the carried item's state sequence, every other player's states, model scale and flag
word, health, the PSY writes (write trace on `stats+0x0E`; the special's deduction is the write
at pc 0x8002D850), new text in the run log, and `dispatch_stats.miss_total`,
`unknown_dispatch_log.total`, `dirty_ram_stats.blocks_run` before and after.

### 3.3 Facts established on the way (observed unless marked)

- Special = player state equal to the glove type (25..42); the thrown item goes to state
  `type - 18` (7..24). Both seen for all 74 gloves.
- PSY cost = u16 at `0x80078ACA + type*10 + level*2`; the deducted amount equalled the table value
  in every practice run (74/74) and in every real-match firing.
- Practice stage: byte 0x800DCCDC = 0xFF, PSY is refilled by the game every frame (write at
  0x800298F4), opponents stand still and **nobody loses health** (the one exception is DEATH,
  which sets every player's health to 1 there too). Damage evidence therefore comes from passes B-D.
- P1 started every real match with PSY 15000 of 20000.
- Stage id byte 0x800DB0E0 on STAGE SELECT: 0 PRACTICE, 1 FLAT LAND (round card read), 6 ICEBERG
  (known route), 2 and 5 looked like Moai Land and Desert (inferred from the screenshots).
- Leaving a real match from a script: hold Select+Start about 150 frames (the game's soft reset).
- The debug server's `screenshot` returns the 1x frame even on an instance rendering at 4x, so the
  4x run added no image detail (it only shows the two effects also run there without a counter).

## 4. One row per glove id

Columns: states are the `chr+0x42` values in order of first appearance (0 free, 3 carrying,
6 knocked down, 7 crawling/ducked, 20 giant, 21 shrunk, 22 moved by the item, 23 captured).
"gone" = the item slot was freed. In the real-match column only the states 20, 21, 23, 24 are
listed (knockdowns and ducking happen all the time in a match and say nothing about the glove). "opponents in practice" lists the opponents' non-zero states in
pass A. PSY cost is `table / deducted in practice / deducted in the real matches x number of
deductions` (the number can exceed the "fires" count: a special that was interrupted by a hit
before my poll saw the state still paid its cost). Shots are in `shots/` (6 frames each; practice frames are 16..120 after the trigger, for
SUPER BOMB and DEATH 150..290 from a late-frame re-run; the `_match` file is 4 frames after P1's first
special and 2 frames of a CPU player using the glove, where one was caught).

| id | name | family / class | P1 states (practice) | item states | PSY cost: table / practice / match | opponents in practice | real match: P1 fires, CPU uses, special states, opp. HP lost ≤250 f after P1's fires | what I saw (practice screenshots) | verdict | shots |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | BOMB1 | BOMB / F | 3→28→0 (triangle) | 1→10→6→0→gone→4→0 (type 1 item) | 5000 / 5000 / 5000 ×6 | none hit | 6 fires; CPU 14 uses; -; 6 of 10 opp. HP losses ≤1500 u from the glove object (98 HP) | rock thrown in arc, orange fireball explosion with red ground glow on landing; rock re-supplied by the UFO | OK | `g00_BOMB1_practice.png` `g00_BOMB1_match.png` |
| 1 | KNIFE1 | KNIFE / F | 3→35→6→0 (r1) | 1→17→2→3→6→gone→4→0 (type 3 item) | 7000 / 7000 / 7000 ×3 | none hit | 3 fires; CPU 7 uses; -; 0 of 0 opp. HP losses ≤1500 u from the glove object (0 HP) | item (a bomb here) shot flat with blue glow, P1 recoils backwards onto the floor; short range, bomb then explodes (blue-white blast) | OK — no opponent hit logged in practice (short range); knockdowns in real matches not attributed to the bolt | `g01_KNIFE1_practice.png` `g01_KNIFE1_match.png` |
| 2 | SEEKER1 | SEEKER / F | 3→38→0 (triangle) | 1→20→3→0 (type 1 item) | 9000 / 9000 / 9000 ×6 | P3 6 | 6 fires; CPU 9 uses; -; 0 of 4 opp. HP losses ≤1500 u from the glove object (0 HP) | rock glows yellow, rises and flies slowly to the nearest opponent, drops on him (knockdown) | OK | `g02_SEEKER1_practice.png` `g02_SEEKER1_match.png` |
| 3 | CRUSH1 | CRUSH / F | 3→30→0 (r1) | 1→12→3→0 (type 1 item) | 8000 / 8000 / 8000 ×6 | P3 6 | 6 fires; CPU 10 uses; -; 2 of 7 opp. HP losses ≤1500 u from the glove object (56 HP) | rock turns red, lobbed high, bursts into a ring of small fireballs over the target; opponent knocked down | OK | `g03_CRUSH1_practice.png` `g03_CRUSH1_match.png` |
| 4 | HOP1 | HOP / F | 31→0 (triangle) | 1→13→3→6→gone→4→0 (type 3 item) | 8000 / 8000 / 8000 ×6 | P3 6 | 6 fires; CPU 11 uses; -; 3 of 3 opp. HP losses ≤1500 u from the glove object (70 HP) | item (a bomb here) becomes an orange sparkling ball that hops in high bounces toward an opponent; knockdown, then the bomb explodes | OK | `g04_HOP1_practice.png` `g04_HOP1_match.png` |
| 5 | THUNDER1 | THUNDER / F | 3→32→0 (r1) | 1→14→0→gone→4→0 (type 1 item) | 4000 / 4000 / 4000 ×6 | none hit | 6 fires; CPU 11 uses; -; 4 of 4 opp. HP losses ≤1500 u from the glove object (106 HP) | P1 hops, rock turns into a green bolt that runs along the floor leaving a green dotted trail; fades after a short distance | OK | `g05_THUNDER1_practice.png` `g05_THUNDER1_match.png` |
| 6 | CHASE1 | CHASE / F | 3→27→0 (triangle) | 1→9→gone→4→0 (type 1 item) | 9000 / 9000 / 9000 ×3 | none hit | 3 fires; CPU 6 uses; -; 2 of 2 opp. HP losses ≤1500 u from the glove object (60 HP) | rock becomes an orange energy ball flying in an arc toward an opponent, shrinks away | OK | `g06_CHASE1_practice.png` `g06_CHASE1_match.png` |
| 7 | HUNTER1 | HUNTER / F | 3→33→0 (r1) | 1→15→3→0 (type 1 item) | 7000 / 7000 / 7000 ×6 | none hit | 6 fires; CPU 2 uses; -; 1 of 1 opp. HP losses ≤1500 u from the glove object (25 HP) | rock glows red-speckled, slides out low and curves toward an opponent (homing), no hit in this run | OK | `g07_HUNTER1_practice.png` `g07_HUNTER1_match.png` |
| 8 | SHOUT1 | SHOUT / F | 3→25→0 (triangle) | 1→7→3→0 (type 1 item) | 6000 / 6000 / 6000 ×6 | none hit | 6 fires; CPU 6 uses; -; 2 of 6 opp. HP losses ≤1500 u from the glove object (41 HP) | P1 hops; item (a large bomb here) glows red and flies wildly through the air toward an opponent; lands, explodes with a blue-white blast, opponent knocked down | OK | `g08_SHOUT1_practice.png` `g08_SHOUT1_match.png` |
| 9 | HURRICANE1 | HURRICANE / F | 3→34→0 (r1) | 1→16→3→0 (type 1 item) | 7000 / 7000 / 7000 ×6 | none hit | 6 fires; CPU 7 uses; -; 1 of 5 opp. HP losses ≤1500 u from the glove object (32 HP) | rock thrown high, lands near opponent and spins on the floor with dust for ~1 s | OK | `g09_HURRICANE1_practice.png` `g09_HURRICANE1_match.png` |
| 10 | HAIL1 | HAIL / F | 3→37→0 (triangle) | 1→19→3→0 (type 1 item) | 5000 / 5000 / 5000 ×6 | P4 6 | 6 fires; CPU 13 uses; -; 2 of 4 opp. HP losses ≤1500 u from the glove object (55 HP) | P1 somersaults, rock becomes a blue-white sparkling comet flying to the far opponent; lands in a burst of white/green sparkles, opponent knocked down | OK | `g10_HAIL1_practice.png` `g10_HAIL1_match.png` |
| 11 | STAR1 | STAR / F | 3→26→0 (r1) | 1→8→3→0 (type 1 item) | 6000 / 6000 / 6000 ×5 | none hit | 5 fires; CPU 7 uses; -; 4 of 5 opp. HP losses ≤1500 u from the glove object (121 HP) | P1 hops and slams the rock down; blue star-shaped sparks fly out sideways with a blue ground glow | OK | `g11_STAR1_practice.png` `g11_STAR1_match.png` |
| 12 | MAGIC1 | MAGIC / F | 3→36→0 (triangle) | 1→18→2→0 (type 1 item) | 6000 / 6000 / 6000 ×7 | P3 6 | 6 fires; CPU 12 uses; -; 2 of 7 opp. HP losses ≤1500 u from the glove object (60 HP) | rock tossed straight up out of view, hangs ~1.5 s, then drops on an opponent (knockdown) | OK | `g12_MAGIC1_practice.png` `g12_MAGIC1_match.png` |
| 13 | POISON1 | POISON / F | 3→29→0 (r1) | 1→11→6→0 (type 1 item) | 7000 / 7000 / 7000 ×6 | none hit | 6 fires; CPU 4 uses; -; 2 of 5 opp. HP losses ≤1500 u from the glove object (35 HP) | rock shot a short distance with a yellow flash, stops, small dark (black) blast around it | OK | `g13_POISON1_practice.png` `g13_POISON1_match.png` |
| 14 | BOMB2 | BOMB / D | 3→28→0 (triangle) | 1→10→6→gone→4→0 (type 1 item) | 9000 / 9000 / 9000 ×6 | none hit | 6 fires; CPU 12 uses; -; 3 of 5 opp. HP losses ≤1500 u from the glove object (74 HP) | rock glows orange, thrown in an arc; larger orange blast and ground glow than BOMB1 | OK | `g14_BOMB2_practice.png` `g14_BOMB2_match.png` |
| 15 | KNIFE2 | KNIFE / D | 35→6→0 (r1) | 1→17→2→0 (type 1 item) | 8000 / 8000 / 8000 ×6 | none hit | 6 fires; CPU 6 uses; -; 4 of 7 opp. HP losses ≤1500 u from the glove object (91 HP) | rock shot flat as a blue-white bolt, P1 falls backwards; travels further than KNIFE1 and curves at the end | OK | `g15_KNIFE2_practice.png` `g15_KNIFE2_match.png` |
| 16 | SEEKER2 | SEEKER / D | 38→0 (triangle) | 1→20→3→0 (type 1 item) | 10000 / 10000 / 10000 ×6 | P4 6 | 6 fires; CPU 10 uses; -; 3 of 6 opp. HP losses ≤1500 u from the glove object (70 HP) | yellow glowing rock floats across the arena after an opponent in several legs, drops on him (knockdown) | OK | `g16_SEEKER2_practice.png` `g16_SEEKER2_match.png` |
| 17 | CRUSH2 | CRUSH / D | 3→30→0 (r1) | 1→12→3→0 (type 1 item) | 8000 / 8000 / 8000 ×6 | P4 6 | 6 fires; CPU 4 uses; -; 5 of 14 opp. HP losses ≤1500 u from the glove object (139 HP) | red rock lobbed over target, ring of larger fireballs with orange ground glow; opponent knocked down | OK | `g17_CRUSH2_practice.png` `g17_CRUSH2_match.png` |
| 18 | HOP2 | HOP / D | 3→31→0 (triangle) | 1→13→3→0 (type 1 item) | 8500 / 8500 / 8500 ×5 | P3 6 | 5 fires; CPU 12 uses; -; 2 of 4 opp. HP losses ≤1500 u from the glove object (44 HP) | rock becomes an orange sparkling ball that hops across the arena in bounces toward an opponent (2 knockdowns logged) | OK | `g18_HOP2_practice.png` `g18_HOP2_match.png` |
| 19 | THUNDER2 | THUNDER / D | 3→32→0 (r1) | 1→14→gone→4→0 (type 1 item) | 4000 / 4000 / 4000 ×6 | P4 6 | 6 fires; CPU 7 uses; -; 3 of 8 opp. HP losses ≤1500 u from the glove object (90 HP) | longer, wider green beam along the floor reaching the opponent, who is knocked down | OK | `g19_THUNDER2_practice.png` `g19_THUNDER2_match.png` |
| 20 | CHASE2 | CHASE / D | 27→0 (triangle) | 1→9→0→gone (type 1 item) | 9000 / 9000 / 9000 ×5 | P4 6 | 5 fires; CPU 13 uses; -; 4 of 5 opp. HP losses ≤1500 u from the glove object (110 HP) | three orange energy balls fly in arcs toward the opponent; orange blast and green hit flash, knockdown | OK | `g20_CHASE2_practice.png` `g20_CHASE2_match.png` |
| 21 | HUNTER2 | HUNTER / D | 3→33→0 (r1) | 1→15→3→0 (type 1 item) | 7000 / 7000 / 7000 ×5 | P3 6 | 5 fires; CPU 7 uses; -; 2 of 4 opp. HP losses ≤1500 u from the glove object (50 HP) | red glowing rock slides out, climbs and homes onto an opponent from above (knockdown) | OK | `g21_HUNTER2_practice.png` `g21_HUNTER2_match.png` |
| 22 | SHOUT2 | SHOUT / D | 25→0 (triangle) | 1→7→3→0 (type 1 item) | 6000 / 6000 / 6000 ×4 | none hit | 4 fires; CPU 7 uses; -; 4 of 5 opp. HP losses ≤1500 u from the glove object (85 HP) | P1 hops, red glowing rock thrown high, wanders in the air and lands by the opponent | OK | `g22_SHOUT2_practice.png` `g22_SHOUT2_match.png` |
| 23 | HURRICANE2 | HURRICANE / D | 3→34→0 (r1) | 1→16→3→0 (type 1 item) | 8000 / 8000 / 8000 ×6 | P4 6 | 6 fires; CPU 6 uses; -; 1 of 2 opp. HP losses ≤1500 u from the glove object (33 HP) | tan-tinted rock thrown high, lands and spins along the floor with dust toward an opponent | OK | `g23_HURRICANE2_practice.png` `g23_HURRICANE2_match.png` |
| 24 | HAIL2 | HAIL / D | 3→37→0 (triangle) | 1→19→3→0 (type 1 item) | 7000 / 7000 / 7000 ×6 | P3 6 | 6 fires; CPU 9 uses; -; 5 of 5 opp. HP losses ≤1500 u from the glove object (135 HP) | blue comet with white sparkle trail right after release; opponent knocked down | OK | `g24_HAIL2_practice.png` `g24_HAIL2_match.png` |
| 25 | STAR2 | STAR / D | 26→0 (r1) | 1→8→3→0 (type 1 item) | 6500 / 6500 / 6500 ×6 | none hit | 6 fires; CPU 14 uses; -; 5 of 6 opp. HP losses ≤1500 u from the glove object (128 HP) | P1 hops and slams; five small blue star lights fly out around the impact point | OK | `g25_STAR2_practice.png` `g25_STAR2_match.png` |
| 26 | MAGIC2 | MAGIC / D | 3→36→0 (triangle) | 1→18→2→3→6→0→gone→4→0 (type 3 item) | 6000 / 6000 / 6000 ×5 | P3 6 | 5 fires; CPU 2 uses; -; 0 of 2 opp. HP losses ≤1500 u from the glove object (0 HP) | item (a bomb here) tossed up out of view and drops almost at once on an opponent; bomb goes off with a blue-white blast, opponent knocked down | OK | `g26_MAGIC2_practice.png` `g26_MAGIC2_match.png` |
| 27 | POISON2 | POISON / D | 29→0 (r1) | 1→11→6→0 (type 1 item) | 9000 / 9000 / 9000 ×6 | none hit | 6 fires; CPU 9 uses; -; 2 of 4 opp. HP losses ≤1500 u from the glove object (50 HP) | rock shot a short way with a yellow flash, then a translucent blast spreads around it (dark at first, bluish as it fades) | OK | `g27_POISON2_practice.png` `g27_POISON2_match.png` |
| 28 | BOMB3 | BOMB / C | 28→0 (triangle) | 1→10→6→gone→4→0 (type 1 item) | 9000 / 9000 / 9000 ×2 | none hit | 2 fires; CPU 10 uses; -; 1 of 1 opp. HP losses ≤1500 u from the glove object (24 HP) | orange rock thrown; very large white-blue blast covering a quarter of the arena | OK | `g28_BOMB3_practice.png` `g28_BOMB3_match.png` |
| 29 | KNIFE3 | KNIFE / C | 3→35→6→0 (r1) | 1→17→2→0 (type 1 item) | 9000 / 9000 / 9000 ×6 | P3 6 | 6 fires; CPU 6 uses; -; 8 of 19 opp. HP losses ≤1500 u from the glove object (173 HP) | blue-violet bolt travels slowly and steers toward the opponent from the start; hit (knockdown) | OK | `g29_KNIFE3_practice.png` `g29_KNIFE3_match.png` |
| 30 | SEEKER3 | SEEKER / C | 3→38→0 (triangle) | 1→20→3→0 (type 1 item) | 10000 / 10000 / 10000 ×7 | P3 6 | 6 fires; CPU 7 uses; -; 3 of 11 opp. HP losses ≤1500 u from the glove object (80 HP) | yellow glowing rock floats after the opponent in several long legs and drops on him (knockdown) | OK | `g30_SEEKER3_practice.png` `g30_SEEKER3_match.png` |
| 31 | CRUSH3 | CRUSH / C | 3→30→0 (r1) | 1→12→3→0 (type 1 item) | 8000 / 8000 / 8000 ×4 | none hit | 4 fires; CPU 8 uses; -; 2 of 2 opp. HP losses ≤1500 u from the glove object (55 HP) | red rock lobbed, bursts into a ring of very large fireballs that roll outward | OK | `g31_CRUSH3_practice.png` `g31_CRUSH3_match.png` |
| 32 | HOP3 | HOP / C | 3→31→0 (triangle) | 1→13→3→0 (type 1 item) | 9000 / 9000 / 9000 ×3 | P3 6 | 3 fires; CPU 8 uses; -; 1 of 2 opp. HP losses ≤1500 u from the glove object (25 HP) | rock becomes a blue sparkling ball hopping after the opponent with tight homing (3 knockdowns logged) | OK | `g32_HOP3_practice.png` `g32_HOP3_match.png` |
| 33 | THUNDER3 | THUNDER / C | 3→32→0 (r1) | 1→14→gone→4→0 (type 1 item) | 4500 / 4500 / 4500 ×6 | P4 6 | 6 fires; CPU 8 uses; -; 2 of 6 opp. HP losses ≤1500 u from the glove object (60 HP) | P1 hops; thick orange-yellow beam along the floor to the arena edge, opponent knocked down | OK | `g33_THUNDER3_practice.png` `g33_THUNDER3_match.png` |
| 34 | CHASE3 | CHASE / C | 3→27→0 (triangle) | 1→9→0→gone (type 1 item) | 9000 / 9000 / 9000 ×6 | P4 6 | 6 fires; CPU 10 uses; -; 6 of 8 opp. HP losses ≤1500 u from the glove object (154 HP) | three orange energy balls fly in arcs, bounce on after reaching the opponent (knockdown) | OK | `g34_CHASE3_practice.png` `g34_CHASE3_match.png` |
| 35 | HUNTER3 | HUNTER / C | 3→33→0 (r1) | 1→15→3→0 (type 1 item) | 9000 / 9000 / 9000 ×6 | P4 6 | 6 fires; CPU 7 uses; -; 3 of 9 opp. HP losses ≤1500 u from the glove object (65 HP) | red glowing rock slides out low, turns and homes fast onto an opponent (knockdown) | OK | `g35_HUNTER3_practice.png` `g35_HUNTER3_match.png` |
| 36 | SHOUT3 | SHOUT / C | 3→25→0 (triangle) | 1→7→3→0 (type 1 item) | 6000 / 6000 / 6000 ×6 | P4 6 | 6 fires; CPU 10 uses; -; 2 of 7 opp. HP losses ≤1500 u from the glove object (50 HP) | P1 hops, red glowing rock flies across the arena, bounces on the opponent several times (3 knockdowns logged), green hit flash | OK | `g36_SHOUT3_practice.png` `g36_SHOUT3_match.png` |
| 37 | HURRICANE3 | HURRICANE / C | 3→34→0 (r1) | 1→16→3→0 (type 1 item) | 8000 / 8000 / 8000 ×5 | P3 6 | 5 fires; CPU 7 uses; -; 1 of 5 opp. HP losses ≤1500 u from the glove object (15 HP) | same as HURRICANE2, longer spin; opponent knocked down | OK | `g37_HURRICANE3_practice.png` `g37_HURRICANE3_match.png` |
| 38 | HAIL3 | HAIL / C | 3→37→0 (triangle) | 1→19→3→0 (type 1 item) | 7000 / 7000 / 7000 ×6 | P3 6 | 6 fires; CPU 11 uses; -; 2 of 3 opp. HP losses ≤1500 u from the glove object (66 HP) | large blue comet with a wide white sparkle trail from the moment of release, blue ground glow at impact; opponent knocked down | OK | `g38_HAIL3_practice.png` `g38_HAIL3_match.png` |
| 39 | STAR3 | STAR / C | 3→26→0 (r1) | 1→8→3→0 (type 1 item) | 7000 / 7000 / 7000 ×6 | P3 6 | 6 fires; CPU 11 uses; -; 3 of 5 opp. HP losses ≤1500 u from the glove object (80 HP) | P1 hops and slams; five blue star lights spread outward over a wide area, opponent thrown up, nearby bomb set off | OK | `g39_STAR3_practice.png` `g39_STAR3_match.png` |
| 40 | MAGIC3 | MAGIC / C | 36→0 (triangle) | 1→18→2→0 (type 1 item) | 6000 / 6000 / 6000 ×4 | P3 6 | 4 fires; CPU 7 uses; -; 2 of 3 opp. HP losses ≤1500 u from the glove object (58 HP) | rock tossed up out of view and drops on an opponent almost at once (green hit flash, knockdown) | OK | `g40_MAGIC3_practice.png` `g40_MAGIC3_match.png` |
| 41 | POISON3 | POISON / C | 29→0 (r1) | 1→11→6→0 (type 3 item) | 10000 / 10000 / 10000 ×6 | none hit | 6 fires; CPU 10 uses; -; 3 of 4 opp. HP losses ≤1500 u from the glove object (59 HP) | item (a bomb here) shot a short way with a yellow flash, then a large dark translucent blast darkens the floor around it | OK | `g41_POISON3_practice.png` `g41_POISON3_match.png` |
| 42 | RAIL BOMB | BOMB / B | 3→28→0 (triangle) | 1→10→6→gone→4→0 (type 1 item) | 10000 / 10000 / 10000 ×6 | P3 6 | 6 fires; CPU 10 uses; -; 1 of 5 opp. HP losses ≤1500 u from the glove object (20 HP) | orange glowing rock thrown, explosion then a big yellow-white/blue blast that moved on to the opponent; opponent launched | OK | `g42_RAIL_BOMB_practice.png` `g42_RAIL_BOMB_match.png` |
| 43 | KILL KNIFE | KNIFE / B | 35→6→0 (r1) | 1→17→gone→4→0 (type 3 item) | 7000 / 7000 / 7000 ×4 | none hit | 4 fires; CPU 9 uses; -; 1 of 2 opp. HP losses ≤1500 u from the glove object (25 HP) | item shot as a very fast thin vertical sheet of blue light that crosses the whole arena; P1 recoils onto his back | OK | `g43_KILL_KNIFE_practice.png` `g43_KILL_KNIFE_match.png` |
| 44 | HOLY | SEEKER / B | 3→38→0 (triangle) | 1→20 (type 1 item) | 10000 / 10000 / 10000 ×6 | none hit | 6 fires; CPU 9 uses; -; 1 of 4 opp. HP losses ≤1500 u from the glove object (25 HP) | yellow glowing rock drifts slowly to an opponent and hovers over him (he stands still in practice, so it never drops within the window) | OK — hovers over an idle target and never drops in practice (the FAQ says it waits for the target to act); a drop next to the target was logged in the Iceberg match | `g44_HOLY_practice.png` `g44_HOLY_match.png` |
| 45 | ACID RAIN | CRUSH / B | 3→30→0 (r1) | 1→12→3→0 (type 1 item) | 9000 / 9000 / 9000 ×6 | P3 6 | 6 fires; CPU 6 uses; -; 6 of 10 opp. HP losses ≤1500 u from the glove object (150 HP) | red rock lobbed up; large fireballs rain down scattered (not in a ring) for ~3 s; opponent knocked down twice | OK | `g45_ACID_RAIN_practice.png` `g45_ACID_RAIN_match.png` |
| 46 | ESCAPE | HOP / B | 3→31→22→3 (triangle) | 1→13→1 (type 1 item) | 5000 / 5000 / 5000 ×6 | none hit | 6 fires; CPU 9 uses; -; 2 of 5 opp. HP losses ≤1500 u from the glove object (46 HP) | P1 and rock wrapped in a blue sparkling ball, P1 makes one long leap across the arena and lands still carrying the rock (state 22 during the leap) | OK | `g46_ESCAPE_practice.png` `g46_ESCAPE_match.png` |
| 47 | FINGER RAY | THUNDER / B | 3→32→0 (r1) | 1→14→gone→4→0 (type 1 item) | 8000 / 8000 / 8000 ×4 | P3 6 | 4 fires; CPU 10 uses; -; 8 of 9 opp. HP losses ≤1500 u from the glove object (233 HP) | P1 hops; yellow bolt splits into five yellow-orange balls fanning out; opponent knocked down, green hit flash | OK | `g47_FINGER_RAY_practice.png` `g47_FINGER_RAY_match.png` |
| 48 | WIND ARROW | CHASE / B | 3→27→0 (triangle) | 1→9→gone→4→0 (type 1 item) | 9821 / 9821 / 9821 ×5 | P3 6 | 5 fires; CPU 9 uses; -; 3 of 4 opp. HP losses ≤1500 u from the glove object (90 HP) | three energy balls of different colours (yellow, red, blue) fly fast to the opponent; knockdown | OK | `g48_WIND_ARROW_practice.png` `g48_WIND_ARROW_match.png` |
| 49 | GUARD | HUNTER / B | 3→33→0 (r1) | 1→15 (type 1 item) | 10000 / 10000 / 10000 ×6 | none hit | 6 fires; CPU 4 uses; -; 3 of 11 opp. HP losses ≤1500 u from the glove object (87 HP) | rock becomes a red glowing boomerang that keeps circling P1 at waist height for the rest of the window | OK — barrier effect seen; damage to an opponent walking into it not isolated | `g49_GUARD_practice.png` `g49_GUARD_match.png` |
| 50 | EARTH | SHOUT / B | 3→25→0 (triangle) | 1→7→3→0 (type 1 item) | 10000 / 10000 / 10000 ×6 | P2 6; P3 6; P4 6 | 6 fires; CPU 7 uses; -; 1 of 3 opp. HP losses ≤1500 u from the glove object (25 HP) | P1 hops and slams the red rock; all players, rocks and items are bounced into the air, bombs go off (blue and orange blasts), pickups appear; all three opponents knocked down | OK | `g50_EARTH_practice.png` `g50_EARTH_match.png` |
| 51 | TORNADO | HURRICANE / B | 3→34→0 (r1) | 1→16→gone→4→0 (type 1 item) | 10000 / 10000 / 10000 ×5 | P4 23→6 | 5 fires; CPU 7 uses; opp. states 23; P1 got 23; 1 of 3 opp. HP losses ≤1500 u from the glove object (40 HP) | tan rock thrown; a dark whirl of debris (tornado) forms, travels to an opponent, lifts him (state 23) and drops him | OK | `g51_TORNADO_practice.png` `g51_TORNADO_match.png` |
| 52 | RED SHOCK | HAIL / B | 3→37→0 (triangle) | 1→19→3→0 (type 1 item) | 7500 / 7500 / 7500 ×3 | P4 6 | 3 fires; CPU 9 uses; -; 2 of 2 opp. HP losses ≤1500 u from the glove object (33 HP) | comet with a red/orange sparkle trail along the floor to the opponent, red burst at impact; knockdown | OK | `g52_RED_SHOCK_practice.png` `g52_RED_SHOCK_match.png` |
| 53 | STAR FORCE | STAR / B | 3→26→0 (r1) | 1→8→0→gone (type 1 item) | 6000 / 6000 / 6000 ×6 | none hit | 6 fires; CPU 6 uses; -; 1 of 2 opp. HP losses ≤1500 u from the glove object (38 HP) | P1 hops, slams; rock is consumed and P1 stays wrapped in blue sparkles (speed/strength buff) for the rest of the window | OK — buff: flag 0x2000 on the user and blue sparkles; the speed/strength gain itself was not measured | `g53_STAR_FORCE_practice.png` `g53_STAR_FORCE_match.png` |
| 54 | STEALTH | MAGIC / B | 3→36→0 (triangle) | 1→18→3→0 (type 1 item) | 6000 / 6000 / 6000 ×6 | P3 6 | 6 fires; CPU 7 uses; -; 3 of 9 opp. HP losses ≤1500 u from the glove object (69 HP) | rock tossed up with a yellow glow and stays out of view; drops on the opponent standing next to P1 (knockdown) | OK | `g54_STEALTH_practice.png` `g54_STEALTH_match.png` |
| 55 | BLACK BALL | POISON / B | 3→29→0 (r1) | 1→11→gone (type 1 item) | 10000 / 10000 / 10000 ×6 | none hit | 6 fires; CPU 7 uses; -; 0 of 1 opp. HP losses ≤1500 u from the glove object (0 HP) | rock turns into a black ball that flies toward an opponent and fades out next to him (no knockdown; the opponent got flag 0x0100) | OK | `g55_BLACK_BALL_practice.png` `g55_BLACK_BALL_match.png` |
| 56 | SUPER BOMB | BOMB / A | 3→28→0 (triangle) | 1→10→6→0→gone→4→0 (type 1 item) | 10000 / 10000 / 10000 ×6 | none hit | 6 fires; CPU 9 uses; -; 9 of 12 opp. HP losses ≤1500 u from the glove object (283 HP) | orange rock thrown; a series of small orange blasts around the landing point for ~3 s, then a final large explosion (frame ~230) | OK | `g56_SUPER_BOMB_practice.png` `g56_SUPER_BOMB_match.png` |
| 57 | FLASH WALL | KNIFE / A | 3→35→6→0 (r1) | 1→17→4→0 (type 1 item) | 10000 / 10000 / 10000 ×6 | P4 6 | 6 fires; CPU 8 uses; -; 8 of 9 opp. HP losses ≤1500 u from the glove object (158 HP) | blue-white bolt becomes a thin tall sheet of light sweeping across the arena; opponent hit (orange flash, knockdown); P1 recoils | OK | `g57_FLASH_WALL_practice.png` `g57_FLASH_WALL_match.png` |
| 58 | HITMAN | SEEKER / A | 3→38→0 (triangle) | 1→20 (type 1 item) | 10000 / 10000 / 10000 ×6 | none hit | 6 fires; CPU 5 uses; -; 4 of 9 opp. HP losses ≤1500 u from the glove object (40 HP) | rock glows yellow, then becomes a magenta ball drifting slowly toward an opponent, still hunting at the end of the window | OK — still hunting at the end of the practice window; see the real-match column | `g58_HITMAN_practice.png` `g58_HITMAN_match.png` |
| 59 | CRACKER | CRUSH / A | 3→30→0 (r1) | 1→12→3→6→0→gone→4 (type 3 item) | 10000 / 10000 / 10000 ×4 | P3 6 | 4 fires; CPU 11 uses; -; 1 of 2 opp. HP losses ≤1500 u from the glove object (30 HP) | item (a bomb here) lobbed up, large fireballs rain down and bounce on; opponent knocked down repeatedly; the bomb finally explodes | OK | `g59_CRACKER_practice.png` `g59_CRACKER_match.png` |
| 60 | GUARD HOP | HOP / A | 3→31→0 (triangle) | 1→13 (type 1 item) | 4000 / 4000 / 4000 ×6 | none hit | 6 fires; CPU 6 uses; -; 1 of 2 opp. HP losses ≤1500 u from the glove object (30 HP) | P1 dives, rock becomes a green glowing object that keeps bouncing in place in front of P1 as a barrier for the rest of the window | OK — barrier effect seen; damage to an opponent walking into it not isolated | `g60_GUARD_HOP_practice.png` `g60_GUARD_HOP_match.png` |
| 61 | RAINBOW | THUNDER / A | 32→0 (r1) | 1→14→gone→4→0 (type 1 item) | 5000 / 5000 / 5000 ×6 | P3 6 | 6 fires; CPU 5 uses; -; 3 of 7 opp. HP losses ≤1500 u from the glove object (84 HP) | P1 hops; very wide multi-coloured (rainbow) beam shoots to the arena edge; opponent knocked down | OK | `g61_RAINBOW_practice.png` `g61_RAINBOW_match.png` |
| 62 | WAVE ARROW | CHASE / A | 3→27→0 (triangle) | 1→9→gone→4→0 (type 3 item) | 10000 / 10000 / 10000 ×5 | P3 6 | 5 fires; CPU 5 uses; -; 7 of 7 opp. HP losses ≤1500 u from the glove object (192 HP) | five blue energy balls fly out fast in a spread to the far edge; opponent knocked down, green hit flash | OK | `g62_WAVE_ARROW_practice.png` `g62_WAVE_ARROW_match.png` |
| 63 | FALCON | HUNTER / A | 3→33→0 (r1) | 1→15→gone (type 1 item) | 8000 / 8000 / 8000 ×4 | P4 6 | 4 fires; CPU 10 uses; -; 2 of 2 opp. HP losses ≤1500 u from the glove object (51 HP) | red glowing object slides out, rises, then red boomerang-like blobs home onto the far opponent; hit with orange/green flash, knockdown | OK | `g63_FALCON_practice.png` `g63_FALCON_match.png` |
| 64 | QUAKE | SHOUT / A | 25→0 (triangle) | 1→7→3→0 (type 1 item) | 10000 / 10000 / 10000 ×5 | P2 6→7; P3 6→7; P4 6→7 | 5 fires; CPU 4 uses; -; 1 of 2 opp. HP losses ≤1500 u from the glove object (25 HP) | P1 hops and slams the red rock; all three opponents are thrown into the air, then stay down crawling (state 7) for about 4.5 s | OK | `g64_QUAKE_practice.png` `g64_QUAKE_match.png` |
| 65 | TWISTER | HURRICANE / A | 34→0 (r1) | 1→16→0→gone→4→0 (type 1 item) | 10000 / 10000 / 10000 ×6 | P3 23→6 | 6 fires; CPU 5 uses; opp. states 23; P1 got 23; 4 of 7 opp. HP losses ≤1500 u from the glove object (127 HP) | rock thrown high; where it lands a dark whirl of debris (tornado) forms, picks up an opponent (state 23) and drops him | OK | `g65_TWISTER_practice.png` `g65_TWISTER_match.png` |
| 66 | AURORA | HAIL / A | 3→37→0 (triangle) | 1→19→3→0 (type 1 item) | 7500 / 7500 / 7500 ×6 | P3 6 | 6 fires; CPU 12 uses; -; 2 of 3 opp. HP losses ≤1500 u from the glove object (55 HP) | blue comet flies a curved (zig-zag) path leaving a very wide white sparkle trail; opponent knocked down | OK | `g66_AURORA_practice.png` `g66_AURORA_match.png` |
| 67 | SPEED STAR | STAR / A | 3→26→0 (r1) | 1→8→gone→4 (type 1 item) | 10000 / 10000 / 10000 ×5 | P4 6 | 5 fires; CPU 7 uses; -; 2 of 3 opp. HP losses ≤1500 u from the glove object (50 HP) | P1 hops, slams; rock becomes a blue glowing ball that races around the floor in loops for ~6 s, knocking the opponent down repeatedly (orange/green hit flashes) | OK | `g67_SPEED_STAR_practice.png` `g67_SPEED_STAR_match.png` |
| 68 | GHOST | MAGIC / A | 36→0→6→0 (triangle) | 1→18→3→0 (type 1 item) | 6000 / 6000 / 6000 ×6 | none hit | 6 fires; CPU 11 uses; -; 0 of 5 opp. HP losses ≤1500 u from the glove object (0 HP) | rock tossed up with a yellow glow, roams above the arena and came down on P1 himself in this run (P1 knocked down, state 6) | OK — came down on P1 himself in the practice run (all opponents stand still there) | `g68_GHOST_practice.png` `g68_GHOST_match.png` |
| 69 | DARK ZONE | POISON / A | 3→29→0 (r1) | 1→11→6→0→gone→4→0 (type 1 item) | 10000 / 10000 / 10000 ×6 | none hit | 6 fires; CPU 5 uses; -; 0 of 0 opp. HP losses ≤1500 u from the glove object (0 HP) | rock turns into a black ball that homes onto an opponent and bursts into a dark blast next to him | OK | `g69_DARK_ZONE_practice.png` `g69_DARK_ZONE_match.png` |
| 70 | METEOR | METEOR / S | 3→39→0 (triangle) | 1→21 (type 1 item) | 10000 / 10000 / 10000 ×5 | P2 6; P4 6 | 5 fires; CPU 5 uses; -; 14 of 14 opp. HP losses ≤1500 u from the glove object (371 HP) | sky turns dark blue and the stage backdrop is hidden, camera pulls back; P1 rises into the air holding the rock; blue-white fireballs rain on the arena for several seconds, two opponents knocked down | OK | `g70_METEOR_practice.png` `g70_METEOR_match.png` |
| 71 | DWARF | DWARF / S | 40→0 (r1) | 1→22→gone (type 1 item) | 8000 / 8000 / 8000 ×7 | P3 21; scale 8–16 | 6 fires; CPU 9 uses; opp. states 21; P1 got 21; scale P1 8–16, P3 8–16, P4 8–16; 1 of 3 opp. HP losses ≤1500 u from the glove object (27 HP) | rock turns into a black diamond with a dark trail, flies to the opponent, who shrinks to a tiny figure for ~6 s (state 21, scale 16 -> 8) and grows back | OK | `g71_DWARF_practice.png` `g71_DWARF_match.png` |
| 72 | GIANT | GIANT / S | 3→41→20 (triangle) | 1→23→0→gone→4→0 (type 1 item) | 10000 / 10000 / 10000 ×4 | none hit; scale 16–32 | 4 fires; CPU 5 uses; opp. states 20; P1 got 20; scale P1 16–32, P2 16–32, P3 16–32, P4 16–32; 0 of 2 opp. HP losses ≤1500 u from the glove object (0 HP) | yellow flash, purple aura, then P1 grows to double size (state 20, scale 16 -> 32) and can walk around | OK | `g72_GIANT_practice.png` `g72_GIANT_match.png` |
| 73 | DEATH | DEATH / S | 3→42→0 (r1) | 1→24→0→gone→4→0 (type 1 item) | 10000 / 10000 / 10000 ×2 | none hit; HP [150, 140, 169, 150]→[1, 1, 1, 1] | 2 fires; CPU 3 uses; -; 0 of 3 opp. HP losses ≤1500 u from the glove object (0 HP) | camera pulls back; P1 floats up holding the rock for ~4 s, then a dark red translucent dome covers the whole arena, turns dark grey and fades after about a second. RAM: all four players' health becomes 1 and all get animation 44 | OK | `g73_DEATH_practice.png` `g73_DEATH_match.png` |
| 74 | COMMON | (none) / - | 43→9→11→6→0 (triangle) | 1→0 (type 1 item) | 18038 / 18038 / - | none hit | not run | not a glove effect: P1 is flung forward as if he had been thrown (states 43 -> 9 -> 11 -> 6), drops the rock and gets up; nothing is launched | n/a — not a glove: name-table entry only. Forced selection gives state 43, which is outside the 25..42 handler range; no runtime failure | `g74_COMMON_practice.png` |

## 5. Receiving side and CPU use

All observed (RAM values from the run JSON named in brackets, pictures seen by me).

| what | evidence |
|---|---|
| **DWARF received by an opponent** | practice: target goes to state 21, model scale 16→8 and back after about 6 s, seen as a tiny figure (`shots/g71_DWARF_practice.png`). Real matches: CPU players shrunk by P1 and by each other (states 21, scale 8..16). |
| **DWARF received by the human player** | Moai Land match with CPU-only DWARF [`m_dwarf`]: P1 state 21 at frame 1526, scale down to 8; FLAT LAND run [`m_g71`]: P1 shrunk three times (frames 118, 344, 673) by CPU players. Tiny P1 seen in the screenshots. Whether a shrunk player really cannot lift, or gets stepped on, was not staged. |
| **GIANT used by P1** | state 41 then 20, scale 16→32, yellow flash and purple aura, double-size model (`shots/g72_GIANT_practice.png`). Walking into opponents [`m_giantwalk`, P1 giant during frames 132..535]: four opponent HP losses of exactly 20 within 750..915 units of P1, P1's own health unchanged at 150 for the whole giant phase while two BOMB1 specials were fired by CPU players, first damage to P1 25 frames after it ended. |
| **GIANT used by CPU players** | [`m_g72`, `m_h72`, `m_giant`] CPU players reach state 20 and scale 32; a double-size CPU character seen (`shots/g72_GIANT_match.png`). P1 was knocked down several times in those runs; I did not attribute the knockdowns to the giant. |
| **DEATH by P1** | practice and real match: every player's health becomes 1 about 226 frames after the trigger, including P1's. Real match to the end of the round [`m_death_long`, no writes]: all at 1 at frame 342, P4 out at 503, P1 at 525, P3 at 838; the round ended, "FLAT LAND STAGE / ROUND 2" card and "READY!" followed with full health. |
| **DEATH by CPU players** | [`m_cpudeath`, P1 never fires, no writes] P3, P2 and P4 each used it (state 42); all four at health 1 at frame 304, including P1; later screenshot shows empty (black) hearts for the survivors and "RETIRE!" panels for the others. |
| **METEOR by CPU players** | [`m_g70`] P4 used it three times (state 39); dark sky and fireballs seen with P1 on the receiving side. |
| **QUAKE / EARTH** | practice: all three opponents thrown up (state 6); QUAKE then keeps them in state 7 (crawling) for about 280 frames. Desert match [`m_desert`]: P1 and the other players went to state 7 together 126 frames after a CPU player's QUAKE, twice. |
| **TORNADO / TWISTER** | opponent goes to state 23 (captured) for about 75 frames, then knockdown; in practice and in real matches. |
| **POISON family ("tired")** | actor flag 0x0100 appears on the opponent reached by the blast or ball, without a knockdown: POISON2, POISON3, BLACK BALL, DARK ZONE in pass A, BLACK BALL and DARK ZONE again from closer range [`55w`, `69w`]. That 0x0100 is the "tired" status is inferred. |
| **CPU use in general** | 591 special uses by CPU players across the two real-match passes; every glove id 0..73 was used by a CPU player there at least twice. A CPU player caught in the act is in the last two frames of most `_match` shots. |

## 6. What "OK" rests on, and what is unverified

Observed for every real glove (0..73): menu stores the right type/level; special state entered
with both Triangle and R1 used across the set (one button per glove in pass A, alternating in
B/C); item enters the glove's flight state; PSY cost deducted = table; a visible effect in the
screenshots that matches the FAQ's description in kind; the same glove fired 396 times by
P1 and 591 times by CPU players in real matches; counters zero and no log text throughout.

Not verified, or weaker than it sounds:

- **No reference comparison.** I never ran the original game. Colours, sizes, timings and damage
  values are judged against a text FAQ only. A subtly wrong blend mode or colour would pass.
- **Screenshots are 9 per practice run and about 6 per real match.** An effect that glitches on
  frames in between would be missed. No audio was checked at all.
- **Sampling is by polling**, roughly every 1-2 guest frames; states shorter than that can be
  missing from the sequences.
- **Damage attribution is approximate.** In pass C a hit counts as "near" when the victim was
  within 1500 units of an object created by P1's special at the moment of the HP loss; CPU players
  were firing the same glove at the same time. For arena-wide gloves (EARTH, QUAKE, DEATH) the
  distance is meaningless. Gloves with no "near" hit in pass C and no opponent reaction in pass A:
  1 KNIFE1, 55 BLACK BALL, 68 GHOST, 69 DARK ZONE, 72 GIANT, 73 DEATH. For these: KNIFE1 knocked an opponent down when fired from 4200 units in an extra
  practice run (`01w`); BLACK BALL and DARK ZONE give a status, not a knockdown (section 5);
  GIANT and DEATH have their own runs (section 5); GHOST is only known to hit because it fell on
  P1 himself in practice.
- **Status effects:** "tired" after the POISON family is inferred from actor flag 0x0100 appearing
  on the opponent caught by the blast in pass A (POISON2, POISON3, BLACK BALL, DARK ZONE; POISON1's
  blast did not reach anyone there). The same flag is also set by a stage pickup, so real-match
  flag data proves nothing. STAR FORCE's speed/strength gain was not measured (flag 0x2000 and
  sparkles only). ESCAPE's leap, GUARD's and GUARD HOP's barrier were seen, their use against an
  attacker was not staged.
- **MAGIC timings** (how long the item hangs) were not compared with the FAQ's "2 seconds /
  almost instantly"; the three levels gave 53 / 62 / 30 frames in state 18 with different items
  and targets.
- **METEOR** hides the stage backdrop and turns the sky dark blue while the user rises; on Desert
  the sky was back to normal while the last fireballs were still in the air
  (`<scratch>/gl/MM_desert.png`, scratch only). I assume this is the original
  behaviour; not checked.
- **SUPER BOMB's final blast is drawn over the practice help panel** (`shots/g56_SUPER_BOMB_practice.png`
  and my late-frame re-run). Probably normal additive blending; not judged.
- Only **one character** (the default, Harry) was the human player; CPU characters were whatever
  the game picked. Characters with other PSY maxima or the 2-player King layout were not tried.
- **Stages:** pass A on PRACTICE, passes B/C on FLAT LAND; Moai Land, Iceberg and Desert once each;
  Park and Robots never. Glove effects against stage hazards were not tested.
- **PoyPoy Cup** (gloves bought and tuned legitimately, the Cup's own GLOVE SET UP step) is the
  another investigation's job; nothing here exercises the shop, tune-up or save path.
- Multi-tap / second human player: not tested.
- The 4x internal-resolution path was run for RAINBOW and METEOR only, and judged only by
  counters (see 3.3).
- COMMON (id 74) was fired once in practice only.

## 7. Suspect or broken items

None found. Nothing in this pass needs a code change.

Things that looked odd at first and turned out to be the test, not the game (kept here so nobody
re-investigates them):

- First practice runs of HOP1, SHOUT1, CHASE2, MAGIC3, EARTH, TORNADO, SEEKER3 showed no special:
  the pickup helper had released Cross while P1 was still lifting a heavy object, or had picked up
  the wooden box. Fixed in `sweep.py` (hold Cross through states 1/2); all re-run.
- A few practice runs showed no PSY deduction: the write-trace dump returned only the oldest 4000
  writes and a long pickup had filled it. Fixed by clearing the trace at the trigger; all 74 now
  show the deduction.
- **Shared helper changed under the test.** At 10:27 another work stream rewrote
  `notes/gameplay/scripts/pp.py` and `game.py` (which my scripts imported) into shims over
  `bot/client.py`. Runs already in memory were unaffected. Three extra runs started afterwards
  (DEATH late frames, GIANT walk, CPU DEATH) worked but could not parse the `dirty_ram_stats`
  reply (counter recorded as null). I copied the committed versions of both files into
  `notes/gloves/scripts/` (`git show HEAD:...`), pointed `gl.py` at them and re-ran those three;
  the results quoted here are from the re-runs.
- `match.py` first treated `--stage` as a number of Down presses, and Start as "leave the match"
  (it only pauses a real match); two early runs therefore tested nothing. Results from those are
  not used.
