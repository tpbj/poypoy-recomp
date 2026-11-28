# Every glove in Poy Poy (USA, SLUS-00486) and how it is obtained

Source: the game's own data and code, then checked by buying / winning them in the running port.
"Read" = from the disassembly of `SLUS_004.86`; "Seen" = happened in a run (which instance is
stated). Prices are stored in thousands; the game prints three more zeros.

## The count

The glove name table (0x8007A0F0, 12 bytes per entry) has **75 names**: ids 0-73 are gloves a
player can own, id 74 is `COMMON`, the name used when no glove is selected (nothing in the game
sets an ownership bit for it). Ownership is 6 rows of 14 bits in the Cup profile
(0x800DCCFC + 6; glove id = row x 14 + bit), so **74 gloves can be owned: 70 normal + 4 secret**.

| ids | Tier | Gloves (family order: BOMB, KNIFE, SEEKER, CRUSH, HOP, THUNDER, CHASE, HUNTER, SHOUT, HURRICANE, HAIL, STAR, MAGIC, POISON) |
|---|---|---|
| 0-13 | level 1 | BOMB1 KNIFE1 SEEKER1 CRUSH1 HOP1 THUNDER1 CHASE1 HUNTER1 SHOUT1 HURRICANE1 HAIL1 STAR1 MAGIC1 POISON1 |
| 14-27 | level 2 | BOMB2 ... POISON2 |
| 28-41 | level 3 | BOMB3 ... POISON3 |
| 42-55 | tune-up tier 1 | RAIL BOMB, KILL KNIFE, HOLY, ACID RAIN, ESCAPE, FINGER RAY, WIND ARROW, GUARD, EARTH, TORNADO, RED SHOCK, STAR FORCE, STEALTH, BLACK BALL |
| 56-69 | tune-up tier 2 | SUPER BOMB, FLASH WALL, HITMAN, CRACKER, GUARD HOP, RAINBOW, WAVE ARROW, FALCON, QUAKE, TWISTER, AURORA, SPEED STAR, GHOST, DARK ZONE |
| 70 | secret | METEOR |
| 71-73 | secret | DWARF, GIANT, DEATH |

Prices (thousands), from the table the lobby loads (0x80170000 + [0x80170040]); Seen equal to what
was charged for every purchase in the run:

| Family | L1 | L2 | L3 | tier 1 | tier 2 |
|---|---|---|---|---|---|
| BOMB | 100 | 210 | 333 | 1300 | 2865 |
| KNIFE | 92 | 200 | 321 | 1100 | 2900 |
| SEEKER | 95 | 250 | 350 | 1500 | 2800 |
| CRUSH | 80 | 180 | 298 | 1250 | 2550 |
| HOP | 88 | 195 | 325 | 1000 | 2500 |
| THUNDER | 75 | 160 | 280 | 1450 | 2450 |
| CHASE | 90 | 200 | 330 | 1250 | 2400 |
| HUNTER | 88 | 200 | 345 | 1400 | 2850 |
| SHOUT | 74 | 160 | 255 | 1500 | 2777 |
| HURRICANE | 89 | 198 | 300 | 1325 | 3000 |
| HAIL | 86 | 206 | 310 | 1200 | 2500 |
| STAR | 98 | 222 | 318 | 1150 | 2875 |
| MAGIC | 97 | 201 | 299 | 1200 | 2400 |
| POISON | 100 | 200 | 300 | 1200 | 2450 |

All 70 normal gloves cost 63,740 (shown $63,740,000); the three bought secrets 17,190 more.

## How each one is obtained

