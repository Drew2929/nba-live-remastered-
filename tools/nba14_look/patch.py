"""Our lighting in the game's own shaders: takes a translated shader apart into GLSL, changes the
parts that light it, and puts it together again. Everything else in it stays the game's."""
import re,subprocess,sys,os,xxhash
V=r'(_\d+)'
def text(spv): return subprocess.run(['spirv-cross','--version','460','--vulkan-semantics',spv],capture_output=True,text=True,check=True).stdout
def compile(src,out):
    open(out+'.frag','w').write(src); r=subprocess.run(['glslangValidator','-V','--target-env','vulkan1.3','-S','frag',out+'.frag','-o',out],capture_output=True,text=True)
    if r.returncode: raise RuntimeError(r.stdout[-1500:])
def name(h,spv): return f'fs_{h}_{xxhash.xxh3_64(open(spv,"rb").read()).intdigest():016x}.spv'
LIB='''
// ---- NBA LIVE 14 lighting ----
float L14_byte(uint v, int i) { return float((v >> uint(i * 8)) & 255u) / 255.0; }
// How a lamp shines back from a rough surface (GGX), scaled as the game scales its own.
float L14_ggx(float nh, float a) { float a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0; return a2 / max(d * d, 1e-7); }
float L14_geo(float nl, float nv, float a) { // light lost between the bumps, over 4 nl nv
    float a2 = a * a; return 0.5 / max(nl * sqrt(nv * nv * (1.0 - a2) + a2) + nv * sqrt(nl * nl * (1.0 - a2) + a2), 1e-4); }
float L14_schlick(float f0, float x) { float m = 1.0 - clamp(x, 0.0, 1.0), m2 = m * m; return f0 + (1.0 - f0) * m2 * m2 * m; }
float L14_hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float L14_noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(L14_hash(i), L14_hash(i + vec2(1, 0)), f.x), mix(L14_hash(i + vec2(0, 1)), L14_hash(i + vec2(1, 1)), f.x), f.y); }
'''
def one(p,s,what):
    m=re.findall(p,s)
    if len(m)!=1: raise ValueError(f'{what}: {len(m)} places')
    return re.search(p,s)
def halfvector(s,nh):
    """n . h is a sum of three products: which factor is the normal's x, y or z is found by going back to fs_in_attr1."""
    d=dict(re.findall(rf'float {V} = ([^;]*);',s)); plus=lambda v:[x.strip('()- ') for x in d[v].split(' + ')]
    def part(v,deep=0):
        if deep>9 or v not in d: return None
        e=d[v]; m=re.fullmatch(r'fs_in_attr1\.([xyz])',e)
        if m: return m[1]
        q=re.findall(r'fs_in_attr1\.([xyz])',e)
        if ' + ' in e and len(q)==1: return q[0]
        for x in re.findall(r'_\d+',e)[:6]:
            r=part(x,deep+1)
            if r: return r
    a,b=plus(nh); c,e=plus(b if ' + ' in d[b] else a); one_=a if ' + ' in d[b] else b; H={}
    for t in (one_,c,e):
        x=d[t]; m=re.fullmatch(rf'{V} \* (.*)',x); m2=re.fullmatch(rf'(.*) \* {V}',x)
        n,h=(m[1],m[2]) if m else (m2[2],m2[1]); H[part(n)]=h
    assert set(H)==set('xyz'),H
    return f"vec3({H['x']}, {H['y']}, {H['z']})"
