/*
 * The three optional game changes ("poypoy.revival" package), compiled into
 * the game program as a trusted framework plugin. Player-facing names:
 * Button layout, Throw power bar, Easier dive (Settings page). Overview and
 * how to add another: docs/MODS.md.
 *
 *   poypoy.revival.buttons  rewrites the human players' button-mask rows at
 *                           match start from a named preset (poypoy_layouts.h)
 *   poypoy.revival.charge   draws a throw-charge bar above the HUD panel of
 *                           every player who is charging a throw
 *   poypoy.revival.dive     "Easier dive": widens the timing window of the
 *                           dive (jump + direction) for human players
 *
 * Nothing here runs unless the matching feature of the package
 * "poypoy.revival" is switched on: the framework only arms a plugin's hooks
 * when the active mod plan selects it.  With all features off the game code
 * executes exactly as before (each hook site compiles to an early-out on a
 * zero hook count).
 *
 * Hook sites (game.toml [recompiler] mod_instruction_sites):
 *   0x8004B21C  first instruction after the loop in 0x8004B0A4 that fills the
 *               seven button rows for the four players (once per match start)
 *   0x80011D58  the second `jal DrawOTag` of the end-of-frame function
 *               0x80011CA8 (main ordering table: world, then HUD)
 *   0x8002985C  Player_Update (0x800296E8), the instruction that loads the
 *               action state just before the state handler is called; the
 *               held pad word is in $s0 and the newly-pressed word in $s1
 *
 * The charge bar is ordinary PS1 GPU data: a few flat rectangles (GP0 0x60)
 * linked to the end of the game's own ordering table, so it goes through the
 * same path as the game's HUD in every renderer (software and OpenGL).
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "cpu_state.h"
#include "mod_plugins.h"
#include "poypoy_layouts.h"

#define PLUGIN_BUTTONS "poypoy.revival.buttons"
#define PLUGIN_CHARGE  "poypoy.revival.charge"
#define PLUGIN_DIVE    "poypoy.revival.dive"

/* ---- game addresses (SLUS-00486), see docs/reference/input-and-throw.md ---------- */
#define G_BASE          0x800DB090u  /* game-state struct; button rows at +0, 8 apart */
#define G_MATCH_RUNNING 0x800DB0CCu  /* u16, 1 while players are controllable */
#define OBJ_BASE        0x800DB164u  /* object array, 0x80 each, 0..3 = players */
#define OBJ_CHR         0x54u        /* pointer to the object's "chr" struct */
#define CHR_STATE       0x42u        /* s16 action state, 4 = charging a throw */
#define CHR_TIMER       0x50u        /* s16 state timer = throw charge in state 4 */
#define CTRL_BASE       0x800DCC84u  /* per-player control struct, 20 bytes */
#define CTRL_KIND       0x06u        /* s16, -1 = human */
#define OT_HEAD_TABLE   0x8010E9D8u  /* main OT head pointer, 20 bytes per buffer */
#define SYS_BUFFER      0x398u       /* $s0 + this = current draw buffer (0/1) */

#define SITE_ROWS_FILLED 0x8004B21Cu
#define WORD_ROWS_FILLED 0xA0801CDFu /* sb $zero, 0x1cdf($a0) */
#define SITE_DRAW_OTAG   0x80011D58u
#define WORD_DRAW_OTAG   0x0C016895u /* jal 0x8005A254 (DrawOTag) */

#define CHARGE_MAX   24   /* the game clamps the counter to 24 on release */
#define CHARGE_DEAD   2   /* the first 2 ticks add nothing to the throw */

static int is_human(int player)
{
    return (int16_t)psx_mod_read_half(CTRL_BASE + 20u * (uint32_t)player + CTRL_KIND) == -1;
}

/* ======================= button layout ================================== */

static const PoyLayout *s_layout; /* NULL = feature off or preset "stock" */

static void buttons_rows_filled(struct CPUState *cpu, uint32_t address)
{
    (void)address;
    if (!s_layout || !s_layout->rewrite) return;
    if (cpu->gpr[4] != G_BASE) { /* not the call we audited: leave it alone */
        psx_mod_counter_add("poypoy.buttons.unexpected_base", 1);
        return;
    }
    for (int p = 0; p < 4; p++) {
        if (!is_human(p)) continue;
        for (int r = 0; r < POY_ROW_COUNT; r++)
            psx_mod_write_half(G_BASE + 8u * (uint32_t)r + 2u * (uint32_t)p,
                               s_layout->row[r]);
        psx_mod_counter_add("poypoy.buttons.applied", 1);
    }
}

