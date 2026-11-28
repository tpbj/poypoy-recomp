# Slice 3 (0x80040000..0x80058323) — game function names: report

> **Research notes.** Written while the port was being brought up and tested; kept
> because later bot / NPC work and a readable-source effort will need them. Function names are
> the names in `symbols.toml` and are informed guesses unless a line says *observed* or
> *confirmed*. One-off scripts and screenshots these notes mention were not kept in the public
> tree. The organised summary is [GAME_INTERNALS.md](../GAME_INTERNALS.md).

Static analysis of `disc/SLUS_004.86` only. Nothing was built, recompiled or run; nothing outside
`notes/symbols-game/slice3/` was written; nothing was committed. Every proposed entry is `status = "guessed"`.

## 1. Counts

| | count |
|---|---|
| Analyzer function starts in the slice | 293 |
| Already named in `symbols.toml` | 0 |
| Proposed entries (`proposed_symbols.toml`) | **293** (all `guessed`, `emit = false`) |
| — real functions | 280 |
| — analyzer false starts, named `…_part_ADDR`, note begins "NOT a real function" | 13 |
| — real functions with no caller and no table reference, suffixed `_Unused` | 5 (0x80046640, 0x80049150, 0x800519E0, 0x80051A40, 0x800552B0) |

`scripts/build.py` checks: unique pcs, unique names, C identifiers, no clash with names already in
`symbols.toml`, every pc an analyzer start inside the slice and not yet named, all 293 covered, TOML parses.
Not checked: name clashes with the two sibling slices' proposals (their files did not exist when I finished).

How deeply each function was read:

- Read instruction by instruction: the HUD group (0x80053B34..0x800552AC), the small table targets
  (item inits, pickup effects, save-terminal stubs, dispatchers), pool/effect dispatch, the 13 false starts.
- Named from a generated digest (call sequence with constant arguments, globals read/written, struct offsets
  touched, strings, table membership, callers) plus spot reads: most of the rest, about 200 functions.
  Their notes list the evidence actually used.

## 2. What is in the slice

| Range | Subsystem | Prefixes |
|---|---|---|
| 0x80040004–0x80042170 | Glove special attacks: per-glove launch/update handlers (tables 0x800791DC / 0x80079224), indexes 1, 4, 11, 12 (part), 14–17 | `GloveFxNN_` |
| 0x80042170–0x80043EB8 | Item-type handlers: bombs (types 3, 4), explosion state 6, breakable container (type 5), pickups (type 7) and their effects | `ItemTypeNN_`, `Item_`, `Explosion_`, `Pickup_`, `PickupEffect_` |
| 0x80043EB8–0x80045508 | Sprite effects on node list 3: spawners and per-type updaters (table 0x800792F4) | `Effect_`, `Effects_` |
| 0x80045508–0x80049150 | 2D drawing helpers, results-screen pieces, setup/glove screen pieces, text labels | `Gfx_`, `Menu_`, `Results_`, `Glove_` |
| 0x800491E4–0x8004B9FC | Scene 3: pre-match setup (player set up, player entry, stats, glove set up, stage select, button-mask fill) | `Setup_` |
| 0x8004BA24–0x8004C52C | Memory card: load sequence + error dialog; save-terminal state machine (table 0x8007944C) | `MemCard_`, `SaveTerm_` |
| 0x8004C53C–0x8004D7BC | Scene 8: studio intro; shared studio scene helpers; Cup opponent selection | `StudioIntro_`, `Studio_`, `Cup_` |
| 0x8004D994–0x8004E6D8 | Scene 9 (Cup pre-match: stage roulette, glove set up) and scene 11 (VS screen) | `CupPrematch_`, `CupVs_` |
| 0x8004E8B4–0x80053204 | Scene 7: Cup lobby steps, NPC dialogs (glove shop, tune-up, save terminal, zone 3, usher), dialog/message helpers, player walking and zone checks | `Lobby_`, `LobbyDlg_`, `LobbyMsg_`, `Shop_`, `TuneUp_`, `SaveTerm_` |
| 0x80053430–0x80053A8C | Stage floor mesh, light falloff helper | `Stage_` |
| **0x80053B34–0x800552AC** | **Match HUD** | `Hud_` |
| 0x800552B0–0x80055CAC | Per-frame match world drawing: stage + sky, shadows; item reset | `Match_` |
| 0x80055D50–0x80056120 | Menu background particles, framebuffer clear queue | `MenuBg_`, `Gfx_` |
| 0x800561E4–0x80058130 | More item types (6, 10–13, 15, 23–31), stage objects (types 34, 36, 38) | `ItemTypeNN_`, `StageObjNN_` |

Table memberships come from the image words at 0x80078E18..0x80079480 (same data as
`indirect-calls.md`); the index in each name is the table index, which is certain.

