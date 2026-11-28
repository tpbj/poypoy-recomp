/* Poy Poy side of the start screen.
 *
 * The framework (recomp-ui, "simple home") draws the start screen and does
 * every file operation. This file only supplies what is specific to Poy Poy:
 *
 *   - how to read a Poy Poy save file (class, money, gloves) for the
 *     one-line description shown beside each save;
 *   - the built-in, read-only "Complete game (100%)" save;
 *   - what each button does in the game (Controls page);
 *   - the rows of the Settings page that belong to this game;
 *   - the wording of the "game data" messages;
 *   - the default keyboard layout (config/keybinds.ini), written beside the
 *     program on the first start so that every build and package begins with
 *     the same keys.
 *
 * The complete save (completion/06-complete.mcd) and the keyboard layout
 * (config/keybinds.ini) are turned into C arrays at build time by
 * launcher/bin2c.cmake; see CMakeLists.txt, poypoy_embed().
 *
 * The framework calls psx_game_launcher_setup() once, before the start screen
 * opens. It is wired up through LAUNCHER_SETUP_SOURCES in CMakeLists.txt.
 *
 * Save file layout (details: docs/GAME_INTERNALS.md, "Save format"): a save is
 * a 128 KB PlayStation memory-card image. Directory frame i (1..15) is at
 * i*128; state 0x51 marks the first block of a file, whose name is at +0x0A
 * and whose data is block i at i*8192. Poy Poy's file is
 * "BASLUS-00486PoyPoy", one block. */

#include "recomp_launcher.h"

#include <stdio.h>
#include <string.h>

/* ---- Save file layout ---------------------------------------------------- */
#define CARD_SIZE          131072u  /* a whole memory-card image */
#define CARD_FRAME_SIZE    128u     /* one directory frame */
#define CARD_BLOCK_SIZE    8192u    /* one data block */
#define CARD_DIR_ENTRIES   15u
#define CARD_ENTRY_FIRST   0x51u    /* directory state: first block of a file */
#define CARD_ENTRY_NAME    0x0Au    /* offset of the file name in a frame */
#define SAVE_NAME          "BASLUS-00486PoyPoy"

#define SAVE_CHECKSUM_OFF  0x1FFu   /* low byte of the sum of bytes 0..0x1FE */
#define SAVE_PROFILE_OFF   0x194u   /* the PoyPoy Cup profile, 0x18 bytes: */
#define PROFILE_MONEY      0u       /*   u32 money, in thousands of dollars */
#define PROFILE_CLASS      4u       /*   u32, low 2 bits = class */
#define PROFILE_GLOVES     6u       /*   six u16 masks, 14 gloves each */
#define GLOVE_ROWS         6u
#define GLOVES_PER_ROW     14u
#define GLOVES_TOTAL       74

static unsigned rd16(const unsigned char* p) { return (unsigned)p[0] | ((unsigned)p[1] << 8); }
static unsigned long rd32(const unsigned char* p) {
    return (unsigned long)p[0] | ((unsigned long)p[1] << 8) | ((unsigned long)p[2] << 16) |
           ((unsigned long)p[3] << 24);
}

/* "9667000" -> "9,667,000" */
static void group_thousands(unsigned long long v, char* out, size_t cap) {
    char digits[32], tmp[48];
    int n = snprintf(digits, sizeof digits, "%llu", v), o = 0, i;
    for (i = 0; i < n && o < (int)sizeof tmp - 2; ++i) {
        if (i && (n - i) % 3 == 0) tmp[o++] = ',';
        tmp[o++] = digits[i];
    }
    tmp[o] = 0;
    snprintf(out, cap, "%s", tmp);
}

/* Describe the Poy Poy save inside a memory-card image in one line.
 * Returns 1 and fills `out` when the image holds a Poy Poy save (intact or
 * damaged), 0 when it holds none. */
