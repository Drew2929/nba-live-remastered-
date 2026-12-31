/* The shot, as the game itself reckons it. "BBall Shot Info" keeps for each ball who shoots, when the ideal moment
 * of the shot is, how far off the release was and what that did to the chance. Its view of the values is made at
 * +0x14dc880 (self, the actor's state, the asset): pointers to the values, which stay where they are.
 *   BB_NBA14_SHOTLOG=1: a line whenever one of them changes. */
enum { SHOT_SHOOTER = 0x18, SHOT_LAST = 0x20, SHOT_TEAM = 0x28, SHOT_ANIM = 0x30, SHOT_TYPE = 0x38, SHOT_STATE = 0x58, SHOT_VALUE = 0x90, SHOT_USER = 0x98,
    SHOT_TICK = 0xa0, SHOT_THROUGH = 0xb0, SHOT_DONE = 0xb8, SHOT_IS_USER = 0xe0, SHOT_POST = 0x118, SHOT_CHANCE = 0x120, SHOT_TIMING = 0x140, SHOT_ERROR = 0x148,
    SHOT_IDEAL = 0x150, SHOT_START = 0x158, SHOT_DEFENCE = 0x160 };
static struct { void *state; unsigned char *v[42]; } nba14_shots[512]; static unsigned nba14_shot_count;
static volatile unsigned nba14_shot_calls; static volatile int nba14_shot_live;
static ABI void *(*nba14_shot_original)(unsigned char *self, void *state, void *asset);
static ABI void *nba14_shot_view(unsigned char *self, void *state, void *asset) {
    void *r = nba14_shot_original(self, state, asset);
    unsigned at = 0;
    if (nba14_play_mode() < 1 && nba14_shot_live) { nba14_shot_live = 0; nba14_shot_count = 0; } /* the next match is being built */
    while (at < nba14_shot_count && nba14_shots[at].state != state) ++at;
    ++nba14_shot_calls;
    if (at < 512) { nba14_shots[at].state = state; memcpy(nba14_shots[at].v, self + 0x18, sizeof nba14_shots[at].v); if (at == nba14_shot_count) ++nba14_shot_count; }
    return r;
}
static int nba14_watch_of = -1;
static float nba14_shot_f(int i, int what) { const unsigned char *p = nba14_shots[i].v[(what - 0x18) / 8]; float v = 0; if (p) memcpy(&v, p, 4); return v; }
static int nba14_shot_i(int i, int what) { const unsigned char *p = nba14_shots[i].v[(what - 0x18) / 8]; int v = 0; if (p) memcpy(&v, p, 4); return v; }
static int nba14_shot_b(int i, int what) { const unsigned char *p = nba14_shots[i].v[(what - 0x18) / 8]; return p ? *p : 0; }
#ifdef _WIN32
/* BB_NBA14_SHOTWATCH=1: who writes the timing error (user: whose shot it is)? (a debug register on it, in every thread) */
#include <tlhelp32.h>
static volatile LONG nba14_watch_hits; static int nba14_watch_read, nba14_watch_state; static const void *nba14_watch_too;
static LONG CALLBACK nba14_watch_trap(EXCEPTION_POINTERS *e) {
    if (e->ExceptionRecord->ExceptionCode != EXCEPTION_SINGLE_STEP || !(e->ContextRecord->Dr6 & 3)) return EXCEPTION_CONTINUE_SEARCH;
    const int second = !(e->ContextRecord->Dr6 & 1); e->ContextRecord->Dr6 = 0;
    if (nba14_watch_read || nba14_watch_state) { /* the chance: every place that touches it, a few times each */
        static uint64_t seen[256]; static int times[256]; const uint64_t at = (e->ContextRecord->Rip - (uint64_t)(uintptr_t)nba14_image) * 2 + second; int k = 0;
        while (k < 255 && seen[k] && seen[k] != at) ++k;
        seen[k] = at; if (++times[k] > 6) return EXCEPTION_CONTINUE_EXECUTION;
        InterlockedExchange(&nba14_watch_hits, 0);
    }
    if (InterlockedIncrement(&nba14_watch_hits) < 60) {
        char s[400]; int n = snprintf(s, sizeof s, "NBA 14 watch%s: value %.3f user %d at %llx", nba14_watch_read ? second ? " ball" : " man" : "", (double)(nba14_watch_read ? *(const float *)(second ? nba14_watch_too : (const void *)nba14_shots[nba14_watch_of].v[(SHOT_CHANCE - 0x18) / 8]) : nba14_shot_f(nba14_watch_of, SHOT_ERROR)), nba14_shot_i(nba14_watch_of, SHOT_USER), (unsigned long long)(e->ContextRecord->Rip - (uint64_t)(uintptr_t)nba14_image));
        const uint64_t *f = (const uint64_t *)(uintptr_t)e->ContextRecord->Rsp; /* every word on the stack that may be a way back */
        MEMORY_BASIC_INFORMATION m; const int most = VirtualQuery(f, &m, sizeof m) ? (int)(((const uint8_t *)m.BaseAddress + m.RegionSize - (const uint8_t *)f) / 8) : 0;
        for (int i = 0, k = 0; i < 400 && i < most && k < 16 && n < 380; ++i) { const uint64_t a = f[i] - (uint64_t)(uintptr_t)nba14_image; if (a > 0x400000 && a < 0x2430000) { n += snprintf(s + n, sizeof s - (size_t)n, " < %llx", (unsigned long long)a); ++k; } }
        if (nba14_watch_state) printf("%s | state %d chance %.3f\n", s, nba14_shot_i(nba14_watch_of, SHOT_STATE), (double)nba14_shot_f(nba14_watch_of, SHOT_CHANCE)); else printf("%s\n", s);
    }
    return EXCEPTION_CONTINUE_EXECUTION;
}
static void nba14_watch(const void *at) {
    HANDLE all = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0); THREADENTRY32 t = {.dwSize = sizeof t}; int n = 0;
    AddVectoredExceptionHandler(1, nba14_watch_trap);
    for (BOOL k = Thread32First(all, &t); k; k = Thread32Next(all, &t)) {
        if (t.th32OwnerProcessID != GetCurrentProcessId() || t.th32ThreadID == GetCurrentThreadId()) continue;
        HANDLE h = OpenThread(THREAD_ALL_ACCESS, FALSE, t.th32ThreadID); if (!h) continue;
        if (SuspendThread(h) != (DWORD)-1) {
            CONTEXT c; memset(&c, 0, sizeof c); c.ContextFlags = CONTEXT_DEBUG_REGISTERS;
            if (GetThreadContext(h, &c)) { c.Dr0 = (DWORD64)(uintptr_t)at; c.Dr6 = 0; c.Dr7 = (c.Dr7 & ~0xff000fULL) | 1 | ((nba14_watch_read ? 3ULL : 1ULL) << 16) | (3ULL << 18); if (nba14_watch_too) { c.Dr1 = (DWORD64)(uintptr_t)nba14_watch_too; c.Dr7 |= 4 | (3ULL << 20) | (3ULL << 22); } if (SetThreadContext(h, &c)) ++n; }
            ResumeThread(h);
        }
        CloseHandle(h);
    }
    CloseHandle(all); printf("NBA 14 watch on in %d threads\n", n);
}
static DWORD WINAPI nba14_watch_from(void *at) { nba14_watch(at); return 0; }
#endif
static void nba14_dump(void);
static uint32_t nba14_user_id = 0x4980035;
static int nba14_shot_of(const unsigned char *player); static int nba14_user_of(unsigned char *player);
static void nba14_shot_log(void) { /* once a frame */
    nba14_dump();
    static int on = -1; static char was[512][200];
    if (on < 0) on = getenv("BB_NBA14_SHOTLOG") != NULL;
    if (!on) return;
    if (nba14_play_mode() < 1) return;
    nba14_shot_live = 1;
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); const double now = ts.tv_sec + ts.tv_nsec * 1e-9;
    { static unsigned calls; static double t; if (now - t > 5) { printf("NBA 14 shot views %u of %u\n", nba14_shot_calls - calls, nba14_shot_count); calls = nba14_shot_calls; t = now; } }
    for (int i = 0; i < (int)nba14_shot_count; ++i) {
        char s[200]; if (!nba14_shots[i].state) continue;
        snprintf(s, sizeof s, "team %d anim %d type %d state %d value %d user %d/%d start %d post %d done %d in %d | tick %.1f chance %.3f timing %.3f error %.2f ideal %.2f defence %.3f",
            nba14_shot_i(i, SHOT_TEAM), nba14_shot_i(i, SHOT_ANIM), nba14_shot_i(i, SHOT_TYPE), nba14_shot_i(i, SHOT_STATE), nba14_shot_i(i, SHOT_VALUE), nba14_shot_i(i, SHOT_USER), nba14_shot_b(i, SHOT_IS_USER),
            nba14_shot_b(i, SHOT_START), nba14_shot_b(i, SHOT_POST), nba14_shot_b(i, SHOT_DONE), nba14_shot_b(i, SHOT_THROUGH), (double)nba14_shot_f(i, SHOT_TICK), (double)nba14_shot_f(i, SHOT_CHANCE),
            (double)nba14_shot_f(i, SHOT_TIMING), (double)nba14_shot_f(i, SHOT_ERROR), (double)nba14_shot_f(i, SHOT_IDEAL), (double)nba14_shot_f(i, SHOT_DEFENCE));
        if (!strcmp(s, was[i])) continue;
#ifdef _WIN32
        { const char *w = getenv("BB_NBA14_SHOTWATCH"); if (nba14_watch_of < 0 && w && !strcmp(w, "user") && nba14_shot_i(i, SHOT_USER) != -1) { nba14_watch_of = i; CreateThread(NULL, 0, nba14_watch_from, nba14_shots[i].v[(SHOT_USER - 0x18) / 8], 0, NULL); /* from outside: this thread too */ } }
        { const char *w = getenv("BB_NBA14_SHOTWATCH"); if (nba14_watch_of < 0 && w && !strcmp(w, "state") && nba14_shot_i(i, SHOT_USER) != -1) { nba14_watch_of = i; nba14_watch_state = 1; printf("NBA 14 watch: state of %d\n", i); CreateThread(NULL, 0, nba14_watch_from, nba14_shots[i].v[(SHOT_STATE - 0x18) / 8], 0, NULL); } } /* what becomes of the ball */
        { const char *w = getenv("BB_NBA14_SHOTWATCH"); static int ball = -1; if (nba14_watch_of < 0 && w && !strcmp(w, "chance")) { if (nba14_shot_i(i, SHOT_USER) != -1) ball = i; /* the thrower's and the ball's */
            if (nba14_shot_b(i, SHOT_START) && nba14_shot_i(i, SHOT_USER) == -1 && ball >= 0) { nba14_watch_of = i; nba14_watch_read = 1; nba14_watch_too = nba14_shots[ball].v[(SHOT_CHANCE - 0x18) / 8]; printf("NBA 14 watch: man %d ball %d\n", i, ball); CreateThread(NULL, 0, nba14_watch_from, nba14_shots[i].v[(SHOT_CHANCE - 0x18) / 8], 0, NULL); } } }
        if (nba14_watch_of < 0 && nba14_shot_f(i, SHOT_ERROR) != 0 && getenv("BB_NBA14_SHOTWATCH") && !strcmp(getenv("BB_NBA14_SHOTWATCH"), "1")) { nba14_watch_of = i; nba14_watch(nba14_shots[i].v[(SHOT_ERROR - 0x18) / 8]); }
#endif
        if (strstr(s, "start 1") && !strstr(was[i], "start 1")) { /* whose is it? */
            unsigned char *m = nba14_match(), *h = NULL, **p = m ? (unsigned char **)N14A(m, 0x1d8) : NULL, **e = m ? (unsigned char **)N14A(m, 0x1e0) : NULL; float ball[3], way; nba14_ball(ball, &way, &h);
            printf("NBA 14 who shoots %d:", i); for (int k = 0; p && p + k < e && k < 40; ++k) if (p[k]) printf(" %d%s=%d/%u", k, p[k] == h ? "*" : "", nba14_shot_of(p[k]), *(unsigned *)(p[k] + 0x3bc)); printf(" user %d\n", h ? nba14_user_of(h) : -2);
        }
        strcpy(was[i], s); printf("NBA 14 shot %d %.3f %p %s\n", i, now, nba14_shots[i].state, s);
    }
}
/* BB_NBA14_DUMP=<file>: every 2 seconds the match's ten players (0x2000 bytes each) and the shot views' actors, to find out what is where */
static void nba14_dump(void) {
    static const char *path; static int known; static double next; static FILE *f; unsigned char *m, *holder = NULL; float ball[3], way;
    if (!known) { known = 1; path = getenv("BB_NBA14_DUMP"); }
    if (!path || !(m = nba14_match())) return;
    struct timespec ts; clock_gettime(CLOCK_MONOTONIC, &ts); const double now = ts.tv_sec + ts.tv_nsec * 1e-9;
    if (now < next || (!f && !(f = fopen(path, "wb")))) return;
    next = now + 2; nba14_ball(ball, &way, &holder);
    unsigned char **p = (unsigned char **)N14A(m, 0x1d8), **e = (unsigned char **)N14A(m, 0x1e0); uint64_t head[4] = {0x504d5544, (uint64_t)(uintptr_t)holder, nba14_shot_count, 0};
    for (int k = 0; p && p + k < e && k < 10; ++k) head[3] = (uint64_t)k + 1;
    fwrite(head, 1, sizeof head, f);
    for (unsigned i = 0; i < nba14_shot_count; ++i) fwrite(&nba14_shots[i].state, 1, 8, f);
#ifdef _WIN32
    static int looked; if (!looked && holder) { looked = 1; /* which way leads from a player to his actor's state */
        for (int k = 0; k < (int)head[3]; k += 4) for (int i = 0; i < 0x8c0; i += 8) {
            uint64_t a; memcpy(&a, p[k] + i, 8); static uint64_t t[256], u[64]; SIZE_T got;
            for (unsigned s = 0; s < nba14_shot_count; ++s) if ((uint64_t)(uintptr_t)nba14_shots[s].state == a) printf("NBA 14 way %d: %x = state %u\n", k, i, s);
            if (a < 0x1000000000ULL || a > 0x1200000000ULL || !ReadProcessMemory(GetCurrentProcess(), (void *)(uintptr_t)a, t, sizeof t, &got)) continue;
            for (int j = 0; j < 256; ++j) {
                for (unsigned s = 0; s < nba14_shot_count; ++s) if ((uint64_t)(uintptr_t)nba14_shots[s].state == t[j]) printf("NBA 14 way %d: %x > %x = state %u\n", k, i, j * 8, s);
                if (t[j] < 0x1000000000ULL || t[j] > 0x1200000000ULL || j > 40 || !ReadProcessMemory(GetCurrentProcess(), (void *)(uintptr_t)t[j], u, sizeof u, &got)) continue;
                for (int l = 0; l < 64; ++l) for (unsigned s = 0; s < nba14_shot_count; ++s) if ((uint64_t)(uintptr_t)nba14_shots[s].state == u[l]) printf("NBA 14 way %d: %x > %x > %x = state %u\n", k, i, j * 8, l * 8, s);
            }
        }
    }
#endif
    for (uint64_t k = 0; k < head[3]; ++k) { fwrite(&p[k], 1, 8, f); fwrite(p[k], 1, 0x2000, f); }
    fflush(f);
}
static void nba14_shot(unsigned char *image) {
    static const unsigned char want[14] = {0x55, 0x48, 0x89, 0xe5, 0x41, 0x57, 0x41, 0x56, 0x41, 0x54, 0x53, 0x48, 0x89, 0xd3};
    unsigned char *at = image + 0x14dc880, *q;
    if (memcmp(at, want, 14) || !(q = platform_map_anonymous(4096, PROT_READ | PROT_WRITE | PROT_EXEC))) { printf("NBA 14: unknown build, the shot stays unseen\n"); return; }
    const uint64_t back = (uint64_t)(uintptr_t)at + 14, to = (uint64_t)(uintptr_t)nba14_shot_view;
    memcpy(q, at, 14); q[14] = 0x49; q[15] = 0xbb; memcpy(q + 16, &back, 8); q[24] = 0x41; q[25] = 0xff; q[26] = 0xe3;
    nba14_shot_original = (ABI void *(*)(unsigned char *, void *, void *))q;
    at[0] = 0x48; at[1] = 0xb8; memcpy(at + 2, &to, 8); at[10] = 0xff; at[11] = 0xe0;
}
/* Whose pad moves a player: the ball's keeper asks its "users" for it (+0x119d350: self + 0xc8, function 0x60). Self is
 * noted on its way through: it knows the number of the attribute. The actor's state (player + 0x48 > 8, attributes at + 0x40) carries it. -1: nobody's. */