static void buttons_activate(void)
{
    char value[32];
    s_layout = NULL;
    if (!psx_mod_current_option_value("preset", value, sizeof value))
        snprintf(value, sizeof value, "stock");
    for (int i = 0; i < POY_LAYOUT_COUNT; i++)
        if (strcmp(POY_LAYOUTS[i].id, value) == 0) s_layout = &POY_LAYOUTS[i];
    fprintf(stderr, "poypoy.revival: button layout preset '%s'%s\n", value,
            s_layout ? (s_layout->rewrite ? "" : " (stock rows, nothing rewritten)")
                     : " is unknown; using stock");
}

static void buttons_reset(void) { s_layout = NULL; }

/* ======================= charge indicator =============================== */

#define BAR_NODES     4                       /* rectangles per bar */
#define NODE_BYTES    16                      /* tag + 3 command words */
#define ARENA_BYTES   (4 * BAR_NODES * NODE_BYTES)
#define OT_WALK_LIMIT 60000

/* Geometry in the game's 512x240 match screen. HUD panel N starts at
 * x = 8 + 128*N, its top edge is y = 198. */
#define BAR_X0   24
#define BAR_DX   128
#define BAR_Y    188
#define BAR_W    80
#define BAR_H    5

static uint32_t s_arena[2];     /* guest address of the packet arena per draw buffer */
static uint32_t s_arena_next[2];/* list node our packets in that arena link back to */
static int      s_all_players;

static int in_arena(uint32_t addr24, int *which)
{
    for (int k = 0; k < 2; k++) {
        uint32_t base = s_arena[k] & 0x00FFFFFFu;
        if (s_arena[k] && addr24 >= base && addr24 < base + ARENA_BYTES) {
            if (which) *which = k;
            return 1;
        }
    }
    return 0;
}

static uint32_t *put_rect(uint32_t *w, uint32_t self24, int last, uint32_t tail24,
                          uint32_t bgr, int x, int y, int rw, int rh)
{
    uint32_t next = last ? tail24 : self24 + NODE_BYTES;
    w[0] = (3u << 24) | (next & 0x00FFFFFFu);
    w[1] = 0x60000000u | (bgr & 0x00FFFFFFu);          /* opaque flat rectangle */
    w[2] = ((uint32_t)(uint16_t)y << 16) | (uint16_t)x;
    w[3] = ((uint32_t)(uint16_t)rh << 16) | (uint16_t)rw;
    return w + 4;
}

/* Charge counter of a player who is charging right now, or -1. */
static int player_charge(int p)
{
    uint32_t chr = psx_mod_read_word(OBJ_BASE + 0x80u * (uint32_t)p + OBJ_CHR);
    if (chr < 0x80010000u || chr >= 0x80200000u || (chr & 3u)) return -1;
    if ((int16_t)psx_mod_read_half(chr + CHR_STATE) != 4) return -1;
    int c = (int16_t)psx_mod_read_half(chr + CHR_TIMER);
    return c < 0 ? -1 : c;   /* -1 in the game = slam, not a charged throw */
}

