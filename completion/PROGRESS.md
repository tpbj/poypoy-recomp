# Poy Poy completion run: progress log

Headless, no human present. Game instance: `build-release/PoyPoy_Recompiled --no-launcher --headless`
on debug port 4370, private memory card `cup-work/saves/card1.mcd` (blank at
first boot). Driven only by `bot/` through the debug server. Mods off (`tools/mods.py`: charge bar
off, layout stock) for the whole run.

Assistance levels used in this file:

- **A** pad input only.
- **A+state** pad input only, but a lost cup stage was replayed from a framework savestate taken
  at the first tick of that stage, instead of spending one of the game's 3 continues.
- **B** pad input plus RAM pokes to in-match state (my hearts written back to maximum, opponents'
  hearts drained down to 1; the last heart is always removed by a real hit, so the game's own
  knock-out, ranking, results and cup code run).
- **C** money poked. Stated with the exact amount where used.

Nothing else was written to RAM on this instance: no glove masks, class bits, scene numbers or card
bytes. A second scratch instance (`build-cup2/`, port 4371, its own card under
`cup-work/saves2/`) was used to rehearse menus and the end-game with poked class and money; nothing
from that profile is in `completion/`. The same build copy, started fresh with only a copy of the
final card, made the verification screenshots (milestone 9).

Frames are guest frames (VBlanks since boot) of instance 4370. Arena ids: 1 Flat Land, 2 Moai Land,
3 Park, 4 Robots, 5 Desert, 6 Iceberg, 7 King's stage (read off Exhibition STAGE SELECT).

## Milestones

| # | Milestone | Frame | Level | Card | Screenshot |
|---|---|---|---|---|---|
| 0 | First boot with a blank card -> title -> MODE SELECT -> PoyPoy Cup -> CHARACTER SELECT (HARRY, class JUNIOR, money 100,000; 8 characters selectable) -> lobby -> usher -> Junior Cup | 15,237 - 37,999 | A | - | `shots/00-blank-card-8-characters.png` (taken afterwards on a separate blank-card boot) |
| 1 | **Junior Cup won** (6 stages x 3 rounds). "CONGRATULATIONS! YOU'RE THE POY POY CHAMPION!", prize 1,000 (shown as $1,000,000), class JUNIOR -> SENIOR, money 1,348 | 231,199 | A+state (details below) | `01-junior-cup.mcd` (saved at frame 256,594) | `shots/01-junior-cup-champion.png`, `-last-round.png`, `-lobby.png` |

| 2 | **Senior Cup won**. Prize 3,000, class SENIOR -> MASTER, money 4,824. The tune-up clerk and the Shady Guy are now in the lobby | 402,694 | 3 stages A / A+state, 3 stages B (details below) | `02-senior-cup.mcd` (saved at frame 417,876) | `shots/02-senior-cup-champion.png`, `-lobby.png` |
| 2a | Glove Shop: bought SHOUT3 for 255. Glove Tune-Up Shop (first use): SHOUT3 -> EARTH for 1,245; SHOUT3 is consumed by the tune-up. Money 3,324 | 420,193 | A | - | - |

| 3 | **Master Cup won without a continue** (first time). Prize 10,000, money 14,191. Class stays MASTER (the Master Cup does not raise it) | 507,432 | 2 stages A, 4 stages B (details below) | `03-master-cup.mcd` (saved at frame 532,740) | `shots/03-master-cup-champion.png`, `-lobby.png` |
| 3a | **King fight reached** (secret one-on-one, arena 7, cup stage counter 6) and **lost** at level A: 1P 0 hearts, King 158 of 222 | 510,693 | A | - | `shots/03-king-fight-lost.png` |
| 3b | **Ending / credits** play after the King fight even though it was lost: film-strip staff roll (about 3,200 frames), then "WE LOVE POY POY !! THANK YOU ! (C)1997 KONAMI ALL RIGHTS RESERVED", then back to the lobby | 511,093 - 514,400 | A | - | `shots/03-ending-film.png`, `03-ending-thank-you.png` |

| 4 | **Master Cup won again without a continue** (all six stages level B this time: 1st try each), **King beaten** on King's stage: 1P 150 hearts, King 0. **METEOR glove awarded, class MASTER -> KING**, ending plays again. Money 25,058 | 532,810 - 577,558 | Cup stages B (4,9xx heart pokes). King: 2 losses at level A (King left with 123 and 120 hearts), then won at **B** on the 3rd try from the savestate taken at the start of the fight | `04-king-beaten.mcd` (saved at frame 577,996) | `shots/04-king-beaten-round-end.png`, `-you-win.png`, `04-ending-after-king.png` |

