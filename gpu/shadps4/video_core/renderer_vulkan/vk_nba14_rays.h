// SPDX-License-Identifier: GPL-2.0-or-later
// NBA LIVE 14: hardware ray tracing. Every draw of the court, the hoop and the players into the scene
// is noted here (in play there is no depth pass before it, only close-ups have one), the players are posed once more by a compute shader, and all of it goes into the graphics
// card's ray tracing structures. Rays are asked when the scene is finished (half size), and the answer goes over it
// before the game's own finish (glow, exposure, colours). BB_NBA14_RT=1, BB_NBA14_RT_TUNE=file with "name value" lines, read while it runs.
#pragma once
#include <array>
#include <memory>
#include <unordered_map>
#include <unordered_set>
#include <vector>
#include "video_core/buffer_cache/buffer.h"
#include "video_core/renderer_vulkan/vk_common.h"
#include "video_core/texture_cache/image.h"

namespace Vulkan {
class Instance;
class Scheduler;
class Runtime;

class Nba14Rays {
public:
    Nba14Rays(const Instance& instance, Scheduler& scheduler, Runtime& runtime);
    ~Nba14Rays();
    /// BB_NBA14_RT, asked before the device is made.
    static bool Wanted();
    [[nodiscard]] bool Ready() const noexcept { return ready; }

    struct Stream {
        vk::DeviceAddress address = 0;
        u32 step = 0; ///< bytes
    };
    struct Draw {
        Stream position, weight, bone;
        vk::DeviceAddress palette = 0, index = 0;
        vk::Format format{};
        vk::IndexType index_type{};
        u32 vertices = 0, indices = 0;
        s32 base = 0;
        u32 wide = 0;       ///< bone weights: four bytes, 1: numbers, 2: halves
        bool moves = false; ///< players: another shape every frame
        u64 key = 0;        ///< still things: which shape
        u64 net = 0;        ///< moving things: which triangles, whatever their pose
        u64 one = 0;        ///< which thing: drawn twice, it counts once
        std::array<float, 16> world{};
    };
    void Add(const Draw& draw);
    /// The camera's constants (480 bytes) of the depth pass.
    void Camera(const float* data);
    vk::DeviceAddress Address(vk::Buffer buffer);
    /// Called when the scene is finished: asks the rays, at half its size.
    void Trace(VideoCore::Image& scene_depth, VideoCore::Image& scene);
    /// Lays the last answer over the finished scene.
    void Light(VideoCore::Image& picture, VideoCore::Image& depth);
    [[nodiscard]] bool Rests() const noexcept { return values.show == 10; } ///< for measuring: no draw is even noted
    [[nodiscard]] bool Lit() const noexcept { return lit; } ///< an answer waits

private:
    struct Memory {
        std::unique_ptr<VideoCore::UniqueBuffer> buffer;
        u64 size = 0;
        u8* mapped = nullptr;
        [[nodiscard]] vk::DeviceAddress Address() const { return buffer->bda_addr; }
    };
    struct Shape {
        Memory memory;
        vk::AccelerationStructureKHR handle{};
        vk::DeviceAddress address = 0;
        u64 used = 0;
    };
    struct Slot {
        Memory posed, upload, structures, scratch, top; ///< `top`: only when the list of things no longer fits behind the players
        vk::AccelerationStructureKHR players{}, scene{};
        u64 tick = 0, net = 0, room = 0; ///< `net`: the triangles `players` was built from, `room`: its bytes
        u32 bent = 0;                    ///< how often it was bent since
        bool busy = false;
    };
    Memory Make(u64 size, vk::BufferUsageFlags usage, VideoCore::MemoryType type);
    void Grow(Memory& memory, u64 size, vk::BufferUsageFlags usage, VideoCore::MemoryType type);

    struct Own { VideoCore::UniqueImage image; vk::UniqueImageView view; };
    void Tune();
    vk::ImageView View(VideoCore::Image& image, vk::ImageAspectFlagBits aspect);

    struct Values { float reach = 6, throwing = 14, rays = 6, lamps = 4, open = 0.85f, power = 1.35f, shade = 0.5f, lift = 1.0f, bounce = 0.6f, mirror = 1.0f, rough = 0.06f, show = 0; } values;
    const Instance& instance;
    Scheduler& scheduler;
    Runtime& runtime;
    bool ready = false;
    u32 scratch_step = 256;
    std::vector<Draw> draws;
    std::unordered_set<u64> seen;
    std::array<float, 12> eye{};
    std::array<float, 2> lens{}, feet{};
    std::array<Own, 4> own; ///< the answer and the one it is smoothed into, thrown light and the one it is smoothed into; always in the general layout
    std::array<u32, 2> own_size{};
    bool lit = false;
    bool has_camera = false;
    u64 frame = 0, traced = 0, built = 0, bends = 0;
    std::unordered_map<u64, Shape> shapes;
    std::unordered_map<VkBuffer, vk::DeviceAddress> addresses;
    std::unordered_map<u64, vk::UniqueImageView> targets; ///< by the image's own number
    std::array<Slot, 4> slots;
    vk::UniqueDescriptorSetLayout set_layout, over_set;
    vk::UniquePipelineLayout pose_layout, trace_layout, over_layout;
    vk::UniquePipeline pose, trace, smooth, light;
};
} // namespace Vulkan
