#version 450
// NBA LIVE 14's rope net: the weave of the cord and the arena's light on it. Stands in for the game's
// pixel shaders of the net: 39ec09dd and 4735540f (its solid part), 65dc771e (EDGE: blended over it),
// 7fe62374 (MIRROR: in the floor and the glass).
#ifndef MIRROR
layout(set = 0, binding = 0, std430) readonly buffer Look { float look[]; };
layout(set = 0, binding = 1, std430) readonly buffer View { float view[]; };
layout(set = 0, binding = 2, std430) readonly buffer Glow { float glow[]; };
layout(set = 0, binding = 3) uniform texture2D picture;
layout(set = 0, binding = 4) uniform sampler smooth_;
#else
layout(set = 0, binding = 0, std430) readonly buffer Look { float look[]; };
layout(set = 0, binding = 1) uniform texture2D picture;
layout(set = 0, binding = 2) uniform sampler smooth_;
#endif
layout(location = 0) in vec4 in_place;
layout(location = 1) in vec4 in_normal;
layout(location = 2) in vec4 in_world;
layout(location = 3) in vec4 in_edge;
layout(location = 0) out vec4 colour;

const float PI = 3.14159265;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }

// A braid of 2 x 4 strands laid round the cord, each over two and under two. x: turns of the pattern
// along the cord, y: 0..1 round it. Gives the height, and which way the top strand runs.
const float STRANDS = 4.0;
float weave(vec2 u, out float way, out vec2 strand) {
    float a = u.y * STRANDS + u.x, b = u.y * STRANDS - u.x;
    float ia = floor(a), ib = floor(b), fa = a - ia - 0.5, fb = b - ib - 0.5;
    float over = mod(ia + ib, 2.0); // 1: strand a on top
    float ha = sqrt(max(1.0 - 3.6 * fa * fa, 0.0)) * (over > 0.5 ? 1.0 - 0.9 * fb * fb : 0.62 - 0.7 * (0.25 - fb * fb));
    float hb = sqrt(max(1.0 - 3.6 * fb * fb, 0.0)) * (over < 0.5 ? 1.0 - 0.9 * fa * fa : 0.62 - 0.7 * (0.25 - fa * fa));
    way = ha > hb ? 1.0 : -1.0;
    strand = ha > hb ? vec2(fa, b) : vec2(fb, a);
    return max(ha, hb);
}
float height(vec2 u) {
    float way; vec2 s;
    float h = weave(u, way, s);
    // Yarn: fine threads along the strand on top.
    return h + 0.05 * sin(s.x * 34.0 + sin(s.y * 3.0) * 0.8);
}

// What the game's own shader does, for anything of its own drawn with it.
void game() {
    vec4 t = texture(sampler2D(picture, smooth_), in_place.xy);
    vec3 c = t.rgb * t.rgb * vec3(look[92], look[93], look[94]);
#ifdef EDGE
    if (t.a > 0.6) discard;
#else
    if (t.a < 0.6) discard;
#endif
#ifndef MIRROR
    vec3 face = -normalize(cross(dFdxFine(in_world.xyz), dFdyFine(in_world.xyz)));
    vec3 eye = normalize(vec3(view[67], view[71], view[75]) - in_world.xyz);
    c += vec3(glow[0], glow[1], glow[2]) * glow[4] * pow(1.0 - clamp(dot(face, eye), 0.0, 1.0), glow[3]);
    c *= look[115];
#endif
#if defined(MIRROR) || defined(END)
    colour = vec4(c, in_normal.w);
#else
    colour = vec4(c, t.a);
#endif
}