static void charge_before_draw(struct CPUState *cpu, uint32_t address)
{
    (void)address;
    if (!s_arena[0]) return;
    if (psx_mod_read_half(G_MATCH_RUNNING) != 1) return;

    int charge[4], bars = 0;
    for (int p = 0; p < 4; p++) {
        charge[p] = (s_all_players || is_human(p)) ? player_charge(p) : -1;
        if (charge[p] >= 0) bars++;
    }

    uint32_t buf = psx_mod_read_word(cpu->gpr[16] + SYS_BUFFER) & 1u;
    uint32_t head = psx_mod_read_word(OT_HEAD_TABLE + 20u * buf);

    /* Walk the list to its terminator, remembering the last node that is not
     * ours (packets of an earlier frame are skipped, which also unlinks them). */
    uint32_t a = head & 0x00FFFFFFu, prev = 0, term = 0;
    for (int n = 0; n < OT_WALK_LIMIT; n++) {
        int k;
        if (in_arena(a, &k)) { a = s_arena_next[k] & 0x00FFFFFFu; continue; }
        if (a >= 0x00200000u || (a & 3u)) return;       /* not a RAM list: hands off */
        uint32_t next = psx_mod_read_word(0x80000000u | a) & 0x00FFFFFFu;
        if (next == 0x00FFFFFFu) { term = a; break; }
        prev = a;
        a = next;
    }
    if (!term || !prev) return;

    uint32_t prev_tag = psx_mod_read_word(0x80000000u | prev);
    if (!bars) {   /* nothing to draw: make sure the list ends the stock way */
        if ((prev_tag & 0x00FFFFFFu) != term)
            psx_mod_write_word(0x80000000u | prev, (prev_tag & 0xFF000000u) | term);
        return;
    }

    uint32_t packets[4 * BAR_NODES * 4], *w = packets;
    uint32_t base24 = s_arena[buf] & 0x00FFFFFFu, self = base24;
    int left = bars * BAR_NODES;
    for (int p = 0; p < 4; p++) {
        if (charge[p] < 0) continue;
        int c = charge[p] > CHARGE_MAX ? CHARGE_MAX : charge[p];
        int k = c > CHARGE_DEAD ? c - CHARGE_DEAD : 0;        /* what the throw uses */
        int fill = k * BAR_W / (CHARGE_MAX - CHARGE_DEAD);
        int x = BAR_X0 + BAR_DX * p;
        uint32_t colour;                                       /* 0xBBGGRR */
        if (c >= CHARGE_MAX)  colour = (charge[p] & 2) ? 0x00FFFFFFu : 0x002020FFu; /* full: blink */
        else if (k * 2 >= CHARGE_MAX - CHARGE_DEAD) colour = 0x0000C8FFu;            /* orange */
        else                  colour = 0x0020D020u;                                   /* green */
        w = put_rect(w, self, --left == 0, term, 0x00F0F0F0u, x - 2, BAR_Y - 2, BAR_W + 4, BAR_H + 4); self += NODE_BYTES;
        w = put_rect(w, self, --left == 0, term, 0x00101010u, x - 1, BAR_Y - 1, BAR_W + 2, BAR_H + 2); self += NODE_BYTES;
        w = put_rect(w, self, --left == 0, term, 0x00404040u, x, BAR_Y, BAR_W, BAR_H);                 self += NODE_BYTES;
        /* a zero-width rectangle would be skipped by the GPU anyway; keep 1px so the node is uniform */
        w = put_rect(w, self, --left == 0, term, colour, x, BAR_Y, fill > 0 ? fill : 1, BAR_H);        self += NODE_BYTES;
    }
    if (!psx_mod_write_gpu_draw_memory(s_arena[buf], packets,
                                       (uint32_t)((uint8_t *)w - (uint8_t *)packets))) {
        psx_mod_counter_add("poypoy.charge.write_failed", 1);
        return;
    }
    s_arena_next[buf] = term;
    psx_mod_write_word(0x80000000u | prev, (prev_tag & 0xFF000000u) | base24);
    psx_mod_counter_add("poypoy.charge.bars", (uint32_t)bars);
}

static void charge_activate(void)
{
    char value[32];
    s_all_players = psx_mod_current_option_value("players", value, sizeof value) &&
                    strcmp(value, "all") == 0;
    uint32_t arena = psx_mod_alloc_gpu_dma_memory(2 * ARENA_BYTES, 16);
    s_arena[0] = arena;
    s_arena[1] = arena ? arena + ARENA_BYTES : 0;
    s_arena_next[0] = s_arena_next[1] = 0x00FFFFFFu;
    fprintf(stderr, "poypoy.revival: charge indicator %s (arena 0x%08X, %s)\n",
            arena ? "on" : "FAILED to allocate packet memory", arena,
            s_all_players ? "all players" : "human players");
}

static void charge_reset(void)
{
    s_arena[0] = s_arena[1] = 0;
    s_all_players = 0;
}

