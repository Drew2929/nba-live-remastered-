/* NBA LIVE 14's camera. +0x558900 draws a frame: it asks the camera in charge (+0xa036b0) for its matrices.
 * camera: 0x34 its number (1 = the one of live play), lens = *(camera + 8): 8 field of view (up and down,
 * radians), 0x10 its scale, 0x14 near, 0x18 far, 0x20 where it looks, 0x30 up, 0x40 where it stands, 0x50 how
 * far away it is sharp. Feet: the court is 94 x 50 around 0, x along it, y up, z towards the usual camera.
 * Here a camera of ours takes its place just before the frame is drawn; the game gets its own numbers back
 * before it thinks about the next one (+0x5597e0), so its cuts, replays and logic are as before.
 *
 *   <mods>/camera.txt (or the file BB_NBA14_CAMERA names), read again as soon as it changes:
 *     use = <name of a camera: one of those below or one of the file's own>
 *     [name]          an own camera, or changes to a ready-made one
 *     like = <name>   what is not said is as there
 *     height distance zoom fov pitch rotation roll offset ball basket smoothing speed dynamiczoom autoflip flipspeed near far
 *   BB_NBA14_CAMERA_GO=<file>: for tests and pictures, wins over everything while it says something:
 *     "free x y z  tx ty tz  fov"   or   "player n  distance height angle fov"   or   "ball distance height angle fov"
 *     or   "court n  distance height angle fov  up" */
#define N14A(p, o) (*(unsigned char **)((unsigned char *)(p) + (o)))
/* The match itself. +0x1418d00 plans the defence every few moments and gets a list of
 * players in rsi (+ 8 .. + 0x10); a few bytes in front of it write their match down. player: 0x64 kind (3), 0x868
 * match, 0x870 team; match: 0x188 balls, 0x1d8 players; ball: 0x10 place, 0xd0 who holds it; team:
 * 0x7c 1 = attacking, 0x538 its basket (0x10: place). */
static void nba14_green_hook(unsigned char *image); /* nba14_meter.h */
volatile int nba14_still; /* the pause menu or a replay */
static int nba14_play_mode(void) { /* 2: a match is being played, 6 and 7: replays */
    unsigned char *g = ((ABI unsigned char *(*)(void))(void *)(nba14_image + 0xa05680))();
    return g && (g = N14A(g, 0x1130)) ? *(int *)(g + 0x28) : -1;
}
static struct { unsigned char *volatile match; volatile uint32_t calls; } *nba14_seen;
static void nba14_listen(unsigned char *image) {
    static const unsigned char want[12] = {0x55, 0x48, 0x89, 0xe5, 0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54};
    unsigned char *page, *q, *at = image + 0x1418d00; int32_t r;
    if (memcmp(at, want, 12) || !(page = platform_map_anonymous(4096, PROT_READ | PROT_WRITE | PROT_EXEC))) { printf("NBA 14: unknown build, no eyes on the match\n"); return; }
    q = page + 64;
    const uint64_t back = (uint64_t)(uintptr_t)at + 12, to = (uint64_t)(uintptr_t)q;
    static const unsigned char look[] = {0x48, 0x8b, 0x46, 0x08, 0x48, 0x3b, 0x46, 0x10, 0x74, 0x11, /* rax = list, if it is not empty: */
        0x48, 0x8b, 0x00, 0x48, 0x8b, 0x80, 0x68, 0x08, 0x00, 0x00, 0x48, 0x89, 0x05};                  /* its first player's match -> [match] */
    memcpy(q, look, sizeof look); r = (int32_t)(page - (q + 27)); memcpy(q + 23, &r, 4); q += 27;
    q[0] = 0xff; q[1] = 0x05; r = (int32_t)(page + 8 - (q + 6)); memcpy(q + 2, &r, 4); q += 6;            /* inc dword [calls] */
    memcpy(q, at, 12); q[12] = 0x49; q[13] = 0xbb; memcpy(q + 14, &back, 8); q[22] = 0x41; q[23] = 0xff; q[24] = 0xe3;
    at[0] = 0x48; at[1] = 0xb8; memcpy(at + 2, &to, 8); at[10] = 0xff; at[11] = 0xe0;
    nba14_seen = (void *)page;
}
static unsigned char *nba14_match(void) { /* once a frame, from the thread that draws */
    static unsigned char *match; static uint32_t calls;
    if (!nba14_seen) return NULL;
    if (nba14_play_mode() < 1) { match = NULL; calls = nba14_seen->calls; return NULL; } /* between matches it is not there */
    if (nba14_seen->calls != calls) { calls = nba14_seen->calls; match = nba14_seen->match; }
    return match;
}
/* Where the ball is, and the way the attack goes: +1 or -1 along the court, 0 unknown. */
static int nba14_ball(float *out, float *way, unsigned char **holder) {
    unsigned char *m = nba14_match(), **balls, *ball;
    if (!m) return 0;
    balls = (unsigned char **)N14A(m, 0x188);
    if (!balls || N14A(m, 0x190) <= (unsigned char *)balls || !(ball = balls[0])) return 0;
    memcpy(out, ball + 0x10, 12); *holder = N14A(ball, 0xd0); *way = 0;
    unsigned char **p = (unsigned char **)N14A(m, 0x1d8), **e = (unsigned char **)N14A(m, 0x1e0);
    for (int n = 0; p && p < e && n < 40; ++p, ++n) {
        unsigned char *team = *p ? N14A(*p, 0x870) : NULL, *basket = team ? N14A(team, 0x538) : NULL;
        if (team && basket && *(int *)(team + 0x7c) == 1) { *way = *(float *)(basket + 0x10); break; }
    }
    return 1;
}
enum { CAM_HEIGHT, CAM_DISTANCE, CAM_ZOOM, CAM_FOV, CAM_PITCH, CAM_ROTATION, CAM_ROLL, CAM_OFFSET, CAM_BALL, CAM_BASKET, CAM_SMOOTHING, CAM_SPEED, CAM_DYNAMIC, CAM_FLIP, CAM_FLIPSPEED, CAM_NEAR, CAM_FAR, CAM_KIND, CAM_NUMBERS };
static const char *const nba14_cam_keys[CAM_NUMBERS] = {"height", "distance", "zoom", "fov", "pitch", "rotation", "roll", "offset", "ball", "basket", "smoothing", "speed", "dynamiczoom", "autoflip", "flipspeed", "near", "far", "kind"};
static const float nba14_cam_low[CAM_NUMBERS] = {0, 0, 0, 8, -30, -180, -45, -40, 0, 0, 0, 1, 0, 0, 1, 0.5f, 200, 0}, nba14_cam_high[CAM_NUMBERS] = {200, 200, 100, 90, 30, 180, 45, 40, 100, 100, 100, 100, 100, 1, 100, 20, 5000, 3};
/* height 0..100: 5 to 35 feet (more goes on); distance: feet, 0 = from zoom; zoom 0..100: 66 to 26 feet away;
 * fov, pitch, rotation, roll: degrees; rotation 0 = straight behind the attack, 90 = from the side, 180 = facing
 * it; offset: feet towards the usual camera; ball: how much of the ball's way across it follows; basket: how
 * far ahead it looks; kind: 0 follows, 1 stays on its side of the court, 2 from above, 3 the game's own. */