| Gloves | Where | Rule | Evidence |
|---|---|---|---|
| CHASE2 | start | Given by the game when a blank profile first enters the Cup: on CHARACTER SELECT the profile has no glove, in the lobby HARRY owned CHASE2. Other characters probably start with a glove of their own family (not checked) | Seen (first boot, blank card, HARRY) |
| ids 0-41 (levels 1, 2, 3) | **Glove Shop**, open from the start | Any of the 42 can be bought directly at list price; no need to own the lower level first | Read `Shop_UpdateBuyList` 0x80050ABC (cursor 0..41); Seen: all bought |
| ids 42-55 (tier 1) | **Glove Tune-Up Shop** (clerk appears at class SENIOR, i.e. after the Junior Cup is won) | Tune a level-3 glove. Cost = price(tier 1) - price(level 3). **The tuned glove is consumed**: glove N disappears and N+14 appears | Read `TuneUp_Confirm` 0x800510C4 (clears bit N, sets bit N+14); Seen |
| ids 56-69 (tier 2) | Tune-Up Shop | Tune a tier-1 glove the same way (it is consumed too). Tier-2 gloves are not in the tune-up list | Seen |
| | | The tune-up list shows every owned glove below tier 2, so level 1 -> 2 and 2 -> 3 can also be "tuned" for the price difference (Seen on the scratch instance: SHOUT1 -> SHOUT2 for 86) | |
| DWARF, GIANT, DEATH (71-73) | **Shady Guy** (green hood, front left of the lobby; appears at class MASTER, i.e. after the Senior Cup is won) | Pays a flat 5,730 ($5,730,000). He does not let you choose: with probability 1/4 he looks for the first glove you lack counting down from DEATH (73, 72, 71, then 69 ... 0), otherwise counting down from DARK ZONE (69 ... 0, then 73, 72, 71). METEOR is skipped. So he also sells **normal** gloves (overpriced) until you own all 70; after that the next three visits give DEATH, GIANT, DWARF in that order. One sale per lobby visit: he vanishes after the sale and is back when the lobby is entered again. When nothing is left: "Sorry, I don't have anything to give you." | Read `LobbyDlg_Zone3_RandomResult` 0x80051350; Seen (order 73, 72, 71 and the "nothing" message) |
| METEOR (70) | **Beat King** | Win the Master Cup without using a continue: after the trophy screen a one-on-one fight against King starts on his own stage. Beating him sets the METEOR bit and class KING. Beating him again later gives 5,000 extra prize money instead | Read 0x80020D08.. and 0x80020F28; Seen (milestone 4) |

To own everything at once you need, per family: L1, L2 and three L3 from the shop (one stays, one
becomes tier 1, one becomes tier 1 and then tier 2). The total spent is exactly the sum of the
five list prices.

## Where the two guides differ from the game

- The owner's guide ("2 special gloves"): the game has **4** secret gloves (METEOR, DWARF, GIANT,
  DEATH) on top of 70 normal ones.
- Player FAQ: "Shady Guy appears after the first cup": in the code and in the run he appears with
  class MASTER, which is reached by winning the **Senior** Cup. After the Junior Cup only the
  Tune-Up clerk is new.
- FAQ: "after the Master Cup is won he sells Giant, Dwarf, Death, one per Master Cup win": no
  Master Cup win is needed and the limit is one sale per lobby visit (leaving through the exit
  door and coming back is enough). Which glove you get depends on what you already own (above).
- FAQ: "two further tiers from the Tune-Up shop": correct, with the catch that tuning consumes the
  glove.
- FAQ: King fight after a no-continue Master Cup, METEOR and KING class: correct. Losing to King
  still shows the ending and costs nothing but the chance.
- Characters: a blank profile has 8 of the 14 characters selectable; winning any cup clears the
  lock bits (profile word +4, bits 2-15) and all 14 are selectable. (Read 0x8001FC18, 0x8004B3E8;
  Seen: 8 names on a blank card, `shots/00-blank-card-8-characters.png`, 14 on the final card,
  `shots/06-verify-all-14-characters.png`.)

## Money

Round score per player = hits landed + 2 x coins + knock-out order bonus (0, 2, 5, 7 for the last
one standing) + 5 x remaining hearts fraction, times 1 / 2 / 3 for Junior / Senior / Master. Stage
scores are added to the money; winning a cup adds 1,000 / 3,000 / 10,000. (Read 0x8001C1E4..,
0x8001D760.., table 0x80078D04; totals Seen.)
