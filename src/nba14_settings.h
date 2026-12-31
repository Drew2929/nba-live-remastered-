/* NBA LIVE 14 (CUSA00114): the graphics settings of the in-game menu, and what they change in the
 * image. Included by probe.c only. bbport.ini keys (written by the menu, gpu/shim/bbport_settings):
 *   nba14_render=<w>x<h>      the scene's and the display buffers' size
 *   nba14_fps=<n>             frame rate; 0 = the screen's refresh rate, 1000 = no limit
 *   nba14_lod=max|high|game   models' level of detail by distance
 *   nba14_reflections=<w>x<h> court and backboard reflections (the game's: 800x450)
 *   nba14_aniso=<n>           anisotropic filtering (0 = the game's)
 *   nba14_fullscreen=0|1
 *   nba14_net=1|0             the rope net, or the game's flat one
 * The environment (BB_NBA14_*, BB_ANISO, BB_FULLSCREEN) overrides the file. */
static int nba14_active;
static const char *nba14_from_file[16]; /* variables set here: a restart must not inherit them */
static void nba14_default(const char *name, const char *value) {
    const char *e = getenv(name);
    if (e && *e) return;
    for (int i = 0; i < 16; ++i) if (!nba14_from_file[i]) { nba14_from_file[i] = name; break; }
#ifdef _WIN32
    _putenv_s(name, value);
#else
    setenv(name, value, 1);
#endif
}
static void nba14_forget_settings(void) {
    for (int i = 0; i < 16 && nba14_from_file[i]; ++i)
#ifdef _WIN32
        _putenv_s(nba14_from_file[i], "");
#else
        unsetenv(nba14_from_file[i]);
#endif
}
static void nba14_read_settings(void) {
    const char *path = getenv("BB_CONFIG");
    FILE *f = fopen(path && *path ? path : "bbport.ini", "r");
    char line[256], key[64], value[64];
    while (f && fgets(line, sizeof line, f)) {
        if (sscanf(line, " %63[^= \t] = %63s", key, value) != 2 || strncmp(key, "nba14_", 6)) continue;
        if (!strcmp(key, "nba14_render")) { nba14_default("BB_NBA14_RENDER", value); nba14_default("BB_NBA14_OUTPUT", value); }
        else if (!strcmp(key, "nba14_fps")) nba14_default("BB_NBA14_FPS", value);
        else if (!strcmp(key, "nba14_lod")) nba14_default("BB_NBA14_LOD", value);
        else if (!strcmp(key, "nba14_reflections")) nba14_default("BB_NBA14_REFLECTIONS", value);
        else if (!strcmp(key, "nba14_aniso")) nba14_default("BB_ANISO", value);
        else if (!strcmp(key, "nba14_look")) nba14_default("BB_NBA14_LOOK", value);
        else if (!strcmp(key, "nba14_net")) nba14_default("BB_NBA14_NET", value);
        else if (!strcmp(key, "nba14_fullscreen")) nba14_default("BB_FULLSCREEN", value);
    }
    if (f) fclose(f);
    nba14_default("BB_NBA14", "1"); /* the menu's section (bbport_overlay.cpp) */
    nba14_default("BB_NBA14_FPS", "0");
    nba14_default("BB_NBA14_LOD", "max");
    nba14_default("BB_DMEM_MB", "8192"); /* with the larger VIDEO_WC heap of data/common/config/videoheap.cfg */
}

/* The clocks: Sys::FlowManager's LoopSimulation (+0x2f5ed58) and LoopRender (+0x2f5ed40), objects
 * with the rate at +0x2c, the period (ns) at +0x38, the clock at +0x40 and the tick count at +0x68.
 * The simulation has a fixed step (the period), 30 Hz in the menus and 60 Hz in a match; the
 * constructor's and the match's rates are the constants below, 60.0 each. */
enum { NBA14_RENDER_RATE = 0x2481660, NBA14_MATCH_RATE = 0x242832c, NBA14_PLAY_RATE = 0x2428330, NBA14_RENDER_CLOCK = 0x2f5ed40, NBA14_SIM_CLOCK = 0x2f5ed58 };
static float nba14_play_hz; /* BB_NBA14_PLAY_HZ: steps a second on the court; the game's own 30, 0 = left alone */
static volatile int nba14_target_fps; /* the menu's; 0 = the screen's refresh rate */
static unsigned char *nba14_image;
#ifdef _WIN32
int bbgpu_display_hz(void); /* gpu/shim/window.cpp */
#else
int bbgpu_display_hz(void) __attribute__((weak));
#endif
void nba14_set_fps(int fps) { nba14_target_fps = fps; }
float nba14_speed_percent = 100, nba14_sim_hz;
static float nba14_wanted_rate(void) {
    int fps = nba14_target_fps;
    #ifdef _WIN32
    if (fps <= 0) fps = bbgpu_display_hz();
#else
    if (fps <= 0) fps = bbgpu_display_hz ? bbgpu_display_hz() : 0;
#endif
    if (fps <= 0) fps = 60;
    return fps < 60 ? 60.0f : fps > 1000 ? 1000.0f : (float)fps;
}
static uint32_t nba14_views, nba14_view_moves; /* camera updates, and those that moved it (trace) */
static void nba14_set_clock(unsigned char *clock, float rate) {
    const int64_t period = (int64_t)(1e9 / rate + 0.5);
    float now; memcpy(&now, clock + 0x2c, 4);
    if (now == rate) return;
    memcpy(clock + 0x2c, &rate, 4);
    __atomic_store_n((int64_t *)(clock + 0x38), period, __ATOMIC_RELEASE);
}
/* The simulation's step is fixed: a rate the PC cannot hold would play in slow motion. Twice a
 * second the simulated time is compared with the real time and the match's rate follows what the
 * PC reaches (never under the game's own 60 Hz), so the game keeps its speed at any frame rate. */
static void *nba14_clock_thread(void *arg) {
    (void)arg;
    const int trace = getenv("BB_NBA14_CLOCKS") != NULL;
    uint64_t t0 = platform_monotonic_ns();
    int64_t sim0 = 0; uint32_t ticks0 = 0, frames0 = 0, round = 0;
    float limit = 240, last_target = 0;
    int good = 0, warm = 0;
    for (;;) {
        platform_sleep_ns(500000000);
        unsigned char *render = *(unsigned char **)(nba14_image + NBA14_RENDER_CLOCK);
        unsigned char *sim = *(unsigned char **)(nba14_image + NBA14_SIM_CLOCK);
        if (!render || !sim) continue;
        const float target = nba14_wanted_rate();
        if (target != last_target) { last_target = target; limit = 240; }
        nba14_set_clock(render, target);
        const uint64_t t1 = platform_monotonic_ns();
        const int64_t sim1 = *(volatile int64_t *)(sim + 0x40);
        const uint32_t ticks1 = *(volatile uint32_t *)(sim + 0x68), frames1 = *(volatile uint32_t *)(render + 0x68);
        const double wall = (double)(t1 - t0) * runtime_time_scale, speed = (double)(sim1 - sim0) / wall;
        const double hz = (ticks1 - ticks0) * 1e9 / wall, fps = (frames1 - frames0) * 1e9 / wall;
        float rate; memcpy(&rate, sim + 0x2c, 4);
        const int match = rate >= 59.0f && rate != nba14_play_hz; /* the menus; on the court it is 30 */
        nba14_speed_percent = (float)(speed * 100); nba14_sim_hz = (float)hz;
        if (match) {
            float want = target < limit ? target : limit;
            if (want > 240) want = 240;
            if (++warm > 4) {
                if (speed < 0.985 && hz > 20 && rate > 60) {
                    limit = (float)hz * 0.96f; if (limit < 60) limit = 60;
                    want = limit; good = 0; warm = 2;
                } else if (++good >= 20 && limit < 240) { limit *= 1.04f; good = 0; warm = 2; }
            }
            if (want < 60) want = 60;
            nba14_set_clock(sim, want);
        } else warm = 0;
        if (trace && ++round % 20 == 0)
            printf("NBA 14 clocks: simulation %.1f Hz (set %.1f, speed %.1f%%), render %.1f Hz (set %.1f), camera %u updates, %u moves\n", hz, rate, speed * 100, fps, target, nba14_views, nba14_view_moves);
#ifdef _WIN32
        if (trace && round % 240 == 0) {
            PROCESS_MEMORY_COUNTERS_EX m = {.cb = sizeof m};
            DWORD handles = 0;
            GetProcessHandleCount(GetCurrentProcess(), &handles);
            if (K32GetProcessMemoryInfo(GetCurrentProcess(), (PROCESS_MEMORY_COUNTERS *)&m, sizeof m))
                printf("NBA 14 memory: %llu MiB private, %llu MiB in RAM, %lu handles\n", (unsigned long long)m.PrivateUsage >> 20, (unsigned long long)m.WorkingSetSize >> 20, (unsigned long)handles);
        }
#endif
        if (trace && round % 20 == 0) nba14_views = nba14_view_moves = 0;
        t0 = t1; sim0 = sim1; ticks0 = ticks1; frames0 = frames1;
    }
    return NULL;
}
static int nba14_size(const char *name, uint32_t *w, uint32_t *h) {
    const char *e = getenv(name);
    unsigned a = 0, b = 0;
    if (!e || !*e) return 0;
    if (sscanf(e, "%ux%u", &a, &b) != 2 || a < 640 || b < 360 || a > 7680 || b > 4320) {
        printf("NBA 14: %s=\"%s\" is not a size, ignored\n", name, e);
        return 0;
    }
    *w = a & ~15u; *h = b & ~1u;
    return 1;
}
/* The scene is created at 1600x900 and the display buffers at 1920x1080, as immediates in two
 * functions; everything else (depth, half and quarter size targets, light tiles) derives from them. */
