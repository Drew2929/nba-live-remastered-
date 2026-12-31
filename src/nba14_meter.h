/* What the shot meter shows (drawn by gpu/shim/nba14_meter.h): the shot of the player with the pad, in the game's own
 * numbers. held = its timing error + its ideal moment; the game counts them while the button is down and stops when it
 * is let go. The game scores the release on a curve that depends on the difficulty (free throws: on the shooter); the
 * curves are the game's data (common.cba, linearcurve_shot_timing_zone_*). Which one it uses shows in the scores. */
struct Nba14Meter { int phase, serial, free_throw, type; float held, ideal, timing, from, to, end, best, chance, defence, feet, ago, head[2], foot[2], size; };
static const struct { int n; float x[12], y[12]; } nba14_curves[11] = {
    {10, {-20, -12, -8, -4, 0, 4, 10, 16, 20, 21}, {0.5f, 0.9f, 1, 1, 1, 1, 1, 0.9f, 0.5f, 0.5f}},                                      /* jump shot: rookie */
    {10, {-20, -12, -10, -8, -4, 0, 8, 10, 12, 14}, {0.5f, 0.5f, 0.85f, 0.95f, 1, 1, 1, 0.95f, 0.85f, 0.5f}},                           /* starter */
    {10, {-20, -12, -10, -8, -4, 0, 6, 10, 12, 14}, {0.5f, 0.5f, 0.7f, 0.9f, 1, 1, 1, 0.85f, 0.65f, 0.5f}},                             /* all-star */
    {10, {-20, -12, -10, -8, -4, 0, 6, 10, 12, 14}, {0.5f, 0.5f, 0.65f, 0.85f, 1, 1, 1, 0.8f, 0.6f, 0.5f}},                             /* superstar */
    {9, {-14, -6, -4, -2, 0, 2, 4, 6, 10}, {0, 0.5f, 1, 1.2f, 1.2f, 1.2f, 1, 0.33f, 0}},                                                /* free throw: below 50 .. */
    {9, {-16, -8, -4, -2, 0, 2, 4, 8, 12}, {0, 0.5f, 1, 1.15f, 1.15f, 1.15f, 1, 0.25f, 0}},
    {10, {-16, -12, -8, -4, -2, 0, 2, 4, 8, 12}, {0, 0.5f, 0.75f, 1, 1.12f, 1.12f, 1.12f, 1, 0.5f, 0}},
    {9, {-16, -10, -6, -2, 0, 2, 6, 8, 12}, {0, 0.75f, 1, 1.1f, 1.1f, 1.1f, 1, 0.5f, 0}},
    {9, {-16, -10, -6, -2, 0, 2, 6, 8, 12}, {0, 0.8f, 1, 1.08f, 1.08f, 1.08f, 1, 0.7f, 0}},
    {10, {-16, -12, -8, -6, -2, 0, 2, 6, 8, 12}, {0, 0.6f, 0.9f, 1, 1.05f, 1.05f, 1.05f, 1, 0.8f, 0}},
    {7, {-16, -8, -6, 0, 6, 8, 16}, {0, 0.9f, 1, 1, 1, 0.8f, 0}}};                                                                      /* .. 90 and more */