/* ======================= easier dive ====================================
 *
 * Stock rule (PlayerState_00, 0x80029A0C..0x80029A80), once per game tick
 * (30 per second): the player dives when, on ONE tick, a D-pad direction is
 * held, the jump button is NEWLY pressed and the character is not yet facing
 * that direction.  The facing turns 0x100 (22.5 degrees) per tick towards the
 * D-pad, so the jump has to arrive within 2 / 4 / 8 ticks of the direction
 * for a 45 / 90 / 180 degree change, never works for the direction already
 * faced, and a jump that lands even one tick BEFORE the direction is a plain
 * jump.
 *
 * Assist rule.  A "fresh direction" is a tick on which the D-pad direction is
 * valid and differs from the previous tick's (including from nothing held).
 *   A. direction first: jump newly pressed in state 0 with a direction held,
 *      the character already facing it (so stock would only jump), and the
 *      fresh direction no more than `dir_first` ticks old -> dive.
 *   B. jump first: a plain jump started from state 0 no more than
 *      `jump_first` ticks ago, still in its wind-up on the ground (state 14,
 *      phase <= 2: nothing has moved, no sound played) and a fresh direction
 *      arrives -> the jump is turned into the dive.
 * Both hand the decision back to the game's own code: the hook only edits the
 * inputs of the stock state-0 handler (pressed word, state number, and the
 * facing angle StartDodge overwrites anyway), so the dive itself is stock.
 * Without a fresh direction inside the window nothing is touched: holding a
 * direction and jumping, standing and jumping, walking and turning are the
 * stock code paths with stock inputs.  Human players only.
 */
#define G_JUMP_ROW      (G_BASE + 0x18u)  /* u16 per player: jump button mask */
#define CAMERA_YAW      0x800CE4CCu      /* u16, subtracted from D-pad angles */
#define DPAD_ANGLE_TBL  0x80010904u      /* s16[16] indexed by held >> 12, -1 = no direction */
#define OBJ_FACING      0x5Au            /* s16 facing angle 0..0xFFF */
#define OBJ_INDEX       0x60u            /* u8 object index, 0..3 = players */
#define CHR_STATUS      0x0Eu            /* u16; 0x100 blocks the dive, 0x200 steers by itself */
#define CHR_PHASE       0x44u            /* s16 phase inside the state */
#define ST_FREE         0
#define ST_JUMP         14
#define JUMP_GROUND_PHASE_MAX 2          /* state 14 leaves the ground when phase 2 ends */

#define SITE_STATE_DISPATCH 0x8002985Cu
#define WORD_STATE_DISPATCH 0x86620042u  /* lh $v0, 0x42($s3) */

typedef struct {
    uint32_t now;          /* ticks seen for this player */
    uint32_t prev_nibble;  /* D-pad bits of the previous tick */
    uint32_t dir_tick;     /* tick of the last fresh direction (valid if dir_valid) */
    int      dir_valid;
    int      dir_facing0;  /* facing when that direction arrived */
    uint32_t jump_tick;    /* tick a plain jump was pressed in state 0 */
    int      jump_pressed; /* ... waiting to see state 14 on the next tick */
    int      jump_valid;   /* a plain jump is in progress since jump_tick */
} DiveTrack;

static int       s_dive_dir_first;   /* ticks; 0 = feature off */
static int       s_dive_jump_first;
static DiveTrack s_dive[4];

static int dpad_angle(uint32_t held)
{
    int a = (int16_t)psx_mod_read_half(DPAD_ANGLE_TBL + 2u * ((held >> 12) & 15u));
    if (a < 0) return -1;
    return (a - (int)psx_mod_read_half(CAMERA_YAW)) & 0xFFF;
}

