"""The last step of the picture: light above white rolls off as on film, and the floor is shaded where something stands on it."""
import re,os,sys,glob
from patch import text,compile,name,one
LIB='''
// ---- NBA LIVE 14 picture ----
vec3 L14_shoulder(vec3 x) { return mix(x, 0.60 + 0.40 * (1.0 - exp((0.60 - x) / 0.40)), step(0.60, x)); }
vec3 L14_film(vec3 s, float shade) { // s: square roots, as the game's colour table wants them
    vec3 x = s * s * shade; float l = max(max(x.r, x.g), x.b); vec3 hue = x * (L14_shoulder(vec3(l)).x / max(l, 1e-5));
    return sqrt(mix(hue, L14_shoulder(x), 0.45)); }
'''
FLOOR='''
#define C(i) uintBitsToFloat(CAM.data[i])
float L14_depth(vec2 uv) { return C(30) / (C(26) + textureLod(sampler2D(DEPTH, DSAMP), uv, 0.0).x); }
vec3 L14_at(vec2 uv) { return vec3((uv * 2.0 - 1.0) / vec2(C(16), -C(21)), 1.0) * L14_depth(uv); }
float L14_floor(vec2 uv, vec3 ray) { // how much of the arena the floor sees here: what stands on it hides the rest
    float z = L14_depth(uv), y = C(71) + z / C(100) * ray.y; float open = 1.0;
    if (abs(y) < 0.07 && z < 260.0) {
        vec2 size = vec2(textureSize(sampler2D(DEPTH, DSAMP), 0)), px = 1.0 / size; vec3 p = L14_at(uv), v = normalize(-p), n = normalize(vec3(C(4), C(5), -C(6)));
        const float R = 2.4; float reach = clamp(R / z * C(21) * 0.5 * size.y, 4.0, 0.3 * size.y);
        ivec2 q = ivec2(gl_FragCoord.xy); float turn = float((q.x & 1) + 2 * (q.y & 1)) * 0.25, start = fract(turn * 2.5 + 0.2), sum = 0.0;
        for (int s = 0; s < 4; ++s) {
            float a = (float(s) + turn) * 0.78539816; vec2 w = vec2(cos(a), sin(a));
            vec3 dir = vec3(w.x, -w.y, 0.0), od = dir - v * dot(dir, v), ax = normalize(cross(od, v)), pn = n - ax * dot(n, ax); float len = max(length(pn), 1e-4);
            float g = sign(dot(od, pn)) * acos(clamp(dot(pn, v) / len, -1.0, 1.0)); float h[2];
            for (int side = 0; side < 2; ++side) {
                float sg = side == 0 ? -1.0 : 1.0, low = cos(g + sg * 1.5707963), top = low;
                for (int i = 0; i < 7; ++i) {
                    float f = (float(i) + start) / 7.0; vec2 c = uv + w * (f * f * reach + 1.5) * px * sg;
                    if (any(lessThan(c, vec2(0))) || any(greaterThan(c, vec2(1)))) break;
                    vec3 e = L14_at(c) - p; float dist = length(e), up = dot(e, n), fall = clamp(1.25 - 1.25 * dist / R, 0.0, 1.0) * smoothstep(0.02, 0.10, up) * smoothstep(0.02, 0.10, up / max(dist, 1e-4));
                    top = max(top, mix(low, dot(e, v) / max(dist, 1e-4), fall));
                }
                h[side] = sg * acos(clamp(top, -1.0, 1.0));
            }
            h[0] = g + max(h[0] - g, -1.5707963); h[1] = g + min(h[1] - g, 1.5707963);
            sum += len * 0.25 * ((cos(g) + 2.0 * h[0] * sin(g) - cos(2.0 * h[0] - g)) + (cos(g) + 2.0 * h[1] * sin(g) - cos(2.0 * h[1] - g)));
        }
        open = clamp(sum / 4.0, 0.0, 1.0);
    }
    // The four neighbours looked in other directions: their mean.
    vec2 odd = vec2(ivec2(gl_FragCoord.xy) & 1); open += (0.5 - odd.x) * dFdxFine(open); open += (0.5 - odd.y) * dFdyFine(open);
    return mix(1.0, pow(clamp(open, 0.0, 1.0), 1.4), 0.85);
}
'''
def final(s,ground=True):
    m=one(r'texture\(sampler3D\((fs_img\d+), (fs_samp\d+)\), (vec3\(sqrt.*)\);\n',s,'table'); lib=LIB; shade='1.0'
    d=re.search(r'uintBitsToFloat\((ssbo_\d+_\d+)\.data\[26u\]\) \+ texture\(sampler2D\((fs_img\d+), (fs_samp\d+)\)',s)
    if not d: # the one with focus blur keeps the depth in a variable
        q=re.search(r'uintBitsToFloat\((ssbo_\d+_\d+)\.data\[26u\]\) \+ (_\d+);',s); a=re.search(rf'float {q[2]} = (_\d+)\.x;',s); t=re.search(rf'vec4 {a[1]} = texture\(sampler2D\((fs_img\d+), (fs_samp\d+)\)',s); d=[None,q[1],t[1],t[2]]
    if ground and d: lib+=FLOOR.replace('CAM',d[1]).replace('DEPTH',d[2]).replace('DSAMP',d[3]); shade='L14_floor(fs_in_attr0.xy, fs_in_attr1.xyz)'
    s=s.replace(m[0],f'texture(sampler3D({m[1]}, {m[2]}), L14_film({m[3]}, {shade}));\n'); i=s.index('\nvoid main()'); return s[:i]+lib+s[i:],bool(d)
if __name__=='__main__':
    out='picture'; os.makedirs(out,exist_ok=True)
    for f in sorted(glob.glob('d2/fs_0x3f4b9a98*_*.spv')+glob.glob('dumps/fs_0x3f4b9a98*_*.spv')):
        h=os.path.basename(f)[5:21]; o=f'{out}/{name(h,f)}'
        if os.path.exists(o): continue
        s=text(f)
        if 'sampler3D' not in s: print('left',f); continue
        s,g=final(s); compile(s,o); os.replace(o+'.frag','work/'+h+'.frag'); print(f,'->',o,'floor' if g else '')