typedef struct { char name[32]; float v[CAM_NUMBERS]; } nba14_cam;
static nba14_cam nba14_cams[64] = {
    /*                 height dist zoom fov pitch rot roll off ball bask smooth speed dyn flip fspd near far  kind */
    {"2k",               {38,  50,   0, 27,  0,   0,  0,  0,  70,  45,  62, 100,  0,  1,  55, 2, 2500, 0}},
    {"2k-low",           {20,  44,   0, 28,  0,   0,  0,  0,  70,  45,  62, 100,  0,  1,  55, 2, 2500, 0}},
    {"2k-high",          {66,  54,   0, 28,  0,   0,  0,  0,  65,  45,  64, 100,  0,  1,  55, 2, 2500, 0}},
    {"2k-zoom",          {30,  40,   0, 26,  0,   0,  0,  0,  75,  40,  60, 100,  0,  1,  55, 2, 2500, 0}},
    {"2k-broadcast",     {62,  84,   0, 18,  0,  90,  0,  0,  35,  35,  72, 100,  0,  0,  50, 2, 2500, 1}},
    {"2k-side",          {26,  58,   0, 25,  0,  90,  0,  0,  45,  30,  65, 100,  0,  0,  50, 2, 2500, 1}},
    {"2k-skybox",        {120,105,   0, 18,  0,  90,  0,  0,  20,  25,  80, 100,  0,  0,  50, 2, 2500, 1}},
    {"standard-2k",      {48,   0,  42, 36,  0,   0,  0,  0,  55,  50,  70, 100,  0,  1,  50, 2, 2500, 0}},
    {"low-2k",           {24,   0,  62, 38,  0,   0,  0,  0,  60,  50,  65, 100,  0,  1,  50, 2, 2500, 0}},
    {"high-2k",          {88,   0,  25, 35,  0,   0,  0,  0,  50,  50,  72, 100,  0,  1,  50, 2, 2500, 0}},
    {"broadcast",        {0,    0,   0, 20,  0,   0,  0,  0,   0,   0,   0, 100,  0,  0,  50, 2, 2500, 3}},
    {"broadcast-low",    {45,  78,   0, 22,  0,  90,  0,  0,  30,  30,  75, 100,  0,  0,  50, 2, 2500, 1}},
    {"broadcast-stadium",{130, 112,   0, 20,  0,  90,  0,  0,  20,  25,  80, 100,  0,  0,  50, 2, 2500, 1}},
    {"sideline",         {8,   44,   0, 38,  0,  90,  0,  0,  45,  30,  65, 100,  0,  0,  50, 2, 2500, 1}},
    {"baseline",         {22,  38,   0, 40,  0, 172,  0,  0,  40,  20,  70, 100,  0,  1,  50, 2, 2500, 0}},
    {"player-lock",      {12,  19,   0, 42,  0,   8,  0,  0, 100,  25,  50, 100,  0,  1,  60, 1, 2500, 0}},
    {"cinematic",        {6,   30,   0, 30,  0,  38,  0,  0,  85,  25,  85, 100, 40,  1,  30, 1, 2500, 0}},
    {"tactical",         {100, 33,   0, 78,  0,  90,  0,  0,  15,  25,  75, 100,  0,  0,  50, 2, 2500, 2}},
    {"mine",             {90,   0,  45, 36,  0,  30,  0,  0,  55,  50,  80, 100,  0,  1,  50, 2, 2500, 0}}, /* the user's */
};
static int nba14_cam_count = 19, nba14_cam_use = -1;
static int nba14_cam_find(const char *name) { for (int i = 0; i < nba14_cam_count; ++i) if (!strcmp(nba14_cams[i].name, name)) return i; return -1; }
static int nba14_cam_path(char *path, size_t size) { /* BB_NBA14_CAMERA=<file>, else the mods folder's */
    const char *own = getenv("BB_NBA14_CAMERA"), *mods = getenv("BB_NBA14_MODS");
    if (own && *own) return (size_t)snprintf(path, size, "%s", own) < size;
    return mods && *mods && (size_t)snprintf(path, size, "%s/camera.txt", mods) < size;
}
static void nba14_cam_read(void) {
    static char path[600]; static int known; static struct timespec was; PlatformStat st; FILE *f; char line[200], use[32] = ""; int own = -1;
    if (!known) known = nba14_cam_path(path, sizeof path) ? 1 : -1;
    if (known < 0 || platform_stat(path, &st) != 0 || (st.mtim.tv_sec == was.tv_sec && st.mtim.tv_nsec == was.tv_nsec) || !(f = fopen(path, "r"))) return;
    was = st.mtim;
    while (fgets(line, sizeof line, f)) {
        char key[32], word[32], *cut = strpbrk(line, "#;"); if (cut) *cut = 0;
        if (sscanf(line, " [%31[^]]]", key) == 1) {
            own = nba14_cam_find(key);
            if (own < 0 && nba14_cam_count < 64) { own = nba14_cam_count++; nba14_cams[own] = nba14_cams[0]; snprintf(nba14_cams[own].name, 32, "%s", key); }
        } else if (sscanf(line, " %31[a-zA-Z] = %31s", key, word) == 2) {
            int k = 0; for (char *c = key; *c; ++c) *c |= 32;
            if (!strcmp(key, "use")) { snprintf(use, sizeof use, "%s", word); continue; }
            if (own < 0) { printf("NBA 14 camera.txt: \"%s\" stands before any [name]\n", key); continue; }
            if (!strcmp(key, "like")) { const int o = nba14_cam_find(word); if (o >= 0) memcpy(nba14_cams[own].v, nba14_cams[o].v, sizeof nba14_cams[o].v); else printf("NBA 14 camera.txt: no camera \"%s\"\n", word); continue; }
            while (k < CAM_NUMBERS && strcmp(key, nba14_cam_keys[k])) ++k;
            if (k == CAM_NUMBERS) { printf("NBA 14 camera.txt: \"%s\" is not a setting\n", key); continue; }
            float x = !strcmp(word, "true") || !strcmp(word, "on") ? 1 : !strcmp(word, "false") || !strcmp(word, "off") ? 0 : strtof(word, NULL);
            if (!(x >= nba14_cam_low[k])) x = nba14_cam_low[k]; if (x > nba14_cam_high[k]) x = nba14_cam_high[k];
            nba14_cams[own].v[k] = x;
        }
    }
    fclose(f);
    nba14_cam_use = *use ? nba14_cam_find(use) : -1;
    if (nba14_cam_use >= 0) printf("NBA 14: camera \"%s\"\n", use); else printf("NBA 14: the game's own camera%s%s\n", *use ? ", there is none called " : "", use);
}
/* A spring that never swings past its goal, the same at every frame rate; w: per second. */
static void nba14_spring(float *x, float *v, float goal, float w, float dt) {
    const float d = *x - goal, e = expf(-w * dt), t = (*v + w * d) * dt;
    *v = (*v - w * t) * e; *x = goal + (d + t) * e;
}
static struct { char what[12]; float n[8]; int on; } nba14_cam_go;
static void nba14_cam_orders(void) {
    static const char *path; static int known; static struct timespec was; PlatformStat st; FILE *f;
    if (!known) { path = getenv("BB_NBA14_CAMERA_GO"); known = 1; }
    if (!path || !*path) return;
    if (platform_stat(path, &st) != 0) { nba14_cam_go.on = 0; return; }
    if ((st.mtim.tv_sec == was.tv_sec && st.mtim.tv_nsec == was.tv_nsec) || !(f = fopen(path, "r"))) return;
    was = st.mtim; memset(&nba14_cam_go, 0, sizeof nba14_cam_go);
    float *n = nba14_cam_go.n;
    nba14_cam_go.on = fscanf(f, "%11s %f %f %f %f %f %f %f", nba14_cam_go.what, n, n + 1, n + 2, n + 3, n + 4, n + 5, n + 6) > 1;
    fclose(f);
}
static struct { unsigned char *lens; float was[24]; } nba14_cam_put;
static ABI void (*nba14_draw_original)(void *, void *, void *, void *, void *, void *);
static ABI void (*nba14_frame_original)(void *, void *, void *, void *, void *, void *);
#include "nba14_shot.h"
#include "nba14_trace.h"
#include "nba14_meter.h"
static int nba14_shot_of(const unsigned char *player) { /* the shot view of a player */
    const unsigned char *a = N14A(player, 0x48), *state = a ? N14A(a, 8) : NULL;
    for (unsigned i = 0; state && i < nba14_shot_count; ++i) if (nba14_shots[i].state == state) return (int)i;
    return -1;
}
/* Our work comes before the game's own function, which then starts as if nobody had been there: every register and the stack
 * as its caller left them. An ordinary C function in between is not enough: something below reads a register it never set, and
 * what our compiler happened to leave in it decided, from build to build, whether the pause button opened the menu (lab79-82). */
