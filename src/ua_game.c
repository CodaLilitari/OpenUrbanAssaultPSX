/* What this repository adds to the recompiled prototype. Without an option it does nothing: the game runs as it is.
 *
 *     --option watch=FILE   write every change of a match in an arena to FILE: the mode, the flags and who carries
 *                           them, the scores, the end of the match, and who is alive every 300 frames
 *     --option thief=safe   whoever carries a flag cannot be destroyed (to see the way home; says so in the log)
 *     --option ctf=on       7 May only: that build has the rules but switches the mode off on the way into a
 *                           level. This switches it on again as the level's objects load
 *
 * Where a build keeps these things is in data/symbols.tsv; tests/test_data.py compares the two. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "devices.h"

typedef struct layout {
    uint32_t mode;                      /* byte: 0 campaign, 1 Deathmatch, 2 Capture the Flag */
    uint32_t flags;                     /* four of 8 bytes: home sector, carrier (unit number, -1 none), owner */
    uint32_t units, unit_size;          /* 200 of them */
    uint32_t scores;                    /* a word for each faction, 1 to 8 */
    uint32_t end;                       /* word: not zero once the match is decided */
} layout;

#if defined(UA_MAY07)
static const layout L = {0x800A7A44u, 0x80037868u, 0x80140158u, 0x27Cu, 0x800A0B08u, 0x80012CB8u};
#elif defined(UA_MAY14)
static const layout L = {0x800A6424u, 0x80037990u, 0x80141B94u, 0x27Cu, 0x8009F480u, 0x80012DD8u};
#elif defined(UA_JUN15)
static const layout L = {0x800A7CE4u, 0x80037960u, 0x801452B4u, 0x280u, 0x800A0D38u, 0x80012D28u};
#else
static const layout L = {0, 0, 0, 0, 0, 0};
#endif

enum { FLAGS = 4, FLAG_SIZE = 8, UNITS = 200, OWNERS = 8, UNIT_ALIVE = 1, UNIT_SHOT = 0x200 };

static FILE *watch;
static int safe_thief;

static uint32_t peek(uint32_t address, unsigned size) {
    uint32_t value = 0;
    memcpy(&value, psx_ram + (address & 0x1FFFFFu), size);
    return value;
}
static int32_t peek_s16(uint32_t address) { return (int16_t)peek(address, 2); }
static uint32_t unit_at(int number) { return L.units + (uint32_t)number * L.unit_size; }

static void write_unit(int number) {
    if (number < 0 || number >= UNITS) { fprintf(watch, "nobody"); return; }
    uint32_t u = unit_at(number);
    fprintf(watch, "unit %d (owner %u, type %u, state %u, energy %d, sector %u,%u)", number, peek(u + 0x10, 2),
            peek(u + 0x0C, 2), peek(u, 2), (int32_t)peek(u + 0x1C, 4), peek(u + 0x4C, 1), peek(u + 0x4D, 1));
}

static int flag_in_play(int i) { return peek(L.flags + FLAG_SIZE * (uint32_t)i + 6, 2) != 0; }
static int carrier_of(int i) { return peek_s16(L.flags + FLAG_SIZE * (uint32_t)i + 4); }

static void keep_thieves_alive(void) {
    for (int i = 0; i < FLAGS; i++) {
        int number = carrier_of(i);
        if (!flag_in_play(i) || number < 0 || number >= UNITS) continue;
        uint32_t u = unit_at(number);
        int32_t energy = (int32_t)peek(u + 0x1C, 4), plenty = 1000000;
        if (peek(u, 2) == UNIT_ALIVE && energy < plenty) memcpy(psx_ram + ((u + 0x1C) & 0x1FFFFFu), &plenty, 4);
    }
}

static void write_changes(uint64_t frame) {
    static uint32_t mode = ~0u, end = ~0u, scores[OWNERS];
    static uint8_t flags[FLAGS][FLAG_SIZE];
    static int started;
    unsigned long long now = frame;

    uint32_t value = peek(L.mode, 1);
    if (value != mode) fprintf(watch, "%llu mode %u\n", now, mode = value);
    value = peek(L.end, 4);
    if (value != end) { end = value; fprintf(watch, "%llu match %s\n", now, end ? "decided" : "open"); }
    if (mode != 1 && mode != 2) return;

    for (int i = 0; mode == 2 && i < FLAGS; i++) {
        uint32_t a = L.flags + FLAG_SIZE * (uint32_t)i;
        if (started && !memcmp(flags[i], psx_ram + (a & 0x1FFFFFu), FLAG_SIZE)) continue;
        memcpy(flags[i], psx_ram + (a & 0x1FFFFFu), FLAG_SIZE);
        if (!flag_in_play(i)) continue;
        /* The home is a sector's place in the map: y times the map's width, plus x. */
        fprintf(watch, "%llu flag of owner %u, home %u, carried by ", now, peek(a + 6, 2), peek(a, 4));
        write_unit(carrier_of(i));
        fputc('\n', watch);
    }
    for (int o = 0; o < OWNERS; o++) {
        value = peek(L.scores + 4u * (uint32_t)o, 4);
        if (value != scores[o] || !started) {
            scores[o] = value;
            if ((int32_t)value >= 0 && started) fprintf(watch, "%llu score of owner %d: %u\n", now, o + 1, value);
        }
    }
    started = 1;
    if (frame % 300 == 0) {
        unsigned living[OWNERS + 1] = {0};
        for (int n = 0; n < UNITS; n++) {
            uint32_t u = unit_at(n), owner = peek(u + 0x10, 2);
            if (peek(u, 2) == UNIT_ALIVE && owner <= OWNERS && !(peek(u + 0x0E, 2) & UNIT_SHOT)) living[owner]++;
        }
        fprintf(watch, "%llu alive:", now);
        for (int o = 1; o <= OWNERS; o++) if (living[o]) fprintf(watch, " owner %d %u", o, living[o]);
        fputc('\n', watch);
    }
}

static void on_frame(psx_cpu *c, uint64_t frame) {
    (void)c;
    if (safe_thief && peek(L.mode, 1) == 2) keep_thieves_alive();
    if (watch) { write_changes(frame); fflush(watch); }
}

#ifdef UA_MAY07
/* config/may07.json: called when the level's object records are about to be read. The match is set up right after,
 * and the mode byte is zero by then. Any earlier, and the level would be looked for in a place that only the
 * programmers' missing test level had. */
static int ctf_on;
void ua_objects_load(psx_cpu *c) {
    (void)c;
    if (!ctf_on) return;
    if (watch) fprintf(watch, "%llu ASSISTED: Capture the Flag switched on\n", (unsigned long long)psx_frames);
    psx_ram[L.mode & 0x1FFFFFu] = 2;
}
#endif

void psx_game_init(psx_cpu *c) {
    (void)c;
    const char *path = psx_game_option("watch"), *thief = psx_game_option("thief");
    if (path && !L.mode) {
        fprintf(stderr, "watch: nobody has looked up yet where this build keeps its flags\n");
        exit(64);
    }
    if (path && !(watch = fopen(path, "w"))) { perror(path); exit(70); }
    if (thief && strcmp(thief, "safe")) psx_game_option_reject("thief");
    safe_thief = thief && L.mode;
    if (safe_thief && watch) fprintf(watch, "ASSISTED: whoever carries a flag cannot be destroyed\n");
#ifdef UA_MAY07
    const char *ctf = psx_game_option("ctf");
    if (ctf && strcmp(ctf, "on")) psx_game_option_reject("ctf");
    ctf_on = ctf != NULL;
#endif
    psx_game_frame_hook = on_frame;
}
