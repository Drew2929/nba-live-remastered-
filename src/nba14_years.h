/* Which season it is. LIVE 14 has 2013-14 written into its code as whole numbers: the calendar, ages, contract
 * years, "last season" (2012-13). <mods>/season.txt holds the year the season starts; every one of the numbers
 * moves by the difference. {place of the number, what it is in LIVE 14}. Made by tools/nba14_season/years.py. */
static const struct { uint32_t at; uint16_t year; } nba14_years[] = {
    {0x51defb, 2013}, {0x5346cb, 2013}, {0x534708, 2013}, {0x534ccc, 2012}, {0x6d004a, 2013}, {0x6d004e, 2014}, {0x6d006e, 2015}, {0x768fca, 2013},
    {0x79b6df, 2013}, {0x79ee84, 2014}, {0x7aecb2, 2013}, {0x7aecd3, 2014}, {0x7cce71, 2013}, {0x7cce8b, 2012}, {0x7cceab, 2012}, {0x7dc435, 2012},
    {0x7e0521, 2014}, {0x7ed1aa, 2012}, {0x803ac3, 2013}, {0x803f43, 2013}, {0x803f50, 2013}, {0x80ef3e, 2013}, {0x80f182, 2013}, {0x81050d, 2014},
    {0x810517, 2015}, {0x810521, 2016}, {0x81052b, 2017}, {0x810532, 2018}, {0x810539, 2019}, {0x81053f, 2014}, {0x810548, 2009}, {0x810555, 2010},
    {0x810561, 2011}, {0x81056d, 2012}, {0x810579, 2013}, {0x810581, 2014}, {0x81069e, 2019}, {0x8106a3, 2014}, {0x8106aa, 2015}, {0x8106b1, 2016},
    {0x8106b8, 2017}, {0x8106bf, 2018}, {0x8106c7, 2014}, {0x8106d0, 2013}, {0x8106d9, 2012}, {0x8106e2, 2011}, {0x8106eb, 2010}, {0x8106f4, 2009},
    {0x81080d, 2014}, {0x810813, 2015}, {0x810819, 2016}, {0x81081f, 2013}, {0x810825, 2017}, {0x81082b, 2018}, {0x810831, 2019}, {0x81083a, 2013},
    {0x810841, 2012}, {0x810848, 2011}, {0x81084f, 2010}, {0x810856, 2014}, {0x81085e, 2009}, {0x810a54, 2014}, {0x810a58, 2015}, {0x810a62, 2016},
    {0x810a69, 2017}, {0x810a70, 2018}, {0x810a77, 2019}, {0x810a7e, 2009}, {0x810a86, 2010}, {0x810a8f, 2011}, {0x810a98, 2012}, {0x810aa1, 2013},
    {0x810aa9, 2014}, {0x8140c3, 2013}, {0x814f22, 2013}, {0x82a9d9, 2014}, {0x82ada9, 2014}, {0x82d4fb, 2013}, {0x82d508, 2013}, {0x82d591, 2013},
    {0x82d5d9, 2013}, {0x83938f, 2012}, {0x83a126, 2012}, {0x899bfe, 2014}, {0x89fc0b, 2013}, {0x89fc1c, 2013}, {0x8a1ecb, 2014}, {0x8a6248, 2013},
    {0x8a6366, 2013}, {0x8a78cb, 2013}, {0xa29938, 2013}, {0xa29959, 2013}, {0xc66fef, 2013}, {0xc6700a, 2012}, {0xc67263, 2013}, {0xc6727e, 2012},
    {0xc69b8f, 2012}, {0xc69f25, 2012}, {0xc6b5f9, 2013}, {0xc6b60d, 2012}, {0xc8addf, 2012}, {0xc8ae7e, 2012}, {0xd02e76, 2012}, {0xd02f25, 2012},
    {0x1a6b260, 2012}, {0x1ad45fe, 2012}, {0x1ad4621, 2012}, {0x1ad4647, 2012}, {0x1ad466d, 2012}, {0x1ad4693, 2012}, {0x1ad46b9, 2012}, {0x1ad46df, 2012},
    {0x1ad4705, 2012}, {0x1ad472b, 2012}, {0x1ad4751, 2012}, {0x1ad4777, 2012}, {0x1ad4b92, 2012}, {0x1ad4baf, 2012}, {0x1ad4bcc, 2012}, {0x1ad4be9, 2012},
    {0x1ad4e79, 2013}, {0x1ad4e8b, 2012}, {0x1ad5384, 2012}, {0x1ad5389, 2012}, {0x1ad6225, 2013}, {0x1ad6236, 2012}, {0x1ad647f, 2012}, {0x1ad6484, 2012},
    {0x1ad8199, 2012}, {0x1ad8e0c, 2012},
};
static void nba14_season_init(unsigned char *image) {
    const char *mods = getenv("BB_NBA14_MODS"); char path[600]; FILE *f; int year = 0; const size_t n = sizeof nba14_years / sizeof *nba14_years;
    if (!mods || !*mods || (size_t)snprintf(path, sizeof path, "%s/season.txt", mods) >= sizeof path || !(f = fopen(path, "r"))) return;
    if (fscanf(f, "%d", &year) != 1) year = 0;
    fclose(f);
    if (year < 2000 || year > 2100) { printf("NBA 14: %s: no year in it\n", path); return; }
    for (size_t i = 0; i < n; ++i) { uint32_t v; memcpy(&v, image + nba14_years[i].at, 4); if (v != nba14_years[i].year) { printf("NBA 14: unknown build, the season stays 2013-14\n"); return; } }
    for (size_t i = 0; i < n; ++i) { const uint32_t v = (uint32_t)(nba14_years[i].year + year - 2013); memcpy(image + nba14_years[i].at, &v, 4); }
    /* "which season of this career is it" (+0x82d463) takes 2013 away from the year: left at 2013, a new career or
     * franchise began in its sixth season and cleared away a first one that never was: crash after the settings */
    { const int32_t was = -2013, now = -year; if (!memcmp(image + 0x82d464, &was, 4)) memcpy(image + 0x82d464, &now, 4); else printf("NBA 14: unknown build, careers count their seasons from 2013\n"); }
    printf("NBA 14: the season is %d-%02d\n", year, (year + 1) % 100);
}
