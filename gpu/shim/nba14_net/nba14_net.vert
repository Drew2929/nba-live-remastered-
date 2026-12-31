#version 450
// NBA LIVE 14's rope net: bends the fixed rope mesh (nba14_net.h) onto the game's moving net points.
// Stands in for the game's vertex shader 1ec2d2f0eddc9012, which draws other two-bone cloth too: a draw
// without OURS in its instance number is done as the game does it.
#ifndef BASE
#define BASE 0
#endif
layout(set = 0, binding = BASE + 0, std430) readonly buffer Points { float pts[]; };
layout(set = 0, binding = BASE + 1, std430) readonly buffer World { float world[]; };
layout(set = 0, binding = BASE + 2, std430) readonly buffer Ends { float ends[]; };
layout(set = 0, binding = BASE + 3, std430) readonly buffer View { float view[]; };
layout(location = 0) in vec4 in_a;
layout(location = 1) in vec4 in_b;
layout(location = 2) in vec4 in_c;
layout(location = 0) out vec4 out_place;  // feet along the cord, angle round it, kind, height in the net (0 rim, 1 bottom)
layout(location = 1) out vec4 out_normal;
layout(location = 2) out vec4 out_world;
layout(location = 3) out vec4 out_edge;   // pixels from the cord's middle line across it, the cord's radius in pixels

// The game's net at rest (feet under the hooks, feet from the middle), and the one it is made into:
// long loops at the top, then seven close rows of knots, a waist, and a little open at the bottom.
const float HAS_Y[9] = float[9](0.0, 0.343, 0.459, 0.598, 0.751, 0.914, 1.083, 1.257, 1.433);
const float HAS_R[9] = float[9](0.793, 0.543, 0.490, 0.420, 0.386, 0.340, 0.320, 0.304, 0.296);
// Four shapes, chosen in the menu: short (as on Drew's picture), an NBA game net, a long one, a bell.
const float WANT_Y[36] = float[36](0.0, 0.455, 0.576, 0.698, 0.820, 0.942, 1.064, 1.185, 1.322,
                                   0.0, 0.330, 0.500, 0.680, 0.860, 1.040, 1.220, 1.400, 1.570,
                                   0.0, 0.420, 0.620, 0.830, 1.040, 1.250, 1.460, 1.670, 1.860,
                                   0.0, 0.360, 0.500, 0.650, 0.800, 0.960, 1.120, 1.280, 1.430);
const float WANT_R[36] = float[36](0.793, 0.560, 0.510, 0.472, 0.445, 0.427, 0.420, 0.427, 0.445,
                                   0.793, 0.600, 0.500, 0.432, 0.388, 0.366, 0.360, 0.374, 0.402,
                                   0.793, 0.580, 0.475, 0.405, 0.365, 0.345, 0.338, 0.342, 0.356,
                                   0.793, 0.555, 0.448, 0.382, 0.350, 0.352, 0.380, 0.425, 0.475);
