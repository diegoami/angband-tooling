/* Save-backed adaptation of neo-angband-tracker's ownfoe-721 scenario.c.
 * Source revision and the loader setup's provenance are in README.md.
 */
#include "unit-test.h"
#include "test-utils.h"
#include "cave.h"
#include "game-world.h"
#include "init.h"
#include "mon-make.h"
#include "mon-util.h"
#include "monster.h"
#include "player.h"
#include "player-calcs.h"
#include "player-timed.h"
#include "savefile.h"
#include "ui-prefs.h"
#include "ui-term.h"
#include "z-file.h"
#include "borg/borg-cave.h"
#include "borg/borg-flow-kill.h"
#include "borg/borg-init.h"
#include "borg/borg-inventory.h"
#include "borg/borg-io.h"
#include "borg/borg-trait.h"
#include "borg/borg-update.h"
#include "borg/borg.h"
#include <stdlib.h>

static term screen;
static const char *mode;
static struct loc record_grid;
static int record_slot;

int setup_tests(void **state)
{
    const char *profile = getenv("SCENARIO_PROFILE");
    const char *name = getenv("SCENARIO_SAVE");
    mode = getenv("SCENARIO_MODE");
    if (!profile || !name || !mode) { printf("SETUPFAIL environment\n"); return 1; }
    if (!streq(mode, "under") && !streq(mode, "elsewhere") && !streq(mode, "visible")) {
        printf("SETUPFAIL mode\n");
        return 1;
    }
    set_file_paths();
    string_free(ANGBAND_DIR_USER);
    ANGBAND_DIR_USER = string_make(profile);
    string_free(ANGBAND_DIR_SAVE);
    ANGBAND_DIR_SAVE = string_make(format("%s/save", profile));
    string_free(ANGBAND_DIR_PANIC);
    ANGBAND_DIR_PANIC = string_make(format("%s/panic", profile));
    string_free(ANGBAND_DIR_SCORES);
    ANGBAND_DIR_SCORES = string_make(format("%s/scores", profile));
    string_free(ANGBAND_DIR_ARCHIVE);
    ANGBAND_DIR_ARCHIVE = string_make(format("%s/archive", profile));
    if (!init_angband()) { printf("SETUPFAIL init\n"); return 1; }
    create_needed_dirs();
    term_init(&screen, 198, 66, 256);
    Term_activate(&screen);
    angband_term[0] = &screen;
    textui_prefs_init();

    char savepath[1024];
    path_build(savepath, sizeof(savepath), ANGBAND_DIR_SAVE, name);
    if (!savefile_load(savepath, false)) { printf("SETUPFAIL load\n"); return 1; }
    printf("LOADED mode=%s save=%s class=%s level=%d depth=%d player=%d,%d\n",
        mode, name, player->class->name, player->lev, player->depth,
        player->grid.x, player->grid.y);
    if (!character_dungeon || !loc_eq(player->grid, loc(18, 12)) || player->depth != 5
        || player->lev != 30 || player->timed[TMD_SINVIS] <= 0) {
        printf("SETUPFAIL saved player\n");
        return 1;
    }
    on_new_level();
    player->upkeep->update |= PU_UPDATE_VIEW | PU_MONSTERS;
    update_stuff(player);

    record_grid = loc(19, 12);
    struct monster *mon = square_monster(cave, record_grid);
    const struct monster_race *expected = lookup_monster(streq(mode, "visible") ? "wolf" : "poltergeist");
    if (!mon || mon->race != expected || mon->m_timed[MON_TMD_SLEEP] <= 0
        || !mflag_has(mon->mflag, MFLAG_VISIBLE)) {
        printf("SETUPFAIL saved monster\n");
        return 1;
    }

    borg_rand_local = 721;
    borg_init();
    if (borg_init_failure || borg_cfg[BORG_CHEAT_DEATH] || OPT(player, cheat_live)) {
        printf("SETUPFAIL borg\n");
        return 1;
    }
    borg.c = player->grid;
    borg.status.active = true;
    borg.ready_morgoth = 0;
    borg.time.level = borg.time.town = borg.time.now;
    borg_equipment();
    borg_inventory();
    borg_notice(true);
    borg_alloc_detection();
    borg.avoidance = player->chp;
    borg_update();
    borg_update_entrypoint(true);
    borg_flush();

    record_slot = borg_grids[record_grid.y][record_grid.x].kill;
    if (record_slot <= 0 || borg_kills[record_slot].r_idx != expected->ridx) {
        printf("SETUPFAIL no matching Borg record\n");
        return 1;
    }
    printf("RECORDED monster=\"%s\" grid=%d,%d\n", expected->name, record_grid.x, record_grid.y);
    return 0;
}

static int follow_missing_monster(void *state)
{
    const char *name = r_info[borg_kills[record_slot].r_idx].name;
    player->timed[TMD_SINVIS] = 0;
    player->upkeep->update |= PU_BONUS;
    update_stuff(player);
    borg.see_inv = 0;
    borg_notice(true);
    if (borg.see_inv || borg.trait[BI_SINV] || borg.trait[BI_ESP] || borg.trait[BI_INFRA]) {
        printf("SETUPFAIL visibility traits\n");
        return 1;
    }

    /* Recreate the unseen disappearance and optional step from the tracker. */
    delete_monster(cave, record_grid);
    bool elsewhere = streq(mode, "elsewhere");
    if (!elsewhere) monster_swap(player->grid, record_grid);
    update_view(cave, player);
    for (int update = 0; update < 5; ++update) {
        ++borg.time.now;
        borg_update();
    }

    struct loc expected_grid = elsewhere ? loc(18, 12) : record_grid;
    if (!loc_eq(borg.c, expected_grid) || square_monster(cave, record_grid)) {
        printf("SETUPFAIL follow position or monster\n");
        return 1;
    }
    bool kept = borg_kills[record_slot].r_idx != 0;
    if (kept && !loc_eq(borg_kills[record_slot].pos, record_grid)) {
        printf("SETUPFAIL record moved\n");
        return 1;
    }
    printf("OUTCOME mode=%s monster=\"%s\" borg_at=%d,%d record_at=%d,%d still_remembered=%d\n",
        mode, name, borg.c.x, borg.c.y, record_grid.x, record_grid.y, kept);
    require(kept == elsewhere);
    ok;
}

int teardown_tests(void *state)
{
    borg_update_entrypoint(false);
    textui_prefs_free();
    cleanup_angband();
    term_nuke(&screen);
    angband_term[0] = NULL;
    return 0;
}

const char *suite_name = "native-c/ownfoe-721-saveplay";
struct test tests[] = {{"follow_missing_monster", follow_missing_monster}, {NULL, NULL}};