static int poypoy_describe_card(const unsigned char* card, size_t size, char* out, size_t cap) {
    static const char* const kClass[4] = {"JUNIOR", "SENIOR", "MASTER", "KING"};
    unsigned i;
    if (!card || size != CARD_SIZE || card[0] != 'M' || card[1] != 'C') return 0;
    for (i = 1; i <= CARD_DIR_ENTRIES; ++i) {
        const unsigned char* e = card + i * CARD_FRAME_SIZE;
        const unsigned char* data;
        const unsigned char* prof;
        unsigned sum = 0, gloves = 0, r, b, k;
        char money[48];
        if (e[0] != CARD_ENTRY_FIRST ||
            memcmp(e + CARD_ENTRY_NAME, SAVE_NAME, sizeof(SAVE_NAME) - 1) != 0)
            continue;
        data = card + i * CARD_BLOCK_SIZE;
        if (data[0] != 'S' || data[1] != 'C') { snprintf(out, cap, "Poy Poy save (damaged)"); return 1; }
        for (k = 0; k < SAVE_CHECKSUM_OFF; ++k) sum += data[k];
        if ((sum & 0xFF) != data[SAVE_CHECKSUM_OFF]) {
            snprintf(out, cap, "Poy Poy save (damaged: the game will refuse to load it)");
            return 1;
        }
        prof = data + SAVE_PROFILE_OFF;
        for (r = 0; r < GLOVE_ROWS; ++r) {
            const unsigned mask = rd16(prof + PROFILE_GLOVES + r * 2);
            for (b = 0; b < GLOVES_PER_ROW; ++b) gloves += (mask >> b) & 1u;
        }
        group_thousands((unsigned long long)rd32(prof + PROFILE_MONEY) * 1000ull, money, sizeof money);
        snprintf(out, cap, "Class %s  -  $%s  -  %u of %d gloves",
                 kClass[rd32(prof + PROFILE_CLASS) & 3u], money, gloves, GLOVES_TOTAL);
        return 1;
    }
    return 0;
}

/* ---- Files compiled into the program (launcher/bin2c.cmake) --------------- */
extern const unsigned char poypoy_complete_save[];      /* completion/06-complete.mcd */
extern const unsigned long poypoy_complete_save_size;
extern const unsigned char poypoy_default_keybinds[];   /* config/keybinds.ini */
extern const unsigned long poypoy_default_keybinds_size;

static RecompLauncherCBundledSave g_bundled[] = {
    { "Complete game (100%)", 0,
      "The finished game: class KING and every glove. Add it to try everything; your own saves are not touched.",
      0, 0 },
};

/* ---- Controls page -------------------------------------------------------- */

/* What each button does in the game.
 * Order: Up Down Left Right Triangle Circle Cross Square L1 L2 R1 R2 L3 R3 Start Select */
static const char* const kActions[16] = {
    "Move; choose in menus",
    0, 0, 0,
    "Jump; carrying: glove special",
    "Jump; carrying: backward throw",
    "Pick up, throw, duck; confirm",
    "Jump; carrying: slam",
    0, 0,
    "Carrying: glove special",
    0, 0, 0,
    "Pause; start on the title screen",
    "Camera; with Start: back to title",
};

/* What the keyboard and the pad do besides the game's buttons. */
static const char* const kHotkeys[] = {
    "Pause menu (resume, fullscreen, volume, back to this start screen, quit):  Esc  -  on a "
    "controller: press both sticks in together, or the Home / Guide button",
    "Fullscreen or window:  F11  or  Alt+Enter",
    "Volume:  + and - on the number pad",
    "A controller's buttons all belong to the game (Select is the camera; Select + Start goes "
    "back to the title screen), so the keys above are on the keyboard only.",
};

/* ---- Settings page rows that are stored as mod features -------------------
 * Picture quality is the framework's internal-resolution player setting
 * (feature "display" of the settings package, 1x / 2x / 4x / 8x); the three
 * game options are the features of the "poypoy.revival" package
 * (docs/MODS.md). A null value means "feature switched off". */
static const char* const kQualityLabels[] = {"Original", "Sharp", "Sharper", "Sharpest"};
static const char* const kQualityValues[] = {"1x", "2x", "4x", "8x"};
static const char* const kDiveLabels[] = {"Off (original)", "A little easier", "Much easier"};
static const char* const kDiveValues[] = {0, "mild", "generous"};
static const char* const kChargeLabels[] = {"Off (original)", "On"};
static const char* const kChargeValues[] = {0, "humans"};
static const char* const kLayoutLabels[] = {"Original", "Separate buttons"};
static const char* const kLayoutValues[] = {0, "revival"};

