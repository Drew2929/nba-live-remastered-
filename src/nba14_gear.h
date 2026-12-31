/* Other gear with every game (menu "Random look every game"). The game asks for what a player wears in one place (+0x5cc800: 17 numbers of
 * the roster into his settings, + 0x78). What comes out of there is changed for the players of the roster (shorts.txt has them all); a
 * player the user made himself keeps his things. Numbers: wwe_nba_*accessory in nba_ng_db.db, left ones odd or even as listed there. */
enum { GEAR_FINGER_L, GEAR_FINGER_R, GEAR_WRIST_L, GEAR_WRIST_R, GEAR_FOREARM_L, GEAR_FOREARM_R, GEAR_ELBOW_L, GEAR_ELBOW_R, GEAR_BICEP_L, GEAR_BICEP_R, GEAR_KNEE_L, GEAR_KNEE_R, GEAR_CALF_L, GEAR_CALF_R, GEAR_HEAD, GEAR_SOCK, GEAR_SHOE };
static unsigned char *nba14_match(void);
/* one number a game: it changes only while no match is on */
static uint64_t nba14_game_seed(void) {
    static uint64_t last, game; const uint64_t now = platform_monotonic_ns();
    if (!game || (now - last > 15000000000ull && !nba14_match())) game = now | 1;
    last = now; return game;
}
static float nba14_chance(uint64_t *h) { *h ^= *h >> 30; *h *= 0xbf58476d1ce4e5b9ull; *h ^= *h >> 27; *h *= 0x94d049bb133111ebull; *h ^= *h >> 31; *h += 0x9e3779b97f4a7c15ull; return (float)(*h >> 40) / 16777216.0f; }
static void nba14_random_gear(uint32_t id, int32_t *g) {
    uint64_t h = nba14_game_seed() ^ (id * 0x9e3779b97f4a7c15ull) ^ 0x6765617221ull; float r = nba14_chance(&h);
    const int tone = r < 0.50f ? 0 : r < 0.78f ? 1 : 2; /* the team's color, black, white: one for all he wears */
    for (int i = 0; i < GEAR_HEAD; ++i) g[i] = 0;
    /* arms: a sleeve, a padded one, a band; one side */
    static const int sleeve[3] = {42, 50, 56}, comb[3] = {62, 71, 69}, pad[3] = {46, 52, 58}, band[3] = {40, 48, 54};
    r = nba14_chance(&h); const int right = nba14_chance(&h) < 0.42f; int arm = 0;
    if (r < 0.17f) arm = sleeve[tone]; else if (r < 0.25f) arm = comb[tone]; else if (r < 0.30f) arm = pad[tone]; else if (r < 0.35f) arm = band[tone];
    if (arm) g[right ? GEAR_BICEP_R : GEAR_BICEP_L] = arm + right;
    const int covered = arm && r < 0.30f ? 1 + right : 0; /* 1 left, 2 right */
    r = nba14_chance(&h);
    if (r < 0.10f) { const int side = covered ? covered == 1 : nba14_chance(&h) < 0.5f; static const int e[3] = {5, 9, 13}, p[3] = {7, 11, 15}; g[side ? GEAR_ELBOW_R : GEAR_ELBOW_L] = (r < 0.06f ? e : p)[tone] + side; }
    /* wrists: rubber band, sweatband, two bands */
    static const int wrist[3][3] = {{11, 13, 15}, {17, 19, 21}, {23, 25, 27}};
    r = nba14_chance(&h); const int both = r < 0.10f; if (r < 0.46f) for (int side = 0; side < 2; ++side) { const float what = nba14_chance(&h); if ((both || side == (r < 0.28f)) && covered != side + 1) g[side ? GEAR_WRIST_R : GEAR_WRIST_L] = wrist[tone][what < 0.45f ? 0 : what < 0.85f ? 1 : 2] + side; }
    /* legs: tights on both, one leg sleeve, knee pads */
    static const int tights[3] = {15, 25, 35}, knee[3] = {11, 21, 31}, high[3] = {13, 23, 33}, kneepad[3] = {9, 19, 29}, calf[3] = {9, 11, 13};
    r = nba14_chance(&h); const int leg = nba14_chance(&h) < 0.5f;
    if (r < 0.24f) { g[GEAR_KNEE_L] = tights[tone]; g[GEAR_KNEE_R] = tights[tone] + 1; }
    else if (r < 0.36f) g[leg ? GEAR_KNEE_R : GEAR_KNEE_L] = tights[tone] + leg;
    else if (r < 0.45f) { g[GEAR_KNEE_L] = knee[tone]; g[GEAR_KNEE_R] = knee[tone] + 1; }
    else if (r < 0.52f) g[leg ? GEAR_KNEE_R : GEAR_KNEE_L] = high[tone] + leg;
    else if (r < 0.60f) { g[GEAR_KNEE_L] = kneepad[tone]; if (r < 0.56f) g[GEAR_KNEE_R] = kneepad[tone] + 1; }
    else if (r < 0.64f) g[leg ? GEAR_CALF_R : GEAR_CALF_L] = calf[tone] + leg;
    /* tape on a finger */
    static const int left[4] = {4, 5, 19, 21}, rights[4] = {14, 15, 22, 24};
    r = nba14_chance(&h); if (r < 0.13f) g[r < 0.065f ? GEAR_FINGER_L : GEAR_FINGER_R] = (r < 0.065f ? left : rights)[(int)(nba14_chance(&h) * 3.99f)];
    /* the headband stays with those who have one, most nights */
    if (g[GEAR_HEAD] && nba14_chance(&h) < 0.3f) g[GEAR_HEAD] = 0;
}
/* <mods>/shoes.txt: shoes that are nobody's own. Who wears one of them gets another one of the same maker now and then; who has none of
 * his own (0) mostly gets one. */
