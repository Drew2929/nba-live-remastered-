// NBA LIVE 14's rope net (nba14_net.h): which of the game's shaders its own stand in for.
// bbport.ini nba14_net=0 (BB_NBA14_NET=0) leaves the game's net as it was.
#pragma once
#include <algorithm>
#include <cstdlib>
#include <span>
#include "nba14_net.h"
namespace Nba14Net {
#include "nba14_net_spv.h"

constexpr std::uint64_t Vertex = 0x1ec2d2f0eddc9012ull, Main = 0x1ec2d2f039ec09ddull, Main2 = 0x1ec2d2f04735540full,
                        Edge = 0x1ec2d2f065dc771eull, Mirror = 0x1ec2d2f07fe62374ull;

constexpr std::uint32_t Indices = 624, Ours = 0x1000000; // a net's draw; the mark in the instance number

inline bool& Enabled() {
    static bool on = [] {
        const char* game = std::getenv("BB_NBA14");
        const char* e = std::getenv("BB_NBA14_NET");
        return game && game[0] == '1' && !(e && e[0] == '0');
    }();
    return on;
}

/// The words to use in place of a shader's (empty: its own). `spv` is the game's shader translated.
inline std::span<const std::uint32_t> Replace(std::uint64_t hash, std::span<const std::uint32_t> spv) {
    if (hash >> 32 != Vertex >> 32 || !Enabled()) return {};
    if (hash == Main) return frag_main;
    if (hash == Main2) return frag_end;
    if (hash == Edge) return frag_edge;
    if (hash == Mirror) return frag_mirror;
    if (hash != Vertex) return {};
    // Its buffers are numbered after the pixel shader's: 3 or 5.
    std::uint32_t base = ~0u;
    for (std::size_t i = 5; i < spv.size();) {
        const std::uint32_t words = spv[i] >> 16, op = spv[i] & 0xFFFF;
        if (words == 0) break;
        if (op == 71 && words >= 4 && i + 3 < spv.size() && spv[i + 2] == 33) base = std::min(base, spv[i + 3]);
        i += words;
    }
    if (base == 3) return vert_base3;
    if (base == 5) return vert_base5;
    std::printf("NBA LIVE 14: the net's shader has buffers from %u, the game's net stays\n", base);
    Enabled() = false;
    return {};
}
} // namespace Nba14Net
