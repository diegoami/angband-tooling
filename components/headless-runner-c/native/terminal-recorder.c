/* Terminal capture from diegoami/patched-borg-c tools/native-replay.c.
 * GPL-2.0-or-later or Angband licence. See ATTRIBUTION.md. */
#include "angband.h"
#include "game-world.h"
#include "player.h"
#include "ui-term.h"
#include "z-color.h"
#include "terminal-recorder.h"

static FILE *frames;
static unsigned long long frame_count;
static unsigned int *previous_chars;
static int *previous_attrs;
static int previous_width, previous_height;
static uint8_t previous_palette[MAX_COLORS][4];

void record_terminal_init(void)
{
    const char *path = getenv("BORG_RECORD_FRAMES");
    if (!path) return;
    frames = fopen(path, "wx");
    if (!frames) quit_fmt("Cannot open terminal recording %s", path);
}

void record_terminal_frame(void)
{
    int x, y, i, full, comma = 0;
    term *screen = angband_term[0];
    if (!frames || !character_generated || !screen || !player) return;
    ++frame_count;
    full = screen->wid != previous_width || screen->hgt != previous_height
        || frame_count % 100 == 1;
    if (screen->wid != previous_width || screen->hgt != previous_height) {
        mem_free(previous_chars); mem_free(previous_attrs);
        previous_chars = mem_zalloc(screen->wid * screen->hgt * sizeof(*previous_chars));
        previous_attrs = mem_zalloc(screen->wid * screen->hgt * sizeof(*previous_attrs));
        previous_width = screen->wid; previous_height = screen->hgt;
    }
    fprintf(frames, "{\"index\":%llu,\"phase\":\"command\",\"turn\":%ld,",
        frame_count, (long)turn);
    fprintf(frames, "\"width\":%d,\"height\":%d,\"hp\":%d,\"level\":%d,\"depth\":%d,\"full\":%d,\"cells\":[",
        screen->wid, screen->hgt, player->chp, player->lev, player->depth, full);
    for (y = 0; y < screen->hgt; y++) for (x = 0; x < screen->wid; x++) {
        int at = y * screen->wid + x;
        unsigned int c = screen->scr->c[y][x];
        int attr = screen->scr->a[y][x];
        if (full || c != previous_chars[at] || attr != previous_attrs[at]) {
            fprintf(frames, "%s[%d,%u,%d]", comma ? "," : "", at, c, attr);
            comma = 1;
        }
        previous_chars[at] = c; previous_attrs[at] = attr;
    }
    fprintf(frames, "],\"palette\":");
    if (full || memcmp(previous_palette, angband_color_table, sizeof(previous_palette))) {
        fprintf(frames, "[");
        for (i = 0; i < MAX_COLORS; i++) fprintf(frames, "%s[%u,%u,%u]", i ? "," : "",
            angband_color_table[i][1], angband_color_table[i][2], angband_color_table[i][3]);
        fprintf(frames, "]");
        memcpy(previous_palette, angband_color_table, sizeof(previous_palette));
    } else fprintf(frames, "null");
    fprintf(frames, "}\n");
    if (fflush(frames) == EOF || ferror(frames))
        quit("Terminal recording write failed");
}