static const RecompLauncherCGameOption kOptions[] = {
    { "PICTURE", "Picture quality",
      "How finely the 3D picture is drawn. Sharper is right for most computers; choose Sharp or "
      "Original if the game runs slowly, Sharpest for a very large screen.",
      "psx.runtime.settings", "display", "video.internal_resolution",
      kQualityLabels, kQualityValues, 4 },
    { "GAME OPTIONS", "Easier dive",
      "The dive (a direction and jump together) needs exact timing in the original game. "
      "This gives your fingers a little more time.",
      "poypoy.revival", "easier-dive", "window", kDiveLabels, kDiveValues, 3 },
    { "GAME OPTIONS", "Throw power bar",
      "Shows a bar that fills while you hold the throw button: the fuller, the farther the throw.",
      "poypoy.revival", "charge-indicator", "players", kChargeLabels, kChargeValues, 2 },
    { "GAME OPTIONS", "Button layout",
      "Separate buttons: Cross picks up and throws, Circle throws backwards, Triangle jumps, "
      "Square slams, R1 uses the glove.",
      "poypoy.revival", "button-layout", "preset", kLayoutLabels, kLayoutValues, 2 },
};

/* ---- Game data -------------------------------------------------------------
 * Where the game data goes and what the file is called. game.toml,
 * [runtime] game_data, names the same place for the runtime. */
#define POYPOY_DATA_DIR  "gamedata"
#define POYPOY_DATA_FILE "poypoy.chd"

static RecompLauncherCSimpleHome g_home = {
    poypoy_describe_card,
    g_bundled, (int)(sizeof g_bundled / sizeof g_bundled[0]),
    kActions, 16,
    "The game loads the marked save by itself when it starts. To save your progress, use the "
    "computer terminal in the PoyPoy Cup lobby.",
    "Poy Poy uses the D-pad and the buttons only (no analog sticks); the left stick of a "
    "controller works as the D-pad. Three and four players each need a controller.",
    /* Prompt texts of the framework presentation (PSX_STANDALONE=0 only). */
    "Choose your Poy Poy (USA) disc image",
    "Pick the .cue or .bin file of your Poy Poy (USA) disc (keep the two together in one "
    "folder), or a .chd file.",
    /* standalone */ 1,
    "Poy Poy", 0,
    /* Saves are <saves folder>/player/<name>.sav. Builds made before the
     * standalone presentation used profiles/<name>.mcd; those are copied in
     * once by the framework. */
    "player", ".sav", "profiles", ".mcd",
    POYPOY_DATA_DIR, POYPOY_DATA_FILE,
    kOptions, (int)(sizeof kOptions / sizeof kOptions[0]),
    kHotkeys, (int)(sizeof kHotkeys / sizeof kHotkeys[0]),
    "Game button",
};

/* Write the project's default keyboard layout to `path` unless a file is
 * already there. Both the start screen and the game create a keybinds.ini
 * with the framework's generic layout when none exists (the same keys for
 * every player, so one keyboard would steer everybody); writing ours first
 * makes them load it instead. A player's own file is never overwritten. */
static void poypoy_write_default_keybinds(const char* path) {
    FILE* f;
    if (!path || !*path) return;
    f = fopen(path, "rb");
    if (f) { fclose(f); return; }
    f = fopen(path, "wb");
    if (!f) return;
    fwrite(poypoy_default_keybinds, 1, (size_t)poypoy_default_keybinds_size, f);
    fclose(f);
}

/* 1 = ordinary-PC-game presentation (game.toml [runtime] standalone, or the
 * PSX_STANDALONE=0/1 environment variable for a developer run). */
extern int psx_standalone_mode(void);

/* Called by the runtime once, before the start screen opens. */
void psx_game_launcher_setup(RecompLauncherCGameInfo* gi) {
    if (!gi) return;
    poypoy_write_default_keybinds(gi->keybinds_path);
    g_bundled[0].data = poypoy_complete_save;
    g_bundled[0].size = (size_t)poypoy_complete_save_size;
    g_home.standalone = psx_standalone_mode();
    gi->simple_home = &g_home;
}