static float nba14_curve(int c, float x) {
    const int n = nba14_curves[c].n; const float *X = nba14_curves[c].x, *Y = nba14_curves[c].y;
    if (x <= X[0]) return Y[0];
    for (int i = 1; i < n; ++i) if (x <= X[i]) return Y[i - 1] + (Y[i] - Y[i - 1]) * (x - X[i - 1]) / (X[i] - X[i - 1]);
    return Y[n - 1];
}
static float nba14_lens[24]; /* the picture's camera, at the last draw */
static int nba14_on_picture(const float *at, float *xy) {
    const float *l = nba14_lens, *p = l + 16, *d = l + 8, *u = l + 12; const float v[3] = {at[0] - p[0], at[1] - p[1], at[2] - p[2]};
    float r[3] = {d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0]}; const float n = sqrtf(r[0] * r[0] + r[1] * r[1] + r[2] * r[2]) + 1e-6f;
    for (int i = 0; i < 3; ++i) r[i] /= n;
    const float w[3] = {r[1] * d[2] - r[2] * d[1], r[2] * d[0] - r[0] * d[2], r[0] * d[1] - r[1] * d[0]}; /* up, square to where it looks */
    const float z = v[0] * d[0] + v[1] * d[1] + v[2] * d[2], t = tanf(l[2] * 0.5f); if (z < 1 || t <= 0) return 0;
    const float wide = nba14_wide_factor > 0 ? 1 / nba14_wide_factor : 1;
    xy[0] = 0.5f + 0.5f * (v[0] * r[0] + v[1] * r[1] + v[2] * r[2]) / (z * t * 16.0f / 9.0f * wide); xy[1] = 0.5f - 0.5f * (v[0] * w[0] + v[1] * w[1] + v[2] * w[2]) / (z * t);
    return 1;
}
static struct Nba14Meter nba14_meter_out; static volatile unsigned nba14_meter_turn; /* odd while it is written */
int nba14_meter(struct Nba14Meter *out) {
    for (int i = 0; i < 4; ++i) { const unsigned a = nba14_meter_turn; __sync_synchronize(); *out = nba14_meter_out; __sync_synchronize(); if (!(a & 1) && a == nba14_meter_turn) return out->phase != 0; }
    return 0;
}
static int nba14_shot_of(const unsigned char *player); static int nba14_user_of(unsigned char *player);
/* A green release goes in (the user's own jump shots and free throws, nobody else's). The game rolls for make or miss before the ball
 * leaves the hand: +0x125b540 reads the shooter's chance and hands it to the roll, for a jump shot at +0x125bb90, for a free throw at
 * +0x125bb32; a shot on the move rolls by itself (+0x119f75f: chance times what else counts, against a number from 0 to 1). There a
 * green one is given a chance that cannot miss. Green is what the meter calls green (gpu/shim/nba14_meter.h, Judge). */