#define NBA14_BEFORE(name, ours, original) \
static __attribute__((naked, noinline)) void name(void) { \
    __asm__ volatile("push %%rax; push %%rdi; push %%rsi; push %%rdx; push %%rcx; push %%r8; push %%r9; push %%r10; push %%r11\n\t" \
        "sub $512, %%rsp\n\t" \
        "vmovups %%ymm0, (%%rsp); vmovups %%ymm1, 32(%%rsp); vmovups %%ymm2, 64(%%rsp); vmovups %%ymm3, 96(%%rsp)\n\t" \
        "vmovups %%ymm4, 128(%%rsp); vmovups %%ymm5, 160(%%rsp); vmovups %%ymm6, 192(%%rsp); vmovups %%ymm7, 224(%%rsp)\n\t" \
        "vmovups %%ymm8, 256(%%rsp); vmovups %%ymm9, 288(%%rsp); vmovups %%ymm10, 320(%%rsp); vmovups %%ymm11, 352(%%rsp)\n\t" \
        "vmovups %%ymm12, 384(%%rsp); vmovups %%ymm13, 416(%%rsp); vmovups %%ymm14, 448(%%rsp); vmovups %%ymm15, 480(%%rsp)\n\t" \
        "vzeroupper; call %P0\n\t" \
        "vmovups (%%rsp), %%ymm0; vmovups 32(%%rsp), %%ymm1; vmovups 64(%%rsp), %%ymm2; vmovups 96(%%rsp), %%ymm3\n\t" \
        "vmovups 128(%%rsp), %%ymm4; vmovups 160(%%rsp), %%ymm5; vmovups 192(%%rsp), %%ymm6; vmovups 224(%%rsp), %%ymm7\n\t" \
        "vmovups 256(%%rsp), %%ymm8; vmovups 288(%%rsp), %%ymm9; vmovups 320(%%rsp), %%ymm10; vmovups 352(%%rsp), %%ymm11\n\t" \
        "vmovups 384(%%rsp), %%ymm12; vmovups 416(%%rsp), %%ymm13; vmovups 448(%%rsp), %%ymm14; vmovups 480(%%rsp), %%ymm15\n\t" \
        "add $512, %%rsp\n\t" \
        "pop %%r11; pop %%r10; pop %%r9; pop %%r8; pop %%rcx; pop %%rdx; pop %%rsi; pop %%rdi; pop %%rax\n\t" \
        "jmp *%P1(%%rip)" : : "i"(ours), "i"(&original)); }
