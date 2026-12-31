"""Names on the jerseys: the smaller copies of the name's picture hold scrambled rests of others, which showed as a white fuzz round the
letters. The jersey's shaders now read only the full picture, and smooth it themselves over the pixel's own patch."""
import sys,glob,os
from patch import text,compile,name,re
def layers(s):
    """Name, logo and digits: the game adds up their colours as they are and lays the sum over the cloth by the sum of their masks. LIVE 19's digits carry
    their colour far beyond their edges: where a name crosses the number's box that colour came through as a ghost. Each now counts by its own mask, the name lies on top."""
    def sub(p,r,n=1):
        nonlocal s
        s,k=re.subn(p,r,s); assert k==n,(p,k)
    F='precise float '
    N=re.search(r'vec4 (_\d+) = L14_name\(',s)[1]; T=[re.search(rf'vec4 (_\d+) = texture\(sampler2D\(fs_img{i},',s)[1] for i in (19,20)]
    al=lambda v,c: re.search(rf'float (_\d+) = {v}\.{c};',s)[1]
    nw=al(N,'w'); box=re.search(rf'{F}_\d+ = (_\d+) \* {nw};',s)[1]; rows=re.findall(rf'{F}(_\d+) = {box} \* {nw};',s); na=[r for r in rows if re.search(rf'{F}_\d+ = {r} \+ _\d+\.w;',s)]; assert len(na)==1,rows; na=na[0]
    X=[]
    for t in T:
        m=re.search(rf'{F}(_\d+) = (_\d+) \* {t}\.w;',s); X.append((t,m[1],m[2])); s=s.replace(m[0],f'{F}{m[1]} = {m[2]} * clamp(({t}.w - 0.06) / 0.88, 0.0, 1.0) * (1.0 - clamp({na}, 0.0, 1.0));')
    m=re.search(rf'{F}(_\d+) = {X[1][1]} \+ (_\d+);',s); S=m[1]; assert re.search(rf'{F}{m[2]} = {X[0][1]} \+ _\d+;',s)
    s=s.replace(m[0],f'float L14_sum = {X[1][1]} + {m[2]}; {F}{S} = min(L14_sum, 1.0);'); at=s.index('float L14_sum')
    for t,x,b in X:
        for c in 'xyz':
            v=al(t,c); q=re.search(rf'{F}(_\d+) = {v} \* {v};',s)[1]; g=re.search(rf'{F}(_\d+) = {b} \* {q};',s); assert g.start()>at
            s=s.replace(g[0],f'{F}{g[1]} = {q} * {x} / max(L14_sum, 1e-4);')
    for c in 'xyz':
        v=al(N,c); q=re.search(rf'{F}(_\d+) = {v} \* {v};',s)[1]; g=re.search(rf'{F}(_\d+) = {box} \* {q};',s)[1]
        u=list(re.finditer(rf'(= uintBitsToFloat\(ssbo_1_1\.data\[(\d+)u\]\) \* ){g};',s)); assert len(u)==1 and u[0].start()>at,(c,len(u))
        assert len(re.findall(rf'{g}\b',s))==2,g
        s=s.replace(u[0][0],f'{u[0][1]}({nw} > 0.004 ? min({g} / ({nw} * {nw}), 1.0) * {nw} / max(L14_sum, 1e-4) : 0.0);') # its colour is stored times its mask
    return s