volatile int nba14_green_make = 1, nba14_green_tight = 0;
static volatile struct { int shot, free_throw; float best; } nba14_green = {-1, 0, 1}; /* the shot the meter follows. Its error stays as it was when the button was let go; the ideal moment does not */
static float nba14_green_chance(void *man, float chance, float sure) {
    const int i = nba14_green.shot; static int log = -1; if (log < 0) log = getenv("BB_NBA14_SHOTLOG") != NULL;
    const int mine = i >= 0 && nba14_shot_f(i, SHOT_CHANCE) == chance; const float off = mine ? nba14_shot_f(i, SHOT_ERROR) : 0, timing = mine ? nba14_shot_f(i, SHOT_TIMING) : 0;
    const int green = mine && nba14_green_make && timing >= nba14_green.best - 0.004f && (!nba14_green_tight || nba14_green.free_throw || fabsf(off) <= 2.5f);
    if (log) printf("NBA 14 drawn with %.3f%s: off by %.1f, timing %.3f of %.3f%s%s (%p, followed %d %p %.3f)\n", (double)chance, sure > 1 ? " on the move" : "", (double)off, (double)timing, (double)nba14_green.best, nba14_green.free_throw ? ", free throw" : "", green ? ": GREEN, it goes in" : mine ? "" : ": not his", man, i, i < 0 ? NULL : nba14_shots[i].state, i < 0 ? 0 : (double)nba14_shot_f(i, SHOT_CHANCE));
    return green ? sure : chance;
}
static ABI float nba14_make_or_miss(unsigned char *self, void *man) { /* on the move */
    void *keeper; memcpy(&keeper, self + 0xa8, 8); void **const f = *(void ***)keeper;
    return nba14_green_chance(man, ((ABI float (*)(void *, void *))f[0x248 / 8])(keeper, man), 1e6f);
}
static ABI float nba14_jump_chance(unsigned char *frame, void *man) { /* jump shots (+0x125bb83) and free throws (+0x125bb25): what is given to the roll */
    void *keeper; memcpy(&keeper, frame - 0x90, 8); void **const f = *(void ***)keeper;
    static int told; if (!told) { told = 1; if (getenv("BB_NBA14_SHOTLOG")) { void **roll; memcpy(&roll, frame - 0xb0, 8); roll = *(void ***)roll; printf("NBA 14 the roll is at %llx\n", (unsigned long long)((uint64_t)(uintptr_t)roll[0x88 / 8] - (uint64_t)(uintptr_t)nba14_image)); } }
    return nba14_green_chance(man, ((ABI float (*)(void *, void *))f[0x248 / 8])(keeper, man), 1);
}
static void nba14_green_hook(unsigned char *image) {
    static const unsigned char want[27] = {0x48, 0x8b, 0xbb, 0xa8, 0, 0, 0, 0x48, 0x8b, 0x07, 0x4c, 0x89, 0xee, 0xff, 0x90, 0x48, 0x02, 0, 0, 0xc5, 0xfa, 0x11, 0x85, 0x90, 0xfa, 0xff, 0xff};
    unsigned char now[27] = {0x48, 0x89, 0xdf, 0x4c, 0x89, 0xee, 0x49, 0xbb, 0, 0, 0, 0, 0, 0, 0, 0, 0x41, 0xff, 0xd3, 0xc5, 0xfa, 0x11, 0x85, 0x90, 0xfa, 0xff, 0xff}, *at = image + 0x119f75f;
    const uint64_t to = (uint64_t)(uintptr_t)nba14_make_or_miss; memcpy(now + 8, &to, 8);
    if (memcmp(at, want, 27)) { printf("NBA 14: unknown build, a green release changes nothing\n"); return; }
    static const unsigned char jump[19] = {0x48, 0x8b, 0xbd, 0x70, 0xff, 0xff, 0xff, 0x48, 0x8b, 0x07, 0x4c, 0x89, 0xe6, 0xff, 0x90, 0x48, 0x02, 0, 0};
    unsigned char mine[19] = {0x48, 0x89, 0xef, 0x4c, 0x89, 0xe6, 0x48, 0xb8, 0, 0, 0, 0, 0, 0, 0, 0, 0xff, 0xd0, 0x90}; /* mov rdi, rbp; mov rsi, r12; movabs rax; call rax */
    const uint64_t other = (uint64_t)(uintptr_t)nba14_jump_chance; memcpy(mine + 8, &other, 8);
    if (memcmp(image + 0x125bb25, jump, 19) || memcmp(image + 0x125bb83, jump, 19)) { printf("NBA 14: unknown build, a green release changes nothing\n"); return; }
    const char *parts = getenv("BB_NBA14_GREEN_PARTS"); const int on = parts ? atoi(parts) : 7; /* for tests: 1 on the move, 2 free throws, 4 jump shots */
    if (on & 2) memcpy(image + 0x125bb25, mine, 19);
    if (on & 4) memcpy(image + 0x125bb83, mine, 19);
    if (on & 1) memcpy(at, now, 27);
}
static void nba14_meter_tick(void) { /* once a frame, before the game's own */
    static struct Nba14Meter m; static double moved, let, began; static float last; static int armed, was_start, posted; static unsigned jump = 15, line = 127 << 4; static const unsigned char *who;
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); const double now = ts.tv_sec + ts.tv_nsec * 1e-9;
    unsigned char *match = nba14_play_mode() == 2 ? nba14_match() : NULL, *user = NULL; int i = -1;
    if (match) {
        float ball[3], way; unsigned char *holder = NULL; nba14_ball(ball, &way, &holder);
        if (holder && nba14_user_of(holder) >= 0) user = holder;
        if (who && (m.phase || armed)) user = (unsigned char *)who; /* the shot stays his to the end */
        if (user) i = nba14_shot_of(user);
    }
    { static int log = -1; static double next; if (log < 0) log = getenv("BB_NBA14_SHOTLOG") != NULL; if (log && match && now > next) { next = now + 1; unsigned char **p = (unsigned char **)N14A(match, 0x1d8), **e = (unsigned char **)N14A(match, 0x1e0); float b[3], w; unsigned char *h = NULL; nba14_ball(b, &w, &h); printf("NBA 14 pad has:"); for (int k = 0; p && p + k < e && k < 40; ++k) if (p[k]) { const int u = nba14_user_of(p[k]); if (u >= 0) printf(" %d=%d", k, u); if (p[k] == h) printf(" ball %d", k); } printf("\n"); } }
    if (i < 0) { m.phase = 0; armed = 0; who = NULL; }
    else {
        if (who && !m.phase && !armed) who = NULL;
        const float error = nba14_shot_f(i, SHOT_ERROR), ideal = nba14_shot_f(i, SHOT_IDEAL), timing = nba14_shot_f(i, SHOT_TIMING), held = error + ideal; const int start = nba14_shot_b(i, SHOT_START), post = nba14_shot_b(i, SHOT_POST);
        if (start && !was_start) { armed = 1; began = now; m.phase = 0; ++m.serial; last = -99; posted = 0; who = user; line = 127 << 4; m.free_throw = 0; }
        was_start = start;
        if (armed && m.phase == 0 && now - began > 2.5) { armed = 0; who = NULL; }
        if (m.phase < 2) { float at[3]; memcpy(at, user + 0x10, 12); /* the baskets are at 41.75 feet; type 14 is the long heave at the far one, all else goes to the near one */
            const float x = fabsf(at[0]) + (nba14_shot_i(i, SHOT_TYPE) == 14 ? 41.75f : -41.75f); m.feet = sqrtf(x * x + at[2] * at[2]); }
        const int graded = timing > 0 || m.feet > 12; /* layups and dunks: the game does not score when the button is let go, so there is nothing to show (free throws begin at 0, too) */
        if (armed && graded && !start && held >= 0 && held < 90 && (m.phase == 0 || m.phase == 1) && error > last) { /* counting; once let go the ideal moment may change, the count does not */
            { moved = now; last = error; m.phase = 1; m.held = held; m.ideal = ideal; m.timing = timing; m.chance = nba14_shot_f(i, SHOT_CHANCE); m.defence = nba14_shot_f(i, SHOT_DEFENCE);
                m.type = nba14_shot_i(i, SHOT_TYPE); if (timing > 1.01f || timing < 0.48f) m.free_throw = 1;
                const unsigned left = m.free_throw ? line : jump; int c = 0; while (c < 11 && !(left >> c & 1)) ++c; if (!m.free_throw) for (int k = c + 1; k < 4; ++k) if (left >> k & 1) c = k; /* not sure yet: the narrowest */
                m.from = 1; m.to = 0; m.best = m.free_throw ? 1.05f : 1; m.end = ideal * 2;
                if (c < 11) {
                    float best = 0; for (int k = 0; k < nba14_curves[c].n; ++k) if (nba14_curves[c].y[k] > best) best = nba14_curves[c].y[k];
                    float lo = 99, hi = -99; for (int k = 0; k < nba14_curves[c].n; ++k) if (nba14_curves[c].y[k] >= best - 0.004f) { if (nba14_curves[c].x[k] < lo) lo = nba14_curves[c].x[k]; hi = nba14_curves[c].x[k]; }
                    m.best = best; m.from = ideal + lo; m.to = ideal + hi; m.end = ideal + nba14_curves[c].x[nba14_curves[c].n - 1];
                }
            }
        }
        if (m.phase == 1 && now - moved > 0.045) { /* let go. In a match the game scores only now: the score tells the curve, too */
            m.phase = 2; let = moved; armed = 0; m.timing = timing; if (timing > 1.01f || timing < 0.48f) m.free_throw = 1;
            unsigned *left = m.free_throw ? &line : &jump; const unsigned all = m.free_throw ? 127u << 4 : 15u;
            for (int c = 0; c < 11; ++c) if (fabsf(nba14_curve(c, m.held - m.ideal) - timing) > 0.03f) *left &= ~(1u << c);
            if (!(*left &= all)) *left = all;
        }
        if (m.phase == 2) { posted |= post; m.ago = (float)(now - let); if (m.ago > 1.4f || (!posted && m.ago > 0.9f)) { m.phase = 0; who = NULL; } } else m.ago = 0;
        if (m.phase == 1) { /* beside him; after the release it stays where it was */
            float at[3]; memcpy(at, user + 0x10, 12);
            float top[3] = {at[0], at[1] + 7.0f, at[2]}; if (!nba14_on_picture(top, m.head) || !nba14_on_picture(at, m.foot)) m.phase = 0; else m.size = m.foot[1] - m.head[1];
        }
    }
    if (m.phase == 1) { nba14_green.best = m.best; nba14_green.free_throw = m.free_throw; }
    nba14_green.shot = m.phase ? i : -1;
    ++nba14_meter_turn; __sync_synchronize(); nba14_meter_out = m; __sync_synchronize(); ++nba14_meter_turn;
}