static void dive_before_state(struct CPUState *cpu, uint32_t address)
{
    (void)address;
    if (!s_dive_dir_first && !s_dive_jump_first) return;
    uint32_t obj = cpu->gpr[20], chr = cpu->gpr[19];
    if (obj < OBJ_BASE || obj >= OBJ_BASE + 4u * 0x80u || ((obj - OBJ_BASE) & 0x7Fu)) return;
    int p = (int)((obj - OBJ_BASE) >> 7);
    if (psx_mod_read_byte(obj + OBJ_INDEX) != (uint8_t)p ||
        psx_mod_read_word(obj + OBJ_CHR) != chr || !is_human(p)) return;

    DiveTrack *t = &s_dive[p];
    uint32_t held = cpu->gpr[16], pressed = cpu->gpr[17];
    uint32_t nibble = held & 0xF000u;
    int state = (int16_t)psx_mod_read_half(chr + CHR_STATE);
    int status = psx_mod_read_half(chr + CHR_STATUS);
    int facing = (int16_t)psx_mod_read_half(obj + OBJ_FACING);
    uint32_t jump_mask = psx_mod_read_half(G_JUMP_ROW + 2u * (uint32_t)p);
    int angle = nibble ? dpad_angle(held) : -1;

    t->now++;
    if (psx_mod_read_half(G_MATCH_RUNNING) != 1 || (status & 0x0300)) {
        /* not playable, or a status effect owns the steering: stay out */
        t->dir_valid = t->jump_valid = t->jump_pressed = 0;
        t->prev_nibble = nibble;
        return;
    }

    int fresh = angle >= 0 && nibble != t->prev_nibble;
    t->prev_nibble = nibble;
    if (fresh) { t->dir_valid = 1; t->dir_tick = t->now; t->dir_facing0 = facing; }

    /* did last tick's jump press start a plain jump? */
    if (t->jump_pressed) {
        t->jump_pressed = 0;
        t->jump_valid = state == ST_JUMP && t->jump_tick + 1u == t->now;
    }
    if (state != ST_JUMP) t->jump_valid = 0;

    int force = 0;
    if (state == ST_FREE && (pressed & jump_mask)) {
        if (angle >= 0 && facing == angle && t->dir_valid && s_dive_dir_first &&
            t->now - t->dir_tick <= (uint32_t)s_dive_dir_first) {
            force = 1;                                   /* rule A */
            facing = t->dir_facing0;                     /* as if pressed together */
            psx_mod_counter_add("poypoy.dive.direction_first", 1);
        } else if (angle < 0 || facing == angle) {
            t->jump_pressed = 1;                         /* stock: plain jump (if nothing pre-empts) */
            t->jump_tick = t->now;
        }
    } else if (state == ST_JUMP && t->jump_valid && fresh && s_dive_jump_first &&
               t->now - t->jump_tick <= (uint32_t)s_dive_jump_first &&
               (int16_t)psx_mod_read_half(chr + CHR_PHASE) <= JUMP_GROUND_PHASE_MAX) {
        force = 1;                                       /* rule B */
        psx_mod_write_half(chr + CHR_STATE, ST_FREE);    /* the load at this site now reads 0 */
        cpu->gpr[17] = pressed | (jump_mask & (0u - jump_mask));
        psx_mod_counter_add("poypoy.dive.jump_first", 1);
    }
    if (force) {
        /* The stock handler dives only when facing != direction; StartDodge then
         * overwrites the facing.  One unit off selects the same variant as 0. */
        if (facing == angle) facing = (angle + 1) & 0xFFF;
        psx_mod_write_half(obj + OBJ_FACING, (uint16_t)facing);
        t->dir_valid = t->jump_valid = 0;
    }
}

static void dive_activate(void)
{
    char value[32];
    if (!psx_mod_current_option_value("window", value, sizeof value))
        snprintf(value, sizeof value, "mild");
    if (strcmp(value, "generous") == 0) { s_dive_dir_first = 6; s_dive_jump_first = 3; }
    else                                { s_dive_dir_first = 3; s_dive_jump_first = 2; }
    memset(s_dive, 0, sizeof s_dive);
    fprintf(stderr, "poypoy.revival: easier dive '%s' (direction first %d ticks, jump first %d ticks)\n",
            value, s_dive_dir_first, s_dive_jump_first);
}

static void dive_reset(void)
{
    s_dive_dir_first = s_dive_jump_first = 0;
    memset(s_dive, 0, sizeof s_dive);
}

/* ======================= registration =================================== */

PSX_MOD_CONSTRUCTOR(register_poypoy_revival)
{
    (void)psx_mod_register_activation_plugin(PLUGIN_BUTTONS, buttons_activate);
    (void)psx_mod_register_session_reset_plugin(PLUGIN_BUTTONS, buttons_reset);
    (void)psx_mod_register_instruction_plugin(PLUGIN_BUTTONS, SITE_ROWS_FILLED,
                                              WORD_ROWS_FILLED, buttons_rows_filled);

    (void)psx_mod_register_activation_plugin(PLUGIN_CHARGE, charge_activate);
    (void)psx_mod_register_session_reset_plugin(PLUGIN_CHARGE, charge_reset);
    (void)psx_mod_register_instruction_plugin(PLUGIN_CHARGE, SITE_DRAW_OTAG,
                                              WORD_DRAW_OTAG, charge_before_draw);

    (void)psx_mod_register_activation_plugin(PLUGIN_DIVE, dive_activate);
    (void)psx_mod_register_session_reset_plugin(PLUGIN_DIVE, dive_reset);
    (void)psx_mod_register_instruction_plugin(PLUGIN_DIVE, SITE_STATE_DISPATCH,
                                              WORD_STATE_DISPATCH, dive_before_state);
}