def build(f,out):
    s=text(f); h=os.path.basename(f)[5:21]
    # the name's place: rect data[20..23]; its v is 2 q + 1
    hits=[]
    for m in re.finditer(r'vec4 (_\d+) = texture\(sampler2D\((fs_img\d+), (fs_samp\d+)\), vec2\((_\d+), (_\d+)\)\);',s):
        v=re.search(rf'precise float {m[5]} = fma\(2\.0, (_\d+), 1\.0\);',s)
        if not v: continue
        hits.append(m)
    first=[m for m in hits]; assert first,h
    # logo and name share the form; the name is the one placed by data[20u] / data[21u]
    def rect(m):
        d=re.search(rf'precise float {m[4]} = [^;]*?: (_\d+)\) \+ 0\.5;',s); a=re.search(rf'precise float {d[1]} = (_\d+) \* ',s)[1]; b=re.search(rf'precise float {a} = \(-0\.5\) \+ (_\d+);',s)[1]; return int(re.search(rf'precise float {b} = [^;]*data\[(\d+)u\]',s)[1])
    r={m[0]:rect(m) for m in hits}; print(h,sorted(set(r.values())),[(m[2],r[m[0]]) for m in hits])
    top=max(r.values()); pick=[m for m in hits if r[m[0]]==top]; assert len(pick)==1
    m=pick[0]; s=s.replace(m[0],f'vec4 {m[1]} = L14_name({m[4]}, {m[5]});')
    i=s.index('\nvoid main()'); s=s[:i]+f'''
vec4 L14_name(float x, float y) {{ // the picture's own points, past the game's sampler: that one leans towards the smaller copies whatever level is asked for
    vec2 uv = vec2(x, y), dx = dFdx(uv), dy = dFdy(uv); ivec2 z = textureSize(sampler2D({m[2]}, {m[3]}), 0); vec2 size = vec2(z); vec4 c = vec4(0.0);
    ivec2 n = ivec2(clamp(ceil(vec2(length(dx * size), length(dy * size)) * 1.0), vec2(2.0), vec2(8.0)));
    for (int j = 0; j < n.y; ++j) for (int i = 0; i < n.x; ++i) {{
        vec2 p = (uv + dx * ((float(i) + 0.5) / float(n.x) - 0.5) + dy * ((float(j) + 0.5) / float(n.y) - 0.5)) * size - 0.5, f = floor(p), w = p - f; ivec2 a = ivec2(f), hi = z - 1;
        if (n.x * n.y >= 12) {{ c += texelFetch(sampler2D({m[2]}, {m[3]}), clamp(ivec2(round(p)), ivec2(0), hi), 0); continue; }}
        c += mix(mix(texelFetch(sampler2D({m[2]}, {m[3]}), clamp(a, ivec2(0), hi), 0), texelFetch(sampler2D({m[2]}, {m[3]}), clamp(a + ivec2(1, 0), ivec2(0), hi), 0), w.x),
                 mix(texelFetch(sampler2D({m[2]}, {m[3]}), clamp(a + ivec2(0, 1), ivec2(0), hi), 0), texelFetch(sampler2D({m[2]}, {m[3]}), clamp(a + 1, ivec2(0), hi), 0), w.x), w.y); }}
    c /= float(n.x * n.y); float k = clamp((c.a - 0.12) / 0.8, 0.0, 1.0); // the font's faint noise round the letters: next to nothing, but the lamps' shine brings it out on a bent back
    return c.a > 0.004 ? vec4(c.rgb * min(k / c.a, 1.0), k) : vec4(0.0); }}
'''+s[i:]
    k=s.rindex('frag_color0.w = '); k=s.index(';',k)+1 # brighter than white, the picture's glow draws the cloth's bright parts out into blocks: whites end just below it
    s=s[:k]+"""
    { float m_ = max(max(frag_color0.x, frag_color0.y), max(frag_color0.z, 1e-5)); if (m_ > 0.7) frag_color0.xyz *= (0.7 + 0.24 * (1.0 - exp((0.7 - m_) / 0.24))) / m_; }"""+s[k:]
    s=layers(s) if h in ('1002ac17ff7de2b2','02ac17ff7de2b2_f','02ac17ff7de2b2_6') else s
    compile(s,out)
if __name__=='__main__':
    os.makedirs('namelook',exist_ok=True); seen=set()
    for f in sorted(glob.glob('d2/fs_0x*_*.spv')+glob.glob('dumps/fs_0x*_*.spv')):
        h=os.path.basename(f)[5:21]
        if h not in ('1002ac17ff7de2b2','a4dc86e6b6d0ccff'): continue
        n=name(h,f)
        if n in seen: continue
        seen.add(n); build(f,'work/t.spv'); os.replace('work/t.spv','namelook/'+n); print(n)
