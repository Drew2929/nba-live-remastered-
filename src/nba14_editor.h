/* The player editor (F1 menu, gpu/shim/bbport_overlay.cpp): every player's shorts and build, changed while the game runs.
 * What is changed goes into <mods>/players.txt, over shorts.txt and bodies.txt, which stay as they are:
 *   shorts <head id> <the 8 numbers of shorts.txt>    # name
 *   body <head id> <the 24 numbers of bodies.txt>     # name
 * The game dresses the players when it loads a match or practice: from then on it shows. */
typedef struct { uint32_t id; int shorts, body; char name[40], team[32]; float s0[NBA14_SHORTS], b0[24]; } nba14_edited;
static nba14_edited *nba14_edits; static int nba14_edits_count; static char nba14_edits_path[600];
static int nba14_edit_find(uint32_t id) { for (int i = 0; i < nba14_edits_count; ++i) if (nba14_edits[i].id == id) return i; return -1; }
static int nba14_edited_shorts(uint32_t id) { const int i = nba14_edit_find(id); return i >= 0 && memcmp(nba14_edits[i].s0, nba14_shorts_table[nba14_edits[i].shorts].v, sizeof nba14_edits[i].s0) != 0; }
static void nba14_editor_load(void) {
    const char *mods = getenv("BB_NBA14_MODS"); char path[600], line[700]; FILE *f; int changed = 0;
    if (!mods || !*mods || !nba14_shorts_count || (size_t)snprintf(path, sizeof path, "%s/shorts.txt", mods) >= sizeof path || (size_t)snprintf(nba14_edits_path, sizeof nba14_edits_path, "%s/players.txt", mods) >= sizeof nba14_edits_path) return;
    if (!(nba14_edits = calloc((size_t)nba14_shorts_count, sizeof *nba14_edits)) || !(f = fopen(path, "r"))) return;
    while (nba14_edits_count < nba14_shorts_count && fgets(line, sizeof line, f)) { /* "<id> <shape> # Name, Team" */
        char *e, *mark, *comma; const unsigned long id = strtoul(line, &e, 10);
        if (e == line || !id || id > 0xffff || !(mark = strchr(e, '#')) || !(comma = strrchr(mark, ',')) || nba14_edit_find((uint32_t)id) >= 0) continue;
        nba14_edited *p = nba14_edits + nba14_edits_count; *comma = 0; p->id = (uint32_t)id; p->shorts = p->body = -1;
        for (char *q = mark + 1; *q == ' ' || *q == '#'; ++q) mark = q;
        snprintf(p->name, sizeof p->name, "%s", mark + 1 + strspn(mark + 1, " ")); comma += 1 + strspn(comma + 1, " "); comma[strcspn(comma, "\r\n#")] = 0; for (size_t n = strlen(comma); n && comma[n - 1] == ' '; ) comma[--n] = 0;
        snprintf(p->team, sizeof p->team, "%s", comma);
        for (int i = 0; i < nba14_shorts_count; ++i) if (nba14_shorts_table[i].id == id) { p->shorts = i; memcpy(p->s0, nba14_shorts_table[i].v, sizeof p->s0); break; }
        for (int i = 0; i < nba14_body_count; ++i) if (nba14_body_table[i].id == id) { p->body = i; memcpy(p->b0, nba14_body_table[i].v, sizeof p->b0); break; }
        if (p->shorts >= 0) ++nba14_edits_count;
    }
    fclose(f);
    if ((f = fopen(nba14_edits_path, "r"))) {
        while (fgets(line, sizeof line, f)) {
            char what[8]; int at = 0; unsigned id; float v[24]; int n = 0;
            if (sscanf(line, " %7[a-z] %u%n", what, &id, &at) != 2) continue;
            const int body = !strcmp(what, "body"), want = body ? 24 : NBA14_SHORTS, i = nba14_edit_find(id);
            if ((!body && strcmp(what, "shorts")) || i < 0) continue;
            for (char *q = line + at, *e; n < want; ++n, q = e) { v[n] = strtof(q, &e); if (e == q || !(v[n] >= 0 && v[n] <= 100)) break; }
            if (n < want || (body && nba14_edits[i].body < 0)) { printf("NBA 14: players.txt: not understood: %s", line); continue; }
            memcpy(body ? nba14_body_table[nba14_edits[i].body].v : nba14_shorts_table[nba14_edits[i].shorts].v, v, (size_t)want * sizeof *v); ++changed;
        }
        fclose(f);
    }
    printf("NBA 14: %d players for the editor, %d changes from players.txt\n", nba14_edits_count, changed);
}
int nba14_players(void) { return nba14_edits_count; }
const char *nba14_player_name(int i) { return nba14_edits[i].name; }
const char *nba14_player_team(int i) { return nba14_edits[i].team; }
float *nba14_player_shorts(int i) { return nba14_shorts_table[nba14_edits[i].shorts].v; }
float *nba14_player_body(int i) { return nba14_edits[i].body < 0 ? NULL : nba14_body_table[nba14_edits[i].body].v; }
int nba14_player_changed(int i) { const nba14_edited *p = nba14_edits + i; return memcmp(p->s0, nba14_shorts_table[p->shorts].v, sizeof p->s0) || (p->body >= 0 && memcmp(p->b0, nba14_body_table[p->body].v, sizeof p->b0)); }
void nba14_player_reset(int i, int shorts, int body) {
    const nba14_edited *p = nba14_edits + i;
    if (shorts) memcpy(nba14_shorts_table[p->shorts].v, p->s0, sizeof p->s0);
    if (body && p->body >= 0) memcpy(nba14_body_table[p->body].v, p->b0, sizeof p->b0);
}
int nba14_shorts_kind(int k, const char **name, const float **v) { if (k < 0 || k >= (int)(sizeof nba14_shorts_presets / sizeof *nba14_shorts_presets)) return 0; *name = nba14_shorts_presets[k].name; *v = nba14_shorts_presets[k].v; return 1; }
int nba14_players_save(void) { /* whole and in one go: a power cut leaves the old file */
    char next[620]; FILE *f; snprintf(next, sizeof next, "%s.new", nba14_edits_path);
    if (!nba14_edits_count || !(f = fopen(next, "w"))) return 0;
    fprintf(f, "# Players changed in the game's own menu (F1 or L3 + R3, \"Edit players\"). Take a line out to get his old look back.\n");
    for (int i = 0; i < nba14_edits_count; ++i) {
        const nba14_edited *p = nba14_edits + i; const float *s = nba14_shorts_table[p->shorts].v, *b = nba14_player_body(i);
        if (memcmp(p->s0, s, sizeof p->s0)) { fprintf(f, "shorts %u", p->id); for (int k = 0; k < NBA14_SHORTS; ++k) fprintf(f, " %.4g", (double)s[k]); fprintf(f, " # %s\n", p->name); }
        if (b && memcmp(p->b0, b, sizeof p->b0)) { fprintf(f, "body %u", p->id); for (int k = 0; k < 24; ++k) fprintf(f, " %.4f", (double)b[k]); fprintf(f, " # %s\n", p->name); }
    }
    const int ok = !ferror(f) && !fclose(f);
#ifdef _WIN32
    return ok && MoveFileExA(next, nba14_edits_path, MOVEFILE_REPLACE_EXISTING);
#else
    return ok && rename(next, nba14_edits_path) == 0;
#endif
}
