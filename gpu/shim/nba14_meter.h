// SPDX-License-Identifier: GPL-2.0-or-later
// NBA LIVE 14: the shot meter. What it shows is the game's own reckoning (src/nba14_shot.h): how long the shot has
// been held, the ideal moment, the score the game gives the release. Nothing here decides anything.
#pragma once
#include <cmath>
#include <cstdlib>
#include "imgui.h"

extern "C" {
struct Nba14Meter {
    int phase;             // 0 nothing, 1 held, 2 let go: the numbers are final
    int serial;            // one more for every shot
    int free_throw, type;
    float held, ideal;     // ticks, 60 a second
    float timing;          // the game's score of the release, 1 = full
    float from, to, end;   // where the score is full; where the game gives nothing any more (ticks held; from > to: not known)
    float best;            // the highest score this kind of shot can get
    float chance, defence, feet, ago; // make chance, what the defence takes, distance, seconds since it was let go
    float head[2], foot[2], size; // the shooter on the picture (0 .. 1), his height
};
int nba14_meter(struct Nba14Meter* out);
}

namespace Nba14MeterDraw {

struct Look { int style, size, place, color, effect, words, window; bool free_throws, sound; };

inline ImU32 Rgba(float r, float g, float b, float a) { return ImGui::ColorConvertFloat4ToU32(ImVec4(r, g, b, a)); }
inline float Hash(int n) { n = (n << 13) ^ n; return float((n * (n * n * 15731 + 789221) + 1376312589) & 0x7fffffff) / 2147483647.0f; }

/// How the release was, by the game's own score and the side it missed on.
enum Grade { VeryEarly, Early, SlightlyEarly, Excellent, SlightlyLate, Late, VeryLate };
inline Grade Judge(const Nba14Meter& m, bool tight) {
    const float off = m.held - m.ideal;
    const bool full = m.timing >= m.best - 0.004f && (!tight || std::fabs(off) <= 2.5f);
    if (full) return Excellent;
    if (tight && m.timing >= m.best - 0.004f) return off < 0 ? SlightlyEarly : SlightlyLate;
    if (m.timing >= 0.84f * m.best) return off < 0 ? SlightlyEarly : SlightlyLate;
    if (m.timing > 0.52f * m.best) return off < 0 ? Early : Late;
    return off < 0 ? VeryEarly : VeryLate;
}
inline const char* Word(Grade g) {
    static const char* const words[] = {"VERY EARLY", "EARLY", "SLIGHTLY EARLY", "EXCELLENT", "SLIGHTLY LATE", "LATE", "VERY LATE"};
    return words[g];
}

inline void Effect(ImDrawList* d, ImVec2 c, float r, float t, int kind, int seed) {
    if (t > 0.9f) return;
    const float k = t / 0.9f, a = (1 - k) * (1 - k);
    if (kind == 1) { // flash
        for (int i = 6; i > 0; --i) d->AddCircleFilled(c, r * (0.5f + 0.35f * float(i)) * (0.7f + k), Rgba(0.35f, 1.0f, 0.45f, a * 0.11f), 48);
    } else if (kind == 2) { // splash: drops thrown up and falling
        for (int i = 0; i < 34; ++i) {
            const float w = Hash(seed * 97 + i) * 6.2832f, v = r * (2.4f + 4.6f * Hash(seed * 31 + i * 7)), x = std::cos(w) * v * t, y = std::sin(w) * v * t * 0.8f - r * 3.0f * t + r * 6.5f * t * t;
            d->AddCircleFilled(ImVec2(c.x + x, c.y + y), r * 0.17f * (1 - k) * (0.5f + Hash(i * 13)), Rgba(0.30f, 1.0f, 0.42f, a), 10);
        }
    } else if (kind == 3) { // flame
        for (int i = 0; i < 46; ++i) {
            const float life = std::fmod(Hash(seed + i * 3) + t * 1.9f, 1.0f), x = (Hash(seed * 5 + i) - 0.5f) * r * 1.6f * (1 - life * 0.7f) + std::sin(t * 15 + float(i)) * r * 0.10f;
            d->AddCircleFilled(ImVec2(c.x + x, c.y + r * 0.6f - life * r * 2.6f), r * 0.30f * (1 - life) + 1, Rgba(0.15f + 0.75f * (1 - life), 1.0f, 0.25f + 0.3f * (1 - life), a * 0.42f * (1 - life)), 14);
        }
    } else if (kind == 4) { // lightning
        for (int b = 0; b < 5; ++b) {
            const int step = int(t * 22); const float w = 6.2832f * (float(b) + Hash(seed + step * 5 + b)) / 5; ImVec2 p = c;
            for (int i = 1; i <= 7; ++i) {
                const float f = float(i) / 7 * r * 2.5f, j = (Hash(seed + step * 71 + b * 11 + i) - 0.5f) * r * 0.55f; const ImVec2 q(c.x + std::cos(w) * f - std::sin(w) * j, c.y + std::sin(w) * f + std::cos(w) * j);
                d->AddLine(p, q, Rgba(0.35f, 1.0f, 0.5f, a * 0.35f), r * 0.16f); d->AddLine(p, q, Rgba(0.9f, 1.0f, 0.92f, a), r * 0.045f); p = q;
            }
        }
    } else if (kind == 5) { // ring
        for (int i = 0; i < 2; ++i) { const float q = k - 0.18f * float(i); if (q > 0) d->AddCircle(c, r * (0.6f + 2.6f * q), Rgba(0.35f, 1.0f, 0.45f, (1 - q) * (1 - q)), 64, r * 0.20f * (1 - q) + 1); }
    }
}

/// The bar along a path: at(0 .. 1) -> a point; the game's window lit, the filled part on top.
template <class Path>
void Bar(ImDrawList* d, Path at, float width, float fill, float from, float to, ImU32 color, float alpha, bool known) {
    const auto run = [&](float a, float b, float w, ImU32 c) {
        ImVec2 p[41]; int n = 0; a = std::fmax(a, 0.0f); b = std::fmin(b, 1.0f); if (b <= a) return;
        const int steps = std::max(2, int((b - a) * 40)); for (int i = 0; i <= steps && n < 41; ++i) p[n++] = at(a + (b - a) * float(i) / float(steps));
        d->AddPolyline(p, n, c, 0, w);
    };
    run(0, 1, width + width * 0.45f, Rgba(0.02f, 0.03f, 0.05f, 0.80f * alpha)); run(0, 1, width, Rgba(0.16f, 0.18f, 0.22f, 0.90f * alpha));
    if (known) run(from, to, width, Rgba(0.10f, 0.62f, 0.24f, 0.85f * alpha));
    run(0, fill, width * 0.72f, color);
    if (known) { const float e = 0.012f; run(from - e, from + e, width * 1.35f, Rgba(1, 1, 1, 0.9f * alpha)); run(to - e, to + e, width * 1.35f, Rgba(1, 1, 1, 0.9f * alpha)); }
}

inline void Draw(ImDrawList* d, ImVec2 screen, float scale, const Look& look, const Nba14Meter& m) {
    if (m.phase == 0 || look.style == 0 || (m.free_throw && !look.free_throws)) return;
    const float stay = 1.3f; if (m.phase == 2 && m.ago > stay) return;
    const bool tight = look.window == 1 && !m.free_throw, known = m.from <= m.to; const Grade g = Judge(m, tight); const bool done = m.phase == 2, green = done && g == Excellent;
    const float alpha = done ? std::fmin(1.0f, (stay - m.ago) / 0.35f) : 1.0f, unit = scale * (look.size == 0 ? 0.75f : look.size == 2 ? 1.4f : 1.0f), end = std::fmax(m.end, m.ideal * 1.6f);
    const float fill = std::fmin(m.held / end, 1.0f), from = (tight ? m.ideal - 2.5f : m.from) / end, to = (tight ? m.ideal + 2.5f : m.to) / end;
    static const float colors[][3] = {{0.40f, 0.78f, 1.0f}, {1, 1, 1}, {1.0f, 0.80f, 0.25f}, {1.0f, 0.42f, 0.30f}, {0.78f, 0.55f, 1.0f}}; const float* q = colors[look.color < 0 || look.color > 4 ? 0 : look.color];
    ImU32 color = Rgba(q[0], q[1], q[2], alpha);
    if (done) color = green ? Rgba(0.25f, 1.0f, 0.38f, alpha) : g == SlightlyEarly || g == SlightlyLate ? Rgba(1.0f, 0.88f, 0.25f, alpha) : Rgba(1.0f, 0.35f, 0.25f, alpha);
    const float h = std::fmax(m.size * screen.y, 60 * unit); ImVec2 c;
    if (look.place == 1) c = ImVec2(m.head[0] * screen.x, m.head[1] * screen.y - 46 * unit);
    else if (look.place == 2) c = ImVec2(m.foot[0] * screen.x, m.foot[1] * screen.y + 30 * unit);
    else c = ImVec2(m.head[0] * screen.x + h * 0.34f + 26 * unit, (m.head[1] + m.foot[1]) * 0.5f * screen.y - h * 0.10f);
    c.x = std::fmin(std::fmax(c.x, 90 * unit), screen.x - 90 * unit); c.y = std::fmin(std::fmax(c.y, 80 * unit), screen.y - 80 * unit);
    const float len = 116 * unit, wide = 13 * unit; ImVec2 mark = c;
    if (look.style == 1) { // upright
        const auto at = [&](float t) { return ImVec2(c.x, c.y + len * (0.5f - t)); }; Bar(d, at, wide, fill, from, to, color, alpha, known); mark = at(m.ideal / end);
    } else if (look.style == 2) { // curved
        const auto at = [&](float t) { const float w = (0.95f - 1.9f * t); return ImVec2(c.x - len * 0.35f + std::cos(w) * len * 0.62f, c.y + std::sin(w) * len * 0.62f); }; Bar(d, at, wide, fill, from, to, color, alpha, known); mark = at(m.ideal / end);
    } else if (look.style == 3) { // level
        const auto at = [&](float t) { return ImVec2(c.x + len * (t - 0.5f), c.y); }; Bar(d, at, wide, fill, from, to, color, alpha, known); mark = at(m.ideal / end);
    } else if (look.style == 4) { // round
        const float r = 33 * unit; const auto at = [&](float t) { const float w = -1.5708f + 6.2f * t; return ImVec2(c.x + std::cos(w) * r, c.y + std::sin(w) * r); }; Bar(d, at, wide * 0.8f, fill, from, to, color, alpha, known); mark = c;
    } else { // an arrow running to the mark
        const auto at = [&](float t) { return ImVec2(c.x, c.y + len * (0.5f - t)); }; Bar(d, at, wide * 0.38f, 0, from, to, color, alpha, known);
        const ImVec2 p = at(fill); const float a = 9 * unit; d->AddTriangleFilled(ImVec2(p.x + 5 * unit, p.y), ImVec2(p.x + 5 * unit + a * 1.7f, p.y - a), ImVec2(p.x + 5 * unit + a * 1.7f, p.y + a), color); mark = at(m.ideal / end);
    }
    if (green) Effect(d, mark, 34 * unit, m.ago, look.effect, m.serial);
    if (done && look.words) {
        ImFont* f = ImGui::GetFont(); const float s = 21 * unit; const auto say = [&](const char* t, float y, float size, ImU32 col) {
            const ImVec2 w = f->CalcTextSizeA(size, 1e9f, 0, t); const ImVec2 p(c.x - w.x * 0.5f, y); d->AddText(f, size, ImVec2(p.x + 1.5f * unit, p.y + 1.5f * unit), Rgba(0, 0, 0, 0.85f * alpha), t); d->AddText(f, size, p, col, t); };
        const float y = look.style == 3 ? c.y + 14 * unit : look.style == 4 ? c.y + 44 * unit : c.y + len * 0.5f + 8 * unit;
        say(Word(g), y, s, color);
        if (look.words == 2) { char t[96]; std::snprintf(t, sizeof t, "%+.0f ms   %.0f ft   chance %.0f%%   defence %.0f%%", double(m.held - m.ideal) * 1000 / 60, double(m.feet), double(m.chance) * 100, double(m.defence) * 100); say(t, y + s * 1.05f, s * 0.72f, Rgba(0.9f, 0.93f, 1.0f, alpha)); }
    }
}
} // namespace Nba14MeterDraw
