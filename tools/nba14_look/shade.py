"""Shadows and contact shading of our own in the game's passes."""
import re,os,sys,glob
from patch import text,compile,name,one
U='uintBitsToFloat(%s.data[%du])'
GTAO='''
// ---- NBA LIVE 14 contact shading: horizon based (GTAO), over the game's half size depth ----
#define S(i) uintBitsToFloat(BUF.data[i])
float L14_depth(vec2 uv) { return textureLod(sampler2D(fs_img0, fs_samp0), uv, 0.0).x; }
vec3 L14_at(vec2 uv, vec2 k) { return vec3((uv * 2.0 - 1.0) * vec2(k.x, -k.y), 1.0) * L14_depth(uv); }
float L14_open(vec2 uv) {
    vec2 size = vec2(S(0), S(1)), px = 1.0 / size; uv = (floor(uv * size) + 0.5) * px;
    float t = tan(radians(30.0 / S(6))); vec2 k = vec2(t * size.x * px.y, t); // S(6): 60 over the view's angle
    vec3 p = L14_at(uv, k); if (p.z > 400.0) return 1.0;
    // The surface's own direction, from the nearer neighbour on each side.
    vec3 l = p - L14_at(uv - vec2(px.x, 0), k), r = L14_at(uv + vec2(px.x, 0), k) - p, d = p - L14_at(uv - vec2(0, px.y), k), u = L14_at(uv + vec2(0, px.y), k) - p;
    vec3 n = normalize(cross(abs(l.z) < abs(r.z) ? l : r, abs(d.z) < abs(u.z) ? d : u)); vec3 v = normalize(-p); if (dot(n, v) < 0.0) n = -n;
    const float R = 1.15; // feet
    float reach = clamp(R / (p.z * t) * 0.5 * size.y, 3.0, 0.16 * size.y); // pixels
    vec2 q = floor(uv * size); float turn = fract(52.9829189 * fract(dot(mod(q, 4.0), vec2(0.06711056, 0.00583715) * 37.0))), start = fract(dot(mod(q, 4.0), vec2(0.25, 0.0625)) + 0.03125);
    float sum = 0.0;
    for (int s = 0; s < 3; ++s) {
        float a = (float(s) + turn) * 1.04719755; vec2 w = vec2(cos(a), sin(a));
        vec3 dir = vec3(w.x, -w.y, 0.0), od = dir - v * dot(dir, v), ax = normalize(cross(od, v)), pn = n - ax * dot(n, ax); float len = max(length(pn), 1e-4);
        float g = sign(dot(od, pn)) * acos(clamp(dot(pn, v) / len, -1.0, 1.0)); float h[2]; 
        for (int side = 0; side < 2; ++side) {
            float sg = side == 0 ? -1.0 : 1.0, low = cos(g + sg * 1.5707963), top = low;
            for (int i = 0; i < 6; ++i) {
                float f = (float(i) + start) / 6.0; vec2 o = round(w * (f * f * reach + 1.0)) * px * sg; vec2 c = uv + o;
                if (any(lessThan(c, vec2(0))) || any(greaterThan(c, vec2(1)))) break;
                vec3 e = L14_at(c, k) - p; float dist = length(e), fall = clamp(1.6 - 1.6 * dist / R, 0.0, 1.0) * smoothstep(0.03, 0.14, dot(e, n) / max(dist, 1e-4)); // a flat floor does not shade itself
                top = max(top, mix(low, dot(e, v) / max(dist, 1e-4), fall));
            }
            h[side] = sg * acos(clamp(top, -1.0, 1.0));
        }
        h[0] = g + max(h[0] - g, -1.5707963); h[1] = g + min(h[1] - g, 1.5707963);
        sum += len * 0.25 * ((cos(g) + 2.0 * h[0] * sin(g) - cos(2.0 * h[0] - g)) + (cos(g) + 2.0 * h[1] * sin(g) - cos(2.0 * h[1] - g)));
    }
    return clamp(sum / 3.0, 0.0, 1.0);
}
'''
def ao(s):
    b=re.search(r'\} (ssbo_1_\d+);',s)[1]; i=s.index('\nvoid main()'); s=s[:i]+GTAO.replace('BUF',b)+'\nvoid main()\n{\n    float o = L14_open(fs_in_attr0.xy); frag_color0 = vec4(pow(o, 1.35));\n}\n'; return s
FLOOR='''
// ---- NBA LIVE 14 floor shadows: sharp where the foot stands, softer the farther up the body ----
vec4 L14_soft(vec2 uv) {
    float up = clamp(1.0 - uv.y, 0.0, 1.0), r = mix(0.0025, 0.030, up * up * 0.35 + up * 0.65); vec4 m = vec4(0.0);
    for (int i = 0; i < 28; ++i) { float a = float(i) * 2.39996323, d = sqrt((float(i) + 0.5) / 28.0) * r;
        m += textureLod(sampler2D(fs_img0, fs_samp0), clamp(uv + vec2(cos(a), sin(a)) * d, vec2(0.002), vec2(0.998)), 0.0); }
    return m / 28.0;
}
'''
def floor(s):
    m=one(r'texture\(sampler2D\(fs_img0, fs_samp0\), (vec2\([^;]*\))\);',s,'shadow map'); i=s.index('\nvoid main()'); s=s.replace(m[0],f'L14_soft({m[1]});'); return s[:i]+FLOOR+s[i:]
JOBS={'02a097b6f7d96a3c':ao,'ae66b34480a7b788':floor}
if __name__=='__main__':
    out='shadow'; os.makedirs(out,exist_ok=True)
    for f in sorted(glob.glob('d2/fs_0x*_*.spv')+glob.glob('dumps/fs_0x*_*.spv')):
        h=os.path.basename(f)[5:21]
        if h in JOBS:
            o=f'{out}/{name(h,f)}'
            if os.path.exists(o): continue
            compile(JOBS[h](text(f)),o); os.replace(o+'.frag','work/'+h+'.frag'); print(f,'->',o)