static void nba14_resolution(unsigned char *image) {
    static const struct { uint32_t at; uint32_t want; uint8_t kind, height; } sites[] = {
        {0xac9d87, 1600, 0, 0}, {0xac9d8b, 900, 0, 1}, {0xac9d93, 1600, 0, 0}, {0xac9d9b, 900, 0, 1},
        {0xac9f0c, 1600, 0, 0}, {0xac9f16, 900, 0, 1},
        {0xb380f3, 1920, 1, 0}, {0xb380fc, 1080, 1, 1}, {0xb3811a, 1920, 1, 0}, {0xb38124, 1080, 1, 1},
        {0xa99609, 800, 2, 0}, {0xa9960f, 450, 2, 1}, {0xaa4977, 800, 2, 0}, {0xaa497d, 450, 2, 1},
        /* the mirror's depth, its size as the game asks for it, and the picture it is blurred through:
         * left at 800x450 they cut a larger mirror down to its upper left part */
        {0xa6f14f, 800, 2, 0}, {0xa6f16c, 450, 2, 1}, {0xa6f2e2, 800, 2, 0}, {0xa6f2e8, 450, 2, 1}, {0xa6f359, 800, 2, 0}, {0xa6f363, 450, 2, 1}};
    static const struct { uint32_t at; float want; uint8_t height; } area[] = {{0xa6f606, 800, 0}, {0xa6f610, 450, 1}};
    const int n = (int)(sizeof sites / sizeof sites[0]);
    uint32_t size[3][2] = {{1600, 900}, {1920, 1080}, {800, 450}};
    for (int i = 0; i < n; ++i) {
        uint32_t v; memcpy(&v, image + sites[i].at, 4);
        if (v != sites[i].want) { printf("NBA 14: unknown build (%#x), sizes left as they are\n", sites[i].at); return; }
    }
    for (int i = 0; i < 2; ++i) {
        if (memcmp(image + area[i].at, &area[i].want, 4)) { printf("NBA 14: unknown build (%#x), sizes left as they are\n", area[i].at); return; }
    }
    nba14_size("BB_NBA14_RENDER", &size[0][0], &size[0][1]);
    nba14_size("BB_NBA14_OUTPUT", &size[1][0], &size[1][1]);
    nba14_size("BB_NBA14_REFLECTIONS", &size[2][0], &size[2][1]);
    for (int i = 0; i < n; ++i) memcpy(image + sites[i].at, &size[sites[i].kind][sites[i].height], 4);
    for (int i = 0; i < 2; ++i) { const float v = (float)size[2][area[i].height]; memcpy(image + area[i].at, &v, 4); }
    printf("NBA 14: scene %ux%u, output %ux%u, reflections %ux%u\n", size[0][0], size[0][1], size[1][0], size[1][1], size[2][0], size[2][1]);
}
/* The players' shadow maps are 128 x 128, written in the code of their textures (the blur's, the
 * players' own; the depth goes with the blur's) and three times as a drawing area. The blur's step
 * and the clearing follow the texture. BB_NBA14_SHADOWS=512: four times finer each way. */
static void nba14_shadows(unsigned char *image) {
    static const uint32_t whole[] = {0xa72358, 0xa72362, 0xa739f7, 0xa739fe};
    static const uint32_t real[] = {0xa72572, 0xa72579, 0xa738b2, 0xa738b9, 0xa73cc2, 0xa73cc9};
    const char *e = getenv("BB_NBA14_SHADOWS");
    const unsigned long size = e ? strtoul(e, NULL, 10) : 0;
    const float was = 128, now = (float)size;
    const uint32_t want = 128, to = (uint32_t)size;
    if (!e || !*e || size == 128) return;
    if (size != 256 && size != 512 && size != 1024) { printf("NBA 14: BB_NBA14_SHADOWS=%s ignored (256, 512 or 1024)\n", e); return; }
    for (int i = 0; i < 4; ++i) if (memcmp(image + whole[i], &want, 4)) { printf("NBA 14: unknown build (%#x), shadows left as they are\n", whole[i]); return; }
    for (int i = 0; i < 6; ++i) if (memcmp(image + real[i], &was, 4)) { printf("NBA 14: unknown build (%#x), shadows left as they are\n", real[i]); return; }
    for (int i = 0; i < 4; ++i) memcpy(image + whole[i], &to, 4);
    for (int i = 0; i < 6; ++i) memcpy(image + real[i], &now, 4);
    printf("NBA 14: shadow maps %lux%lu\n", size, size);
}
/* A movie's sound joins the game's mixer (+0xc18100, a virtual): "Main_Mixer", or without it the
 * output's master (object +0x18, looked up when the object is made). The boot movie can come before
 * both exist; the master is then null and the game crashes (+0x1849110). Wait for one of them. */
static ABI void nba14_movie_audio(unsigned char *object) {
    typedef ABI void *(*Master)(void *output);
    typedef ABI void (*Start)(unsigned char *object);
    const Master master = (Master)(nba14_image + 0x184ef30);
    void *volatile *slot = (void *volatile *)(object + 0x18);
    int waited = 0, mixer = 0;
    for (; waited < 5000; ++waited) {
        const unsigned char *game_audio = *(unsigned char *volatile *)(nba14_image + 0x30d6a80);
        mixer = game_audio && ((volatile const unsigned char *)game_audio)[0x220];
        if (!*slot) *slot = master(*(void **)(object + 0x10));
        if (*slot || mixer) break;
        platform_sleep_ns(1000000);
    }
    printf("NBA 14: movie sound: mixer %s, master %s after %d ms\n", mixer ? "ready" : "missing", *slot ? "found" : "missing", waited);
    if (*slot || mixer) ((Start)(nba14_image + 0xc18100))(object);
}
/* Screens wider than 16:9: every view's matrices go through +0x5aa2f0 (view index, enabled, view,
 * projection, four floats). A 16:9 projection is widened to the scene's shape: more court at the
 * sides, nothing stretched. The game's own code is replaced whole (it only copies). */
static float nba14_wide_factor = 1;
static ABI void nba14_set_view(unsigned char *views, int index, int enabled, const float *view, const float *projection, int extra,
                               float a, float b, float near_z, float far_z) {
    unsigned char *v = views + 0xa0 + (int64_t)index * 0xb0;
    float p[16];
    memcpy(p, projection, sizeof p);
    static int notes;
    const float shape = p[5] != 0 ? p[0] / p[5] : 0;
    if (notes < 40 && getenv("BB_NBA14_CLOCKS")) {
        ++notes;
        printf("NBA 14 view %d (%d): %.4g %.4g near %.4g far %.4g, projection %.4g %.4g %.4g %.4g | %.4g %.4g %.4g %.4g | %.4g %.4g %.4g %.4g | %.4g %.4g %.4g %.4g\n", index, enabled, a, b, near_z, far_z,
               p[0], p[1], p[2], p[3], p[4], p[5], p[6], p[7], p[8], p[9], p[10], p[11], p[12], p[13], p[14], p[15]);
    }
    if (shape > 0.55f && shape < 0.575f) { p[0] *= nba14_wide_factor; p[8] *= nba14_wide_factor; if (b > 1.77f && b < 1.79f) b /= nba14_wide_factor; }
    if (index == 1) { ++nba14_views; if (memcmp(v + 0x10, view, 64)) ++nba14_view_moves; }
    v[0] = (unsigned char)enabled;
    memcpy(v + 0x10, view, 64);
    memcpy(v + 0x50, p, 64);
    memcpy(v + 0x90, &a, 4); memcpy(v + 0x94, &b, 4); memcpy(v + 0x98, &near_z, 4); memcpy(v + 0x9c, &far_z, 4);
    memcpy(v + 0xa0, &extra, 4);
}
/* Body builds. Every player's model has 24 shapes: belly, biceps, calves, chest, forearms, shoulders,
 * thighs and traps, each skinny, muscular and heavy. The numbers for them come from the player's
 * "BlendTargets" (+0xa8b3d0: key, two maps, out: 24 floats, in the order of the names' hashes). They
 * do reach the meshes, but they are timid, and a third of the players share theirs with another.
 *   <mods>/bodies.txt: lines "<head id> <24 numbers>": the player's own numbers. The character data
 *   beside it (attribdb/Common_Character_Vault.bin) names the head id in the key: 0xb0d0hhhh.
 *   BB_NBA14_BODIES=<n>: every player n times as far from the average, eased off towards +-1.6.
 * The game's function runs through a copy of its first 12 bytes. */