static __attribute__((used, noinline)) ABI void nba14_frame_before(void) { /* a new frame: the game's own numbers back */
    if (nba14_cam_put.lens) { memcpy(nba14_cam_put.lens, nba14_cam_put.was, sizeof nba14_cam_put.was); nba14_cam_put.lens = NULL; }
    nba14_shot_log();
    nba14_meter_tick();
}
NBA14_BEFORE(nba14_frame, nba14_frame_before, nba14_frame_original)
static void nba14_cam_aim(float *l, const float *at, const float *to, float fov, float roll, float near_z, float far_z) {
    float x = to[0] - at[0], y = to[1] - at[1], z = to[2] - at[2]; const float n = sqrtf(x * x + y * y + z * z) + 1e-4f;
    x /= n; y /= n; z /= n;
    l[2] = fov; l[4] = 1; l[5] = near_z; l[6] = far_z;
    l[8] = x; l[9] = y; l[10] = z; l[11] = 0;
    { /* up, square to where it looks, turned by roll */
        float rx = -z, rz = x; const float r = sqrtf(rx * rx + rz * rz); if (r < 1e-3f) { rx = 1; rz = 0; } else { rx /= r; rz /= r; }
        const float ux = -rz * y, uy = rz * x - rx * z, uz = rx * y, c = cosf(roll), s = sinf(roll);
        l[12] = ux * c + rx * s; l[13] = uy * c; l[14] = uz * c + rz * s; l[15] = 0;
        if (roll == 0 && fabsf(y) < 0.98f) { l[12] = 0; l[13] = 1; l[14] = 0; }
    }
    l[16] = at[0]; l[17] = at[1]; l[18] = at[2]; l[19] = 0; l[20] = n;
}
volatile unsigned nba14_cam_next; /* F8 */
/* The menu's camera (F1): which one, zoom 1 far .. 10 near, height 1 .. 10 (5: as made), key zoom, auto flip, flip pace 0 .. 2.
 * 0: the menu has not spoken, camera.txt counts. 14, the user's own place: 6 height and 7 distance in feet, 8 angle round
 * the court, 9 feet to the side, 10 tilt, 11 lens, 12 how much it follows the ball. */