int form() { return (gl_InstanceIndex >> 25) & 3; }
bool lively() { return (gl_InstanceIndex & 0x8000000) != 0; }
const float HOOK_R = 0.776, HOOK_UP = -0.010;
vec3 raw(int i) { return vec3(pts[i * 4], pts[i * 4 + 1], pts[i * 4 + 2]); }
vec3 middle(int r) { return (raw(r * 12) + raw(r * 12 + 3) + raw(r * 12 + 6) + raw(r * 12 + 9)) * 0.25; }
// Rope does not stretch: how long the cord from a knot of ring r to one of ring r + 1 is.
float cord_length(int r) {
    int k = form() * 9 + r;
    float a = r == 0 ? HOOK_R : WANT_R[k], b = WANT_R[k + 1], d = WANT_Y[k + 1] - WANT_Y[k];
    return sqrt(d * d + a * a + b * b - 2.0 * a * b * 0.9659258);
}
// Every ring of the net: the game's middle and size of it, and ours.
vec3 game_mid[9], our_mid[9];
float widen[9], deepen[9];
float soft(float x, float room) { return room * (1.0 - exp(-x / room)); }
void solve() {
    vec3 rim = middle(0);
    game_mid[0] = rim;
    our_mid[0] = rim + vec3(0, HOOK_UP, 0);
    widen[0] = HOOK_R / HAS_R[0];
    deepen[0] = 1.0;
    float above = HOOK_R;
    for (int r = 1; r < 9; ++r) {
        int k = form() * 9 + r;
        vec3 m = middle(r);
        float size = 0.0;
        for (int c = 0; c < 12; c += 3) size += length(raw(r * 12 + c).xz - m.xz) * 0.25;
        float deep = WANT_Y[k] / HAS_Y[r], off = size - HAS_R[r], lift = m.y - rim.y + HAS_Y[r], round_ = size;
        vec2 sway = m.xz - rim.xz; // all its swing and swish stay
        if (lively()) { // a little more of it, the lower the more
            float low = float(r) / 8.0;
            sway += clamp(sway * 0.55 * low, vec2(-0.14), vec2(0.14));
            round_ += clamp(off * (off > 0.0 ? 0.25 : 0.40) * low, -0.08, 0.08);
            lift += clamp(lift * 0.55 * low, -0.12, 0.14);
        }
        float want = max(round_, 0.06) * WANT_R[k] / HAS_R[r], hang = (lift - HAS_Y[r]) * deep, roof = -0.13 - 0.007 * float(r);
        // A hard swish throws some of the game's points over the rim: here the net bunches up under it instead.
        if (hang > roof - 0.12) hang = roof - 0.12 * exp(-(hang - roof + 0.12) / 0.12);
        vec3 to = rim + vec3(sway.x, hang, sway.y);
        // No cord gets longer than it is: a net thrown wide has to come up, one thrown aside pulls narrow.
        float cord = cord_length(r - 1) * 1.015, most = cord * 0.93 / 0.2610524;
        if (want > most * 0.85) want = most * 0.85 + soft(want - most * 0.85, most * 0.15);
        vec3 step_ = to - our_mid[r - 1];
        float grow = want - above, turn = 4.0 * above * want * 0.0170371;
        float has = dot(step_, step_) + grow * grow, may = max(cord * cord - turn, 0.0004);
        if (has > may) {
            float f = sqrt(may / has);
            step_ *= f;
            want = above + grow * f;
        }
        if (r == 8) { // the loops at the bottom are free: they hang from their knots, however the net lies
            float aside = 4.0 * above * want * 0.0170371 + (want - above) * (want - above);
            step_.y = min(step_.y, -0.80 * sqrt(max(cord * cord - aside - dot(step_.xz, step_.xz), 0.0025)));
        }
        our_mid[r] = our_mid[r - 1] + step_;
        above = want;
        game_mid[r] = m;
        widen[r] = want / max(size, 1e-3);
        deepen[r] = deep;
    }
}
float chance(int i, float k) { return fract(sin(float(i) * 12.9898 + k * 78.233) * 43758.5453) - 0.5; }
vec3 pt(int i) {
    int r = i / 12;
    vec3 p = raw(i), from = p - game_mid[r];
    p = our_mid[r] + vec3(from.x * widen[r], from.y * min(deepen[r], 1.2), from.z * widen[r]);
    if (r == 0) return p; // right under the rim
    // Tied by hand: no two knots sit quite alike.
    float low = min(float(r) / 3.0, 1.0), loop_ = r == 8 ? 1.7 : 1.0;
    p += vec3(chance(i, 1.0) * 0.018, chance(i, 2.0) * 0.020 * loop_, chance(i, 3.0) * 0.018) * low;
    p.y = min(p.y, our_mid[0].y - 0.10);
    return p;
}
vec3 at(int i) { return i >= 200 ? pt(i - 200) + vec3(0, 0.45, 0) : pt(i); }
int col(int i, int d) { return (i / 12) * 12 + (i % 12 + d + 12) % 12; }
vec3 ring(int r) { return our_mid[r]; }

