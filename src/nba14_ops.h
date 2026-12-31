/* A step on the court is a row of jobs (the game's own names, BBall..SceneOp): what the team wants, what each man wants,
 * then what he does, how he moves, the ball, the referee. A tool for the laboratory, off unless BB_NBA14_THINK is set:
 * =log counts the jobs; =half:Name,Name runs those in every second step of 60 and tells them that two ticks passed.
 * NOT for playing: with TeamStrategy and PlayerStrategy at half pace the choices came as often as before (passes 1.20
 * times those of 30 steps, 1.23 without), and after 24 minutes TeamStrategy fell over a play with nobody in it
 * (+0x1412c47): it had missed something that lasts one step. */
typedef ABI uint64_t (*Nba14Op)(void *, void *, void *, void *);
#define NBA14_OPS 32
static const struct { const char *name; uint32_t slot, own; } nba14_op_at[NBA14_OPS] = {
    {"TeamStrategy", 0x2e59380, 0x14e9f60}, {"PlayerStrategy", 0x2e4fff0, 0x14c5250}, {"PlayerAction", 0x2e45de0, 0x149c7a0}, {"Defend", 0x2e3caf0, 0x146f220},
    {"Offball", 0x2e44560, 0x1490de0}, {"Dribble", 0x2e3e4b0, 0x1476f50}, {"DribblePhysics", 0x2e3e3e0, 0x1475a20}, {"AcquireBall", 0x2e34870, 0x1448eb0},
    {"FindCatch", 0x2e3f290, 0x147af00}, {"DropBall", 0x2e3e960, 0x1478d90}, {"Input", 0x2e40fc0, 0x1484bf0}, {"Loco", 0x2e43a30, 0x148b020},
    {"LocoRequestedSpeedFacing", 0x2e43960, 0x148a060}, {"Magnet", 0x2e43b60, 0x148be90}, {"NisManager", 0x2e43fc0, 0x148e720}, {"PlayerAvoidance", 0x2e47340, 0x14a2a40},
    {"PlayerGlasswall", 0x2e4b530, 0x14b29c0}, {"BallGlasswall", 0x2e357d0, 0x144d550}, {"BallOnGround", 0x2e35a10, 0x144e870}, {"Bench", 0x2e36260, 0x14518a0},
    {"CollisionHumanBall", 0x2e38ba0, 0x1458cf0}, {"CollisionImpact", 0x2e38c70, 0x145a9b0}, {"CollisionObjectsHuman", 0x2e38d40, 0x145bbe0}, {"Collision", 0x2e38e10, 0x145e060},
    {"CommonMeasure", 0x2e38f60, 0x145f990}, {"HeadTracking", 0x2e40920, 0x14818a0}, {"Referee", 0x2e54090, 0x14d48e0}, {"SecondaryCharacter", 0x2e550f0, 0x14d9680},
    {"WarpAnimatable", 0x2e61cd0, 0x1506480}, {"HandsOnRim", 0x2e6df50, 0x1523200}, {"HandsReach", 0x2e6e240, 0x1524ab0}, {"PinBall", 0x2e45b90, 0x1496f40}};
static struct { Nba14Op own; int half; _Atomic uint32_t runs, left; uint32_t ran; uint64_t gave; } nba14_op[NBA14_OPS];
static __thread int nba14_op_now, nba14_op_ticks; /* which job this thread is in (from 1), and how many steps it stands for */
static uint64_t nba14_op_run(int i, void *a, void *b, void *c, void *d) {
    const int half = nba14_op[i].half;
    const uint32_t step = nba14_step(); /* left out only right after a step it did run in: never in the first */
    if (half && nba14_op[i].ran + 1 == step) { atomic_fetch_add_explicit(&nba14_op[i].left, 1, memory_order_relaxed); return nba14_op[i].gave; }
    atomic_fetch_add_explicit(&nba14_op[i].runs, 1, memory_order_relaxed); nba14_op[i].ran = step;
    const int was = nba14_op_now, ticks = nba14_op_ticks; nba14_op_now = i + 1; nba14_op_ticks = half ? 2 : 1;
    const uint64_t r = nba14_op[i].own(a, b, c, d);
    nba14_op_now = was; nba14_op_ticks = ticks; nba14_op[i].gave = r; return r;
}
#define O(n) static ABI uint64_t nba14_op_##n(void *a, void *b, void *c, void *d) { return nba14_op_run(n, a, b, c, d); }
O(0) O(1) O(2) O(3) O(4) O(5) O(6) O(7) O(8) O(9) O(10) O(11) O(12) O(13) O(14) O(15) O(16) O(17) O(18) O(19) O(20) O(21) O(22) O(23) O(24) O(25) O(26) O(27) O(28) O(29) O(30) O(31)
#undef O
static const Nba14Op nba14_op_mine[NBA14_OPS] = {
#define O(n) nba14_op_##n
    O(0), O(1), O(2), O(3), O(4), O(5), O(6), O(7), O(8), O(9), O(10), O(11), O(12), O(13), O(14), O(15), O(16), O(17), O(18), O(19), O(20), O(21), O(22), O(23), O(24), O(25), O(26), O(27), O(28), O(29), O(30), O(31)};