void main() {
    if (in_edge.w < 0.5) {
        game();
        return;
    }
    int kind = int(in_place.z + 0.5);
    vec3 n = normalize(in_normal.xyz);
    float along = in_place.x, ang = in_place.y / (2.0 * PI), down = in_place.w;
    vec3 px = dFdx(in_world.xyz), py = dFdy(in_world.xyz);
    vec2 u = vec2(along / 0.0215, ang);
    vec2 ux = dFdx(u), uy = dFdy(u);
    // How much of the weave this distance can show.
    float grain = max(length(vec2(ux.x, uy.x)), STRANDS * length(vec2(ux.y, uy.y)));
    float see = clamp(1.35 - grain * 1.7, 0.0, 1.0);
    float crease = 0.86, fuzz = 0.0, way = 1.0;
    vec2 strand = vec2(0);
    if (see > 0.0) {
        float h0 = weave(u, way, strand);
        const float e = 0.03;
        float hx = height(u + vec2(e, 0)) - height(u - vec2(e, 0)), hy = height(u + vec2(0, e / STRANDS)) - height(u - vec2(0, e / STRANDS));
        // Tangents of the cord from the picture itself.
        vec3 r1 = cross(py, n), r2 = cross(n, px);
        float det = dot(px, r1);
        vec3 tu = (r1 * ux.x + r2 * uy.x), tv = (r1 * ux.y + r2 * uy.y);
        tu = normalize(tu + 1e-9) * sign(det); tv = normalize(tv + 1e-9) * sign(det);
        n = normalize(n - (tu * hx + tv * hy) / (2.0 * e) * 0.21 * see);
        crease = mix(0.86, smoothstep(0.05, 0.95, h0) * 0.42 + 0.58, see);
        fuzz = (hash(floor(vec2(strand.x * 9.0, strand.y * 26.0))) - 0.5) * 0.10 * see;
    }
#ifndef MIRROR
    vec3 eye = normalize(vec3(view[67], view[71], view[75]) - in_world.xyz);
#else
    vec3 eye = vec3(0, 0, 1);
#endif
#ifdef EDGE
    if (dot(normalize(in_normal.xyz), eye) < 0.0) discard;
    float cover = min(clamp(in_edge.y + 0.5 - abs(in_edge.x), 0.0, 1.0), 2.0 * in_edge.y);
    if (cover <= 0.004) discard;
#else
    const float cover = 1.0;
#endif
    // The arena: rows of lamps high over both sides of the court, its glow above, the warm floor below.
    vec3 light = mix(vec3(0.175, 0.150, 0.125), vec3(0.345, 0.36, 0.385), n.y * 0.5 + 0.5);
    float shine = 0.0;
    const vec3 lamps[4] = vec3[4](normalize(vec3(0.55, 1.0, 0.62)), normalize(vec3(-0.55, 1.0, 0.62)), normalize(vec3(0.55, 1.0, -0.62)), normalize(vec3(-0.55, 1.0, -0.62)));
    const float power[4] = float[4](0.47, 0.36, 0.20, 0.16);
    for (int i = 0; i < 4; ++i) {
        float d = dot(n, lamps[i]);
        light += vec3(1.0, 0.975, 0.93) * power[i] * max((d + 0.18) / 1.18, 0.0); // nylon lets a little light round
        shine += power[i] * pow(max(dot(n, normalize(lamps[i] + eye)), 0.0), 22.0);
    }
    // The rim's shade on the first inches, a tight dark in the knots, the net's own shade lower down.
    light *= mix(0.62, 1.0, smoothstep(0.0, 0.10, down)) * (kind == 2 ? 0.93 : 1.0) * mix(1.0, 0.90, down);
    // White nylon that has seen some games: a little grey and cream here and there, more of it low down and in the knots.
    float worn = 0.5 + 0.25 * sin(along * 7.3 + 1.7) + 0.25 * sin(along * 17.9 + ang * 6.2831853);
    vec3 cord = vec3(1.13, 1.095, 1.05) * mix(vec3(1.0), vec3(0.90, 0.87, 0.82), clamp(worn * (0.35 + 0.65 * down) + (kind == 2 ? 0.25 : 0.0), 0.0, 1.0)) + fuzz;
    vec3 c = cord * light * crease + shine * 0.10 * crease;
    c += pow(1.0 - max(dot(n, eye), 0.0), 4.0) * 0.045 * light; // the fuzz's rim of light
    vec3 tint = vec3(look[92], look[93], look[94]);
#ifndef MIRROR
#ifdef END
    colour = vec4(c * tint * look[115], in_normal.w);
#else
    colour = vec4(c * tint * look[115], cover);
#endif
#else
    colour = vec4(c * tint, in_normal.w);
#endif
}