| 5 | **Four more Master Cups for prize money**, each without a continue, each followed by the King fight and the ending. Per cup: 10,000 prize + 5,000 for beating King again + stage scores, about 15,900. Money 25,058 -> 40,934 -> 56,804 -> 72,743 -> 88,697. Saved at the terminal after every cup | 577,998 - 763,830 | Cup stages **B**, first try every time (about 6,400 heart pokes per cup). King each time: 2 losses at level A, then won at **B** from the savestate | (overwritten each time; not kept) | - |
| 6 | **All 70 normal gloves bought**: 68 Glove Shop purchases (16,671) and 41 tune-ups (45,169), in three shop / tune-up rounds because a tune-up consumes the glove. Money 26,857. No refusal, every price equal to the table | 763,900 - 832,720 | A | `05-all-normal-gloves.mcd` (saved at frame 833,339) | `shots/05-all-normal-gloves-lobby.png` |
| 7 | **Secret gloves from the Shady Guy**, one per lobby visit (exit door -> MODE SELECT -> back in): DEATH (frame 834,038), GIANT (835,000), DWARF (835,966), 5,730 each. 4th visit: "Sorry, I don't have anything to give you." Money 9,667 | 834,038 - 836,940 | A | - | `shots/06-shady-offer.png`, `06-shady-nothing-left.png`, `06-shady-visit-1..4.png` |
| 8 | **Final save: class KING, 74 gloves, money 9,667 ($9,667,000)**. "Data saved successfully." Saved a second time at frame 860,871 for the screenshot: the card file is byte-identical | 838,781 | A | **`06-complete.mcd`** (sha256 `6f32186a...36c04d`) | `shots/06-save-done.png`, `06-complete-lobby.png` |
| 9 | **Fresh-boot check of `06-complete.mcd`** on a second instance with only that card: see "Verification" below | (other instance) | A | - | `shots/06-verify-*.png` |

### 1. Junior Cup, stage by stage

The player is HARRY with the glove he starts with (CHASE2). Stage = 3 rounds; the stage is won when
player 1 has the highest score of the four.

| Cup stage | Arena id | How it was won | Final scores (1P, 2P, 3P, 4P) |
|---|---|---|---|
| 1 | 2 | Lost the first try (the bot was still being written: rounds 1-2 were partly unattended), game **continue** (REMATCH, credits 3 -> 2), then won. Level A. | 45, 21, 17, 17 |
| 2 | 4 | Lost twice with game continues (one of them while the driver script was stopped), then lost once and won on the 3rd try from the stage savestate. Level A+state. | 41, 37, 20, 21 |
| 3 | 6 | Won on the first try. Level A. | 36, 10, 19, 34 |
| 4 | 3 | Won on the 2nd try (1 savestate reload). Level A+state. | 37, 19, 31, 19 |
| 5 | 1 | Won on the 3rd try (2 reloads). Level A+state. | 44, 16, 30, 24 |
| 6 | 5 | Won on the 2nd try (1 reload). Level A+state. | not captured (score words already reused by the prize screen); 2P 43, 3P 11, 4P 17 |

So, honestly: at level A the bot wins a Junior Cup stage about one time in two or three. Two stages
(1 after a game continue, 3 outright) were won with no savestate at all; the cup as a whole needed
3 game continues early on and 6 savestate reloads. No RAM was poked.

### 2. Senior Cup, stage by stage

Same character and glove (CHASE2). Rule used: up to 3 tries at level A per stage (savestate
reload after a loss), then the 4th try at level B. Senior scores are doubled by the game.

| Cup stage | Arena id | Result | Lost tries (1P, 2P, 3P, 4P) | Winning scores |
|---|---|---|---|---|
| 1 | 3 | won on the 1st try, level A | - | 62, 58, 48, 52 |
| 2 | 5 | 3 losses at A, won at **B** (1,107 heart pokes) | last: 72, 36, 38, 78 | 90, 6, 24, 60 |
| 3 | 6 | won on the 2nd try, level A+state | 52, 86, 54, 14 | 76, 30, 48, 40 |
| 4 | 2 | 3 losses at A, won at **B** (1,228 pokes) | last: 18, 46, 74, 62 | 82, 14, 36, 30 |
| 5 | 4 | won on the 1st try, level A | - | 82, 62, 12, 62 |
| 6 | 1 | 3 losses at A, won at **B** (1,246 pokes) | last: 36, 90, 64, 54 | not captured; 2P 54, 3P 20, 4P 14 |

No game continue was used. Level A on its own would not have won this cup in the time spent.

### 3. Master Cup (first win), stage by stage