volatile int nba14_cam_menu[13];
static const char *const nba14_cam_menus[] = {"", "2k", "2k-low", "2k-high", "2k-zoom", "2k-broadcast", "2k-side", "2k-skybox", "baseline", "player-lock", "cinematic", "tactical", "broadcast", "file", "2k"};
static const float *nba14_cam_from_menu(int *which) { /* what the menu asks for, or NULL: camera.txt */
    static float v[CAM_NUMBERS]; const int n = nba14_cam_menu[0]; int c;
    if (n <= 0 || n == 13 || n >= (int)(sizeof nba14_cam_menus / sizeof *nba14_cam_menus) || (c = nba14_cam_find(nba14_cam_menus[n])) < 0) return NULL;
    memcpy(v, nba14_cams[c].v, sizeof v); *which = c;
    if (v[CAM_KIND] == 3) return v;
    if (n == 14) { /* where the user puts it */
        const volatile int *m = nba14_cam_menu; *which = 100;
        v[CAM_HEIGHT] = ((float)m[6] - 5) / 0.30f; v[CAM_DISTANCE] = (float)m[7]; v[CAM_ROTATION] = (float)m[8]; v[CAM_OFFSET] = (float)m[9];
        v[CAM_PITCH] = (float)m[10]; v[CAM_FOV] = (float)m[11]; v[CAM_BALL] = (float)m[12];
        v[CAM_DYNAMIC] = m[3] ? 50 : 0; v[CAM_FLIP] = m[4] ? 1 : 0; v[CAM_FLIPSPEED] = m[5] == 0 ? 25 : m[5] == 2 ? 95 : 55;
        return v;
    }
    const float z = (float)(nba14_cam_menu[1] - 5), h = (float)(nba14_cam_menu[2] - 5), feet = (5 + 0.30f * v[CAM_HEIGHT]) * (1 + (h > 0 ? 0.12f : 0.10f) * h);
    if (v[CAM_DISTANCE] <= 0) v[CAM_DISTANCE] = 66 - 0.40f * v[CAM_ZOOM];
    v[CAM_DISTANCE] *= 1 - 0.06f * z; v[CAM_HEIGHT] = (feet - 5) / 0.30f;
    if (nba14_cam_menu[3]) v[CAM_DYNAMIC] = 50;
    if (v[CAM_KIND] == 0) v[CAM_FLIP] = nba14_cam_menu[4] ? 1 : 0;
    v[CAM_FLIPSPEED] = nba14_cam_menu[5] == 0 ? 25 : nba14_cam_menu[5] == 2 ? 95 : 55;
    return v;
}
/* The game turns the stick by its own camera, which is not the one on the screen. Both headings for the pad's side
 * (runtime_pad.c), as one number that is never half written: ours high, the game's low, in 1/10000 radian + 40000;
 * 0: the stick stays as it is. */
