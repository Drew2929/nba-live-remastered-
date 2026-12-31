/* The announcers' script asks for facts of the match by number (+0x10d3860). For three of them it goes to the match's
 * own object ([+0x30d6a88]) without looking whether there is one, and between two matches there is none: the game fell
 * over loading practice after a match (29 Dec 2026, +0x10ab609). Everywhere else in that function "nothing there" leaves
 * the answer at -1 and goes on (+0x10d3be1); now here too. */
static void nba14_talk(unsigned char *image) {
    static const struct { uint32_t at, ask; } spot[3] = {{0x10d4b75, 0x10aca50}, {0x10d4b89, 0x10ab600}, {0x10d4bfd, 0x10c4660}};
    unsigned char *q; int done = 0;
    for (int i = 0; i < 3; ++i) { /* lea rax, [the object's place]; mov rdi, [rax]; call ask; jmp +0x10d3bdb */
        const unsigned char *p = image + spot[i].at; int32_t a, b, c; memcpy(&a, p + 3, 4); memcpy(&b, p + 11, 4); memcpy(&c, p + 16, 4);
        if (p[0] != 0x48 || p[1] != 0x8d || p[2] != 0x05 || p[7] != 0x48 || p[8] != 0x8b || p[9] != 0x38 || p[10] != 0xe8 || p[15] != 0xe9 ||
            spot[i].at + 7 + (uint32_t)a != 0x30d6a88 || spot[i].at + 15 + (uint32_t)b != spot[i].ask || spot[i].at + 20 + (uint32_t)c != 0x10d3bdb) { printf("NBA 14: unknown build, the announcers stay as they are\n"); return; }
    }
    if (!(q = platform_map_anonymous(4096, PROT_READ | PROT_WRITE | PROT_EXEC))) return;
    for (int i = 0; i < 3; ++i, q += 64) {
        unsigned char *at = image + spot[i].at, *w = q; uint64_t v;
#define N14T(...) do { static const unsigned char x[] = {__VA_ARGS__}; memcpy(w, x, sizeof x); w += sizeof x; } while (0)
#define N14A64(o) do { v = (uint64_t)(uintptr_t)(image + (o)); memcpy(w, &v, 8); w += 8; } while (0)
        N14T(0x48, 0xb8); N14A64(0x30d6a88); N14T(0x48, 0x8b, 0x38, 0x48, 0x85, 0xff, 0x74, 25); /* rdi = [object]; none: on to the end */
        N14T(0x48, 0xb8); N14A64(spot[i].ask); N14T(0xff, 0xd0);                                  /* call ask */
        N14T(0x49, 0xbb); N14A64(0x10d3bdb); N14T(0x41, 0xff, 0xe3);                              /* its answer */
        N14T(0x49, 0xbb); N14A64(0x10d3be1); N14T(0x41, 0xff, 0xe3);                              /* no answer */
#undef N14A64
#undef N14T
        at[0] = 0x48; at[1] = 0xb8; v = (uint64_t)(uintptr_t)q; memcpy(at + 2, &v, 8); at[10] = 0xff; at[11] = 0xe0; ++done;
    }
    printf("NBA 14: the announcers ask before they speak of a match (%d)\n", done);
}