static struct { int32_t code, maker; } nba14_shoe_pool[128];
static int nba14_shoe_count;
static void nba14_shoes_load(void) {
    const char *mods = getenv("BB_NBA14_MODS"); char path[600], line[200]; FILE *f; int code, maker;
    if (!mods || !*mods || (size_t)snprintf(path, sizeof path, "%s/shoes.txt", mods) >= sizeof path || !(f = fopen(path, "r"))) return;
    while (nba14_shoe_count < 128 && fgets(line, sizeof line, f)) if (sscanf(line, "%d %d", &code, &maker) == 2 && code > 0) { nba14_shoe_pool[nba14_shoe_count].code = code; nba14_shoe_pool[nba14_shoe_count++].maker = maker; }
    fclose(f);
}
static int32_t nba14_random_shoe(uint32_t id, int32_t code) {
    uint64_t h = nba14_game_seed() ^ (id * 0x9e3779b97f4a7c15ull) ^ 0x73686f6573ull; int maker = code ? 0 : -1, many = 0, pick;
    for (int i = 0; i < nba14_shoe_count; ++i) if (nba14_shoe_pool[i].code == code) maker = nba14_shoe_pool[i].maker;
    if (!maker || nba14_chance(&h) > (code ? 0.5f : 0.8f)) return code;
    for (int i = 0; i < nba14_shoe_count; ++i) many += maker < 0 || nba14_shoe_pool[i].maker == maker;
    pick = (int)(nba14_chance(&h) * (float)many);
    for (int i = 0; i < nba14_shoe_count; ++i) if ((maker < 0 || nba14_shoe_pool[i].maker == maker) && !pick--) return nba14_shoe_pool[i].code;
    return code;
}
static int nba14_known(uint32_t id) { for (int i = 0; id && i < nba14_shorts_count; ++i) if (nba14_shorts_table[i].id == id) return 1; return 0; }
static ABI void (*nba14_gear_original)(void *, uint32_t **, unsigned char *), (*nba14_shoes_original)(void *, uint32_t **, unsigned char *);
/* his fourteen pairs (home, road, holidays), + 0xbc */
static ABI void nba14_shoes(void *self, uint32_t **who, unsigned char *settings) {
    nba14_shoes_original(self, who, settings);
    const uint32_t id = who && *who ? **who : 0; int32_t *g = (int32_t *)(settings + 0xbc);
    if (nba14_random_look && nba14_known(id)) for (int i = 0; i < 14; ++i) if (g[i] >= 0) g[i] = nba14_random_shoe(id, g[i]);
}
static ABI void nba14_gear(void *self, uint32_t **who, unsigned char *settings) {
    nba14_gear_original(self, who, settings);
    static int told; const uint32_t id = who && *who ? **who : 0; int32_t *g = (int32_t *)(settings + 0x78);
    if (!nba14_random_look || !nba14_known(id)) return;
    nba14_random_gear(id, g); g[GEAR_SHOE] = nba14_random_shoe(id, g[GEAR_SHOE]);
    if (told < 40) { ++told; printf("NBA 14 gear: player %u:", id); for (int i = 0; i < 17; ++i) printf(" %d", g[i]); printf("\n"); }
}
static void *nba14_before(unsigned char *at, void *mine) { /* both functions begin with the same 14 bytes */
    static const unsigned char want[14] = {0x55, 0x48, 0x89, 0xe5, 0x41, 0x57, 0x41, 0x56, 0x41, 0x54, 0x53, 0x49, 0x89, 0xd6}; unsigned char *q;
    if (memcmp(at, want, sizeof want) || !(q = platform_map_anonymous(4096, PROT_READ | PROT_WRITE | PROT_EXEC))) return NULL;
    const uint64_t back = (uint64_t)(uintptr_t)at + 14, to = (uint64_t)(uintptr_t)mine;
    memcpy(q, at, 14); q[14] = 0x49; q[15] = 0xbb; memcpy(q + 16, &back, 8); q[24] = 0x41; q[25] = 0xff; q[26] = 0xe3; /* movabs r11; jmp r11 */
    at[0] = 0x48; at[1] = 0xb8; memcpy(at + 2, &to, 8); at[10] = 0xff; at[11] = 0xe0; at[12] = at[13] = 0x90;
    return q;
}
static void nba14_gears(unsigned char *image) {
    if (!nba14_shorts_count) return;
    nba14_shoes_load();
    *(void **)&nba14_gear_original = nba14_before(image + 0x5cc800, (void *)nba14_gear);
    if (nba14_shoe_count) *(void **)&nba14_shoes_original = nba14_before(image + 0x5cc950, (void *)nba14_shoes);
    if (!nba14_gear_original) printf("NBA 14: unknown build, everybody wears what the roster says\n");
}