static ABI void (*nba14_body_original)(void *key, void *values, void *defaults, float **out);
static float nba14_body_gain = 1;
static float nba14_body_average[24] = {0.26f, 0.34f, 0.01f, 0.00f, 0.06f, 0.34f, 0.13f, 0.20f, 0.11f, 0.07f, 0.00f, 0.08f, 0.27f, 0.18f, 0.17f, 0.06f, 0.15f, 0.30f, 0.18f, 0.22f, 0.19f, 0.32f, 0.00f, 0.17f}; /* of 24 players of the game's own */
static struct { uint32_t id; float v[24]; } *nba14_body_table;
static int nba14_body_count;
static void nba14_body_load(void) {
    const char *mods = getenv("BB_NBA14_MODS");
    char path[600], line[600]; FILE *f; double sum[24] = {0};
    if (!mods || !*mods || (size_t)snprintf(path, sizeof path, "%s/bodies.txt", mods) >= sizeof path || !(f = fopen(path, "r"))) return;
    nba14_body_table = calloc(4096, sizeof *nba14_body_table);
    while (nba14_body_table && nba14_body_count < 4096 && fgets(line, sizeof line, f)) {
        char *q = line, *e; const unsigned long id = strtoul(q, &e, 10);
        if (e == q || id > 0xffff) continue;
        int i = 0;
        for (q = e; i < 24; ++i, q = e) { nba14_body_table[nba14_body_count].v[i] = strtof(q, &e); if (e == q) break; }
        if (i < 24) continue;
        for (i = 0; i < 24; ++i) sum[i] += (double)nba14_body_table[nba14_body_count].v[i];
        nba14_body_table[nba14_body_count++].id = (uint32_t)id;
    }
    fclose(f);
    if (nba14_body_count) for (int i = 0; i < 24; ++i) nba14_body_average[i] = (float)(sum[i] / nba14_body_count);
    printf("NBA 14: %d players' own bodies from %s\n", nba14_body_count, path);
}
static ABI void nba14_body(void *key, void *values, void *defaults, float **out) {
    const uint32_t *k = key;
    const float *own = NULL;
    if (k[1] >> 16 == 0xb0d0) {
        struct { uint32_t type, key; void *data; } any = {k[0], 0x95b0f2cd, NULL}; /* one of the game's: gives the names their places */
        for (int i = 0; i < nba14_body_count; ++i) if (nba14_body_table[i].id == (k[1] & 0xffff)) { own = nba14_body_table[i].v; break; }
        nba14_body_original(&any, values, defaults, out);
        printf("NBA 14 body: head %u%s\n", k[1] & 0xffff, own ? "" : ", no numbers for it");
    } else nba14_body_original(key, values, defaults, out);
    float *v = out[0];
    if (v) for (int i = 0; i < 24; ++i) {
        /* 12 and 16 are the calves, heavy and muscular: thicker than this they come through the socks */
        v[i] = nba14_body_average[i] + 1.6f * tanhf(nba14_body_gain * ((own ? own[i] : v[i]) - nba14_body_average[i]) / 1.6f);
        if (own && i == 16) { const float calf = 0.11f * v[12] + 0.08f * v[16]; if (calf > 0.06f) { v[12] *= 0.06f / calf; v[16] *= 0.06f / calf; } }
    }
    if (v) for (int i = 0; i < 24; ++i) {
        if (own) { /* his line in the table rides along in the last 12 bits, for his shorts */
            uint32_t b; const uint32_t line = (uint32_t)((own - nba14_body_table[0].v) / (long)(sizeof *nba14_body_table / sizeof(float)));
            if (fabsf(v[i]) < 1e-3f) v[i] = 1e-3f;
            memcpy(&b, v + i, 4); b = (b & ~0xfffu) | (line & 0xfff); memcpy(v + i, &b, 4);
        }
    }
}
/* Shorts. The game shapes a player's jersey cloth out of four (average, muscular, skinny, heavy), but
 * all players share one cloth for the shorts (+0xa5bdd0 gives it out). Every player gets a copy with
 * points of his own; the game's blender (+0x1d934c0) works out the cloth's rest lengths from them, so it
 * hangs, swings and meets the legs as before, and the pictures stay where they were on it.
 *   <mods>/shorts.txt, a line a player, what follows the numbers is a remark:
 *     <head id, 0 = everybody else> <length> <fit> <opening left> <opening right> <flare> <waist> <slit> <roll>
 *     <head id> <name of a preset below>
 *     length 0 (middle of the thigh) .. 100 (below the knee); LIVE 14's own is 72
 *     fit, openings 0 (slim) .. 100 (loose), 75 is LIVE 14's; flare 0 .. 100
 *     waist, slit (at the sides), roll (of the waistband): inches */
#define NBA14_SHORTS 8
static const struct { const char *name; float v[NBA14_SHORTS]; } nba14_shorts_presets[] = {
    {"extra-short", {12, 38, 38, 38, 0, 0, 0, 0}}, {"above-knee", {48, 40, 40, 40, 0, 0, 0, 0}},
    {"knee", {66, 55, 55, 55, 0, 0, 0, 0}},        {"below-knee", {84, 72, 72, 72, 0, 0, 0, 0}},
    {"baggy", {88, 98, 98, 98, 30, 0, 0, 0}},      {"slim", {46, 12, 12, 12, 0, 0, 0, 0}},
    {"rolled", {48, 40, 40, 40, 0, 0, 0, 1.5f}},   {"high-waist", {46, 40, 40, 40, 0, 1.5f, 0, 0}}};
static struct { uint32_t id; float v[NBA14_SHORTS]; } *nba14_shorts_table;
static int nba14_shorts_count;
/* The jersey (jersey.txt in the mods folder, eight numbers, inches): how far the shorts and the tucked edge go up, how far the
 * jersey hangs over the band in front, how much more at the hips, how far it stands out, how deep its folds are; how far
 * below the chest the change starts; shoulders and arm holes: how much closer they lie, and which share of the room to move they lose (0 .. 1). A ninth number, not needed: how much more room to move chest and belly get (1 = twice LIVE 14's). A tenth and an eleventh: the outer tips of the straps, which stood up over a hanging arm: the share
 * of their room they lose, and the share of them that goes with the upper arm. Without the file everything stays as LIVE 14 has it. */
