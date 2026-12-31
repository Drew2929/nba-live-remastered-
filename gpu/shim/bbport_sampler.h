// SPDX-License-Identifier: GPL-2.0-or-later
// BB_GPU_SAMPLE=<file>: where the GPU command thread spends its time (Windows). Every millisecond the thread is stopped for a
// moment and the functions it is in are counted; every 20 s the counts since the last time go into the file as offsets into the
// program: "self <offset> <n>" and "all <offset> <n>" (any depth). For llvm-symbolizer on the build that has its names.
#pragma once
#ifdef _WIN32
#include <windows.h>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <thread>
#include <unordered_map>
#include <unordered_set>
inline void BbSampleThisThread() {
    static const char* const path = std::getenv("BB_GPU_SAMPLE");
    if (!path) return;
    HANDLE t = nullptr;
    if (!DuplicateHandle(GetCurrentProcess(), GetCurrentThread(), GetCurrentProcess(), &t, 0, FALSE, DUPLICATE_SAME_ACCESS)) return;
    std::thread([t] {
        const u64 base = u64(GetModuleHandleW(nullptr));
        const auto* dos = reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
        const u64 end = base + reinterpret_cast<const IMAGE_NT_HEADERS*>(base + dos->e_lfanew)->OptionalHeader.SizeOfImage;
        std::unordered_map<u64, u32> self, all;
        u32 n = 0, outside = 0;
        ULONGLONG said = GetTickCount64();
        for (;;) {
            Sleep(1);
            u64 pc[24]; int depth = 0;
            if (SuspendThread(t) == DWORD(-1)) return;
            CONTEXT c{}; c.ContextFlags = CONTEXT_FULL;
            if (GetThreadContext(t, &c)) {
                while (depth < 24 && c.Rip) {
                    pc[depth++] = c.Rip;
                    DWORD64 image; PRUNTIME_FUNCTION f = RtlLookupFunctionEntry(c.Rip, &image, nullptr);
                    if (!f) { if (depth > 1 || c.Rsp & 7) break; c.Rip = *reinterpret_cast<u64*>(c.Rsp); c.Rsp += 8; continue; }
                    void* handler; DWORD64 frame;
                    RtlVirtualUnwind(UNW_FLAG_NHANDLER, image, c.Rip, f, &c, &handler, &frame, nullptr);
                }
            }
            ResumeThread(t);
            ++n;
            std::unordered_set<u64> seen;
            for (int i = 0; i < depth; ++i) {
                if (pc[i] < base || pc[i] >= end) { if (!i) ++outside; continue; }
                DWORD64 image; PRUNTIME_FUNCTION f = RtlLookupFunctionEntry(pc[i], &image, nullptr);
                const u64 at = f ? f->BeginAddress : pc[i] - base;
                if (!i) ++self[at];
                if (seen.insert(at).second) ++all[at];
            }
            if (GetTickCount64() - said > 20000) {
                said = GetTickCount64();
                if (std::FILE* o = std::fopen(path, "ab")) {
                    std::fprintf(o, "round %u outside %u\n", n, outside);
                    for (auto& [a, k] : self) if (k > 3) std::fprintf(o, "self %llx %u\n", (unsigned long long)a, k);
                    for (auto& [a, k] : all) if (k > n / 200) std::fprintf(o, "all %llx %u\n", (unsigned long long)a, k);
                    std::fclose(o);
                }
                self.clear(); all.clear(); n = outside = 0;
            }
        }
    }).detach();
}
#else
inline void BbSampleThisThread() {}
#endif