def skin(s):
    """The game's skin: four fixed shines over 28 % reflection -> one skin, its oil, and sweat."""
    n={}
    F=one(rf'precise float {V} = {V} \+ 0\.2800000011920928955078125;',s,'fresnel')[1]
    prod=re.findall(rf'precise float {V} = {F} \* (\(\(\({V} == 0\.0\)[^;]*);',s); assert len(prod)==4,len(prod)
    den=[m for m in re.finditer(rf'precise float {V} = {V} \* {V};\n\s*precise float {V} = {V} \* \3;\n\s*precise float {V} = {V} \* \3;\n\s*precise float {V} = {V} \* \3;',s)]
    den=[q for q in den if re.search(rf'precise float {q[3]} = {V} \* \1;',s)]; assert len(den)==1,('m2',len(den)); den=den[0]; m2=[den[2],den[5],den[7],den[9]]; nh4=den[3]
    nh2=one(rf'precise float {nh4} = {V} \* \1;',s,'nh4')[1]; nh=one(rf'precise float {nh2} = {V} \* \1;',s,'nh2')[1]
    # clamp(n . l) * the sum of the four, and what the half vector's length needs: 1 + l . v
    fin=[m for m in re.finditer(rf'precise float {V} = ([^;=]*) \* \(isnan\({V}\) \? 0\.0 : \(isnan\(0\.0\) \? \3 : max\(0\.0, \3\)\)\);',s) if 'data[' not in m[2]]; assert len(fin)==1,('sum',len(fin)); fin=fin[0]
    hv=[m for m in re.finditer(rf'precise float {V} = ([^;=]*) \* 0\.5;',s) if f'precise float {F} =' in s[:m.start()] and re.search(rf'precise float {V} = 1\.0 \+ {V};',s[m.end():m.end()+400])]; assert len(hv)==1,('n.l',[m[0] for m in hv]); nl=re.findall(r'_\d+',hv[0][2])[0]
    lv=re.search(rf'precise float {V} = 1\.0 \+ {V};',s[hv[0].end():])
    lvn=lv[1]
    # n . v: the game's own, from the edge term
    fr=one(rf'precise float {V} = \(-abs\({V}\)\) \+ 1\.0;\n',s[:s.index(f'precise float {F} =')],'nv'); nv=fr[2]
    weights=[m[0] for m in re.finditer(r'uintBitsToFloat\(ssbo_\d+_\d+\.data\[[4-7]u\]\) \* \(isnan',s)]
    mat=re.search(r'(ssbo_\d+_\d+)\.data\[7u\]\) \* \(isnan',s)[1]; n.update(nh=nh,nl=nl,nv=nv,m2=m2,mat=mat,lv=lvn)
    spec=one(rf'uintBitsToFloat\({mat}\.data\[12u\]\) \* {V}\.y;',s,'mask')[1]
    # Sweat of this player where the shader knows it.
    wet=re.search(rf'float {V} = fma\({V}, {V}, 1\.0\);',s); sweat=wet[2] if wet else None; n['sweat']=sweat
    half_=halfvector(s,nh)
    new=f'''precise float {fin[1]} = clamp({nl}, 0.0, 1.0) * L14_skin({nh}, {nl}, {nv}, sqrt(clamp({lvn} * 0.5, 0.0, 1.0)), sqrt({m2[2]}), {spec}, {sweat or '0.0'}, {half_});'''
    s=s.replace(fin[0],new)
    # The light itself: it goes round the edge of the shadow, red furthest.
    wr=[re.search(rf'precise float {V} = {V} \+ {V};\n',s)]
    ndl=re.findall(rf'float {V} = clamp\(isnan\({V}\) \? \2 : \(isnan\(\2\) \? \2 : max\(\2, \2\)\), 0\.0, 1\.0\);\n\s*precise float {V} = \(-abs\(\2\)\) \+ 1\.0;',s); assert len(ndl)==1,('ndl',len(ndl)); c,raw,_=ndl[0]
    ch=re.findall(rf'precise float {V} = {V} \+ {c};',s); assert len(ch)==3,('channels',len(ch))
    for (a,b),w in zip(ch,('0.20','0.075','0.04')): s=s.replace(f'precise float {a} = {b} + {c};',f'precise float {a} = {b} + L14_wrap({raw}, {w});')
    return s,n