static struct { float up, hang, hips, out, fold, from, close, tight, move, still, drape; int on; } nba14_jersey;
static void nba14_jersey_load(void) {
    const char *mods = getenv("BB_NBA14_MODS"); char path[600]; FILE *f;
    if (!mods || !*mods || (size_t)snprintf(path, sizeof path, "%s/jersey.txt", mods) >= sizeof path || !(f = fopen(path, "r"))) return;
    char line[300]; float v[11]; int got;
    while (fgets(line, sizeof line, f)) if ((got = sscanf(line, "%f %f %f %f %f %f %f %f %f %f %f", v, v + 1, v + 2, v + 3, v + 4, v + 5, v + 6, v + 7, v + 8, v + 9, v + 10)) >= 8) {
        int fine = v[7] <= 1; for (int i = 0; i < 8; ++i) if (!(v[i] >= 0 && v[i] <= 12)) fine = 0;
        if (fine) { nba14_jersey.up = v[0] / 12; nba14_jersey.hang = v[1] / 12; nba14_jersey.hips = v[2] / 12; nba14_jersey.out = v[3] / 12; nba14_jersey.fold = v[4] / 12; nba14_jersey.from = v[5] / 12; nba14_jersey.close = v[6] / 12; nba14_jersey.tight = v[7]; nba14_jersey.move = got > 8 && v[8] >= 0 && v[8] <= 3 ? v[8] : 0; nba14_jersey.still = got > 9 && v[9] >= 0 && v[9] <= 1 ? v[9] : 0; nba14_jersey.drape = got > 10 && v[10] >= 0 && v[10] <= 1 ? v[10] : 0; nba14_jersey.on = 1; }
    }
    fclose(f);
    if (nba14_jersey.on) printf("NBA 14: jerseys: waist up %.1f, hang %.1f and %.1f at the hips, out %.1f, folds %.1f inches\n", (double)nba14_jersey.up * 12, (double)nba14_jersey.hang * 12, (double)nba14_jersey.hips * 12, (double)nba14_jersey.out * 12, (double)nba14_jersey.fold * 12);
}
/* Points of the common cloth: 28 of them (at 3.75 feet) are held inside the shorts, the next row (3.77) is the edge of what hangs over. */
#define NBA14_JERSEY_POINTS 466
#define NBA14_JERSEY_HELD 28
static void nba14_jersey_point(uint32_t i, float seed, float *p) {
    const float up = nba14_jersey.up, y = p[1], a = atan2f(p[0], p[2] + 0.085f), c = cosf(a), side = sinf(a) * sinf(a), top = 4.47f - nba14_jersey.from;
    if (i < NBA14_JERSEY_HELD) { p[1] += up; return; }
    if (y >= top) return; /* the shoulders: nba14_jersey_position */
    /* unequal on purpose: no two sides and no two players hang alike */
    const float f = (0.40f * cosf(4 * a + 1.1f + seed * 1.7f) + 0.75f * cosf(7 * a + 2.9f + seed * 4.0f) + 0.55f * cosf(9 * a + 0.4f + seed * 6.3f) + 0.45f * cosf(11 * a + 5.1f + seed * 8.6f)) / 1.3f;
    float t = (y - 3.775f) / (top - 3.775f); if (t < 0) t = 0;
    const float low = 3.86f + up - nba14_jersey.hang - nba14_jersey.hips * side - (c < 0 ? 0.010f * c * c : 0) - 0.9f * nba14_jersey.fold * f, b = (t - 0.17f) / 0.26f, e = t / 0.50f;
    const float out = nba14_jersey.out * (1 + 1.5f * side + (c < 0 ? 0.6f * c * c : 0)) * expf(-b * b) + nba14_jersey.fold * f * expf(-e * e);
    p[1] = low + (top - low) * t; p[0] += sinf(a) * out; p[2] += c * out;
}
/* Another look with every game: shorts between 48 and 53 long (Drew, 29 Dec; 44 to 46 before), a little slimmer or wider, now and then rolled once. Whom the user has
 * changed himself stays as he is (nba14_editor.h). Off in the menu: everybody as shorts.txt has him. */