volatile uint64_t nba14_pad_view;
static void nba14_pad_tell(float ours, float game) { nba14_pad_view = (uint64_t)(uint32_t)(int)(ours * 10000 + 40000) << 32 | (uint32_t)(int)(game * 10000 + 40000); }
static void nba14_cam_live(unsigned char *cam, float *l) {
    static float x[8], v[8]; static double last; static int fresh = 1, used = -1; static float way = 1;
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts);
    const double now = (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9; float dt = (float)(now - last);
    static double read_at; if (now - read_at > 0.5) { read_at = now; nba14_cam_read(); }
    nba14_cam_orders();
    float ball[3], attack = 0; unsigned char *holder = NULL; const int mode = nba14_play_mode(), have = nba14_ball(ball, &attack, &holder);
    if (nba14_cam_go.on) {
        const float *n = nba14_cam_go.n; float at[3], to[3];
        if (!strcmp(nba14_cam_go.what, "free")) { memcpy(at, n, 12); memcpy(to, n + 3, 12); nba14_cam_aim(l, at, to, n[6] > 1 ? n[6] * 0.0174533f : 0.5f, 0, 0.5f, 2500); return; }
        if (have) {
            const float *g = n; memcpy(to, ball, 12);
            if (!strcmp(nba14_cam_go.what, "player")) {
                unsigned char *m = nba14_match(), **p = (unsigned char **)N14A(m, 0x1d8), **e = (unsigned char **)N14A(m, 0x1e0);
                if (p && p + (int)n[0] < e && p[(int)n[0]]) memcpy(to, p[(int)n[0]] + 0x10, 12);
                to[1] += 3.4f; g = n + 1;
            }
            float turned = 0;
            if (!strcmp(nba14_cam_go.what, "court") || !strcmp(nba14_cam_go.what, "front")) { /* the n-th of those on the court; the sixth number: how far above the hips to look; angle against where he faces */
                unsigned char *m = nba14_match(), **p = (unsigned char **)N14A(m, 0x1d8), **e = (unsigned char **)N14A(m, 0x1e0); int k = (int)n[0];
                for (; p && p < e; ++p) if (*p) { const float *q = (const float *)(*p + 0x10); if (fabsf(q[0]) < 47 && fabsf(q[2]) < 25 && !k--) { memcpy(to, q, 12); break; } }
                if (nba14_cam_go.what[0] == 'f') turned = atan2f(ball[2] - to[2], ball[0] - to[0]); /* front: from where the ball is, where most of them look */
                to[1] += n[5]; g = n + 1;
            }
            const float turn = g[2] * 0.0174533f + turned; at[0] = to[0] + cosf(turn) * g[0]; at[1] = to[1] + g[1]; at[2] = to[2] + sinf(turn) * g[0];
            nba14_cam_aim(l, at, to, g[3] > 1 ? g[3] * 0.0174533f : 0.5f, 0, 0.3f, 2500); return;
        }
    }
    static unsigned next; if (next != nba14_cam_next) { next = nba14_cam_next; if (!nba14_cam_menu[0] || nba14_cam_menu[0] == 13) nba14_cam_use = (nba14_cam_use + 1) % nba14_cam_count; printf("NBA 14: camera \"%s\"\n", nba14_cams[nba14_cam_use].name); }
    /* paused: nobody on the court moves at all */
    /* Places alone do not tell: a lone player in practice stands still as well, and the stick went by the game's camera
     * until he moved. While the game runs, something in a player changes at every step. */
    static uint64_t where; static double alive; uint64_t sum = 0;
    if (have) { unsigned char *m = nba14_match(), **p = (unsigned char **)N14A(m, 0x1d8), **e = (unsigned char **)N14A(m, 0x1e0); for (int n = 0; p && p < e && n < 12; ++p, ++n) if (*p) for (int k = 0; k < 0x860; k += 8) sum = (sum ^ *(uint64_t *)(*p + k)) * 1099511628211ull; }
    if (sum != where) { where = sum; alive = now; }
    const int paused = now - alive > 0.35;
    static int rest = -1; if (rest < 0) { const char *v = getenv("BB_NBA14_SWEAT_REST"); rest = v ? atoi(v) : 1; } nba14_still = rest && (paused || mode == 6 || mode == 7); /* the sweat stands still then, too */
    int use = nba14_cam_use; const float *menu = nba14_cam_from_menu(&use);
    static int logs = -1; if (logs < 0) logs = getenv("BB_NBA14_CAMLOG") ? 1 : 0;
    if (logs) { static int was[5]; const int is[5] = {use, have, mode, *(int *)(cam + 0x34), paused}; if (memcmp(was, is, sizeof was)) { memcpy(was, is, sizeof was); printf("NBA 14 cam state %.2f use %d ball %d mode %d shot %d paused %d | game's at %.1f %.1f %.1f lens %.2f\n", now, use, have, mode, is[3], paused, (double)l[16], (double)l[17], (double)l[18], (double)l[2]); } }
    const int shot = *(int *)(cam + 0x34); /* live play: 1, and 13 (seen from behind the basket) from the tip to the first stop and whenever the user's own side is at it; the others are cuts */
    if (use < 0 || (menu ? menu : nba14_cams[use].v)[CAM_KIND] == 3 || !have || (mode != 2 && mode != 3) || (shot != 1 && shot != 13)) { nba14_pad_view = 0; fresh = 1; last = now; return; }
    const float *s = menu ? menu : nba14_cams[use].v; const int kind = (int)s[CAM_KIND];
    if (used != use || dt > 0.5f || dt < 0) { used = use; fresh = 1; }
    last = now;
    if (attack != 0) way = attack > 0 ? 1.0f : -1.0f;
    const float side = s[CAM_FLIP] != 0 ? way : 1.0f;
    /* what it watches: between the ball and the basket under attack */
    const float ahead = s[CAM_BASKET] * 0.01f, across = s[CAM_BALL] * 0.01f;
    float tx = ball[0] + (way * 41.75f - ball[0]) * ahead * 0.55f, tz = ball[2] * across;
    if (tx > 40) tx = 40; if (tx < -40) tx = -40;
    /* how it stands to it: the angle runs from behind the attack through the usual camera's side, so a new attack swings round the side and never over the top */
    float r = s[CAM_ROTATION] * 0.0174533f;
    if (kind == 0 && fabsf(r) < 0.4f) { /* ball behind the camera's own basket (throw-ins): step aside, or the backboard is in the way */
        /* the board is glass, the post behind it is cut away below: a small step is enough, so the picture stays straight */
        const float past = nba14_unit((-way * x[7] + cosf(r) * x[3] - 36) / 9) * (fresh ? 0 : 1); float room = 41.75f + way * x[7]; if (room < 17) room = 17;
        r += (r < 0 ? -1 : 1) * atanf(3.0f / room) * past;
    }
    const float turn = kind == 1 ? 1.5707963f : side > 0 ? 3.1415927f - r : r;
    float away = s[CAM_DISTANCE] > 0 ? s[CAM_DISTANCE] : 66 - 0.40f * s[CAM_ZOOM], fov = s[CAM_FOV] * 0.0174533f;
    if (s[CAM_DYNAMIC] > 0) { /* closer when the ball is near the basket, wider on the run */
        const float d = fabsf(way * 41.75f - ball[0]); fov *= 1 - s[CAM_DYNAMIC] * 0.0035f * (d < 12 ? 1 - d / 12 : 0) + s[CAM_DYNAMIC] * 0.0020f * (d > 45 ? 1 : d < 25 ? 0 : (d - 25) / 20);
    }
    const float follow = (14 - 0.122f * s[CAM_SMOOTHING]) * (0.2f + 0.008f * s[CAM_SPEED]), swing = 1.0f + 0.05f * s[CAM_FLIPSPEED];
    /* it stands by the ball and looks ahead: standing by what it looks at, it ran past a ball far from the basket */
    float stand = kind == 0 ? ball[0] + (tx - ball[0]) * 0.35f : tx; if (stand > 44) stand = 44; if (stand < -44) stand = -44;
    const float goal[8] = {tx, tz, turn, away, 5 + 0.30f * s[CAM_HEIGHT], fov, 0, stand}, pace[8] = {follow, follow * 0.8f, swing, 3, 3, 2, 3, follow};
    if (fresh) { memcpy(x, goal, sizeof x); memset(v, 0, sizeof v); }
    else { if (dt > 0.1f) dt = 0.1f; for (int i = 0; i < 8; ++i) if (i != 6) nba14_spring(x + i, v + i, goal[i], pace[i], dt); }
    float to[3] = {x[0], 3.2f, x[1]}, at[3];
    if (kind == 2) { at[0] = x[0]; at[1] = x[3]; at[2] = x[1] + 0.12f * x[3]; }
    else { at[0] = x[7] + cosf(x[2]) * x[3]; at[1] = x[4]; at[2] = x[1] * (kind == 1 ? 0.3f : 1) + sinf(x[2]) * x[3] + s[CAM_OFFSET]; }
    if (kind != 2) { /* up and down: the ball stays clear of the score at the bottom, and the basket in the picture as far as it goes */
        const float bx = ball[0] - at[0], bz = ball[2] - at[2], gx = way * 41.75f - at[0], gz = -at[2];
        const float low = atan2f(2 - at[1], sqrtf(bx * bx + bz * bz) + 1), high = atan2f(11 - at[1], sqrtf(gx * gx + gz * gz) + 1), half = x[5] * 0.5f;
        float mid = low + (high > low ? high - low : 0) * 0.28f;
        if (mid > low + 0.36f * half) mid = low + 0.36f * half;
        if (fresh) { x[6] = mid; v[6] = 0; } else nba14_spring(x + 6, v + 6, mid, follow > 5 ? follow : 5, dt);
        const float tox = to[0] - at[0], toz = to[2] - at[2]; to[1] = at[1] + tanf(x[6]) * sqrtf(tox * tox + toz * toz);
    }
    fresh = 0;
    if (s[CAM_PITCH] != 0) to[1] += tanf(s[CAM_PITCH] * 0.0174533f) * x[3];
    const float game = atan2f(l[10], l[8]);
    nba14_cam_aim(l, at, to, x[5], s[CAM_ROLL] * 0.0174533f, s[CAM_NEAR], s[CAM_FAR]);
    if (kind == 0) { /* standing among the spectators behind the basket: those between the camera and the floor are not drawn */
        const float beyond = fabsf(at[0]) - 53, lies = fabsf(l[8]);
        if (beyond > 0 && at[0] * l[8] < 0 && beyond * lies > l[5]) l[5] = beyond * lies;
    }
    const float turned = atan2f(l[10], l[8]) - game;
    if (paused) nba14_pad_view = 0; else nba14_pad_tell(atan2f(l[10], l[8]), game);
    { /* BB_NBA14_PLAYLOG=<file>: where everybody is, step by step: time, who has the ball, the ball, then player:place */
        static FILE *play; static int asked; static float was[3];
        if (!asked) { const char *path = getenv("BB_NBA14_PLAYLOG"); asked = 1; if (path && *path) play = fopen(path, "wb"); }
        if (play && !paused && (ball[0] != was[0] || ball[1] != was[1] || ball[2] != was[2])) {
            unsigned char *m = nba14_match(), **p = (unsigned char **)N14A(m, 0x1d8), **q = (unsigned char **)N14A(m, 0x1e0);
            was[0] = ball[0]; was[1] = ball[1]; was[2] = ball[2];
            fprintf(play, "%.3f %llx %.0f %.2f %.2f %.2f", now, (unsigned long long)(uintptr_t)holder & 0xffffffffull, (double)way, (double)ball[0], (double)ball[1], (double)ball[2]);
            for (int k = 0; p && p < q && k < 40; ++p, ++k) if (*p && fabsf(*(float *)(*p + 0x18)) < 29) fprintf(play, " %d:%llx:%.2f,%.2f", k, (unsigned long long)(uintptr_t)*p & 0xffffffffull, (double)*(float *)(*p + 0x10), (double)*(float *)(*p + 0x18));
            fputc('\n', play); fflush(play); nba14_states(now, (unsigned char **)N14A(m, 0x1d8), q, holder);
        }
    }
    if (getenv("BB_NBA14_CAMLOG")) {
        static uint32_t each;
        static int every; if (!every) every = atoi(getenv("BB_NBA14_CAMLOG")) == 2 ? 1 : 6;
        if (++each % (uint32_t)every == 0) { /* all ten, to see who follows the stick */
            unsigned char *m = nba14_match(), **p = (unsigned char **)N14A(m, 0x1d8), **q = (unsigned char **)N14A(m, 0x1e0);
            printf("NBA 14 cam who %.3f %.0f %.0f", now, (double)(atan2f(l[10], l[8]) * 57.29578f), (double)(paused ? 0 : turned * 57.29578f));
            for (int k = 0; p && p < q && k < 10; ++p, ++k) if (*p) printf(" %.2f,%.2f", (double)*(float *)(*p + 0x10), (double)*(float *)(*p + 0x18));
            static int users[10]; static uint32_t asked; if (++asked % 8 == 1) for (int k = 0; m && k < 10 && (unsigned char **)N14A(m, 0x1d8) + k < q; ++k) { unsigned char *one = ((unsigned char **)N14A(m, 0x1d8))[k]; users[k] = one ? nba14_user_of(one) : -1; }
            printf(" users"); for (int k = 0; k < 10; ++k) printf(" %d", users[k]); printf("\n");
        }
        static void *had; static float went; static const char *balllog; if (!balllog) balllog = getenv("BB_NBA14_BALLLOG") ? "1" : "";
        if (*balllog && ((void *)holder != had || way != went)) { /* who has the ball, from hand to hand */
            had = (void *)holder; went = way; printf("NBA 14 ball %.3f %p way %.0f at %.1f %.1f %.1f\n", now, had, (double)way, (double)ball[0], (double)ball[1], (double)ball[2]);
        }
        static uint32_t n; if (++n % 60 == 0) printf("NBA 14 cam ball %.1f %.1f %.1f way %.0f holder %p | at %.1f %.1f %.1f to %.1f %.1f angle %.0f away %.0f, stick turned %.0f, dt %.4f\n", (double)ball[0], (double)ball[1], (double)ball[2], (double)way, (void *)holder,
            (double)at[0], (double)at[1], (double)at[2], (double)to[0], (double)to[2], (double)(x[2] * 57.29578f), (double)x[3], (double)(paused ? 0 : turned * 57.29578f), (double)dt);
    }
}
/* The basket fades out when the camera stands behind it (+0xa6a390). It asked the game's own camera, so with ours the wrong one
 * went, or one in plain sight. Now it asks the camera that is on the screen. */