## 3. HUD findings (for the throw-charge indicator)

Call chain, all Read: `main` (0x80011BD0, only when the u16 at `g+4` is non-zero) → **`Hud_Draw` 0x80053B34**.
`main` calls `Match_DrawStageAndSky` (0x80055368) and `Match_DrawShadows` (0x80055AC8) just before it under the same flag.

| pc | name | What it draws | Key facts |
|---|---|---|---|
| 0x80053B34 | `Hud_Draw` | Bottom panel background: two textured strips, x 0..0x200, y 0xC6..0xDE and 0xDE..0xF0 (0xB0..0xC8 / 0xC8..0xF0 plus two sprite lists 0x8007963C / 0x8007966C when byte 0x800DCCDC == 0xFF). Then loops players. | **When 0x800DCCDC == 0xFF it returns right after the strips and sprite lists (jump at 0x80053D44 to the epilogue): no player panels, no PSY bars, no timer.** That matches the practice arena having no timer; that 0xFF means practice is my inference. Otherwise: loop count = `W+0x39`, or 2 when the s8 at 0x800DCB91 (player 1's character id) is 0x0E; blink phase passed to the gauge = triangle wave of the frame counter 0x800CE624; ends with `Hud_DrawTimer(W)`. |
| 0x80053EF4 | `Hud_DrawPlayerPanel(prim, player)` → next prim | Panel frame (three 24-px-high pieces at y 0xCA..0xE2), character portrait (40 px wide, tpage (1,0,0x3C0,0x100), clut 0x1F0 + character id), **heart** (40 x 18 px at y 0xCD, clut 0xF6; filled part = 18*S[6]/S[2] and 18*S[4]/S[2], the difference drawn dimmed), an "out" overlay when S[4] == 0, and a tag sprite (64 x 16, texture row 0x20 + player*16) above every panel; it blinks (frame bit 0x10) for the player whose number+1 equals the s16 at 0x800CE65C. | Panel x = 0x10 + player*0x180/(count-1) (0x190 for the special 2-panel layout). **It also changes game state**: steps S[6] toward S[4], runs the S[0x12]/S[0x13] flash state and, in state 4, adds 1 to S[4] per frame (the heal pickup works through the HUD). |
| 0x80054B00 | `Hud_DrawPsyGauge(prim, player, blink)` → next prim | One flat bar (POLY_F4), x = 0x18 + player*0x180/(count-1), y 0xE2..0xE4, width = 80*S[0x0E]/S[0x0C]. | Colour: one channel = blink value; which channel depends on `func_8002C24C(S)` (PSY ≥ cost of the equipped glove). Before drawing it sets S[0x0E] = S[0x0C] when S[0x0E] > S[0x0C], S[0x0E] < 0, or 0x800DCCDC == 0xFF (0x80054B64..0x80054B94). |
| 0x80054CEC | `Hud_DrawTimer(W)` | Seconds = (W+0x48 + 29)/30; minutes and two-digit seconds through `Hud_DrawDigits` at x 0x20 and 0x48, y 0x0E; frame/colon pieces at x 0x08..0x60, y 0x0E..0x1E; a label sprite at (0x0C,0x1B). | Clut 0xF9 normally; blinks with 0xFA under 30 s (bit 3 of W+0x48) and under 10 s (bit 1). |
| 0x8005511C | `Hud_DrawDigits` | 16x16 digit sprites right to left, texture row from (9 - digit). | Stack arguments (y, count, clut) inferred from use. |

`S` = stats record 0x800DCB64 + player*0x18 (layout in DATA.md §2). The "hearts" on screen are one heart
sprite per player that drains, not a row of hearts — that is my reading of the quad maths, not a screenshot comparison.

Where a charge indicator could attach (assessment, not tested):

- Same primitive convention as the PSY bar: take the prim pointer from 0x800CE6CC, build a POLY_F4
  (`SetPolyF4`, `SetSemiTrans(p,0)`), `AddPrim([0x8010E9CC + [0x800CE644]*0x14], p)`, store the advanced pointer back.
- `Hud_DrawPsyGauge` is the closest template: it already receives the player number and computes the panel x.
  A second bar at y 0xE5..0xE7 (free space under the PSY bar; the strip runs to 0xF0) with
  width = 80 * clamp(chr+0x50, 0, 24)/24 while `chr+0x42 == 4` would use the data from `input-and-throw.md` §4.
- A function-entry hook on `Hud_DrawPsyGauge` or a call appended to the player loop in `Hud_Draw` are the two
  natural insertion points. The loop keeps the running prim pointer in `$s0` and writes 0x800CE6CC only after
  the loop (0x80053EC4), so code inserted inside the loop must chain through the returned pointer rather than 0x800CE6CC.
- In the 0x800DCCDC == 0xFF mode (practice, inferred) the player loop does not run, so an indicator attached to
  `Hud_DrawPsyGauge` or the loop would not appear there; it would need its own call from `Hud_Draw` or `main`.
- Budget: I did not find the size of the primitive buffer or any overflow check in these functions.

## 4. Other findings worth knowing

- Glove type = player state: `stats+0x16` holds the state number (0x19..0x2A) that the glove special sets, and
  table 0x80078CF0 maps the 14 base gloves to it (DATA.md §2). So `PlayerState_25..42` and
  `GloveFx00..17` can be labelled by glove: SHOUT 25, STAR 26, CHASE 27, BOMB 28, POISON 29, CRUSH 30, HOP 31,
  THUNDER 32, HUNTER 33, HURRICANE 34, KNIFE 35, MAGIC 36, HAIL 37, SEEKER 38. Derived from tables only.
- Items: 48 slots at 0x800DB364; type in `chr+0x0C`; three dispatch tables (init / update / glove projectile)
  and a common explosion state 6 (DATA.md §3).
- `Setup_Step07_FillButtonMasks` (0x8004B0A4, the routine the gameplay report saw writing the button rows) is
  step 7 of the scene-3 table and is also called directly at the end of the Cup pre-match glove step.
- Save file: 0x200 bytes, key layouts (0x800DAFE4, 0x25 words) + Cup profile (0x800DCCFC, 6 words) + checksum byte.

## 5. Least certain names

- **Glove names inside `GloveFx01_Star_*`, `GloveFx04_Poison_*`, `GloveFx11_Magic_*`, `GloveFx12_Hail_*`**:
  the index is certain, the glove name rests on the two-table derivation above. `GloveFx14..17` have no name.
- `GloveFx*` helper suffixes (`LaunchLevelA/B`, `UpdatePhase3`, `UpdateHoming`, `UpdateChase`, `UpdateSpiral`):
  from call patterns only.
- **All `Setup_StepNN_*` suffixes**, especially steps 3, 4, 8, 9, 10 (memory-card character path) and which
  button leads where in step 1.
- `StudioIntro_*` / `Studio_*`: "studio" is taken from STATUS.md's description of the Cup flow; scene 8 could be a
  different cutscene that uses the same presenter set. `CupVs_*` likewise (it shows portraits and name plates
  after picking opponents; I did not confirm it is a "VS" card).
- `LobbyDlg_Zone1_TuneUp` (STATUS.md could not open that counter), `LobbyDlg_Zone3` and
  `LobbyDlg_Zone3_RandomResult` (purpose unknown), `Shop_*` vs `TuneUp_*` split (assigned by which dialog calls them).
- `Results_Draw*` (0x80046A18, 0x80046FD0, 0x800471FC, 0x80047498): named after their callers in slice 1
  (Match phase-2 handlers); I did not read those callers.
- `Menu_DrawPortrait`, `Menu_DrawNamePlate`, `Menu_DrawStripSprite3C5E`, `Menu_DrawFixedSpriteB/C`,
  `Menu_DrawBlinkIcon`: what the textures show is unknown.
- `ItemTypeNN_*` for types 6, 10–13, 15, 23–31 and `StageObj34/36/38_*`: behaviour summarised, identity
  (which rock, animal or hazard) unknown. `ItemType03/04` = bombs and `ItemType05` = breakable container are inferences.
- `PickupEffect_Status100/200`, `PickupEffect_AddCounter`: effect of the flag / counter unknown.
- `Stage_BuildFloorMesh`, `Stage_DrawFloorMesh`, `Stage_CalcFalloff`, `Match_DrawSkyLayers`, `Match_DrawSkySprite`.
- `Effect_*TypeN`: numbered by node type; what each looks like is unknown.
- The 5 `_Unused` functions: "unused" means no direct caller and no pointer in the image; a computed call is not excluded.

## 6. Not done

- No runtime check of any name. The HUD geometry was not compared with a screenshot.
- About 200 functions were named from the digest and spot reads rather than a full read (see §1).
- Mapping of the 32 special gloves (ids 42..73) to effect indexes 14..17 and to anything else.
- Internals of the big drawers (`Setup_DrawPlayerEntry` 3332 bytes, `Results_DrawPanel`, `Menu_DrawStageCard`).
- Sprite record field meanings, window rectangle table contents, the lobby data-file format beyond the pointers used.
- The 13 false starts point at analyzer splits of four real functions (0x8003FF44, 0x80040F20, 0x80041F54,
  0x800428D4/0x80042EE8). I did not check how the recompiler treats those splits.
- Functions outside the slice that these depend on (pool, object, collision, text) were read only as far as
  needed; I refer to them as `func_XXXXXXXX` and did not propose names for them.
