# The complete save, and how to use it

`06-complete.mcd` is a save of the finished game: class KING, all 74 gloves (70 normal plus
METEOR, DWARF, GIANT, DEATH), $9,667,000, all 14 characters selectable. The game's own save
screen wrote it at the end of the automated play-through described in
[PROGRESS.md](PROGRESS.md); nothing in it was edited.

## For players: it is built in

The same save is compiled into the program. On the start screen, under **INCLUDED WITH THE
GAME**, the entry **Complete game (100%)** has a button **Add to my saves**. One press copies
it into your list as a save of your own and marks it; your other saves are not touched.
Press **PLAY**.

To go back to your own save, mark it in the list (select it and press the button, or click
it) and press PLAY again.

## Seeing that it worked

Keyboard defaults: Start = Enter, Cross (confirm) = K or X, Select = Backspace, D-pad = arrow
keys. A controller works the same.

**PoyPoy Cup:** on the title screen press Start, press Down once ("PoyPoy Cup"), then Cross.
CHARACTER SELECT shows **CLASS KING** and **MONEY 9,667,000**; Up / Down goes through 14
characters. Cross takes you into the lobby, where the Shady Guy (green hood, front left) now
says he has nothing left to give you.

**Exhibition:** Start, Cross on "Exhibition", Cross on OK, choose a character, Cross. GLOVE
SET UP then lists your gloves in the 1P column: 74 lines, BOMB1 to POISON3, RAIL BOMB to
DARK ZONE, then METEOR, DWARF, GIANT, DEATH. Choose one, choose a stage, and in the match
Triangle or R1 while carrying a rock fires it. Pictures of what to expect:
`shots/06-verify-*.png`.

## For developers: using the file itself

- **Start screen:** *Import...* accepts `06-complete.mcd` or any of the checkpoints below
  (and memory-card files from PlayStation emulators in general).
- **Headless tests:** copy it as `card1.mcd` into the instance's private save folder
  (`--memcard-dir DIR`). The regression gate does exactly that.
- **Decoding:** `python3 -m bot.card completion/06-complete.mcd` prints class, money, gloves
  and the checksum.

The file is a standard 128 KB memory-card image with one save, `BASLUS-00486PoyPoy`; the
`.sav` files of the start screen are the same format under another extension. Layout:
[docs/GAME_INTERNALS.md](../docs/GAME_INTERNALS.md), "Save format".

## The checkpoints

The same save at earlier points of the play-through:

| File | State |
|---|---|
| `01-junior-cup.mcd` | Junior Cup won, class SENIOR |
| `02-senior-cup.mcd` | Senior Cup won, class MASTER |
| `03-master-cup.mcd` | Master Cup won |
| `04-king-beaten.mcd` | King beaten, class KING, METEOR |
| `05-all-normal-gloves.mcd` | all 70 normal gloves bought and tuned |
| `06-complete.mcd` | plus DWARF, GIANT, DEATH from the Shady Guy |

`06-complete.mcd` must stay where it is: the build compiles it into the program.

## What was and was not checked

Checked off-screen by the start-screen functional test on every build: *Add to my saves*
creates the save, marks it, and a game started afterwards shows CLASS KING with 74 gloves.
Checked headless during the play-through: both routes above on a fresh start with only this
save. Not checked by a person at a real window.