static float nba14_cam_shown[24] __attribute__((aligned(16))); static volatile int nba14_cam_ours;
static ABI void nba14_hoop_view(const float *lens, float *out) {
    ((ABI void (*)(const float *, float *))(void *)(nba14_image + 0x9fb9c0))(nba14_cam_ours ? nba14_cam_shown : lens, out);
}
static void nba14_hoop(unsigned char *image) {
    static const unsigned char want[12] = {0x48, 0x8d, 0xb5, 0x70, 0xff, 0xff, 0xff, 0x48, 0x8b, 0x78, 0x08, 0xe8};
    unsigned char *at = image + 0xa6a515, *q;
    if (memcmp(at, want, sizeof want) || !(q = platform_map_anonymous(4096, PROT_READ | PROT_WRITE | PROT_EXEC))) { printf("NBA 14: unknown build, the baskets fade by the game's camera\n"); return; }
    const uint64_t to = (uint64_t)(uintptr_t)nba14_hoop_view, stub = (uint64_t)(uintptr_t)q;
    /* It stopped at a fifth of its strength: a ghost of the stand, with the shot clock's digits hanging bright in the picture. Now it goes all the way:
     * strength = 1 - x in place of 1.2 - (0.2 + 0.8 x). The four numbers serve nothing else. */
    static const float was[4] = {-0.8f, 0.2f, 1.2f, 0.8f}, all[4] = {-1, 0, 1, 1}; static const uint32_t at_[4] = {0x24f7770, 0x24f7774, 0x24f7778, 0x24f7780}; int same = 1;
    for (int i = 0; i < 4; ++i) same &= !memcmp(image + at_[i], &was[i], 4);
    if (same && !getenv("BB_NBA14_HOOP_GHOST")) for (int i = 0; i < 4; ++i) memcpy(image + at_[i], &all[i], 4);
    memcpy(q, want, 11); q[11] = 0x49; q[12] = 0xbb; memcpy(q + 13, &to, 8); q[21] = 0x41; q[22] = 0xff; q[23] = 0xe3; /* the two arguments as they were; jmp r11 */
    at[0] = 0x48; at[1] = 0xb9; memcpy(at + 2, &stub, 8); at[10] = 0xff; at[11] = 0xd1; memcpy(at + 12, "\x0f\x1f\x40\x00", 4); /* movabs rcx; call rcx */
}
static __attribute__((used, noinline)) ABI void nba14_draw_before(void) {
    unsigned char *all = N14A(nba14_image, 0x30cd3a8), *port, *cam;
    if (all && (port = ((ABI unsigned char *(*)(void *, int))(void *)(nba14_image + 0x9fc480))(all, 0)) &&
        (cam = ((ABI unsigned char *(*)(void *))(void *)(nba14_image + 0xa036b0))(port)) && N14A(cam, 8)) {
        float now[24]; memcpy(now, N14A(cam, 8), sizeof now);
        nba14_cam_live(cam, (float *)N14A(cam, 8));
        memcpy(nba14_lens, N14A(cam, 8), sizeof nba14_lens);
        memcpy(nba14_cam_shown, N14A(cam, 8), sizeof nba14_cam_shown); nba14_cam_ours = memcmp(now, N14A(cam, 8), sizeof now) != 0;
        if (nba14_cam_ours) { memcpy(nba14_cam_put.was, now, sizeof now); nba14_cam_put.lens = N14A(cam, 8); }
    }
}
NBA14_BEFORE(nba14_draw, nba14_draw_before, nba14_draw_original)
static void nba14_camera(unsigned char *image) {
    static const unsigned char want[12] = {0x55, 0x48, 0x89, 0xe5, 0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54};
    char path[600]; PlatformStat st; unsigned char *q;
    if (!getenv("BB_NBA14_CAMERA_GO") && !(nba14_cam_path(path, sizeof path) && platform_stat(path, &st) == 0)) return;
    if (memcmp(image + 0x558900, want, 12) || memcmp(image + 0x5597e0, want, 12) || !(q = platform_map_anonymous(4096, PROT_READ | PROT_WRITE | PROT_EXEC))) { printf("NBA 14: unknown build, the camera stays as it is\n"); return; }
    nba14_listen(image); nba14_hoop(image);
    nba14_shot(image); nba14_users(image); nba14_green_hook(image); nba14_trace(image);
    struct { uint32_t at; void *mine; } two[2] = {{0x558900, (void *)nba14_draw}, {0x5597e0, (void *)nba14_frame}};
    for (int i = 0; i < 2; ++i, q += 64) {
        unsigned char *at = image + two[i].at; const uint64_t back = (uint64_t)(uintptr_t)at + 12, to = (uint64_t)(uintptr_t)two[i].mine;
        memcpy(q, at, 12); q[12] = 0x49; q[13] = 0xbb; memcpy(q + 14, &back, 8); q[22] = 0x41; q[23] = 0xff; q[24] = 0xe3;
        if (i) nba14_frame_original = (ABI void (*)(void *, void *, void *, void *, void *, void *))q; else nba14_draw_original = (ABI void (*)(void *, void *, void *, void *, void *, void *))q;
        at[0] = 0x48; at[1] = 0xb8; memcpy(at + 2, &to, 8); at[10] = 0xff; at[11] = 0xe0;
    }
    nba14_cam_read();
}
