"""Every RAM address the bot reads or writes, in one place.

Status words: OBSERVED = the bot changed something / watched it change in the
running game and the value followed; READ = taken from the disassembly of
SLUS_004.86 and consistent with what the bot sees.  bot/README.md has the table
with the evidence for each one.
"""
# --- scene machine (system struct g = 0x800CE2AC) -----------------------------
SCENE = 0x800CE62C        # s32 scene id (see SCENES)
SCENE_DONE = 0x800CE630   # s32 scene finished flag
STEP = 0x800CE634         # s32 step inside the scene
SUBSTEP = 0x800CE63C      # s32 sub-step / dialog step
STEP_FLAG = 0x800CE640    # s32
TICK = 0x800CE624         # u32 global frame counter of the game loop
PAD_HELD = 0x800CE530     # u32 decoded pad 1 held (active-high)
PAD_PRESSED = 0x800CE53C  # u32 decoded pad 1 newly pressed

SCENES = {0: "boot", 1: "title", 2: "options", 3: "setup", 4: "pass", 5: "match",
          6: "demo", 7: "lobby", 8: "studio", 9: "cup_prematch", 10: "continue",
          11: "cup_vs", 12: "cup_result", 13: "king_end", 14: "ending", 15: "still",
          16: "scene16"}

# --- match / world struct W = 0x800DB090 --------------------------------------
W = 0x800DB090
PLAYER_COUNT = W + 0x39       # u8
MATCH_PHASE = W + 0x3C        # u16 0 intro / between rounds, 1 play (players accept input), 2 round over
TIME_LEFT = W + 0x48          # s32 ticks (30 per second)
STAGE = W + 0x50              # s32 arena id (see ARENAS)
STAGE_FLAGS = W + 0x54
OBJ = 0x800DB164              # object records, 0x80 bytes: 0..3 players, 4..51 items/hazards
OBJ_SIZE = 0x80
N_PLAYERS = 4
N_ITEMS = 48
STAT = 0x800DCB64             # per-player stats, 0x18 bytes
STAT_SIZE = 0x18
WEIGHT = 0x800DCBB4           # s16 pair per object index: weight, aux
CTL = 0x800DCC84              # CPU controller records, 0x14 bytes
BTN_ROWS = W                  # seven rows of 4 u16 button masks, 8 bytes apart
CUP_ID = W + 0x1C4C           # u8 0 Junior 1 Senior 2 Master (address 0x800DCCDC)
CUP_STAGE = W + 0x1C4D        # u8 cup stage counter 0..5, 6 = King fight
CUP_ROULETTE = W + 0x1C4E
ROUND_SCORE = W + 0x1C60      # u16[4]
WINNER = W + 0x1CD5           # u8 winner of the match (0 = player 1)
MODE = CUP_ID                 # the same byte (0x800DCCDC): 0xFF outside the Cup (read, not checked)

# --- Cup profile (what the save file stores) -----------------------------------
PROFILE = 0x800DCCFC          # 0x18 bytes
P_MONEY = PROFILE + 0x00      # u32, in thousands of dollars
P_CLASS = PROFILE + 0x04      # u32, low 2 bits: 0 Junior 1 Senior 2 Master 3 King
P_GLOVES = PROFILE + 0x06     # u16[6], 14 bits each; glove id = row*14 + bit
P_OWNED = PROFILE + 0x14      # u8 owned-glove count (recounted by the game)

# --- lobby ---------------------------------------------------------------------
LOBBY_PLAYER = OBJ            # +0x18 x, +0x20 z, +0x66 room, +0x74 zone
DLG_CURSOR = W + 0x1CE4       # u8 dialog choice cursor
DLG_COUNT = W + 0x1CE3
DLG_MSG = 0x800DCD71          # u8 current lobby message id

GLOVE_NAMES = 0x8007A0F0      # 75 names, 12 bytes each (ROM)

# Arena ids (W+0x50), observed on Exhibition STAGE SELECT and in the Cup roulette.
ARENAS = {0: "Practice", 1: "Flat Land", 2: "Moai Land", 3: "Park", 4: "Robots", 5: "Desert",
          6: "Iceberg", 7: "King's stage"}
