// NBA LIVE 14: a goal net of real rope in place of the game's flat net picture. All our own geometry.
//
// The game moves each net as 9 rings of 12 points (feet, court space), sent as a 1728 byte constant
// buffer every frame. Ring 0 is the hooks of the rim, rings 1-7 are where the knots sit, ring 8 the
// bottom of the loops; ring r+1 is turned half a column from ring r, so point (r+1, c) hangs between
// (r, c) and (r, c+1). This header makes the fixed rope mesh once; nba14_net.vert bends it onto the
// moving points on the graphics card, nba14_net.frag weaves and lights it.
//
// A vertex is three times four floats, a b c; b[3] = 20 * kind + angle round the cord.
//   kind 0, cord:  a = side offset at the hook, part (0 top loop, 1 between knots, 2 bottom loop);
//                     b = p0 + 256 p1, p2 + 256 p3, t;  c = feet along the cord
//   kind 1, hook:  a = turn over the hook;             b = the hook's point;             c = feet along the cord
//   kind 2, knot:  a = normal, and z of the way the cord runs, in the knot's own frame;
//                  b = its point, place x, place y;    c = feet along the cord, place z, x and y of the way
#pragma once
#include <cmath>
#include <cstdint>
#include <vector>

namespace Nba14Net {

struct Mesh {
    std::vector<float> v;        // Floats a vertex
    std::vector<std::uint32_t> i; // triangles
};

constexpr int Floats = 12;
constexpr int Rings = 9, Cols = 12, Knots = 7;
constexpr float Pi = 3.14159265358979f;
constexpr float Cord = 0.0120f;     // radius of the cord, feet (0.29 in. thick)
constexpr float KnotCord = 0.0102f; // the cord in the knots
constexpr float HookGap = 0.0142f;  // half the distance of a loop's two cords at the hook

inline int P(int r, int c) { return r * Cols + ((c % Cols) + Cols) % Cols; }

inline Mesh Build(int cord_sides = 12, int cord_steps = 9) {
    Mesh m;
    const auto count = [&] { return std::uint32_t(m.v.size() / Floats); };
    const auto vert = [&](float a0, float a1, float a2, float b0, float b1, float b2, float kind, float ang, float c0, float c1 = 0, float a3 = 0, float c2 = 0, float c3 = 0) {
        m.v.insert(m.v.end(), {a0, a1, a2, a3, b0, b1, b2, 20.0f * kind + ang, c0, c1, c2, c3});
    };
    // Joins rows of sides + 1 vertices.
    const auto skin = [&](std::uint32_t first, int rows, int sides) {
        for (int r = 0; r + 1 < rows; ++r) {
            for (int k = 0; k < sides; ++k) {
                const std::uint32_t a = first + std::uint32_t(r * (sides + 1) + k), b = a + std::uint32_t(sides + 1);
                m.i.insert(m.i.end(), {a, b, a + 1, a + 1, b, b + 1});
            }
        }
    };
    // p0..p3 = 200 + c: a point straight above hook c (the cord leaves the hook downwards).
    const auto cord = [&](int p0, int p1, int p2, int p3, int steps, float side, float part, float along, float length) {
        const std::uint32_t first = count();
        for (int s = 0; s <= steps; ++s) {
            const float t = float(s) / steps;
            for (int k = 0; k <= cord_sides; ++k) {
                vert(side, part, 0, float(p0 + 256 * p1), float(p2 + 256 * p3), t, 0, 2 * Pi * k / cord_sides, along + length * t);
            }
        }
        skin(first, steps + 1, cord_sides);
    };
    for (int c = 0; c < Cols; ++c) {
        for (int way = 0; way < 2; ++way) {
            // way 0 goes (r, c) -> (r + 1, c), way 1 (r, c) -> (r + 1, c - 1).
            const auto on = [&](int r) { return P(r, way ? c - r : c); };
            const float side = way ? -HookGap : HookGap;
            cord(200 + c, on(0), on(1), on(2), cord_steps * 2, side, 0, 0, 0.42f);
            float along = 0.42f;
            for (int r = 1; r < Knots; ++r) {
                cord(on(r - 1), on(r), on(r + 1), on(r + 2), cord_steps, 0, 1, along, 0.2f);
                along += 0.2f;
            }
            // The last knot to the bottom of the loop, whose other half is the next knot's.
            const int k = on(Knots), b = on(Knots + 1);
            cord(on(Knots - 1), k, b, way ? k - (k % Cols) + (k % Cols + Cols - 1) % Cols : k - (k % Cols) + (k % Cols + 1) % Cols,
                 cord_steps * 2, 0, 2, along, 0.2f);
        }
        // Over the hook.
        const std::uint32_t first = count();
        for (int s = 0; s <= 12; ++s) {
            for (int k = 0; k <= cord_sides; ++k) {
                vert(Pi * s / 12, 0, 0, float(P(0, c)), 0, 0, 1, 2 * Pi * k / cord_sides, HookGap * Pi * s / 12);
            }
        }
        skin(first, 13, cord_sides);
    }
    // One knot: an overhand knot pulled tight, the cord over and under itself.
    struct V { float x, y, z; };
    const auto place = [](float t) {
        // x along the ring, y up, z out of the net.
        const float x = std::sin(t) + 2 * std::sin(2 * t), y = std::cos(t) - 2 * std::cos(2 * t), z = -std::sin(3 * t);
        return V{x * 0.0075f, y * 0.0063f, z * 0.0089f};
    };
    constexpr int knot_steps = 40, knot_sides = 9;
    std::vector<V> pos, nrm, way;
    std::vector<float> run;
    float length = 0;
    V n_prev{0, 0, 1};
    for (int s = 0; s <= knot_steps; ++s) {
        const float t = 2 * Pi * s / knot_steps, e = 0.01f;
        const V p = place(t), q0 = place(t - e), q1 = place(t + e);
        V d{q1.x - q0.x, q1.y - q0.y, q1.z - q0.z};
        const float l = std::sqrt(d.x * d.x + d.y * d.y + d.z * d.z);
        d = {d.x / l, d.y / l, d.z / l};
        const float dn = n_prev.x * d.x + n_prev.y * d.y + n_prev.z * d.z;
        V n{n_prev.x - d.x * dn, n_prev.y - d.y * dn, n_prev.z - d.z * dn};
        const float ln = std::sqrt(n.x * n.x + n.y * n.y + n.z * n.z);
        n = {n.x / ln, n.y / ln, n.z / ln};
        n_prev = n;
        const V b{d.y * n.z - d.z * n.y, d.z * n.x - d.x * n.z, d.x * n.y - d.y * n.x};
        if (s) length += l / (2 * e) * 2 * Pi / knot_steps;
        for (int k = 0; k <= knot_sides; ++k) {
            const float a = 2 * Pi * k / knot_sides, ca = std::cos(a), sa = std::sin(a);
            const V o{n.x * ca + b.x * sa, n.y * ca + b.y * sa, n.z * ca + b.z * sa};
            nrm.push_back(o);
            way.push_back(d);
            pos.push_back({p.x + o.x * KnotCord, p.y + o.y * KnotCord, p.z + o.z * KnotCord});
            run.push_back(length);
        }
    }
    for (int r = 1; r <= Knots; ++r) {
        for (int c = 0; c < Cols; ++c) {
            const std::uint32_t first = count();
            const float flip = (r + c) & 1 ? -1.0f : 1.0f; // no two neighbours tied the same way round
            for (std::size_t j = 0; j < pos.size(); ++j) {
                vert(nrm[j].x * flip, nrm[j].y, nrm[j].z, float(P(r, c)), pos[j].x * flip, pos[j].y, 2,
                     2 * Pi * float(j % (knot_sides + 1)) / knot_sides, run[j], pos[j].z,
                     way[j].z, way[j].x * flip, way[j].y);
            }
            skin(first, knot_steps + 1, knot_sides);
        }
    }
    return m;
}

} // namespace Nba14Net