const float THIN = 0.80; // of the mesh in nba14_net.h: cord of 6 mm, as real game nets have
const float CORD = 0.0120 * THIN, KNOT = 0.0102 * THIN, GAP = 0.0142 * THIN;

void place_it(vec3 p) {
    vec4 q = vec4(world[0] * p.x + world[4] * p.y + world[8] * p.z + world[12], world[1] * p.x + world[5] * p.y + world[9] * p.z + world[13],
                  world[2] * p.x + world[6] * p.y + world[10] * p.z + world[14], world[3] * p.x + world[7] * p.y + world[11] * p.z + world[15]);
    for (int i = 0; i < 4; ++i) gl_Position[i] = view[32 + i] * q.x + view[36 + i] * q.y + view[40 + i] * q.z + view[44 + i] * q.w;
    out_world = vec4(q.xyz, 1.0);
    out_normal.w = q.x < 0.0 ? ends[16] : ends[17];
}

void main() {
    if ((gl_InstanceIndex & 0x1000000) == 0) { // the game's
        vec3 p = raw(int(in_b.x)) * in_b.z + raw(int(in_b.y)) * in_b.w;
        out_place = vec4(in_c.x, 1.0 - in_c.y, p.y, p.y);
        out_normal.xyz = in_a.xyz;
        out_edge = vec4(0.0);
        place_it(p);
        return;
    }
    // The draw's mode, and half the picture's height in pixels (vk_rasterizer.cpp):
    // 0 all of the cord, 1 its solid middle, 2 its edge, blended over: no jagged or broken cords far away.
    solve();
    int mode = gl_InstanceIndex & 3;
    float half_height = float((gl_InstanceIndex & 0xFFFFFF) >> 2);
    int kind = int(floor(in_b.w / 20.0)), point;
    float ang = in_b.w - float(kind) * 20.0;
    vec3 centre, off, dir;
    if (kind == 0) {
        int e0 = int(in_b.x), e1 = int(in_b.y);
        int i0 = e0 & 255, i1 = e0 >> 8, i2 = e1 & 255, i3 = e1 >> 8;
        float t = in_b.z, t2 = t * t, t3 = t2 * t;
        vec3 a = at(i0), b = at(i1), c = at(i2), d = at(i3);
        point = i1;
        if (in_a.x != 0.0) { // a loop's cord begins beside its hook
            vec3 s = normalize(pt(col(i1, 1)) - pt(col(i1, -1)));
            b += s * in_a.x * THIN;
            a += s * in_a.x * 1.6 * THIN;
        }
        vec3 m0 = (c - a) * 0.5, m1 = (d - b) * 0.5;
        // Straight from knot to knot; the long loops hang down from the hook and swing into their knot.
        if (in_a.y == 0.0) m1 = normalize(d - c) * length(c - b) * 0.55;
        else m0 = mix(c - b, m0, 0.15);
        if (in_a.y == 2.0) m1 *= 1.45; // round at the bottom
        if (in_a.y == 1.0) m1 = mix(c - b, m1, 0.15);
        centre = (2.0 * t3 - 3.0 * t2 + 1.0) * b + (t3 - 2.0 * t2 + t) * m0 + (3.0 * t2 - 2.0 * t3) * c + (t3 - t2) * m1;
        dir = normalize((6.0 * t2 - 6.0 * t) * b + (3.0 * t2 - 4.0 * t + 1.0) * m0 + (6.0 * t - 6.0 * t2) * c + (3.0 * t2 - 2.0 * t) * m1);
        // A cord with room to spare hangs in a bow; one squeezed together by a swish buckles out of the way.
        float has = length(c - b), full = cord_length(min(i1, i2) / 12) * 1.004;
        bool loop_ = in_a.y == 2.0; // the bottom loops are round as they are
        if (has < full && !loop_) {
            vec3 run = (c - b) / max(has, 1e-3), out_ = b + c - ring(i1 / 12) - ring(i2 / 12);
            out_.y = 0.0;
            float mine = chance(i1 * 13 + i2, 4.0), loose = clamp((full - has) / full * 3.0, 0.0, 1.0);
            vec3 way = vec3(0, -1, 0) + normalize(out_ + vec3(1e-5, 0, 0)) * (0.35 + 0.9 * loose * (mine + 0.5)) + cross(run, normalize(out_ + vec3(1e-5, 0, 0))) * mine * 1.6;
            way -= run * dot(way, run);
            float bow = min(sqrt(0.375 * max(has, 0.02) * (full - has)), full * 0.33);
            bow *= mix(0.42, 1.0, smoothstep(0.08, 0.45, loose)); // new cord is stiff: it hardly sags by itself
            way = normalize(way + vec3(1e-6, 0, 0)) * bow;
            centre += way * 4.0 * t * (1.0 - t);
            dir = normalize(dir * max(has, 0.02) + way * 4.0 * (1.0 - 2.0 * t));
        }
        vec3 o = centre - mix(ring(i1 / 12), ring(i2 / 12), t);
        o.y = 0.0;
        o = normalize(o + vec3(1e-6, 0, 0));
        o = normalize(o - dir * dot(o, dir));
        off = o * cos(ang) + cross(dir, o) * sin(ang);
    } else {
        point = int(in_b.x);
        int r = point / 12, c = point % 12;
        centre = pt(point);
        vec3 s = normalize(pt(col(point, 1)) - pt(col(point, -1)));
        if (kind == 1) { // over the hook
            vec3 up = normalize(vec3(0, 1, 0) - s * s.y);
            vec3 d = s * cos(in_a.x) + up * sin(in_a.x);
            dir = up * cos(in_a.x) - s * sin(in_a.x);
            centre += d * GAP;
            off = d * cos(ang) + cross(s, up) * sin(ang);
        } else {
            vec3 up = normalize(ring(r - 1) - ring(r + 1)) + normalize(pt((r - 1) * 12 + c) - pt((r + 1) * 12 + c)) * 0.5;
            up = normalize(up - s * dot(up, s));
            vec3 o = cross(s, up);
            if (dot(o, centre - ring(r)) < 0.0) o = -o;
            off = s * in_a.x + up * in_a.y + o * in_a.z;
            dir = s * in_c.z + up * in_c.w + o * in_a.w;
            centre += (s * in_b.y + up * in_b.z + o * in_c.y) * THIN - off * KNOT;
        }
    }
    float w = abs(view[35] * centre.x + view[39] * centre.y + view[43] * centre.z + view[47]);
    float pixel = w / (abs(view[21]) * max(half_height, 1.0)); // feet
    float body = kind == 2 ? KNOT : CORD * (1.0 + 0.05 * sin(in_c.x * 61.0 + float(point) * 2.4) + 0.03 * sin(in_c.x * 143.0 + float(point)));
    float radius = max(body, pixel * 0.72), wide = radius;
    if (mode == 1) wide = max(radius - pixel * 0.5, pixel * 0.2);
    if (mode == 2) wide = (radius + pixel * 0.5) * (kind == 2 ? 1.065 : 1.036) + pixel * 0.15; // round the many-sided cord
    vec3 p = centre + off * wide;
    vec3 eye = -vec3(dot(vec3(view[0], view[1], view[2]), vec3(view[12], view[13], view[14])),
                     dot(vec3(view[4], view[5], view[6]), vec3(view[12], view[13], view[14])),
                     dot(vec3(view[8], view[9], view[10]), vec3(view[12], view[13], view[14])));
    vec3 across = normalize(cross(dir, eye - centre) + vec3(0, 1e-7, 0));
    float top = ring(0).y;
    out_place = vec4(in_c.x + float(point) * 0.37, ang, float(kind), clamp((top - p.y) / max(top - ring(8).y, 0.1), 0.0, 1.0));
    out_normal.xyz = off;
    place_it(p);
    out_edge = vec4(dot(off, across) * wide / pixel, radius / pixel, 0.0, 1.0);
}