static unsigned char *volatile *nba14_keeper;
static void nba14_users(unsigned char *image) {
    static const unsigned char want[12] = {0x55, 0x48, 0x89, 0xe5, 0x41, 0x57, 0x41, 0x56, 0x41, 0x55, 0x41, 0x54};
    unsigned char *at = image + 0x119d350, *page, *q;
    if (memcmp(at, want, 12) || !(page = platform_map_anonymous(4096, PROT_READ | PROT_WRITE | PROT_EXEC))) { printf("NBA 14: unknown build, whose shot it is stays unknown\n"); return; }
    const uint64_t back = (uint64_t)(uintptr_t)at + 12, to = (uint64_t)(uintptr_t)(page + 64); const int32_t r = (int32_t)(page - (page + 64 + 7));
    q = page + 64; q[0] = 0x48; q[1] = 0x89; q[2] = 0x3d; memcpy(q + 3, &r, 4); q += 7; /* mov [page], rdi */
    memcpy(q, at, 12); q[12] = 0x49; q[13] = 0xbb; memcpy(q + 14, &back, 8); q[22] = 0x41; q[23] = 0xff; q[24] = 0xe3;
    at[0] = 0x48; at[1] = 0xb8; memcpy(at + 2, &to, 8); at[10] = 0xff; at[11] = 0xe0; nba14_keeper = (void *)page;
}
#ifdef _WIN32
static int nba14_peek(uint64_t at, void *to, size_t n) { SIZE_T got; return at > 0x1000 && at < 0x7fffffffffffULL && ReadProcessMemory(GetCurrentProcess(), (void *)(uintptr_t)at, to, n, &got) && got == n; }
/* an attribute of an actor (+0x11072e0): a tree by the attribute's number, then its parent's */
static int nba14_attribute(uint64_t set, uint32_t id, uint32_t *value) {
    for (int up = 0; up < 6 && set; ++up) {
        uint64_t root, next; if (!nba14_peek(set, &root, 8) || !nba14_peek(set + 8, &next, 8)) return 0;
        const uint32_t n = id & 0x7fff; uint32_t level = (n >> 2) / 7, slot = n - level * 28; 
        while (root && level) { if (!nba14_peek(root + ((level - 1) & 3) * 8 + 0xe0, &root, 8)) return 0; level = (level - 1) >> 2; }
        uint64_t leaf, map; if (root) { if (!nba14_peek(root + slot * 8, &leaf, 8)) return 0; const uint32_t bits = id >> 16; if (leaf) { if (!nba14_peek(leaf + ((id >> 22) & 3) * 8 + 0xe0, &map, 8)) return 0; if (map >> (bits & 63) & 1) return nba14_peek(leaf + (bits & 255), value, 4); } }
        set = next;
    }
    return 0;
}
#else
static int nba14_peek(uint64_t at, void *to, size_t n) { (void)at; (void)to; (void)n; return 0; }
static int nba14_attribute(uint64_t set, uint32_t id, uint32_t *value) { (void)set; (void)id; (void)value; return 0; }
#endif
/* BB_NBA14_STATES=<list> <log>: game states of the players, by name, as they change (to see which move the game picks and why).
 * The list: first line "delta <hex: from the asset's key back to its start>", then "<b|i|f> <name> <key>". The log: time player name value. */
