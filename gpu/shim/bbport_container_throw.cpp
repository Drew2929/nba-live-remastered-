// NBA LIVE 14: boost::container's throw callbacks. A fixed-capacity container that overflows used to
// say only "bad_alloc thrown"; each distinct call site is reported once with its return addresses
// (relative to the image: llvm-symbolizer on the unstripped executable names them).
#include <array>
#include <cstdint>
#include <cstdio>
#include <mutex>
#include <new>
#include <set>
#include <stdexcept>

#ifdef _WIN32
extern "C" __declspec(dllimport) unsigned short __stdcall RtlCaptureStackBackTrace(
    unsigned long skip, unsigned long count, void** frames, unsigned long* hash);
extern "C" __declspec(dllimport) void* __stdcall GetModuleHandleA(const char* name);
#endif

namespace {
void Report(const char* what) {
#ifdef _WIN32
    std::array<void*, 24> frames{};
    const unsigned count = RtlCaptureStackBackTrace(1, frames.size(), frames.data(), nullptr);
    const auto base = reinterpret_cast<std::uintptr_t>(GetModuleHandleA(nullptr));
    std::uint64_t key = 0;
    for (unsigned i = 0; i < count; ++i) {
        key = key * 1099511628211ull ^ (reinterpret_cast<std::uintptr_t>(frames[i]) - base);
    }
    static std::mutex mutex;
    static std::set<std::uint64_t> seen;
    std::scoped_lock lock{mutex};
    if (seen.size() >= 64 || !seen.insert(key).second) {
        return;
    }
    std::fprintf(stderr, "Container limit: %s at", what);
    for (unsigned i = 0; i < count; ++i) {
        std::fprintf(stderr, " %#llx", static_cast<unsigned long long>(
                                           reinterpret_cast<std::uintptr_t>(frames[i]) - base));
    }
    std::fprintf(stderr, "\n");
    std::fflush(stderr);
#else
    std::fprintf(stderr, "Container limit: %s\n", what);
#endif
}
} // namespace

namespace boost::container {
[[noreturn]] void throw_bad_alloc() { Report("bad_alloc"); throw std::bad_alloc(); }
[[noreturn]] void throw_out_of_range(const char* s) { Report(s); throw std::out_of_range(s); }
[[noreturn]] void throw_length_error(const char* s) { Report(s); throw std::length_error(s); }
[[noreturn]] void throw_logic_error(const char* s) { Report(s); throw std::logic_error(s); }
[[noreturn]] void throw_runtime_error(const char* s) { Report(s); throw std::runtime_error(s); }
} // namespace boost::container
