/* Save-backed adaptation of neo-angband-tracker's ownfoe-721 scenario.c.
 * Source revision and the save setup's provenance are in README.md.
 */
#include "unit-test.h"
#include "test-utils.h"
#include "cave.h"
#include "game-world.h"
#include "init.h"
#include "mon-util.h"
#include "monster.h"
#include "obj-gear.h"
#include "obj-knowledge.h"
#include "obj-make.h"
#include "obj-pile.h"
#include "obj-util.h"
#include "player.h"
#include "player-birth.h"
#include "player-calcs.h"
#include "player-timed.h"
#include "player-util.h"
#include "savefile.h"
#include "ui-prefs.h"
#include "ui-term.h"
#include "z-file.h"
#include <stdlib.h>

static term screen;
static char savepath[1024];

static struct object *known_item(int tval, const char *name, int number)
{
    struct object_kind *kind = lookup_kind(tval, lookup_sval(tval, name));
    if (!kind) quit("fixture item kind missing");
    struct object *obj = object_new();
    object_prep(obj, kind, 50, MAXIMISE);
    obj->number = number;
    obj->known = object_new();
    object_set_base_known(player, obj);
    object_flavor_aware(player, obj);
    inven_carry(player, obj, false, false);
    object_touch(player, obj);
    player_know_object(player, obj);
    return obj;
}

int setup_tests(void **state)
{
    const char *profile = getenv("SCENARIO_PROFILE");
    const char *mode = getenv("SCENARIO_MODE");
    const char *name = getenv("SCENARIO_SAVE");
    if (!profile || !mode || !name) { printf("SETUPFAIL environment\n"); return 1; }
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

    Rand_quick = false;
    Rand_state_init(721);
    if (!player_make_simple("Human", "Warrior", "OwnFoe")) {
        printf("SETUPFAIL birth\n");
        return 1;
    }
    term_init(&screen, 198, 66, 256);
    Term_activate(&screen);
    angband_term[0] = &screen;
    textui_prefs_init();

    cave = t_build_arena(24, 40);
    player->cave = cave_new(cave->height, cave->width);
    player_place(cave, player, loc(18, 12));
    player->depth = player->max_depth = cave->depth = player->cave->depth = 5;
    player_exp_gain(player, player_exp[28] * player->expfact / 100 + 1);
    character_dungeon = true;
    struct object *torch = known_item(TV_LIGHT, "Wooden Torch", 1);
    torch->timeout = 4000;
    inven_wield(torch, wield_slot(torch));
    known_item(TV_FOOD, "Ration of Food", 8);
    player->timed[TMD_SINVIS] = 50;
    player_set_timed(player, TMD_FOOD, PY_FOOD_FULL - 1, false, false);
    player->upkeep->update |= PU_BONUS | PU_HP | PU_TORCH | PU_INVEN | PU_UPDATE_VIEW | PU_MONSTERS;
    update_stuff(player);
    player->chp = player->mhp;

    struct monster *mon = t_add_monster(cave, loc(19, 12),
        streq(mode, "visible") ? "wolf" : "poltergeist");
    mflag_on(mon->mflag, MFLAG_AWARE);
    mon->m_timed[MON_TMD_SLEEP] = 500;
    update_mon(mon, cave, true);
    if (!mflag_has(mon->mflag, MFLAG_VISIBLE)) {
        printf("SETUPFAIL monster visibility\n");
        return 1;
    }
    for (int y = 0; y < cave->height; ++y) {
        for (int x = 0; x < cave->width; ++x) {
            struct grid_data grid;
            map_info(loc(x, y), &grid);
        }
    }

    path_build(savepath, sizeof(savepath), ANGBAND_DIR_SAVE, name);
    if (!savefile_save(savepath)) { printf("SETUPFAIL save\n"); return 1; }
    printf("SAVED mode=%s save=%s class=%s level=%d depth=%d monster=\"%s\"\n",
        mode, name, player->class->name, player->lev, player->depth, mon->race->name);
    return 0;
}

static int save_written(void *state)
{
    require(file_exists(savepath));
    ok;
}

int teardown_tests(void *state)
{
    textui_prefs_free();
    cleanup_angband();
    term_nuke(&screen);
    angband_term[0] = NULL;
    return 0;
}

const char *suite_name = "native-c/ownfoe-721-savegen";
struct test tests[] = {{"save_written", save_written}, {NULL, NULL}};