static struct { char kind, name[60]; unsigned char key[16]; uint32_t id; } nba14_state[128]; static int nba14_state_n; static volatile int nba14_state_ready; static FILE *nba14_state_out;
#ifdef _WIN32
static unsigned long __stdcall nba14_state_find(void *no) {
    (void)no; char list[600]; snprintf(list, sizeof list, "%s", getenv("BB_NBA14_STATES")); char *sp = strchr(list, '|'); if (!sp) return 0; *sp++ = 0;
    FILE *f = fopen(list, "rb"); if (!f) return 0;
    char line[300], hex[40]; unsigned delta = 0;
    while (fgets(line, sizeof line, f) && nba14_state_n < 128) {
        if (sscanf(line, "delta %x", &delta) == 1) continue;
        int n = nba14_state_n; if (sscanf(line, "%c %59s %33s", &nba14_state[n].kind, nba14_state[n].name, hex) != 3) continue;
        for (int k = 0; k < 16; ++k) { unsigned b = 0; sscanf(hex + 2 * k, "%2x", &b); nba14_state[n].key[k] = (unsigned char)b; }
        ++nba14_state_n;
    }
    fclose(f); f = fopen(sp, "wb"); if (!f) return 0;
    static unsigned char maybe[65536]; static unsigned char part[1 << 20]; for (int k = 0; k < nba14_state_n; ++k) { uint16_t h; memcpy(&h, nba14_state[k].key, 2); maybe[h] = 1; }
    MEMORY_BASIC_INFORMATION r; uint64_t at = 0x1000000000ULL; int seen = 0;
    while (at < 0x1200000000ULL && VirtualQuery((void *)(uintptr_t)at, &r, sizeof r)) {
        const uint64_t end = (uint64_t)(uintptr_t)r.BaseAddress + r.RegionSize;
        if (r.State == MEM_COMMIT && !(r.Protect & (PAGE_GUARD | PAGE_NOACCESS))) for (uint64_t p = at; p < end; p += sizeof part) {
            const size_t n = end - p < sizeof part ? (size_t)(end - p) : sizeof part; SIZE_T got = 0; if (!ReadProcessMemory(GetCurrentProcess(), (void *)(uintptr_t)p, part, n, &got)) continue;
            for (size_t o = 0; o + 16 <= got; o += 4) { uint16_t h; memcpy(&h, part + o, 2); if (!maybe[h]) continue;
                for (int k = 0; k < nba14_state_n; ++k) if (!memcmp(part + o, nba14_state[k].key, 16)) {
                    uint32_t id = 0; uint64_t obj = 0; nba14_peek(p + o + 16, &obj, 8); if (obj < 0x1000000000ULL || obj > 0x1200000000ULL) continue; /* the game's table: key, object, next */
                    uint64_t own = 0; nba14_peek(obj + 0x48, &own, 8); /* some have a pointer before the number */ uint64_t kind = 0; nba14_peek(obj + 0x50, &kind, 8); if (nba14_peek(obj + (kind >> 32 == 8 ? 0x60 : !own || own >> 32 == 0x10 || own >> 32 == 0x11 ? 0x50 : 0x48), &id, 4) && (id & 0x7fff) != 0x7fff && id && !nba14_state[k].id) nba14_state[k].id = id;
                    if (seen++ < 60) { fprintf(f, "# %s object %llx:", nba14_state[k].name, (unsigned long long)obj); for (int q = 0; q < 0x90; q += 8) { uint64_t w = 0; nba14_peek(obj + (uint64_t)q, &w, 8); fprintf(f, " %llx", (unsigned long long)w); } fputc('\n', f); } } }
        }
        at = end;
    }
    for (int k = 0; k < nba14_state_n; ++k) fprintf(f, "# id %s %x\n", nba14_state[k].name, nba14_state[k].id);
    fflush(f); setvbuf(f, NULL, _IONBF, 0); nba14_state_out = f; nba14_state_ready = delta != 0; return 0;
}
#endif
static void nba14_states(double now, unsigned char **p, unsigned char **q, unsigned char *holder) {
    static int asked; if (!asked) { asked = 1;
#ifdef _WIN32
        if (getenv("BB_NBA14_STATES")) CreateThread(NULL, 0, nba14_state_find, NULL, 0, NULL);
#endif
    }
    if (!nba14_state_ready) return;
    static uint32_t was[40][128]; static unsigned char had[40][128];
    for (int k = 0; p && p < q && k < 40; ++p, ++k) if (*p && fabsf(*(float *)(*p + 0x18)) < 29) {
        uint64_t set; if (!nba14_peek((uint64_t)(uintptr_t)*p + 0x48, &set, 8) || !nba14_peek(set + 8, &set, 8)) continue;
        for (int n = 0; n < nba14_state_n; ++n) { if (!nba14_state[n].id || (nba14_state[n].kind == 'f' && *p != holder)) continue;
            uint32_t v = 0; if (!nba14_attribute(set + 0x40, nba14_state[n].id, &v)) continue; if (nba14_state[n].kind == 'b') v &= 255;
            if (had[k][n] && was[k][n] == v) continue;
            had[k][n] = 1; was[k][n] = v; float fl; memcpy(&fl, &v, 4);
            if (nba14_state[n].kind == 'f') fprintf(nba14_state_out, "%.3f %d %s %.3f\n", now, k, nba14_state[n].name, (double)fl); else fprintf(nba14_state_out, "%.3f %d %s %d\n", now, k, nba14_state[n].name, (int)v);
        }
    }
}
static int nba14_user_of(unsigned char *player) { /* 0 .. 3: the pad that moves this player */
    uint32_t v = 0xffffffff;
    unsigned char *self = nba14_keeper ? *nba14_keeper : NULL, *users = NULL, *g = NULL;
    if (nba14_play_mode() < 1) { if (nba14_keeper) *nba14_keeper = NULL; return -1; }
    if (self) { if (nba14_peek((uint64_t)(uintptr_t)self + 0xc8, &users, 8) && nba14_peek((uint64_t)(uintptr_t)users + 0x30, &g, 8)) { uint32_t n; if (nba14_peek((uint64_t)(uintptr_t)g + 0x48, &n, 4) && (n & 0x7fff) != 0x7fff) nba14_user_id = n; } *nba14_keeper = NULL; }
    uint64_t set; if (!nba14_peek((uint64_t)(uintptr_t)player + 0x48, &set, 8) || !nba14_peek(set + 8, &set, 8) || !nba14_attribute(set + 0x40, nba14_user_id, &v)) return -1;
    return v < 4 ? (int)v : -1;
}