volatile int nba14_random_look = 1;
static int nba14_edited_shorts(uint32_t id);
static uint64_t nba14_game_seed(void);
static void nba14_random_shorts(uint32_t id, float *v) {
    uint64_t h = (nba14_game_seed() ^ id * 0x9e3779b97f4a7c15ull); float r[4];
    for (int i = 0; i < 4; ++i) { h ^= h >> 30; h *= 0xbf58476d1ce4e5b9ull; h ^= h >> 27; h *= 0x94d049bb133111ebull; h ^= h >> 31; r[i] = (float)(h >> 40) / 16777216.0f; }
    v[0] = 48 + 5 * r[0]; v[1] = 34 + 14 * r[1]; v[2] = v[3] = v[1] - 3 + 6 * r[2]; if (r[3] > 0.86f) v[7] = 0.7f;
}
static void nba14_shorts_load(void) {
    nba14_jersey_load();
    const char *mods = getenv("BB_NBA14_MODS");
    char path[600], line[600]; FILE *f;
    if (!mods || !*mods || (size_t)snprintf(path, sizeof path, "%s/shorts.txt", mods) >= sizeof path || !(f = fopen(path, "r"))) return;
    nba14_shorts_table = calloc(4096, sizeof *nba14_shorts_table);
    while (nba14_shorts_table && nba14_shorts_count < 4096 && fgets(line, sizeof line, f)) {
        char *q = line, *e; const unsigned long id = strtoul(q, &e, 10); int i = 0;
        if (e == q || id > 0xffff) continue;
        for (size_t k = 0; k < sizeof nba14_shorts_presets / sizeof *nba14_shorts_presets; ++k) {
            const char *const name = nba14_shorts_presets[k].name; const size_t n = strlen(name); const char *w = e + strspn(e, " \t");
            if (!strncmp(w, name, n) && strchr(" \t\r\n", w[n])) { memcpy(nba14_shorts_table[nba14_shorts_count].v, nba14_shorts_presets[k].v, sizeof nba14_shorts_presets[k].v); i = NBA14_SHORTS; }
        }
        for (q = e; i < NBA14_SHORTS; ++i, q = e) { nba14_shorts_table[nba14_shorts_count].v[i] = strtof(q, &e); if (e == q) break; }
        if (i < NBA14_SHORTS) { printf("NBA 14: shorts.txt: not understood: %s", line); continue; }
        static const float most[NBA14_SHORTS] = {100, 100, 100, 100, 100, 3, 4, 3};
        for (i = 0; i < NBA14_SHORTS; ++i) { float *const x = nba14_shorts_table[nba14_shorts_count].v + i; if (!(*x >= 0)) *x = 0; if (*x > most[i]) *x = most[i]; }
        nba14_shorts_table[nba14_shorts_count++].id = (uint32_t)id;
    }
    fclose(f);
    printf("NBA 14: shorts for %d players from %s\n", nba14_shorts_count, path);
}
static float nba14_unit(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
/* s: a line of shorts.txt; thigh: how much thicker than the common one the player's is, feet.
 * The waist is at 3.86 feet, the crotch at about 3.0, the hem at 2.04. */
static void nba14_shorts_point(const float *s, float thigh, float *p) {
    const float side = p[0] < 0 ? -1.0f : 1.0f, down = nba14_unit((3.45f - p[1]) / (3.45f - 2.04f));
    const float leg = nba14_unit((3.0f - p[1]) / 0.35f), hem = nba14_unit((3.0f - p[1]) / (3.0f - 2.04f));
    const float width = 1 + (s[1] - 75) * 0.0050f, open = 1 + ((side < 0 ? s[2] : s[3]) - 75) * 0.0050f;
    const float hips = 1 + (width - 1) * 0.35f * down, k = (width * (1 - hem) + open * hem) * (1 + s[4] * 0.0025f * hem * hem);
    const float cx = side * 0.45f, cz = -0.13f, out = (p[0] - cx) * side, turn = out / (sqrtf(out * out + (p[2] - cz) * (p[2] - cz)) + 1e-4f);
    const float top = nba14_unit(1 - (3.86f - p[1]) / 0.22f);
    /* the length is taken out between hip and hem; the last inches with their stripe move as one */
    p[1] += s[6] / 12 * nba14_unit((turn - 0.7f) / 0.28f) * powf(hem, 5) + ((72 - s[0]) * (0.115f / 12) + s[7] / 12) * nba14_unit(down / 0.9f) + (s[5] / 12 + nba14_jersey.up) * (1 - nba14_unit((3.86f - p[1]) / 0.5f));
    if (leg > 0) { /* narrower or wider about the thigh, never into it */
        const float low = 2.8f - p[1], ax = side * (0.33f + 0.065f * nba14_unit(low)), az = -0.055f + 0.02f * nba14_unit(low);
        const float x = p[0] - ax, z = p[2] - az, r = sqrtf(x * x + z * z) + 1e-5f, skin = 0.285f - 0.11f * (low > 0 ? low : 0) + thigh + 0.030f;
        float q = r * (1 + (k - 1) * leg);
        if (q < skin && q < r) q = skin < r ? skin : r;
        p[0] = ax + x * q / r; p[2] = az + z * q / r;
    }
    if (leg < 1) { p[0] *= 1 + (hips - 1) * (1 - leg); p[2] = cz + (p[2] - cz) * (1 + (hips - 1) * (1 - leg)); }
    if (s[7] > 0) { p[0] *= 1 + 0.02f * s[7] * top; p[2] = cz + (p[2] - cz) * (1 + 0.02f * s[7] * top); } /* the folded band is thicker */
}
/* A point that sits higher now also moves with the bones of its new place: without that the cloth buckles when he crouches. */
typedef struct { float share[6]; uint16_t bone[6]; } nba14_ties;
/* below: only points under this height (a jersey's shoulders keep their bones) */
static void nba14_shorts_bones(const float *was, const float *now, const nba14_ties *from, nba14_ties *to, uint32_t points, float below) {
    for (uint32_t i = 0; i < points; ++i) {
        const float y = now[i * 4 + 1], *at = was + i * 4; float sum[128] = {0}, all = 0;
        if (at[1] > below) continue;
        for (uint32_t k = 0; k < points; ++k) {
            const float *o = was + k * 4;
            if ((o[0] < -0.02f && at[0] > 0.02f) || (o[0] > 0.02f && at[0] < -0.02f)) continue;
            const float dx = o[0] - at[0], dy = o[1] - y, dz = o[2] - at[2], d = dx * dx + dy * dy * 4 + dz * dz;
            if (d > 0.25f) continue;
            const float w = 1 / (d * d + 1e-9f);
            for (int b = 0; b < 6; ++b) if (from[k].share[b] > 0 && from[k].bone[b] < 128) { sum[from[k].bone[b]] += w * from[k].share[b]; all += w * from[k].share[b]; }
        }
        if (all <= 0) continue;
        nba14_ties t; memset(&t, 0, sizeof t); float kept = 0;
        for (int b = 0; b < 6; ++b) { int most = 0; for (int j = 1; j < 128; ++j) if (sum[j] > sum[most]) most = j; if (sum[most] / all < 0.004f) break; t.bone[b] = (uint16_t)most; t.share[b] = sum[most]; kept += sum[most]; sum[most] = 0; }
        for (int b = 0; b < 6; ++b) t.share[b] /= kept;
        to[i] = t;
    }
}
/* The outer tips of the straps: a hanging arm takes the shoulder down with it, the strap has to follow. 15, 14 and 18: the left
 * shoulder's bones and the upper arm's; 2, 8 and 9 the right one's. BB_NBA14_TIPS="still drape still drape": left and right side, to compare. */
static void nba14_jersey_tips(const float *at, uint32_t points, unsigned char *rooms, nba14_ties *ties) {
    float v[4] = {nba14_jersey.still, nba14_jersey.drape, nba14_jersey.still, nba14_jersey.drape}; const char *e = getenv("BB_NBA14_TIPS");
    if (e && *e) sscanf(e, "%f %f %f %f", v, v + 1, v + 2, v + 3);
    unsigned char *room; uint32_t many; memcpy(&many, rooms + 12, 4); memcpy(&room, rooms, 8);
#define TIP(p) (nba14_unit((fabsf((p)[0]) - 0.30f) / 0.15f) * nba14_unit(((p)[1] - 5.10f) / 0.15f))
    for (uint32_t k = 0; k < many && k < 600; ++k) { uint16_t p; float feet; memcpy(&p, room + k * 8, 2); memcpy(&feet, room + k * 8 + 4, 4); if (p < points && feet > 0 && feet < 1) { feet *= 1 - v[at[p * 4] > 0 ? 0 : 2] * TIP(at + p * 4); memcpy(room + k * 8 + 4, &feet, 4); } }
    for (uint32_t i = 0; i < points; ++i) {
        const float *p = at + i * 4, f = v[p[0] > 0 ? 1 : 3] * TIP(p); const uint16_t arm = p[0] > 0 ? 18 : 9; int slot = -1, least = 0;
        if (f <= 0) continue;
        for (int b = 0; b < 6; ++b) { if (ties[i].share[b] > 0 && ties[i].bone[b] == arm) slot = b; if (ties[i].share[b] < ties[i].share[least]) least = b; }
        if (slot < 0) { const float lost = ties[i].share[least]; slot = least; ties[i].share[slot] = 0; ties[i].bone[slot] = arm; if (lost < 1) for (int b = 0; b < 6; ++b) ties[i].share[b] /= 1 - lost; }
        for (int b = 0; b < 6; ++b) ties[i].share[b] *= 1 - f;
        ties[i].share[slot] += f;
    }
#undef TIP
}
typedef struct { void *const *table; const float *shape; float thigh; const float *normals; } nba14_provider;
static ABI float *nba14_shorts_position(float *out, nba14_provider *self, uint32_t i, float **in) { (void)i; memcpy(out, *in, 12); nba14_shorts_point(self->shape, self->thigh, out); return out; }
/* 0 at the chest, 1 round the arm holes and on the shoulders */
static float nba14_jersey_arms(const float *p) { return nba14_unit((p[1] - 4.45f) / 0.35f) * nba14_unit((fabsf(p[0]) - 0.22f) / 0.16f); }
static ABI float *nba14_jersey_position(float *out, nba14_provider *self, uint32_t i, float **in) { /* i is not the point's number: found by its place */
    uint32_t k = 0; (void)i; memcpy(out, *in, 12);
    while (k < NBA14_JERSEY_POINTS && memcmp(self->shape + k * 4, out, 12)) ++k;
    if (k == NBA14_JERSEY_POINTS) return out;
    /* most of all under the arms: LIVE 14's jersey stands so wide there that a hanging arm goes through it */
    const float under = nba14_unit((fabsf(out[0]) - 0.36f) / 0.10f) * nba14_unit((out[1] - 4.25f) / 0.30f) * nba14_unit((5.05f - out[1]) / 0.20f);
    const float arms = nba14_jersey.close * (nba14_jersey_arms(out) + 4 * under); if (arms > 0) for (int j = 0; j < 3; ++j) out[j] -= self->normals[k * 4 + j] * arms;
    nba14_jersey_point((uint32_t)k, self->thigh, out); return out;
}
static ABI float *nba14_shorts_normal(float *out, nba14_provider *self, uint32_t i, float **in) { (void)self; (void)i; memcpy(out, *in, 12); return out; }
static ABI float nba14_shorts_number(nba14_provider *self, uint32_t i, float **in) { (void)self; (void)i; return **in; }
static ABI unsigned char *(*nba14_cloth_original)(unsigned char *, uint32_t *, unsigned char *, unsigned char *);
/* BB_NBA14_CLOTHLOG=1: every cloth given out, and whether anything changes under it afterwards. */
static int nba14_cloth_log;
static struct { unsigned char *cloth; uint32_t points, sum[3], told, load; } nba14_cloth_seen[2048];
static volatile uint32_t nba14_cloth_seen_count;
static uint32_t nba14_sum(const void *p, size_t n) { const unsigned char *q = p; uint32_t h = 2166136261u; while (q && n--) h = (h ^ *q++) * 16777619u; return h; }
static void nba14_cloth_sums(unsigned char *c, uint32_t points, uint32_t *sum) {
#define N14(p, o) (*(unsigned char **)((unsigned char *)(p) + (o)))
    unsigned char *at = N14(c, 0x50), *next = N14(c, 0x98), *ties = N14(c, 0xa0);
    sum[0] = at ? nba14_sum(N14(at, 0), points * 16) : 0;
    next = next ? N14(next, 0) : NULL;
    sum[1] = next ? nba14_sum(N14(next, 8), points * 6) : 0;
    sum[2] = nba14_sum(ties, points * 36);
#undef N14
}
#ifdef _WIN32
static int nba14_readable(const void *p) { MEMORY_BASIC_INFORMATION m; return p && VirtualQuery(p, &m, sizeof m) && m.State == MEM_COMMIT && !(m.Protect & (PAGE_NOACCESS | PAGE_GUARD)); }
static uint32_t nba14_thread(void) { return (uint32_t)GetCurrentThreadId(); }
#else
static int nba14_readable(const void *p) { return p != NULL; }
static uint32_t nba14_thread(void) { return 0; }
#endif
static void *nba14_cloth_watch(void *arg) {
    (void)arg;
    for (;;) {
        platform_sleep_ns(1000000000);
        const uint32_t n = __atomic_load_n(&nba14_cloth_seen_count, __ATOMIC_ACQUIRE);
        for (uint32_t i = 0; i < n && i < 2048; ++i) {
            uint32_t now[3]; unsigned char *c = nba14_cloth_seen[i].cloth;
            if (!c || nba14_cloth_seen[i].told) continue;
            if (!nba14_readable(c) || !nba14_readable(*(void **)(c + 0x50)) || !nba14_readable(*(void **)(c + 0x98)) || !nba14_readable(*(void **)(c + 0xa0))
                || !nba14_readable(**(void ***)(c + 0x50)) || !nba14_readable(**(void ***)(c + 0x98))) { nba14_cloth_seen[i].told = 1; printf("NBA 14 cloth watch: #%u %p is gone\n", i, (void *)c); continue; }
            nba14_cloth_sums(c, nba14_cloth_seen[i].points, now);
            if (memcmp(now, nba14_cloth_seen[i].sum, sizeof now)) { nba14_cloth_seen[i].told = 1; printf("NBA 14 cloth watch: #%u %p changed: points %d neighbours %d bones %d\n", i, (void *)c, now[0] != nba14_cloth_seen[i].sum[0], now[1] != nba14_cloth_seen[i].sum[1], now[2] != nba14_cloth_seen[i].sum[2]); }
        }
    }
    return NULL;
}
static void nba14_cloth_note(unsigned char *manager, uint32_t key, unsigned char *cloth, unsigned char *common, uint32_t id, uint32_t points) {
    const uint32_t i = __atomic_fetch_add(&nba14_cloth_seen_count, 1, __ATOMIC_ACQ_REL);
    uint32_t was[3]; nba14_cloth_sums(common, points, was);
    if (i >= 2048) return;
    nba14_cloth_seen[i].points = points; nba14_cloth_sums(cloth, points, nba14_cloth_seen[i].sum); __atomic_store_n(&nba14_cloth_seen[i].cloth, cloth, __ATOMIC_RELEASE);
    printf("NBA 14 cloth note: #%u thread %u key %08x player %u cloth %p from %p sums %08x %08x %08x from %08x %08x %08x; users %u, made %u\n", i, nba14_thread(), key, id, (void *)cloth, (void *)common,
        nba14_cloth_seen[i].sum[0], nba14_cloth_seen[i].sum[1], nba14_cloth_seen[i].sum[2], was[0], was[1], was[2], *(uint32_t *)(manager + 0xc0), (uint32_t)((*(uint64_t *)(manager + 0x78) - *(uint64_t *)(manager + 0x70)) / 8));
}
/* The drawn mesh hangs on the cloth's triangles as they are when the player's cloth is made
 * (+0xa5d880, right after +0xa5bdd0). It was modelled on the common cloth, so that is what it has to be
 * tied to; tied to the new shape it would keep its old one. */
static struct { unsigned char *cloth, *common; } nba14_cloths[4096];
static ABI void (*nba14_dress_original)(unsigned char *, void *, unsigned char *);
static ABI void nba14_dress(unsigned char *self, void *arg, unsigned char *cloth) {
    const uint32_t k = (uint32_t)((uintptr_t)cloth >> 4) & 4095;
    unsigned char *common = nba14_cloths[k].cloth == cloth ? nba14_cloths[k].common : NULL, *ties;
    nba14_dress_original(self, arg, cloth);
    if (nba14_cloth_log) printf("NBA 14 dress: thread %u cloth %p from %p\n", nba14_thread(), (void *)cloth, (void *)common);
    if (!common) return;
    memcpy(&ties, self + 0x10, 8);
    ((ABI void (*)(void *))(void *)(nba14_image + 0x1d9e8e0))(ties);
    memset(self + 0x10, 0, 8);
    ((ABI void (*)(void *, void *, void *))(void *)(nba14_image + 0x1d9cfd0))(self + 0x10, *(void **)(cloth + 0x98), *(void **)(common + 0x50));
}
static unsigned char *nba14_cloth_shaped(unsigned char *manager, uint32_t *key, unsigned char *names, unsigned char *numbers, unsigned char **common) {
    unsigned char *const image = nba14_image, *was = nba14_cloth_original(manager, key, names, numbers);
    *common = was;
    static void *const table[6] = {NULL, NULL, (void *)nba14_shorts_position, (void *)nba14_shorts_normal, (void *)nba14_shorts_number, (void *)nba14_shorts_number};
    static void *const jersey_table[6] = {NULL, NULL, (void *)nba14_jersey_position, (void *)nba14_shorts_normal, (void *)nba14_shorts_number, (void *)nba14_shorts_number};
    static volatile uint32_t shown;
    float low = 1e9f, high = -1e9f, wide = 0; const float *shape = NULL; uint32_t line = 0, b, points; int i, own = 1;
    if (!was || !nba14_shorts_count) return was;
#define N14(p, o) (*(unsigned char **)((unsigned char *)(p) + (o)))
    const float *at = (const float *)N14(N14(was, 0x50), 0); points = *(uint32_t *)(N14(was, 0x50) + 12);
    for (uint32_t k = 0; k < points; ++k) { if (at[k * 4 + 1] < low) low = at[k * 4 + 1]; if (at[k * 4 + 1] > high) high = at[k * 4 + 1]; if (fabsf(at[k * 4]) > wide) wide = fabsf(at[k * 4]); }
    for (i = 0; i < 24; ++i) { memcpy(&b, numbers + i * 16, 4); if (!i) line = b & 0xfff; else if ((b & 0xfff) != line) own = 0; }
    const uint32_t id = own && (int)line < nba14_body_count ? nba14_body_table[line].id : 0;
    const uint32_t n = __atomic_fetch_add(&shown, 1, __ATOMIC_RELAXED);
    if (n < 60) printf("NBA 14 cloth %08x: %u points, %.2f to %.2f feet, player %u\n", key[0], points, (double)low, (double)high, id);
    const int jersey = nba14_jersey.on && points == NBA14_JERSEY_POINTS && low > 3.6f && low < 3.9f && high > 5.2f;
    if (!jersey && !(low > 1.95f && low < 2.15f && high > 3.8f && high < 3.95f && wide < 1.2f)) return was; /* neither shorts nor a jersey */
    for (i = 0; i < nba14_shorts_count; ++i) { if (nba14_shorts_table[i].id == id) { shape = nba14_shorts_table[i].v; break; } if (!nba14_shorts_table[i].id) shape = nba14_shorts_table[i].v; }
    float own_look[NBA14_SHORTS];
    if (shape && !jersey && id && nba14_random_look && !nba14_edited_shorts(id)) { memcpy(own_look, shape, sizeof own_look); nba14_random_shorts(id, own_look); shape = own_look; }
    if (!shape) return was;
    /* as +0xa5bdd0 does it for jerseys */
    unsigned char *heap = ((ABI unsigned char *(*)(const char *))(void *)(image + 0x7240b0))("Render");
    ABI void *(*const take)(void *, size_t, const char *, uint32_t) = (ABI void *(*)(void *, size_t, const char *, uint32_t))(void *)N14(N14(heap, 0), 0x10);
    ABI void (*const give)(void *, void *, size_t) = (ABI void (*)(void *, void *, size_t))(void *)N14(N14(heap, 0), 0x20);
    struct { unsigned char *begin, *end, *cap; void *heap; uint32_t flags, pad; } from = {NULL, NULL, NULL, heap, 0, 0}, share = {NULL, NULL, NULL, heap, 0, 0};
    float ones[256]; for (i = 0; i < 256; ++i) ones[i] = 1;
    share.begin = (unsigned char *)ones; share.end = share.cap = (unsigned char *)(ones + 256);
    float build[24]; for (i = 0; i < 24; ++i) build[i] = !id ? nba14_body_average[i] : nba14_body_average[i] + 1.6f * tanhf(nba14_body_gain * (nba14_body_table[line].v[i] - nba14_body_average[i]) / 1.6f);
    nba14_provider mine = {table, shape, 0.040f * build[1] + 0.015f * build[5] - 0.015f * build[3], NULL}; /* thighs: heavy, muscular, skinny */
    if (!(mine.thigh > -0.02f)) mine.thigh = -0.02f; if (mine.thigh > 0.08f) mine.thigh = 0.08f;
    if (jersey) { mine.table = jersey_table; mine.shape = at; mine.normals = (const float *)N14(N14(was, 0x58), 0); mine.thigh = (float)(id % 97) * 0.13f; }
    unsigned char *copy = take(heap, 0xc0, NULL, 1);
    if (!copy) return was;
    ((ABI void (*)(void *))(void *)(image + 0x1d87a00))(copy);
    ((ABI char (*)(void *, void *))(void *)(image + 0x1d922d0))(&from, was);
    const int ok = from.begin != from.end && ((ABI char (*)(void *, void *, void *, void *))(void *)(image + 0x1d934c0))(&from, copy, &mine, &share);
    for (unsigned char *e = from.begin; e != from.end; e += 0x30) if (N14(e, 8)) { void *h = N14(e, 0x20); ((ABI void (*)(void *, void *, size_t))(void *)N14(N14(h, 0), 0x20))(h, N14(e, 8), (size_t)(N14(e, 0x18) - N14(e, 8))); }
    if (ok) nba14_shorts_bones(at, (const float *)N14(N14(copy, 0x50), 0), (const nba14_ties *)N14(was, 0xa0), (nba14_ties *)N14(copy, 0xa0), points, jersey ? 4.47f - nba14_jersey.from : 100.0f);
    if (ok && jersey && (nba14_jersey.tight > 0 || nba14_jersey.move > 0)) { /* how far every point may leave its place: pairs (point, point, feet) */
        unsigned char *room = N14(copy, 0x78); uint32_t many; memcpy(&many, room + 12, 4); room = N14(room, 0);
        for (uint32_t k = 0; k < many && k < 600; ++k) { uint16_t p; float feet; memcpy(&p, room + k * 8, 2); memcpy(&feet, room + k * 8 + 4, 4); if (p < points && feet > 0 && feet < 1) { feet *= 1 - nba14_jersey.tight * nba14_jersey_arms(at + p * 4) * nba14_unit((at[p * 4 + 1] - 4.98f) / 0.22f); /* not under the arm: there the edge would stick to it */ feet *= 1 + nba14_jersey.move * nba14_unit((5.15f - at[p * 4 + 1]) / 0.75f); memcpy(room + k * 8 + 4, &feet, 4); } }
    }
    if (ok && jersey) nba14_jersey_tips(at, points, N14(copy, 0x78), (nba14_ties *)N14(copy, 0xa0));
    if (from.begin) give(heap, from.begin, (size_t)(from.cap - from.begin));
    /* the manager frees it with the jerseys' */
    ((ABI void (*)(void *, void *))(void *)(image + 0x467f30))(manager + 0xc8, image + 0x2fb9680);
    if (*(uint64_t *)(manager + 0x78) < *(uint64_t *)(manager + 0x80)) { memcpy(N14(manager, 0x78), &copy, 8); N14(manager, 0x78) += 8; }
    else ((ABI void (*)(void *, void *))(void *)(image + 0x1f2fae0))(manager + 0x70, &copy);
    ((ABI void (*)(void *))(void *)(image + 0x4680c0))(manager + 0xc8);
    if (jersey && nba14_cloth_log) { static int once; if (!once++) for (int o = 0x50; o < 0xc0; o += 8) { /* the copy beside its model: what differs, and where */
        const unsigned char *a = N14(was, o), *c = N14(copy, o); if (!nba14_readable(a) || !nba14_readable(c)) continue;
        if (o < 0x90) { uint32_t na, nc; memcpy(&na, a + 12, 4); memcpy(&nc, c + 12, 4); a = N14(a, 0); c = N14(c, 0); if (!nba14_readable(a) || !nba14_readable(c)) continue;
            const uint32_t size = o < 0x60 ? 16 : 8; uint32_t many = 0; printf("NBA 14 copy +%02x: %u and %u\n", o, na, nc);
            for (uint32_t k = 0; k < na && k < nc; ++k) if (memcmp(a + k * size, c + k * size, size)) { float f[4], g[4]; memcpy(f, a + k * size, 16); memcpy(g, c + k * size, 16); const uint32_t p = o < 0x60 ? k : *(const uint16_t *)(a + k * size); if (p < points && at[p * 4 + 1] > 4.6f && ++many <= 6) printf("   %u (point %u at %.2f %.2f %.2f): %.4f %.4f %.4f / %.4f %.4f %.4f\n", k, p, (double)at[p * 4], (double)at[p * 4 + 1], (double)at[p * 4 + 2], (double)f[0], (double)f[1], (double)f[2], (double)g[0], (double)g[1], (double)g[2]); }
            printf("   %u above the waist differ\n", many);
        } else if (o == 0xa0) { uint32_t many = 0; for (uint32_t k = 0; k < points; ++k) if (memcmp(a + k * 36, c + k * 36, 36)) { if (at[k * 4 + 1] > 4.6f && ++many <= 6) { const nba14_ties *t = (const nba14_ties *)a + k, *u = (const nba14_ties *)c + k; printf("   ties of %u at %.2f %.2f: %.2f*%u %.2f*%u / %.2f*%u %.2f*%u\n", k, (double)at[k * 4], (double)at[k * 4 + 1], (double)t->share[0], t->bone[0], (double)t->share[1], t->bone[1], (double)u->share[0], u->bone[0], (double)u->share[1], u->bone[1]); } } printf("NBA 14 copy +a0: %u differ\n", many); }
        else if (o == 0xa8) printf("NBA 14 copy +a8: %s\n", memcmp(a, c, 40) ? "DIFFERS" : "same");
        else if (o == 0xb8) { const float *f, *g; memcpy(&f, a, 8); memcpy(&g, c, 8); for (int k = 0; k < 20; ++k) printf(" %.3f/%.3f", (double)f[k], (double)g[k]); const uint32_t *h, *j; memcpy(&h, a + 8, 8); memcpy(&j, c + 8, 8); for (int k = 0; k < 8; ++k) printf(" %u/%u", h[k], j[k]); printf("\n"); }
    } }
    if (n < 60 && jersey) { const float *now = (const float *)N14(N14(copy, 0x50), 0); printf("NBA 14 jersey: player %u: edge %.3f was %.3f, held %.3f%s\n", id, (double)now[196 * 4 + 1], (double)at[196 * 4 + 1], (double)now[4 + 1], ok ? "" : ", FAILED"); }
    else if (n < 60) printf("NBA 14 shorts: player %u: length %.0f, fit %.0f%s\n", id, (double)shape[0], (double)shape[1], ok ? "" : ", FAILED");
    return ok ? copy : was;
#undef N14
}
static ABI unsigned char *nba14_cloth(unsigned char *manager, uint32_t *key, unsigned char *names, unsigned char *numbers) {
    unsigned char *common = NULL, *cloth = nba14_cloth_shaped(manager, key, names, numbers, &common);
    if (nba14_cloth_log && cloth) { uint32_t b; memcpy(&b, numbers, 4); b &= 0xfff; nba14_cloth_note(manager, key[0], cloth, common, (int)b < nba14_body_count ? nba14_body_table[b].id : 0, *(uint32_t *)(*(unsigned char **)(cloth + 0x50) + 12)); }
    const uint32_t k = (uint32_t)((uintptr_t)cloth >> 4) & 4095;
    nba14_cloths[k].common = cloth != common ? common : NULL; nba14_cloths[k].cloth = cloth;
    return cloth;
}
static void nba14_shorts(unsigned char *image) {
    static const unsigned char want[17] = {0x55, 0x48, 0x89, 0xe5, 0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x53, 0x48, 0x81, 0xec, 0xd8};
    unsigned char *at = image + 0xa5bdd0, *q;
    nba14_shorts_load();
    { const char *e = getenv("BB_NBA14_CLOTHLOG"); nba14_cloth_log = e && *e == '1'; }
    if (!nba14_shorts_count && !nba14_cloth_log) return;
    if (nba14_cloth_log) { pthread_t t; if (pthread_create(&t, NULL, nba14_cloth_watch, NULL) == 0) pthread_detach(t); }
    if (memcmp(at, want, sizeof want) || memcmp(image + 0xa5d880, want, 12)) { printf("NBA 14: unknown build, shorts left as they are\n"); return; }
    if (!(q = platform_map_anonymous(4096, PROT_READ | PROT_WRITE | PROT_EXEC))) return;
    const uint64_t back = (uint64_t)(uintptr_t)at + 12, to = (uint64_t)(uintptr_t)nba14_cloth;
    memcpy(q, at, 12); q[12] = 0x49; q[13] = 0xbb; memcpy(q + 14, &back, 8); q[22] = 0x41; q[23] = 0xff; q[24] = 0xe3;
    nba14_cloth_original = (ABI unsigned char *(*)(unsigned char *, uint32_t *, unsigned char *, unsigned char *))q;
    at[0] = 0x48; at[1] = 0xb8; memcpy(at + 2, &to, 8); at[10] = 0xff; at[11] = 0xe0;
    unsigned char *on = image + 0xa5d880, *r = q + 64;
    const uint64_t on_back = (uint64_t)(uintptr_t)on + 12, on_to = (uint64_t)(uintptr_t)nba14_dress;
    memcpy(r, on, 12); r[12] = 0x49; r[13] = 0xbb; memcpy(r + 14, &on_back, 8); r[22] = 0x41; r[23] = 0xff; r[24] = 0xe3;
    nba14_dress_original = (ABI void (*)(unsigned char *, void *, unsigned char *))r;
    on[0] = 0x48; on[1] = 0xb8; memcpy(on + 2, &on_to, 8); on[10] = 0xff; on[11] = 0xe0;
}
static void nba14_bodies(unsigned char *image) {
    static const unsigned char want[] = {0x55, 0x48, 0x89, 0xe5, 0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54, 0x53, 0x48, 0x83, 0xec, 0x78};
    unsigned char *at = image + 0xa8b3d0, *copy;
    const char *e = getenv("BB_NBA14_BODIES");
    const float gain = e ? (float)atof(e) : 0;
    nba14_body_load();
    if (gain > 0 && gain <= 10) nba14_body_gain = gain;
    else if (!nba14_body_count) return;
    if (memcmp(at, want, sizeof want)) { printf("NBA 14: unknown build, body builds left as they are\n"); return; }
    copy = platform_map_anonymous(4096, PROT_READ | PROT_WRITE | PROT_EXEC);
    if (!copy) return;
    uint64_t back = (uint64_t)(uintptr_t)at + 12, to = (uint64_t)(uintptr_t)nba14_body;
    memcpy(copy, at, 12); copy[12] = 0x49; copy[13] = 0xbb; memcpy(copy + 14, &back, 8); copy[22] = 0x41; copy[23] = 0xff; copy[24] = 0xe3; /* movabs r11; jmp r11 */
    nba14_body_original = (ABI void (*)(void *, void *, void *, float **))copy;
    at[0] = 0x48; at[1] = 0xb8; memcpy(at + 2, &to, 8); at[10] = 0xff; at[11] = 0xe0; /* movabs rax; jmp rax */
    printf("NBA 14: body builds %.1f times as different\n", (double)nba14_body_gain);
}
#include "nba14_editor.h"
#include "nba14_gear.h"
#include "nba14_camera.h"
#include "nba14_years.h"
/* The timers that count two ticks (of 60 a second) a step because LIVE 14 always had 30 steps: how long the shot is
 * held (float_shooting_player_delta_ticks, read at +0x12fabd1: with 60 steps the ideal moment and the make chance ran
 * twice as fast), two action timers, two of the ball handler, two looks one step ahead. With 60 steps they count one. */
static void nba14_one_tick(unsigned char *image) {
    static const struct { uint32_t at, was, now; } p[] = {{0x117e83a, 0x256a31c, 0x257cca8}, {0x117e8ea, 0x256a320, 0x257cca8},
        {0x12e222c, 0x257c8ec, 0x257cca8}, {0x12cc48a, 0x2577d4c, 0x256a278}, {0x11d3ab5, 0x256ace8, 0x256a278}, {0x11d3b25, 0x256acf0, 0x256a278}};
    const int n = (int)(sizeof p / sizeof *p); float one, less;
    memcpy(&one, image + 0x257cca8, 4); memcpy(&less, image + 0x256a278, 4);
    for (int i = 0; i < n; ++i) { int32_t d; memcpy(&d, image + p[i].at + 4, 4); if (one != 1 || less != -1 || image[p[i].at] != 0xc5 || p[i].at + 8 + (uint32_t)d != p[i].was) { printf("NBA 14: unknown build, the step timers stay\n"); return; } }
    for (int i = 0; i < n; ++i) { const int32_t d = (int32_t)(p[i].now - p[i].at - 8); memcpy(image + p[i].at + 4, &d, 4); }
    {   /* rdi: the number's keeper, rbx: whose, [rbp-0x74]: held so far -> xmm0: held now */
        static const unsigned char want[18] = {0x48, 0x8b, 0x07, 0x48, 0x89, 0xde, 0xff, 0x50, 0x50, 0xc5, 0xfa, 0x10, 0x4d, 0x8c, 0xc5, 0xf2, 0x58, 0xc0};
        static const unsigned char code[] = {0x48, 0x83, 0xec, 0x08, 0x48, 0x8b, 0x07, 0x48, 0x89, 0xde, 0xff, 0x50, 0x50, 0xc5, 0xfa, 0x59, 0x05, 10, 0, 0, 0, /* call [rax+0x50]; xmm0 *= half */
            0xc5, 0xfa, 0x58, 0x45, 0x8c, 0x48, 0x83, 0xc4, 0x08, 0xc3, 0, 0, 0, 0x3f};
        unsigned char *at = image + 0x12fabd1, *q; const float half = 0.5f;
        if (memcmp(at, want, sizeof want) || !(q = platform_map_anonymous(4096, PROT_READ | PROT_WRITE | PROT_EXEC))) { printf("NBA 14: unknown build, the shot's timer stays\n"); return; }
        memcpy(q, code, sizeof code); memcpy(q + 31, &half, 4);
        const uint64_t to = (uint64_t)(uintptr_t)q; at[0] = 0x48; at[1] = 0xb8; memcpy(at + 2, &to, 8); at[10] = 0xff; at[11] = 0xd0; memcpy(at + 12, "\x66\x0f\x1f\x44\x00\x00", 6);
    }
    printf("NBA 14: %d step timers and the shot's count one tick\n", n);
}
#include "nba14_dice.h"
#include "nba14_ops.h"
#include "nba14_talk.h"
static void nba14_patch(unsigned char *image, uint64_t size) {
    float v;
    if (!nba14_active || size < 0x2fc0000) return;
    nba14_image = image;
    nba14_resolution(image);
    nba14_shadows(image);
    nba14_bodies(image);
    nba14_shorts(image); nba14_gears(image);
    nba14_editor_load();
    nba14_camera(image);
    nba14_talk(image);
    nba14_season_init(image);
    /* Level of detail (+0xa8f730): the first level whose threshold, cubed, reaches the model's
     * distance over the zoom; 1.732 (+0x24f783c, used only there) scales that distance. */
    {
        const char *lod = getenv("BB_NBA14_LOD");
        const float scale = !lod || !strcmp(lod, "max") ? 0.0f : !strcmp(lod, "high") ? 0.5f : 1.0f;
        memcpy(&v, image + 0x24f783c, 4);
        if (v > 1.731f && v < 1.733f && scale != 1.0f) {
            v *= scale; memcpy(image + 0x24f783c, &v, 4);
            printf("NBA 14: level of detail: %s\n", scale == 0 ? "always the best" : "kept twice as far");
        }
    }
    {
        uint64_t slot; memcpy(&slot, image + 0x2dcb910, 8);
        if (image[0xc18100] == 0x55 && slot == (uint64_t)(uintptr_t)image + 0xc18100) {
            slot = (uint64_t)(uintptr_t)nba14_movie_audio; memcpy(image + 0x2dcb910, &slot, 8);
            printf("NBA 14: movie sound waits for the mixer\n");
        }
    }
    {
        uint32_t w = 1600, h = 900;
        const char *wide = getenv("BB_NBA14_WIDE");
        static const unsigned char want[] = {0x48, 0x63, 0xc6, 0x48, 0x69, 0xc0, 0xb0, 0x00, 0x00, 0x00, 0x88, 0x94, 0x07};
        nba14_size("BB_NBA14_RENDER", &w, &h);
        if (!(wide && *wide == '0') && w * 9 > h * 16 * 1.02 && !memcmp(image + 0x5aa2f0, want, sizeof want)) {
            const uint64_t to = (uint64_t)(uintptr_t)nba14_set_view;
            unsigned char *at = image + 0x5aa2f0;
            nba14_wide_factor = 16.0f / 9.0f / ((float)w / (float)h);
            at[0] = 0x48; at[1] = 0xb8; memcpy(at + 2, &to, 8); at[10] = 0xff; at[11] = 0xe0;
            printf("NBA 14: wide screen, the camera sees %.2f times the width\n", 1 / nba14_wide_factor);
        }
    }
    nba14_target_fps = atoi(getenv("BB_NBA14_FPS") ? getenv("BB_NBA14_FPS") : "0");
    memcpy(&v, image + NBA14_RENDER_RATE, 4);
    float m; memcpy(&m, image + NBA14_MATCH_RATE, 4);
    { const char *hz = getenv("BB_NBA14_PLAY_HZ"); float own; memcpy(&own, image + NBA14_PLAY_RATE, 4);
      if (hz && *hz && own == 30.0f) { const float x = (float)atof(hz); if (x >= 30 && x <= 240) { nba14_play_hz = x == 60 ? 59.94f : x; memcpy(image + NBA14_PLAY_RATE, &nba14_play_hz, 4); if (x == 60) nba14_one_tick(image); printf("NBA 14: %.2f steps a second on the court\n", (double)nba14_play_hz); } } }
    nba14_dice_set(image, nba14_play_hz > 45);
    nba14_ops_set(image, nba14_play_hz > 45);
    if (v == 60.0f && m == 60.0f) {
        pthread_t t;
        if (pthread_create(&t, NULL, nba14_clock_thread, NULL) == 0) pthread_detach(t);
        printf("NBA 14: frame rate %d (0 = the screen's)\n", nba14_target_fps);
    }
}