Glove: EARTH (bought and tuned at milestone 2a). Rule: one try at level A per stage, then level B
from the stage savestate. No game continue (a continue would cancel the King fight). Master scores
are tripled by the game.

| Cup stage | Arena | Result | Lost try | Winning scores |
|---|---|---|---|---|
| 1 | 6 Iceberg | lost at A, won at **B** (1,131 pokes) | 90, 129, 39, 96 | 141, 60, 15, 54 |
| 2 | 1 Flat Land | **won on the 1st try, level A** | - | 171, 78, 132, 24 |
| 3 | 5 Desert | **won on the 1st try, level A** | - | 117, 102, 66, 87 |
| 4 | 4 Robots | lost at A, won at **B** (1,107 pokes) | 84, 72, 69, 117 | 141, 27, 30, 45 |
| 5 | 3 Park | lost at A, won at **B** (1,090 pokes) | 69, 51, 87, 150 | 144, 39, 18, 69 |
| 6 | 2 Moai Land | lost at A, won at **B** (1,433 pokes) | 75, 78, 45, 138 | not captured; 2P 42, 3P 12, 4P 54 |
| King | 7 | lost at level A (single round). The driver had no retry for this fight: a loss there does not show the continue screen, the ending plays and the lobby returns. Fixed in `bot/cup.py` for the next run. | 1P 0, King 158/222 hearts | - |

## Verification of the final card (milestone 9)

A copy of `06-complete.mcd` was placed as `card1.mcd` in an empty folder and a fresh instance
(`build-cup2/`, same binary, port 4371) was booted with it twice. Pad input only, nothing poked,
nothing saved; the card file was compared afterwards and is unchanged.

| Check | Result | Screenshot |
|---|---|---|
| PoyPoy Cup -> CHARACTER SELECT straight after boot (no button pressed to load) | CLASS KING, MONEY 9,667,000; RAM profile 74 gloves | `06-verify-cup-character-select.png` |
| SELECT on that screen (re-reads the card) | same values | `06-verify-cup-character-select-after-select.png` |
| Up / Down through the characters | 14 different characters (HARRY, JOEY, LEE, KOOL, STEEL, ARNOLD, WIZE, KAGE, POISON, NAOMI, CINDY, MIA, BUBBA, MIKE), all KING / 9,667,000 | `06-verify-all-14-characters.png` |
| Lobby | Shop clerk, Tune-Up clerk and Shady Guy present | `06-verify-lobby.png` |
| Exhibition -> PLAYER SET UP -> PLAYER ENTRY -> GLOVE SET UP, with SELECT pressed on PLAYER SET UP | 1P list has 74 entries (cursor 0..73): BOMB1 ... POISON3, RAIL BOMB ... BLACK BALL, SUPER BOMB ... DARK ZONE, METEOR, DWARF, GIANT, DEATH | `06-verify-exhibition-glove-list-all-74.png` (6 pages side by side), `06-verify-glove-set-up-page-*.png`, `06-verify-exhibition-player-set-up.png`, `-player-entry.png` |
| Same without pressing SELECT (first boot) | the same list: the card is read at boot | `06-verify-exhibition-glove-list-no-select.png` |

## Totals

- Money: started with 100, earned 90,097 by play, spent 80,530 (shop 16,926, tune-ups 46,414,
  Shady Guy 17,190), 9,667 left. **Level C was not used: no money was poked.**
- Cups won: Junior 1, Senior 1, Master 6 (all six without a continue). King fought 6 times:
  lost the first (level A, no retry), then beaten 5 times.
- Level A (pad only, including savestate retries): the whole Junior Cup; Senior stages 1, 3, 5;
  Master stages 2 and 3 of the first Master Cup; every menu, shop, tune-up, Shady Guy and save.
  Stage tries at level A: Junior 6 wins in about 15 tries, Senior 3 wins in 12, Master 2 wins in 6,
  King 0 wins in 11.
- Level B (hearts poked): 3 Senior stages, 4 stages of the first Master Cup, all stages of the five
  later Master Cups, and every King win. So **King has not been beaten at level A**.
- Game continues used: 3, all in the first two Junior stages. None in any Master Cup.
- Savestates: used for stage retries as listed, and the King wins came from a restored state.
- Instance 4370 ran one session from frame 0 to about 861,000 (about 4 hours of game time) without
  restart. At frames 838,800 and 872,000 the runtime reported `dispatch_stats` miss_total 0 and
  `unknown_dispatch_log` total 0. The run log has no error line.

Odd things seen: none that is a port fault. No exit, hang, wrong screen, missing BIOS service or
unknown dispatch in the whole run, so nothing had to be fixed in the runtime.
