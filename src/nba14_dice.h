/* The game's dice with 60 steps a second. Its rules ask "is a fresh random number below x" in every step for as long as
 * something could happen; LIVE 14 always had 30 steps a second, so with 60 every such chance comes twice as often (three
 * whole games: 15 to 17 lost balls instead of 6 to 10). All play code draws from one service (BBallRandomNumber, whole
 * numbers +0x1219190 / +0x12191f0, floats +0x1219250 / +0x12192c0), which advances a number in the actor's state at
 * +0xe363b0. A draw at the same place of the code for the same actor in the very next step gets the number of the step
 * before, once: one roll for two steps, as in the original. The assets RandomValue (+0xe363d0, +0xe36480, +0xe36370) get
 * the same, though a match hardly reads them. The step's number is the simulation loop's own count (+0x2f5ed58, + 0x68).
 * BB_NBA14_DICE=0 leaves the dice alone, =log lists where is drawn how often, =off+log lists without changing. */
#include <stdatomic.h>
typedef struct { uint64_t who, seed; uint32_t step; uint8_t n, had, again; uint64_t value[8]; } Nba14Die;
static Nba14Die nba14_dice[8192];
static atomic_flag nba14_dice_lock = ATOMIC_FLAG_INIT;
static int nba14_dice_mode; /* 0 as they are, 1 one roll for two steps */
static int nba14_dice_log;
static struct { uint64_t who; uint32_t kind, all, next, last, kept, seeds[4]; float lo, hi; uint64_t class; } nba14_dice_seen[1024];
static uint32_t nba14_step(void) { unsigned char *loop = N14A(nba14_image, NBA14_SIM_CLOCK); return loop ? *(volatile uint32_t *)(void *)(loop + 0x68) : 0; }
static uint64_t nba14_roll(void *who, uint32_t *seed, int kind, float lo, float hi) {
    const uint32_t step = nba14_step(); uint64_t v = 0; int fresh = 1, seen = -1;
    while (atomic_flag_test_and_set_explicit(&nba14_dice_lock, memory_order_acquire)) {}
    if (nba14_dice_log) {
        uint32_t h = (uint32_t)(((uint64_t)(uintptr_t)who >> 4) * 2654435761u) >> 22; int i = 0;
        for (; i < 1024 && nba14_dice_seen[h].who && nba14_dice_seen[h].who != (uint64_t)(uintptr_t)who; ++i) h = (h + 1) & 1023;
        if (i < 1024) { seen = (int)h; nba14_dice_seen[h].seeds[step & 3] = (uint32_t)(uintptr_t)seed; nba14_dice_seen[h].who = (uint64_t)(uintptr_t)who; nba14_dice_seen[h].kind = (uint32_t)kind; nba14_dice_seen[h].all++; if (nba14_dice_seen[h].last + 1 == step) nba14_dice_seen[h].next++; nba14_dice_seen[h].last = step; nba14_dice_seen[h].lo = lo; nba14_dice_seen[h].hi = hi; nba14_dice_seen[h].class = kind == 2 && lo > 0 ? 0 : 1; }
    }
    Nba14Die *d = NULL;
    if (nba14_dice_mode) {
        uint32_t h = (uint32_t)((((uint64_t)(uintptr_t)who >> 4) * 2654435761u ^ ((uint64_t)(uintptr_t)seed >> 2) * 40503u) & 8191);
        d = nba14_dice + h;
        for (int i = 0; i < 6; ++i) { Nba14Die *e = nba14_dice + ((h + (uint32_t)i) & 8191); if (e->who == (uint64_t)(uintptr_t)who && e->seed == (uint64_t)(uintptr_t)seed) { d = e; break; } if (e->step + 1 < step && d->step + 1 >= step) d = e; }
        if (d->who != (uint64_t)(uintptr_t)who || d->seed != (uint64_t)(uintptr_t)seed) { memset(d, 0, sizeof *d); d->who = (uint64_t)(uintptr_t)who; d->seed = (uint64_t)(uintptr_t)seed; d->step = step - 2; }
        if (d->step != step) { d->again = d->step + 1 == step && !d->again; d->had = d->n; d->n = 0; d->step = step; }
        if (d->n < 8) { if (d->again && d->n < d->had) { fresh = 0; v = d->value[d->n]; if (seen >= 0) nba14_dice_seen[seen].kept++; } } else d = NULL;
    }
    if (fresh) { const uint64_t w = *seed * 0x41c64e6dull + 0x3039; *seed = (uint32_t)w; v = kind == 2 ? w >> 16 : (w >> 22) & 0xffffff; }
    if (d) { d->value[d->n] = v; d->n++; }
    atomic_flag_clear_explicit(&nba14_dice_lock, memory_order_release);
    return v;
}
static float nba14_dice_float(unsigned char *self, void *set, uint32_t id, uint32_t own, uint32_t lo_at, uint32_t back, uint32_t whole) {
    uint32_t flags, *seed = NULL; memcpy(&flags, self + id + 0x10, 4);
    if ((flags & 0x7fff) != 0x7fff) seed = ((ABI uint32_t *(*)(void *, void *))(void *)(nba14_image + 0x11072e0))(set, self + id);
    if (!seed) seed = (uint32_t *)(void *)(self + own);
    float lo, hi, of; memcpy(&lo, self + lo_at, 4); memcpy(&hi, self + lo_at + 4, 4); memcpy(&of, nba14_image + whole, 4); (void)back;
    return lo + (hi - lo) * ((float)(int32_t)nba14_roll(self, seed, back ? 1 : 0, lo, hi) / of);
}
static ABI float nba14_dice_a(unsigned char *self, void *set) { return nba14_dice_float(self, set, 0x30, 0x44, 0x50, 0, 0x2544680); }
static ABI float nba14_dice_b(unsigned char *self, void *set) { return nba14_dice_float(self, set, 0x10, 0x24, 0x30, 0x20, 0x2544684); }
static ABI uint64_t nba14_dice_whole(unsigned char *self, void *set) { return nba14_roll(self, ((ABI uint32_t *(*)(void *, void *, int))(void *)(nba14_image + 0x1107180))(set, self + 0x30, 1), 2, 0, 0); }
static ABI uint64_t nba14_dice_draw(uint32_t *seed, uint64_t outer, uint64_t inner) { /* outer: who asked the service, inner: who asked this function */
    const uint64_t in = inner - (uint64_t)(uintptr_t)nba14_image, who = in >= 0x1219190 && in < 0x1219330 ? outer : inner;
    return nba14_roll((void *)(uintptr_t)who, seed, 2, (float)(in >= 0x1219190 && in < 0x1219330), 0);
}
static void *nba14_dice_report(void *x) {
    (void)x;
    for (;;) {
        platform_sleep_ns(30000000000ll); printf("NBA 14 dice: step %u\n", nba14_step());
        for (int i = 0; i < 1024; ++i) if (nba14_dice_seen[i].all > 5) {
            const uint64_t w = nba14_dice_seen[i].who - (uint64_t)(uintptr_t)nba14_image;
            printf("NBA 14 die at +%llx kind %u%s read %u next step %u kept %u seeds %x %x %x %x\n", (unsigned long long)w, nba14_dice_seen[i].kind, nba14_dice_seen[i].class ? "" : " service", nba14_dice_seen[i].all, nba14_dice_seen[i].next, nba14_dice_seen[i].kept, nba14_dice_seen[i].seeds[0], nba14_dice_seen[i].seeds[1], nba14_dice_seen[i].seeds[2], nba14_dice_seen[i].seeds[3]);
        }
        fflush(stdout);
    }
    return NULL;
}
static void nba14_dice_set(unsigned char *image, int sixty) {
    const char *e = getenv("BB_NBA14_DICE"); nba14_dice_log = e && strstr(e, "log"); nba14_dice_mode = sixty && !(e && (*e == '0' || strstr(e, "off")));
    if (!nba14_dice_log && !nba14_dice_mode) return;
    static const unsigned char a[] = {0x55, 0x48, 0x89, 0xe5, 0x53, 0x50, 0x48, 0x89, 0xfb, 0xb8, 0xff, 0x7f, 0, 0}, c[] = {0x55, 0x48, 0x89, 0xe5, 0x48, 0x8d, 0x47, 0x30, 0x48, 0x89, 0xf7, 0x48, 0x89, 0xc6};
    const struct { uint32_t at; const unsigned char *want; void *mine; } p[] = {{0xe363d0, a, (void *)nba14_dice_a}, {0xe36480, a, (void *)nba14_dice_b}, {0xe36370, c, (void *)nba14_dice_whole}};
    for (int i = 0; i < 3; ++i) if (memcmp(image + p[i].at, p[i].want, 14)) { printf("NBA 14: unknown build, the dice stay\n"); return; }
    for (int i = 0; i < 3; ++i) { unsigned char *q = image + p[i].at; const uint64_t to = (uint64_t)(uintptr_t)p[i].mine; q[0] = 0x48; q[1] = 0xb8; memcpy(q + 2, &to, 8); q[10] = 0xff; q[11] = 0xe0; }
    {   /* rdi: the number; its asker's frame is still rbp */
        static const unsigned char want[22] = {0x8b, 0x07, 0x48, 0x69, 0xc0, 0x6d, 0x4e, 0xc6, 0x41, 0x48, 0x05, 0x39, 0x30, 0, 0, 0x89, 0x07, 0x48, 0xc1, 0xe8, 0x10, 0xc3};
        unsigned char *at = image + 0xe363b0, *q = platform_map_anonymous(4096, PROT_READ | PROT_WRITE | PROT_EXEC); const uint64_t to = (uint64_t)(uintptr_t)nba14_dice_draw, stub = (uint64_t)(uintptr_t)q;
        if (memcmp(at, want, sizeof want) || !q) { printf("NBA 14: unknown build, the play's dice stay\n"); return; }
        static const unsigned char code[] = {0x48, 0x8b, 0x75, 0x08, 0x48, 0x8b, 0x14, 0x24, 0x48, 0xb8}; memcpy(q, code, sizeof code); memcpy(q + 10, &to, 8); q[18] = 0xff; q[19] = 0xe0;
        at[0] = 0x48; at[1] = 0xb8; memcpy(at + 2, &stub, 8); at[10] = 0xff; at[11] = 0xe0;
    }
    if (nba14_dice_log) { pthread_t t; if (!pthread_create(&t, NULL, nba14_dice_report, NULL)) pthread_detach(t); }
    printf("NBA 14: the dice %s\n", nba14_dice_mode ? "are rolled once for two steps" : "as they are");
}
