/* BB_NBA14_TRACE=1 (tests): says when some of the game's own functions are entered, with their first arguments and who called. */
static ABI void nba14_trace_say(uint64_t id, uint64_t a, uint64_t b, uint64_t c, uint64_t from) {
    static uint64_t was[4]; static unsigned same; const uint64_t is[4] = {id, a, b, c};
    if (!memcmp(was, is, sizeof was) && ++same > 3) return;
    if (memcmp(was, is, sizeof was)) { memcpy(was, is, sizeof was); same = 0; }
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    printf("NBA 14 trace %.3f +0x%llx (%llx, %llx, %llx) from +0x%llx\n", t.tv_sec + t.tv_nsec * 1e-9, (unsigned long long)id, (unsigned long long)a, (unsigned long long)b, (unsigned long long)c, (unsigned long long)(from - (uint64_t)(uintptr_t)nba14_image));
}
static void nba14_trace(unsigned char *image) {
    static const struct { uint32_t at; unsigned char n; } f[] = {{0x96a7b0, 12}, {0x96ad60, 14}, {0x96ae50, 13}, {0x1abece0, 12}, {0x1ab12d0, 12}, {0x1ab14b0, 13}, {0x1ab16b0, 13}, {0x1ab18e0, 12}, {0x1abeb10, 12}};
    if (!getenv("BB_NBA14_TRACE")) return;
    unsigned char *page = platform_map_anonymous(4096, PROT_READ | PROT_WRITE | PROT_EXEC); if (!page) return;
    static const unsigned char save[] = {0x57, 0x56, 0x52, 0x51, 0x41, 0x50, 0x41, 0x51, 0x50, 0x41, 0x52, 0x41, 0x53, 0x48, 0x89, 0xd1, 0x48, 0x89, 0xf2, 0x48, 0x89, 0xfe, 0x4c, 0x8b, 0x44, 0x24, 0x48, 0xbf},
                               back_[] = {0x41, 0x5b, 0x41, 0x5a, 0x58, 0x41, 0x59, 0x41, 0x58, 0x59, 0x5a, 0x5e, 0x5f};
    for (size_t i = 0; i < sizeof f / sizeof *f; ++i) {
        unsigned char *at = image + f[i].at, *q = page + i * 128; if (f[i].n < 12 || at[0] != 0x55) continue;
        unsigned char *p = q; memcpy(p, save, sizeof save); p += sizeof save; memcpy(p, &f[i].at, 4); p += 4;
        const uint64_t say = (uint64_t)(uintptr_t)nba14_trace_say, back = (uint64_t)(uintptr_t)at + f[i].n, to = (uint64_t)(uintptr_t)q;
        *p++ = 0x48; *p++ = 0xb8; memcpy(p, &say, 8); p += 8; *p++ = 0xff; *p++ = 0xd0; memcpy(p, back_, sizeof back_); p += sizeof back_;
        memcpy(p, at, f[i].n); p += f[i].n; *p++ = 0x49; *p++ = 0xbb; memcpy(p, &back, 8); p += 8; *p++ = 0x41; *p++ = 0xff; *p++ = 0xe3;
        at[0] = 0x48; at[1] = 0xb8; memcpy(at + 2, &to, 8); at[10] = 0xff; at[11] = 0xe0;
    }
    printf("NBA 14: tracing\n");
}