#undef O
/* the ticks since the last step, asked of the asset, of its second face, or of the number at hand */
typedef ABI float (*Nba14Ticks)(void *, void *);
static Nba14Ticks nba14_ticks_own[3];
static inline float nba14_ticks(int i, void *a, void *b) { const float t = nba14_ticks_own[i](a, b); return nba14_op_ticks == 2 ? t * 2 : t; }
static ABI float nba14_ticks_0(void *a, void *b) { return nba14_ticks(0, a, b); }
static ABI float nba14_ticks_1(void *a, void *b) { return nba14_ticks(1, a, b); }
static ABI float nba14_ticks_2(void *a, void *b) { return nba14_ticks(2, a, b); }
static void *nba14_ops_report(void *x) {
    (void)x; uint32_t step = 0;
    for (;;) {
        platform_sleep_ns(30000000000ll); const uint32_t now = nba14_step(); printf("NBA 14 jobs of %u steps:", now - step); step = now;
        for (int i = 0; i < NBA14_OPS; ++i) { const uint32_t r = atomic_exchange(&nba14_op[i].runs, 0), l = atomic_exchange(&nba14_op[i].left, 0); if (r + l) printf(" %s %u", nba14_op_at[i].name, r); if (l) printf(" (left out %u)", l); }
        printf("\n"); fflush(stdout);
    }
    return NULL;
}
static void nba14_ops_set(unsigned char *image, int sixty) {
    const char *e = getenv("BB_NBA14_THINK"); const int log = e && strstr(e, "log"); const char *names = e ? strchr(e, ':') : NULL; 
    const int half = sixty && e && strstr(e, "half") && names; if (!half && !log) return;
    static const uint32_t tick[3][2] = {{0x2e6b2c8, 0x1515500}, {0x2e6b2f8, 0x1515520}, {0x2e6b330, 0x1515700}};
    static const Nba14Ticks mine[3] = {nba14_ticks_0, nba14_ticks_1, nba14_ticks_2};
    const uint64_t base = (uint64_t)(uintptr_t)image; uint64_t v;
    for (int i = 0; i < NBA14_OPS; ++i) { memcpy(&v, image + nba14_op_at[i].slot, 8); if (v != base + nba14_op_at[i].own) { printf("NBA 14: unknown build, the jobs stay\n"); return; } }
    for (int i = 0; i < 3; ++i) { memcpy(&v, image + tick[i][0], 8); if (v != base + tick[i][1]) { printf("NBA 14: unknown build, the jobs stay\n"); return; } }
    for (int i = 0; i < 3; ++i) { nba14_ticks_own[i] = (Nba14Ticks)(uintptr_t)(base + tick[i][1]); v = (uint64_t)(uintptr_t)mine[i]; memcpy(image + tick[i][0], &v, 8); }
    for (int i = 0; i < NBA14_OPS; ++i) {
        nba14_op[i].half = half && strstr(names, nba14_op_at[i].name) != NULL;
        if (!log && !nba14_op[i].half) continue;
        nba14_op[i].own = (Nba14Op)(uintptr_t)(base + nba14_op_at[i].own); v = (uint64_t)(uintptr_t)nba14_op_mine[i]; memcpy(image + nba14_op_at[i].slot, &v, 8);
        if (nba14_op[i].half) printf("NBA 14: %s runs in every second step\n", nba14_op_at[i].name);
    }
    if (log) { pthread_t t; if (!pthread_create(&t, NULL, nba14_ops_report, NULL)) pthread_detach(t); }
}