SKIN='''
float L14_wrap(float nl, float w) { float x = clamp((nl + w) / (1.0 + w), 0.0, 1.0); return x * mix(1.0, x, w * 1.6) * (1.0 + w * 0.12); }
// One lamp on skin, over the game's shine map: the skin's own broad shine, its oil, and sweat.
float L14_skin(float nh, float nl, float nv, float vh, float rough, vec4 map, float sweat, vec3 half_) {
    nl = clamp(nl, 0.0, 1.0); nv = clamp(abs(nv), 0.03, 1.0); nh = clamp(nh, 0.0, 1.0);
    float r = clamp(rough / 0.4, 0.6, 1.6);                 // the game's roughness of this place
    float broad = L14_ggx(nh, 0.42 * r) * L14_geo(nl, nv, 0.46 * r), oil = L14_ggx(nh, 0.20 * r) * L14_geo(nl, nv, 0.20 * r);
    float skin = L14_schlick(0.028, vh) * (broad * 0.55 + oil * 0.45);
    // Sweat (L14_sweat): the film shines with the skin's own pores in it, the beads with their own round surface.
    float film = L14_PLAYER * L14_FILM, bead = L14_PLAYER * L14_BEADS, f0 = L14_schlick(0.022, vh);
    float wide = 0.215 * mix(1.0, r, 0.5), nb = clamp(dot(normalize(L14_SURF + L14_LEAN + vec3(1e-6)), half_), 0.0, 1.0), sharp = mix(0.10, 0.055, L14_DROP); // water is smooth: no pores in its surface
    float water = f0 * (L14_ggx(nh, wide) * L14_geo(nl, nv, wide) * film * 1.05 + L14_ggx(nh, 0.115) * L14_geo(nl, nv, 0.115) * film * film * 0.34
        + L14_ggx(nb, sharp) * L14_geo(nl, nv, 0.10) * bead * mix(0.75, 1.9, L14_DROP));
    skin *= 1.0 - 0.35 * film; // under water the skin's own dry sheen goes
    return skin * 3.5 + water * 3.9;
}
'''
WATER='''
// Sweat. Real sweat is mostly a wet film: the skin keeps its colour, its pores and its shape and only shines more, where people sweat.
// On it lie beads under a millimetre wide. All of this is in the water's own shine only: the light on the skin itself does not
// know about it, so nothing can look like a raised scar.
float L14_FILM = 0.0, L14_BEADS = 0.0, L14_DROP = 0.0, L14_LENS = 1.0; // the last: a drop is a small lens, dark above and bright below; wet skin is a little darker
 vec3 L14_LEAN = vec3(0.0), L14_SURF = vec3(0.0); // film, beads, and which way the beads' surface leans (in the world)
vec2 L14_two(vec2 p) { return vec2(L14_hash(p), L14_hash(p + 17.31)); }
float L14_spot(vec2 uv, vec2 at, vec2 size) { vec2 d = (uv - at) / size; return exp(-dot(d, d)); }
// Where a head sweats (all heads share one layout): brow, nose, upper lip, temples, neck.
float L14_where(vec2 uv) {
    vec2 s = vec2(0.5 + abs(uv.x - 0.505), uv.y);
    float w = max(max(L14_spot(s, vec2(0.5, 0.19), vec2(0.17, 0.085)), 0.95 * L14_spot(s, vec2(0.5, 0.415), vec2(0.035, 0.065))), 0.85 * L14_spot(s, vec2(0.5, 0.478), vec2(0.055, 0.018)));
    w = max(max(w, 0.80 * L14_spot(s, vec2(0.735, 0.28), vec2(0.06, 0.08))), max(0.55 * L14_spot(s, vec2(0.61, 0.40), vec2(0.06, 0.05)), 0.55 * L14_spot(s, vec2(0.5, 0.585), vec2(0.05, 0.03))));
    return clamp(max(w, 0.75 * smoothstep(0.64, 0.74, uv.y)), 0.0, 1.0); }
// How many feet of skin the picture's width covers here (1.6 on a head, 4.8 on a body), and which way its two axes lean the normal.
vec3 L14_feet(vec3 at, vec2 uv, vec3 n, vec3 g) { vec3 px = dFdxFine(at), py = dFdyFine(at); vec2 ux = dFdxFine(uv), uy = dFdyFine(uv); float d = ux.x * uy.y - ux.y * uy.x;
    if (abs(d) < 1e-14) return vec3(9.0, 1.0, 1.0); vec3 pu = (px * uy.y - py * ux.y) / d, pv = (py * ux.x - px * uy.x) / d;
    return vec3(length(pu), dot(g, pu) < 0.0 ? -1.0 : 1.0, dot(cross(n, g), pv) < 0.0 ? -1.0 : 1.0); }
// Beads: one a cell at most, uneven in size, place and outline. xy: lean, z: water. px: cells a pixel; they melt into the film before they could flicker.
vec3 L14_beads(vec2 p, float many, float small, float big, float px) {
    vec2 c = floor(p), f = p - c, k = L14_two(c + 3.7); float own = L14_hash(c + 41.0), r = mix(small, big, own * own * own);
    vec2 d = f - mix(vec2(big), vec2(1.0 - big), k); float a = own * 6.28; d = vec2(d.x * cos(a) - d.y * sin(a), (d.x * sin(a) + d.y * cos(a)) * 0.78);
    float q = length(d) / r, soft = clamp(px / r, 0.10, 1.0), m = step(1.0 - many, L14_hash(c + 9.2)) * (1.0 - smoothstep(1.0 - soft, 1.0 + 0.6 * soft, q));
    d = vec2(d.x * cos(a) + d.y * sin(a), -d.x * sin(a) + d.y * cos(a)); return vec3(d / r * m * 0.55, m); }
// Drops that run down a face, live. Eight ways, four a side: temple, brow round the eye, beside the nose, neck; s is how far from the
// middle of the face, v goes down. Every drop hangs, slips and hangs again, no two the same, and leaves a track that dries behind it.
float L14_way(int k, float v) {
    if (k == 0) { float x = mix(0.190, 0.232, smoothstep(0.10, 0.27, v)); x = mix(x, 0.205, smoothstep(0.30, 0.45, v)); x = mix(x, 0.165, smoothstep(0.45, 0.58, v)); return mix(x, 0.145, smoothstep(0.60, 0.80, v)); }
    if (k == 1) { float x = mix(0.070, 0.092, smoothstep(0.10, 0.22, v)); x = mix(x, 0.150, smoothstep(0.22, 0.31, v)); x = mix(x, 0.130, smoothstep(0.36, 0.50, v)); return mix(x, 0.095, smoothstep(0.50, 0.64, v)); }
    if (k == 2) { float x = mix(0.030, 0.040, smoothstep(0.33, 0.42, v)); x = mix(x, 0.074, smoothstep(0.42, 0.52, v)); return mix(x, 0.055, smoothstep(0.52, 0.60, v)); }
    return mix(0.205, 0.155, smoothstep(0.62, 0.88, v)); }
vec4 L14_running(vec2 uv, float t, float time, float who, float px) { // xy: lean, z: water, w: wet track
    vec4 all = vec4(0.0); float side = uv.x < 0.505 ? 0.0 : 1.0, s = abs(uv.x - 0.505); const vec4 from = vec4(0.13, 0.13, 0.34, 0.60), to = vec4(0.76, 0.64, 0.60, 0.93);
    for (int i = 0; i < 12; ++i) { int k = i; // three to a way, so that one is always on its way
       
        float key = float(k & 3) + side * 4.0 + float(k / 4) * 8.0 + who * 97.0, every = mix(9.0, 16.0, L14_hash(vec2(key, 1.3))), clock = time / every + L14_hash(vec2(key, 2.9)), n = floor(clock), f = fract(clock) * 1.45;
        vec2 h = L14_two(vec2(key, n * 0.37 + 4.0)); if (h.x > 0.95 * t) continue;
        k &= 3; float v0 = from[k] + 0.07 * h.y, v1 = to[k] - 0.10 * h.x, a = clamp(f, 0.0, 1.0);
        a = clamp(a + 0.026 * sin(6.2832 * (a * 5.0 + h.y)) + 0.012 * sin(6.2832 * (a * 11.0 + h.x)), 0.0, 1.0); // hang and slip
        float v = mix(v0, v1, a * a * 0.45 + a * 0.55), wander = (L14_noise(vec2(key * 3.1 + n, uv.y * 26.0)) - 0.5) * 0.022 + (L14_noise(vec2(key + n * 1.7, uv.y * 80.0)) - 0.5) * 0.005;
        float x = (s - L14_way(k, uv.y) - wander) * 1.65, y = (uv.y - v) * 1.52, lean = 1.0 / sqrt(1.0 + 0.5 * pow((L14_way(k, uv.y + 0.01) - L14_way(k, uv.y - 0.01)) * 50.0 * 1.09, 2.0)); x *= lean;
        float born = smoothstep(0.0, 0.10, f) * (1.0 - smoothstep(1.0, 1.10, f)), r = mix(0.0078, 0.0118, h.y) * born; if (r <= 0.0) continue;
        vec2 d = vec2(x, y > 0.0 ? y : y * 0.55) / r; float q = length(d), soft = clamp(px / r, 0.12, 1.5), m = 1.0 - smoothstep(1.0 - 0.6 * min(soft, 1.0), 1.0 + 0.5 * soft, q); // long above, round below
        float back = -y, dry = (1.0 - smoothstep(0.05, 0.30, back)) * step(0.0, back) * step(v0, uv.y), wide = max(0.0030 * (0.7 + 0.6 * L14_noise(vec2(key, uv.y * 60.0))), px * 0.5), track = dry * (1.0 - smoothstep(wide * 0.5, wide * 1.6, abs(x))) * min(1.0, 0.0030 / wide) * smoothstep(0.0, 0.4, f);
        all.w = max(all.w, track * (1.0 - smoothstep(1.02, 1.40, f)));
        if (m > all.z) all.xyz = vec3(d.x * (side > 0.5 ? 1.0 : -1.0), d.y, 0.0) * 0.80 * m + vec3(0.0, 0.0, m);
    }
    return all; }
// The same on arms, shoulders and chest: v goes down there. One way every inch and a third, each with its own drops; behind a drop its track
// breaks into small ones, as on glass. at: feet on the skin.
vec4 L14_rain(vec2 at, float t, float time, float who, float px) {
    vec4 all = vec4(0.0);
    for (int i = 0; i < 3; ++i) {
        const float W = 0.115, L = 0.80; float layer = float(i) * 13.7 + who * 57.0, x0 = at.x + layer * 0.037 + (L14_noise(vec2(layer, at.y * 5.0)) - 0.5) * 0.050 + (L14_noise(vec2(layer + 5.0, at.y * 21.0)) - 0.5) * 0.010;
        float col = floor(x0 / W), key = L14_hash(vec2(col, layer)), y0 = at.y / L + key * 7.0, row = floor(y0), y1 = fract(y0);
        float every = mix(9.0, 19.0, L14_hash(vec2(key, row + 0.7))), clock = time / every + L14_hash(vec2(key + 2.0, row)), n = floor(clock), f = fract(clock) * 1.35; vec2 h = L14_two(vec2(key * 31.0 + row, n * 0.37));
        if (h.x > 0.62 * t) continue;
        float a = clamp(f, 0.0, 1.0); a = clamp(a + 0.030 * sin(6.2832 * (a * 4.0 + h.y)) + 0.014 * sin(6.2832 * (a * 9.0 + key)), 0.0, 1.0);
        float v = mix(0.06 + 0.25 * h.y, 0.93, a * a * 0.4 + a * 0.6), x = (fract(x0 / W) - 0.25 - 0.5 * h.y) * W, y = (y1 - v) * L;
        float born = smoothstep(0.0, 0.10, f) * (1.0 - smoothstep(1.0, 1.12, f)) * (1.0 - smoothstep(0.88, 0.97, v)), r = mix(0.0068, 0.0105, L14_hash(vec2(key, n))) * born; if (r <= 0.0) continue;
        vec2 d = vec2(x, y > 0.0 ? y : y * 0.5) / r; float q = length(d), soft = clamp(px / r, 0.12, 1.5), m = 1.0 - smoothstep(1.0 - 0.6 * min(soft, 1.0), 1.0 + 0.5 * soft, q);
        float back = -y, dry = (1.0 - smoothstep(0.08, 0.42, back)) * step(0.0, back) * smoothstep(0.02, 0.08, y1), wide = max(0.0034, px * 0.5);
        all.w = max(all.w, dry * (1.0 - smoothstep(wide * 0.5, wide * 1.6, abs(x))) * min(1.0, 0.0034 / wide));
        float k = y * 34.0, c = floor(k), rr = mix(0.0022, 0.0048, L14_hash(vec2(c - floor(v * L * 34.0), key + n))) * dry; vec2 e = vec2(x + (L14_hash(vec2(c, key)) - 0.5) * 0.004, (fract(k) - 0.5) / 34.0) / max(rr, 1e-4);
        float es = clamp(px / max(rr, 1e-4), 0.15, 1.5), em = back > r ? (1.0 - smoothstep(1.0 - 0.6 * min(es, 1.0), 1.0 + 0.5 * es, length(e))) * clamp(1.6 - es, 0.0, 1.0) : 0.0;
        if (em > m) { m = em; d = e; }
        if (m > all.z) all.xyz = vec3(d * 0.80 * m, m);
    }
    return all; }
// The lamps' own small picture in a drop, high on it; a second, soft one low where the light comes out again.
float L14_glint(vec2 d, float m) { vec2 a = d - vec2(-0.26, -0.40), b = d - vec2(0.18, 0.55); return m * (2.6 * exp(-dot(a, a) * 26.0) + 0.45 * exp(-dot(b, b) * 9.0)); }
void L14_sweat(vec2 uv, float level, float time, float who, vec3 place, vec3 up, vec3 along) {
    level = clamp(level, 0.0, 1.0); if (level < 0.10) return;
    vec3 skin = L14_feet(place, uv, up, along); bool head = skin.x < 3.4; vec2 at = uv * (head ? vec2(1.65, 1.52) : vec2(4.8, 2.46)); // feet on the skin
    float w = max(length(dFdxFine(at)), length(dFdyFine(at))), t = smoothstep(0.10, 0.80, level);
    float cloud = L14_noise(at * 11.0) * 0.6 + L14_noise(at * 29.0 + 5.0) * 0.4, zone = head ? L14_where(uv) : 0.72;
    float wet = clamp(zone * 1.35 + (cloud - 0.5) * 0.9 - (1.0 - t) * 0.65, 0.0, 1.0); wet = smoothstep(0.0, 1.0, wet); // it starts where he sweats most and spreads
    L14_FILM = t * (0.22 + 0.78 * wet);
    float grain = smoothstep(0.30, 0.75, L14_noise(at * 60.0 + 9.0)), f1 = w * 290.0, f2 = w * 120.0;
    float s1 = clamp(1.7 - 1.7 * f1, 0.0, 1.0), s2 = head ? clamp(1.7 - 2.2 * f2, 0.0, 1.0) : 0.0;
    vec3 a = L14_beads(at * 290.0, 0.75 * wet * t * (0.25 + 0.75 * grain), 0.16, 0.34, f1) * s1, b = L14_beads(at * 120.0 + 31.7, 0.16 * wet * wet * t * grain, 0.13, 0.30, f2) * s2;
    vec3 s = b.z > a.z ? b : a; s *= smoothstep(0.15, 0.55, wet);
    float f3 = w * 54.0, s3 = clamp(1.9 - 2.2 * f3, 0.0, 1.0); vec3 c = L14_beads(at * 54.0 + 11.3, (head ? 0.85 : 0.62) * (0.22 + 0.78 * wet) * t * smoothstep(0.18, 0.55, L14_noise(at * 17.0 + 3.0)), 0.12, 0.36, f3) * s3 * smoothstep(0.0, 0.22, wet); // two to four millimetres
    if (c.z > s.z) s = c; L14_BEADS = s.z; L14_DROP = c.z;
    L14_LENS = mix(1.0, clamp(1.0 + 0.95 * c.y, 0.74, 1.5), c.z) + L14_glint(c.xy / 0.55 / max(c.z, 0.05), c.z);
    if (w < 0.011) { vec4 run = head ? L14_running(uv, t, time, who, w) : L14_rain(at, t, time, who, w); run *= clamp(2.0 - w * 185.0, 0.0, 1.0); L14_FILM = max(L14_FILM, run.w * 1.15); s = mix(s, vec3(0.0), run.w);
        float under = L14_LENS; if (run.z > 0.02) { s = run.xyz; L14_FILM = max(L14_FILM, 0.5 * run.z); L14_DROP = run.z; } L14_BEADS = max(s.z, 0.0);
        L14_LENS = mix(under, 1.0, run.w) * (1.0 - 0.055 * run.w * (1.0 - run.z)) * mix(1.0, clamp(1.02 + 0.80 * run.y, 0.72, 1.75), run.z) + L14_glint(vec2(run.x * (head && uv.x < 0.505 ? -1.0 : 1.0), run.y) / 0.80 / max(run.z, 0.05), run.z); }
    L14_LENS *= 1.0 - 0.09 * L14_FILM;
    vec3 n = normalize(up); L14_SURF = n; vec3 g = normalize(along - n * dot(along, n));
    L14_LEAN = g * (s.x * skin.y) + cross(n, g) * (s.y * skin.z);
}
'''
def build(spv,out):
    h=os.path.basename(spv)[5:21]; s=text(spv); kind=None
    if '0.2800000011920928955078125' in s:
        s,n=skin(s); kind='skin'; uv='fs_in_attr0.xy'
        push='push_data.motion_param' if 'motion_param' in s else None
        i=s.index('\nvoid main()'); lib=LIB+WATER+SKIN
        if not push:
            lib='\nlayout(push_constant, std430) uniform L14_Aux { layout(offset = 120) uint words; } L14_aux;\n'+lib; push='L14_aux.words'
        player='1.0' if len(re.findall(r'uniform texture2D fs_img',s))>=5 else '0.0' # coaches, officials and fans stay dry
        if player=='1.0': # the sweat of this place, once, before the lamps
            m=one(r'vec4 (_\d+) = texture\(sampler2D\(fs_img0, fs_samp0\), vec2\(fs_in_attr0\.x, fs_in_attr0\.y\)\);',s,'normal')
            s=s.replace(m[0],m[0]+f' L14_sweat(fs_in_attr0.xy, L14_byte({push}, 0), float({push} >> 16) / 64.0, L14_hash(textureLod(sampler2D(fs_img0, fs_samp0), vec2(0.37, 0.21), 5.0).xy * 311.0), fs_in_attr3.xyz, fs_in_attr1.xyz, fs_in_attr2.xyz);'); i=s.index('\nvoid main()')
        if player=='1.0': k=s.rstrip().rindex('}'); s=s[:k]+'    frag_color0.xyz *= L14_LENS;\n}\n' # what is seen through a drop, and wet skin
        i=s.index('\nvoid main()')
        s=s[:i]+lib.replace('L14_PLAYER',player).replace('L14_WORDS',push).replace('L14_UV',uv)+s[i:]
        compile(s,out); return kind,n
    return None,None
if __name__=='__main__': print(build(sys.argv[1],sys.argv[2]))
