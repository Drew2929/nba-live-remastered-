"""The hardwood: the players, baskets and boards of the game's mirror picture, as polished wood shows them."""
import re,os,glob
from patch import text,compile,name,one
LIB='''
// ---- NBA LIVE 14 hardwood ----
vec4 L14_mirror(vec2 uv) { // soft, longer down than across: the grain and the varnish are not flat
    ivec2 q = ivec2(gl_FragCoord.xy) & 3; float turn = fract(52.9829189 * fract(dot(vec2(q), vec2(2.4825, 0.2160)))) * 6.2831853; vec4 c = vec4(0.0); float n = 0.0;
    for (int i = 0; i < 12; ++i) { float a = turn + float(i) * 2.39996323, r = sqrt((float(i) + 0.5) / 12.0), w = 1.0 - 0.6 * r * r;
        c += w * textureLod(sampler2D(IMG, SMP), clamp(uv + vec2(cos(a) * 0.0011, sin(a) * 0.0042) * r, vec2(0.001), vec2(0.999)), 0.0); n += w; }
    return c / n; }
// The game's own curve over the angle, stronger, and never under what varnish gives back (Schlick, 4 %).
float L14_coat(float edge, float weight, float games) { if (weight < 0.001) return games; float e2 = edge * edge, strength = PUSH == 0u ? 1.0 : float((PUSH >> 8u) & 255u) / 64.0;
    return max(games, (0.04 + 0.96 * e2 * e2 * edge) / weight) * strength; }
'''
JOBS={'d5de83203351e390':'fs_img5','12494f84dcd78367':'fs_img2','8538d66f723a72ae':'fs_img6','d0e88b03780a5b90':'fs_img2'}
def court(s,img):
    m=one(rf'texture\(sampler2D\(({img}), (fs_samp\d+)\), (vec2\(_\d+, _\d+\))\);',s,'mirror'); i=s.index('\nvoid main()')
    lib=LIB; push='push_data.motion_param'
    if 'motion_param' not in s: lib='\nlayout(push_constant, std430) uniform L14_Aux { layout(offset = 120) uint words; } L14_aux;\n'+lib; push='L14_aux.words'
    e=re.search(r'precise float (_\d+) = 9\.9999999600419720025001879548654e-12 \+ clamp\(_\d+, 0\.0, 1\.0\);\n\s*float (_\d+) = log2\(\1\);\n\s*precise float (_\d+) = uintBitsToFloat\((ssbo_\d+_\d+)\.data\[24u\]\) \* \2;\n\s*float (_\d+) = exp2\(\3\);',s)
    s=s.replace(f'float {e[5]} = exp2({e[3]});',f'float {e[5]} = L14_coat({e[1]}, uintBitsToFloat({e[4]}.data[23u]), exp2({e[3]}));')
    s=s.replace(m[0],f'L14_mirror({m[3]});'); i=s.index('\nvoid main()'); return s[:i]+lib.replace('IMG',m[1]).replace('SMP',m[2]).replace('PUSH',push)+s[i:]
if __name__=='__main__':
    out='courtfx'; os.makedirs(out,exist_ok=True)
    for f in sorted(glob.glob('d2/fs_0x*_*.spv')+glob.glob('dumps/fs_0x*_*.spv')):
        h=os.path.basename(f)[5:21]
        if h in JOBS:
            o=f'{out}/{name(h,f)}'
            if not os.path.exists(o): compile(court(text(f),JOBS[h]),o); os.replace(o+'.frag','work/'+h+'.frag'); print(f,'->',o)
