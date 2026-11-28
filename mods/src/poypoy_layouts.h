/*
 * Poy Poy Revival - button layout presets (data only).
 *
 * The game keeps one 16-bit button mask per action and per player ("rows" in
 * the game-state struct at 0x800DB090, filled at every match start by
 * 0x8004B0A4).  A preset is simply the seven masks a HUMAN player gets.
 * CPU players are never touched.
 *
 * To add a layout: add one row to POY_LAYOUTS below and one matching
 * [[option.choice]] (same id) to
 * mods/preloaded/packages/poypoy.revival/<version>/manifest.toml, then rebuild.
 *
 * What the rows can and cannot do (read from the action handlers, see
 * docs/reference/mods-design.md):
 *   - pickup, throw, duck and all carry actions test HELD buttons; jump tests
 *     a fresh PRESS.
 *   - Empty hands: pickup wins over duck, duck wins over jump.
 *   - Carrying: nothing happens until the pickup button was released once;
 *     then throw > special > slam > suplex.  The carry state never looks at
 *     the jump row, so no layout can make a player jump while carrying.
 *   - While charging, the throw mask must stay held; a fresh press of the
 *     pickup mask turns the throw into a slam.  Keep pickup == throw unless
 *     that is wanted.
 */
#ifndef POYPOY_LAYOUTS_H
#define POYPOY_LAYOUTS_H

#include <stdint.h>

/* Decoded pad bits as the game stores them (active-high). */
#define PB_L2       0x0001
#define PB_R2       0x0002
#define PB_L1       0x0004
#define PB_R1       0x0008
#define PB_TRIANGLE 0x0010
#define PB_CIRCLE   0x0020
#define PB_CROSS    0x0040
#define PB_SQUARE   0x0080

enum {
    POY_ROW_PICKUP = 0, /* G+0x00  pick up (empty hands)                */
    POY_ROW_THROW,      /* G+0x08  forward throw, hold = charge         */
    POY_ROW_DUCK,       /* G+0x10  duck (empty hands, nothing in reach) */
    POY_ROW_JUMP,       /* G+0x18  jump (empty hands)                   */
    POY_ROW_SLAM,       /* G+0x20  slam (carrying)                      */
    POY_ROW_SPECIAL,    /* G+0x28  lethal / glove special (carrying)    */
    POY_ROW_SUPLEX,     /* G+0x30  backward throw (carrying)            */
    POY_ROW_COUNT
};

typedef struct {
    const char *id;       /* manifest choice value */
    int         rewrite;  /* 0 = leave the game's own rows alone */
    uint16_t    row[POY_ROW_COUNT];
} PoyLayout;

static const PoyLayout POY_LAYOUTS[] = {
    /* Stock: what the game itself gives a human player. Listed for reference;
     * rewrite = 0 means the mod writes nothing at all with this preset. */
    { "stock", 0, {
        PB_CROSS,                               /* pickup  */
        PB_CROSS,                               /* throw   */
        PB_CROSS,                               /* duck    */
        PB_TRIANGLE | PB_CIRCLE | PB_SQUARE,    /* jump    */
        PB_SQUARE,                              /* slam    */
        PB_TRIANGLE | PB_R1,                    /* special */
        PB_CIRCLE } },                          /* suplex  */

    /* Revival: one job per button.
     *   Cross    pick up / forward throw (hold to charge) / duck
     *   Circle   backward throw only (no longer jumps)
     *   Triangle jump only (no longer the special throw)
     *   Square   slam only (no longer jumps)
     *   R1       lethal / special throw (already a stock alternative) */
    { "revival", 1, {
        PB_CROSS,                               /* pickup  */
        PB_CROSS,                               /* throw   */
        PB_CROSS,                               /* duck    */
        PB_TRIANGLE,                            /* jump    */
        PB_SQUARE,                              /* slam    */
        PB_R1,                                  /* special */
        PB_CIRCLE } },                          /* suplex  */
};

#define POY_LAYOUT_COUNT ((int)(sizeof POY_LAYOUTS / sizeof POY_LAYOUTS[0]))

#endif
