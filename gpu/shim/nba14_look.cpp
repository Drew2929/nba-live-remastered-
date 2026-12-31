#include "nba14_look.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <filesystem>
#include <mutex>
#include <string>
#include <unordered_map>
#include <SDL3/SDL_events.h>
#include <xxhash.h>

namespace Nba14Look {

namespace {
const char* Env(const char* name) {
    const char* e = std::getenv(name);
    return e && *e ? e : nullptr;
}
std::mutex mutex;
std::unordered_map<void*, std::string> names; // a module of the game's -> its file's name
/// The folders with our shaders, first one first ("a;b"); the trigger's "dir a;b" changes them.
std::string folders = [] {
    const char* e = Env("BB_NBA14_LOOK_DIR");
    return std::string(e ? e : "share/nba14_look");
}();
std::uint32_t FirstValues() {
    const char* e = Env("BB_NBA14_LOOK_VALUES");
    return e ? std::uint32_t(std::strtoul(e, nullptr, 0)) : 0x80808000u;
}
} // namespace

} // namespace Nba14Look
extern "C" volatile int nba14_still; // src/nba14_camera.h
namespace Nba14Look {
bool Available() {
    static const bool on = [] {
        const char* game = Env("BB_NBA14");
        const char* e = Env("BB_NBA14_LOOK");
        return game && game[0] == '1' && e && e[0] != '0';
    }();
    return on;
}

std::atomic<bool> enabled{true};
std::atomic<std::uint32_t> generation{1};
std::atomic<std::uint32_t> values{FirstValues()};

void Note(void* module, std::uint64_t hash, std::span<const std::uint32_t> spv) {
    if (!Available() || !module) return;
    char name[80];
    std::snprintf(name, sizeof name, "fs_%016llx_%016llx.spv", (unsigned long long)hash,
                  (unsigned long long)XXH3_64bits(spv.data(), spv.size_bytes()));
    if (const char* folder = Env("BB_NBA14_LOOK_DUMP")) { // the game's own, to make ours from
        if (FILE* f = std::fopen((std::string(folder) + "/" + name).c_str(), "wb")) {
            std::fwrite(spv.data(), 4, spv.size(), f);
            std::fclose(f);
        }
    }
    std::scoped_lock lock{mutex};
    names[module] = name;
}

std::vector<std::uint32_t> Find(void* module) {
    std::string name, list;
    {
        std::scoped_lock lock{mutex};
        list = folders;
        const auto it = names.find(module);
        if (it == names.end()) return {};
        name = it->second;
    }
    std::vector<std::uint32_t> words;
    FILE* f = nullptr;
    for (std::size_t at = 0; !f && at <= list.size();) {
        const std::size_t end = std::min(list.find(';', at), list.size());
        if (end > at) f = std::fopen((list.substr(at, end - at) + "/" + name).c_str(), "rb");
        at = end + 1;
    }
    if (f) {
        std::fseek(f, 0, SEEK_END);
        const long size = std::ftell(f);
        std::rewind(f);
        if (size >= 20 && size % 4 == 0) {
            words.resize(std::size_t(size) / 4);
            if (std::fread(words.data(), 4, words.size(), f) != words.size() || words[0] != 0x07230203u) {
                std::printf("NBA LIVE 14 look: %s is damaged, the game's shader stays\n", name.c_str());
                words.clear();
            }
        }
        std::fclose(f);
    }
    static const bool told = Env("BB_NBA14_LOOK_LOG") != nullptr;
    if (told) std::printf("NBA LIVE 14 look: %s %s\n", name.c_str(), words.empty() ? "the game's" : "ours");
    return words;
}

void CountPipeline(bool failed) {
    static std::atomic<unsigned> made{0}, bad{0};
    const unsigned n = failed ? ++bad : ++made;
    if (failed || n <= 3 || n % 50 == 0) {
        std::printf("NBA LIVE 14 look: %u pipelines made%s\n", made.load(),
                    failed ? ", one rejected by the driver (the game's stays)" : "");
    }
}

namespace {
std::atomic<int> compare{0}; // frames into the comparison, 0 = none
std::atomic<bool> single{false};
bool was_on = true;
std::string shot_name;
std::string Name(const char* what) {
    static int number = 0;
    static std::string stamp;
    if (stamp.empty()) {
        char t[32];
        const std::time_t now = std::time(nullptr);
        std::strftime(t, sizeof t, "%Y%m%d-%H%M%S", std::localtime(&now));
        stamp = t;
    }
    if (what[0] != 'n') ++number; // the "new lighting" picture belongs to the one before it
    char name[128];
    std::snprintf(name, sizeof name, "/%s-%02d-%s.bmp", stamp.c_str(), number, what);
    return std::string(Env("BB_NBA14_SHOTS")) + name;
}
} // namespace

bool Key(int f) {
    if (!Env("BB_NBA14_SHOTS")) return false;
    if (f == 9) {
        single = true;
        return true;
    }
    if (f != 10 || !Available()) return false;
    int none = 0;
    if (compare.compare_exchange_strong(none, 1)) was_on = enabled;
    return true;
}

std::string DueShot() {
    if (single.exchange(false)) return Name("picture");
    const int n = compare.load();
    if (n == 0) return {};
    // A few frames each, so that everything on the screen is drawn the one way.
    compare = n + 1;
    if (n == 1) enabled = false;
    if (n == 12) return Name("game lighting");
    if (n == 13) enabled = true;
    if (n == 24) return Name("new lighting");
    if (n >= 60) { // half a second or so to see it, then as before
        enabled = was_on;
        compare = 0;
    }
    return {};
}

namespace {
std::atomic<bool> on_court{false};
bool fixed_values = Env("BB_NBA14_LOOK_VALUES") != nullptr;
/// The first number our skin reads: how much the players sweat. It is there from the tip and rises over the first 5 minutes
/// or so with players on the screen and starts again after a while without any (the menus).
void Sweat(double seconds) {
    if (nba14_still) seconds = 0; // the pause menu and replays: no drop runs, nobody sweats more
    static double played = 0, away = 0;
    if (on_court.exchange(false)) {
        played += seconds;
        away = 0;
    } else if ((away += seconds) > 45) {
        played = 0;
    }
    const double t = std::min(played / 300.0, 1.0);
    const auto level = std::uint32_t(112.0 + 108.0 * t * (2.0 - t));
    // The upper two bytes: a clock of 1/64 seconds, for the drops that run down the faces. The floor's shader has the second byte.
    static double clock = 0;
    clock = std::fmod(clock + seconds, 1024.0);
    const std::uint32_t now = values.load();
    values = (std::uint32_t(clock * 64.0) << 16) | (now & 0xFF00u) | (fixed_values ? now & 0xFFu : level);
}
} // namespace

void OnCourt() {
    on_court.store(true, std::memory_order_relaxed);
}

void Poll() {
    if (Available()) {
        static auto before = std::chrono::steady_clock::now();
        const auto at = std::chrono::steady_clock::now();
        Sweat(std::min(std::chrono::duration<double>(at - before).count(), 0.25));
        before = at;
    }
    // "reload", "on", "off", or "values <number>": the file is removed when it has been read.
    static const char* trigger = Env("BB_NBA14_LOOK_TRIGGER");
    if (!trigger || !Available()) return;
    static auto next = std::chrono::steady_clock::now();
    const auto now = std::chrono::steady_clock::now();
    if (now < next) return;
    next = now + std::chrono::milliseconds(250);
    FILE* f = std::fopen(trigger, "r");
    // A test run in the background ends by itself when nothing has been asked of it for a while.
    static const bool background = Env("BB_BACKGROUND") && Env("BB_BACKGROUND")[0] != '0';
    static auto asked = now;
    if (f) asked = now;
    if (!f && background && now - asked > std::chrono::minutes(75)) {
        std::printf("NBA LIVE 14 look: background run over\n");
        asked = now;
        SDL_Event quit{};
        quit.type = SDL_EVENT_QUIT;
        SDL_PushEvent(&quit);
    }
    if (!f) return;
    char line[1024];
    while (std::fgets(line, sizeof line, f)) {
        if (!std::strncmp(line, "reload", 6)) ++generation;
        else if (!std::strncmp(line, "on", 2)) enabled = true;
        else if (!std::strncmp(line, "off", 3)) enabled = false;
        else if (!std::strncmp(line, "dir ", 4)) {
            std::scoped_lock lock{mutex};
            folders.assign(line + 4, std::strcspn(line + 4, "\r\n"));
            ++generation;
        } else if (!std::strncmp(line, "quit", 4)) {
            SDL_Event quit{};
            quit.type = SDL_EVENT_QUIT;
            SDL_PushEvent(&quit);
        } else if (!std::strncmp(line, "values ", 7)) {
            const auto given = std::uint32_t(std::strtoul(line + 7, nullptr, 0));
            fixed_values = true;
            values = given < 256 ? (values.load() & 0xFFFFFF00u) | given : given;
        }
        else continue;
        std::printf("NBA LIVE 14 look: %s", line);
    }
    std::fclose(f);
    std::remove(trigger);
    std::fflush(stdout);
}

} // namespace Nba14Look
