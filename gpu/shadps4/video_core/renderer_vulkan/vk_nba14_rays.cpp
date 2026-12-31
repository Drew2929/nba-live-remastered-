// SPDX-License-Identifier: GPL-2.0-or-later
#include "video_core/renderer_vulkan/vk_nba14_rays.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vk_mem_alloc.h>
#include "bbport_settings.h"
#include "video_core/host_shaders/nba14_pose_comp.h"
#include "video_core/host_shaders/nba14_rays_comp.h"
#include "video_core/host_shaders/nba14_rays_light_comp.h"
#include "video_core/host_shaders/nba14_rays_smooth_comp.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_runtime.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/renderer_vulkan/vk_shader_util.h"

namespace Vulkan {
namespace {
using Type = VideoCore::MemoryType;
constexpr auto Built = vk::BufferUsageFlagBits::eAccelerationStructureStorageKHR | vk::BufferUsageFlagBits::eShaderDeviceAddress;
constexpr auto Plain = vk::BufferUsageFlagBits::eStorageBuffer | vk::BufferUsageFlagBits::eShaderDeviceAddress;
constexpr auto Input = Plain | vk::BufferUsageFlagBits::eAccelerationStructureBuildInputReadOnlyKHR | vk::BufferUsageFlagBits::eTransferDst;
u64 Up(u64 v, u64 a) { return (v + a - 1) / a * a; }
float Number(const char* name, float other) { const char* e = std::getenv(name); return e && *e ? float(std::atof(e)) : other; }
struct PosePush {
    vk::DeviceAddress position, weight, bone, palette, result;
    u32 position_step, weight_step, bone_step, count, wide, pad;
    std::array<float, 12> world;
};
static_assert(sizeof(PosePush) == 112);
struct TracePush {
    std::array<float, 12> eye;
    std::array<float, 2> lens;
    std::array<u32, 2> size;
    float reach, throwing;
    u32 rays, lamps;
    std::array<float, 2> feet;
    float rough;
    u32 more;
};
static_assert(sizeof(TracePush) == 96);
struct SmoothPush { std::array<float, 2> lens; std::array<u32, 2> size; std::array<float, 2> feet; s32 first, apart; };
struct LightPush { std::array<float, 2> feet; std::array<u32, 2> size; float open, power, lamps, lift, bounce, mirror; u32 show; };
/// Everything one frame's commands need; it lives until they are recorded.
struct Job {
    std::vector<PosePush> posed;
    std::vector<vk::AccelerationStructureGeometryKHR> geometry;
    std::vector<vk::AccelerationStructureBuildRangeInfoKHR> range;
    std::vector<vk::AccelerationStructureBuildGeometryInfoKHR> build; // into `geometry` by pGeometries
    std::vector<const vk::AccelerationStructureBuildRangeInfoKHR*> ranges;
    vk::AccelerationStructureGeometryKHR all;
    vk::AccelerationStructureBuildGeometryInfoKHR scene;
    vk::AccelerationStructureBuildRangeInfoKHR scene_range;
};
} // namespace

bool Nba14Rays::Wanted() {
    static const bool wanted = [] {
        const char *game = std::getenv("BB_NBA14"), *e = std::getenv("BB_NBA14_RT");
        return game && game[0] == '1' && e && e[0] != '0';
    }();
    return wanted;
}

Nba14Rays::Nba14Rays(const Instance& instance_, Scheduler& scheduler_, Runtime& runtime_)
    : instance{instance_}, scheduler{scheduler_}, runtime{runtime_} {
    if (!Wanted()) return;
    if (!instance.IsRayQuerySupported()) {
        std::printf("NBA 14 rays: this graphics card or its driver has no ray queries, the picture stays as it was\n");
        return;
    }
    const auto device = instance.GetDevice();
    {
        const auto chain = instance.GetPhysicalDevice().getProperties2<vk::PhysicalDeviceProperties2, vk::PhysicalDeviceAccelerationStructurePropertiesKHR>();
        scratch_step = std::max(256u, chain.get<vk::PhysicalDeviceAccelerationStructurePropertiesKHR>().minAccelerationStructureScratchOffsetAlignment);
    }
    const auto stage = vk::ShaderStageFlagBits::eCompute;
    const std::array<vk::DescriptorSetLayoutBinding, 5> bindings = {{
        {.binding = 0, .descriptorType = vk::DescriptorType::eAccelerationStructureKHR, .descriptorCount = 1, .stageFlags = stage},
        {.binding = 1, .descriptorType = vk::DescriptorType::eSampledImage, .descriptorCount = 1, .stageFlags = stage},
        {.binding = 2, .descriptorType = vk::DescriptorType::eStorageImage, .descriptorCount = 1, .stageFlags = stage},
        {.binding = 3, .descriptorType = vk::DescriptorType::eSampledImage, .descriptorCount = 1, .stageFlags = stage},
        {.binding = 4, .descriptorType = vk::DescriptorType::eStorageImage, .descriptorCount = 1, .stageFlags = stage},
    }};
    set_layout = Check(device.createDescriptorSetLayoutUnique({.flags = vk::DescriptorSetLayoutCreateFlagBits::ePushDescriptorKHR, .bindingCount = u32(bindings.size()), .pBindings = bindings.data()}));
    const vk::PushConstantRange pose_range{.stageFlags = stage, .size = sizeof(PosePush)}, trace_range{.stageFlags = stage, .size = sizeof(TracePush)};
    pose_layout = Check(device.createPipelineLayoutUnique({.pushConstantRangeCount = 1, .pPushConstantRanges = &pose_range}));
    trace_layout = Check(device.createPipelineLayoutUnique({.setLayoutCount = 1, .pSetLayouts = &*set_layout, .pushConstantRangeCount = 1, .pPushConstantRanges = &trace_range}));
    const std::array<vk::DescriptorSetLayoutBinding, 5> over = {{
        {.binding = 0, .descriptorType = vk::DescriptorType::eSampledImage, .descriptorCount = 1, .stageFlags = stage},
        {.binding = 1, .descriptorType = vk::DescriptorType::eSampledImage, .descriptorCount = 1, .stageFlags = stage},
        {.binding = 2, .descriptorType = vk::DescriptorType::eStorageImage, .descriptorCount = 1, .stageFlags = stage},
        {.binding = 3, .descriptorType = vk::DescriptorType::eSampledImage, .descriptorCount = 1, .stageFlags = stage},
        {.binding = 4, .descriptorType = vk::DescriptorType::eStorageImage, .descriptorCount = 1, .stageFlags = stage},
    }};
    over_set = Check(device.createDescriptorSetLayoutUnique({.flags = vk::DescriptorSetLayoutCreateFlagBits::ePushDescriptorKHR, .bindingCount = u32(over.size()), .pBindings = over.data()}));
    const vk::PushConstantRange over_range{.stageFlags = stage, .size = 64};
    over_layout = Check(device.createPipelineLayoutUnique({.setLayoutCount = 1, .pSetLayouts = &*over_set, .pushConstantRangeCount = 1, .pPushConstantRanges = &over_range}));
    const auto make = [&](std::span<const u32> code, vk::PipelineLayout layout) {
        const auto module = CompileSPV(code, device);
        auto pipeline = Check(device.createComputePipelineUnique({}, vk::ComputePipelineCreateInfo{.stage = {.stage = stage, .module = module, .pName = "main"}, .layout = layout}));
        device.destroyShaderModule(module);
        return pipeline;
    };
    pose = make(NBA14_POSE_COMP, *pose_layout);
    trace = make(NBA14_RAYS_COMP, *trace_layout);
    smooth = make(NBA14_RAYS_SMOOTH_COMP, *over_layout);
    light = make(NBA14_RAYS_LIGHT_COMP, *over_layout);
    values.reach = Number("BB_NBA14_RT_REACH", values.reach); values.rays = Number("BB_NBA14_RT_RAYS", values.rays); values.lamps = Number("BB_NBA14_RT_LAMPS", values.lamps);
    values.open = Number("BB_NBA14_RT_OPEN", values.open); values.power = Number("BB_NBA14_RT_POWER", values.power); values.shade = Number("BB_NBA14_RT_SHADE", values.shade);
    values.lift = Number("BB_NBA14_RT_LIFT", values.lift); values.show = Number("BB_NBA14_RT_SHOW", values.show);
    ready = true;
    std::printf("NBA 14 rays: hardware ray tracing ready\n");
}

Nba14Rays::~Nba14Rays() {
    const auto device = instance.GetDevice();
    for (auto& [key, shape] : shapes) device.destroyAccelerationStructureKHR(shape.handle);
    for (auto& s : slots) { if (s.players) device.destroyAccelerationStructureKHR(s.players); if (s.scene) device.destroyAccelerationStructureKHR(s.scene); }
}

Nba14Rays::Memory Nba14Rays::Make(u64 size, vk::BufferUsageFlags usage, Type type) {
    Memory m;
    m.buffer = std::make_unique<VideoCore::UniqueBuffer>(instance.GetDevice(), instance.GetAllocator());
    vk::BufferCreateInfo info{.size = size, .usage = usage, .sharingMode = vk::SharingMode::eExclusive};
    VmaAllocationInfo got{};
    m.buffer->Create(info, type, &got);
    m.size = size; m.mapped = static_cast<u8*>(got.pMappedData);
    return m;
}
void Nba14Rays::Grow(Memory& memory, u64 size, vk::BufferUsageFlags usage, Type type) {
    if (memory.buffer && memory.size >= size) return;
    memory = {}; // the slot is idle: nothing reads the old one
    memory = Make(Up(size + size / 4, 1 << 20), usage, type);
}

vk::DeviceAddress Nba14Rays::Address(vk::Buffer buffer) {
    auto& a = addresses[VkBuffer(buffer)];
    if (!a) a = instance.GetDevice().getBufferAddress({.buffer = buffer});
    return a;
}

void Nba14Rays::Add(const Draw& draw) {
    if (draws.size() >= 1024 || !seen.insert(draw.one).second) return;
    draws.push_back(draw);
}

void Nba14Rays::Camera(const float* c) {
    // 64..75: the camera's place and directions in the world, rows; 16, 21: the lens.
    std::copy_n(c + 64, 12, eye.begin());
    lens = {1.0f / c[16], 1.0f / c[21]};
    feet = {-c[30], -c[26]}; // feet along the view = feet.x / (feet.y - the card's depth)
    has_camera = c[16] != 0 && c[21] != 0;
}

/// The settings again, a few times a second, from the file named by BB_NBA14_RT_TUNE.
void Nba14Rays::Tune() {
    static const char* const path = std::getenv("BB_NBA14_RT_TUNE");
    if (!path || frame % 32) return;
    std::FILE* f = std::fopen(path, "r");
    if (!f) return;
    char name[32]; float v;
    while (std::fscanf(f, "%31s %f", name, &v) == 2) {
        const std::pair<const char*, float*> all[] = {{"reach", &values.reach}, {"throwing", &values.throwing}, {"rays", &values.rays}, {"lamps", &values.lamps}, {"open", &values.open},
                                                      {"power", &values.power}, {"shade", &values.shade}, {"lift", &values.lift}, {"bounce", &values.bounce}, {"mirror", &values.mirror}, {"rough", &values.rough}, {"show", &values.show}};
        for (const auto& [n, to] : all) if (!std::strcmp(n, name)) *to = v;
    }
    std::fclose(f);
}

vk::ImageView Nba14Rays::View(VideoCore::Image& image, vk::ImageAspectFlagBits aspect) {
    auto& view = targets[image.image_uid];
    if (!view) {
        const vk::ImageViewUsageCreateInfo usage{.usage = aspect == vk::ImageAspectFlagBits::eDepth ? vk::ImageUsageFlags{vk::ImageUsageFlagBits::eSampled} : vk::ImageUsageFlagBits::eStorage | vk::ImageUsageFlagBits::eSampled};
        view = Check(instance.GetDevice().createImageViewUnique({.pNext = &usage, .image = image.GetImage(), .viewType = vk::ImageViewType::e2D, .format = image.info.pixel_format,
            .subresourceRange = {.aspectMask = aspect, .levelCount = 1, .layerCount = 1}}));
    }
    return *view;
}

void Nba14Rays::Light(VideoCore::Image& picture, VideoCore::Image& depth) {
    lit = false;
    if (picture.info.pixel_format != vk::Format::eB10G11R11UfloatPack32 || !(picture.usage_flags & vk::ImageUsageFlagBits::eStorage) || !(depth.usage_flags & vk::ImageUsageFlagBits::eSampled) ||
        depth.info.size.width != picture.info.size.width || depth.info.size.height != picture.info.size.height || picture.info.num_samples > 1) {
        static bool said = false;
        if (!said) std::printf("NBA 14 rays: this scene cannot be lit (%s %ux%u, depth %ux%u)\n", vk::to_string(picture.info.pixel_format).c_str(), picture.info.size.width, picture.info.size.height, depth.info.size.width, depth.info.size.height);
        said = true; return;
    }
    const bool strong = BbSettings::Get().nba14_rays == 2;
    const LightPush push{.feet = feet, .size = {picture.info.size.width, picture.info.size.height}, .open = strong ? 1.0f : values.open, .power = strong ? values.power * 1.3f : values.power,
                         .lamps = strong ? std::min(values.shade * 1.5f, 1.0f) : values.shade, .lift = values.lift, .bounce = values.bounce * (strong ? 1.5f : 1.0f), .mirror = values.mirror * (strong ? 1.8f : 1.0f),
                         .show = u32(values.show)};
    static u32 said = 0;
    if (said++ % 2000 == 0) std::printf("NBA 14 rays: light over image %llu, depth %llu, feet %g %g, show %u, open %g, lamps %g\n", (unsigned long long)picture.image_uid, (unsigned long long)depth.image_uid, feet[0], feet[1], push.show, push.open, push.lamps);
    scheduler.EndRendering();
    const Runtime::TransferMark mark{runtime, "NBA 14 rays: light", picture};
    runtime.Transit(&picture, vk::ImageLayout::eGeneral, vk::PipelineStageFlagBits2::eComputeShader, vk::AccessFlagBits2::eShaderStorageRead | vk::AccessFlagBits2::eShaderStorageWrite);
    runtime.Transit(&depth, vk::ImageLayout::eShaderReadOnlyOptimal, vk::PipelineStageFlagBits2::eComputeShader, vk::AccessFlagBits2::eShaderSampledRead);
    runtime.FlushBarriers();
    scheduler.RecordCrumb({.name = "NBA 14 light"}, [push, in = View(depth, vk::ImageAspectFlagBits::eDepth), answer = *own[0].view, glow = *own[2].view, out = View(picture, vk::ImageAspectFlagBits::eColor), pipeline = *light, to = *over_layout](vk::CommandBuffer cmdbuf) {
        const std::array<vk::DescriptorImageInfo, 4> images = {{{.imageView = in, .imageLayout = vk::ImageLayout::eShaderReadOnlyOptimal}, {.imageView = answer, .imageLayout = vk::ImageLayout::eGeneral}, {.imageView = out, .imageLayout = vk::ImageLayout::eGeneral}, {.imageView = glow, .imageLayout = vk::ImageLayout::eGeneral}}};
        std::array<vk::WriteDescriptorSet, 4> writes;
        for (u32 i = 0; i < 4; ++i) writes[i] = {.dstBinding = i, .descriptorCount = 1, .descriptorType = i == 2 ? vk::DescriptorType::eStorageImage : vk::DescriptorType::eSampledImage, .pImageInfo = &images[i]};
        cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, pipeline);
        cmdbuf.pushDescriptorSetKHR(vk::PipelineBindPoint::eCompute, to, 0, writes);
        cmdbuf.pushConstants(to, vk::ShaderStageFlagBits::eCompute, 0, sizeof push, &push);
        cmdbuf.dispatch((push.size[0] + 7) / 8, (push.size[1] + 7) / 8, 1);
    });
}

void Nba14Rays::Trace(VideoCore::Image& scene_depth, VideoCore::Image& scene) {
    std::vector<Draw> now; now.swap(draws); seen.clear();
    const bool camera = has_camera; has_camera = false; ++frame; lit = false; Tune();
    if (values.show == 8 || values.show == 10) return; // for measuring: nothing asked, nothing laid over
    if (!ready || !camera || now.empty() || !(scene_depth.usage_flags & vk::ImageUsageFlagBits::eSampled) || scene_depth.info.num_samples > 1 ||
        !(scene.usage_flags & vk::ImageUsageFlagBits::eSampled) || !(scene.usage_flags & vk::ImageUsageFlagBits::eStorage)) {
        static u32 said = 0;
        if (said++ % 600 == 0) std::printf("NBA 14 rays: nothing to trace: camera %d, draws %zu\n", camera, now.size());
        return;
    }
    const auto device = instance.GetDevice();
    Slot& slot = slots[frame % slots.size()];
    if (slot.busy) scheduler.Wait(slot.tick); // four frames ago: as good as always done. A frame without its light would flicker
    if (slot.scene) device.destroyAccelerationStructureKHR(std::exchange(slot.scene, {}));

    auto job = std::make_shared<Job>();
    // Rooms first: pointers into these must not move.
    size_t moving = 0; u64 posed_bytes = 0;
    for (const auto& d : now) { moving += d.moves; if (d.palette) posed_bytes += Up(u64(d.vertices) * 12, 16); }
    job->geometry.reserve(now.size()); job->range.reserve(now.size()); job->build.reserve(now.size() + 1);
    Grow(slot.posed, std::max<u64>(posed_bytes, 1 << 20), Input, Type::DeviceLocal);
    const u64 matrices = Up(moving * sizeof(vk::TransformMatrixKHR) + 16, 256);
    Grow(slot.upload, matrices + (now.size() + 1) * sizeof(vk::AccelerationStructureInstanceKHR), Input, Type::Stream);
    auto* const matrix = reinterpret_cast<vk::TransformMatrixKHR*>(slot.upload.mapped);
    auto* const instances = reinterpret_cast<vk::AccelerationStructureInstanceKHR*>(slot.upload.mapped + matrices);
    const auto place = [](const std::array<float, 16>& w) {
        vk::TransformMatrixKHR m;
        for (int r = 0; r < 3; ++r) for (int c = 0; c < 4; ++c) m.matrix[r][c] = w[c * 4 + r];
        return m;
    };
    u32 instance_count = 0; u64 posed_at = 0, scratch = 0; size_t matrix_at = 0;
    const auto triangles = [](const Draw& d, vk::DeviceAddress vertices, u32 step, vk::Format format) {
        vk::AccelerationStructureGeometryKHR g{.geometryType = vk::GeometryTypeKHR::eTriangles, .flags = vk::GeometryFlagBitsKHR::eOpaque};
        g.geometry.triangles = vk::AccelerationStructureGeometryTrianglesDataKHR{.vertexFormat = format, .vertexStride = step, .maxVertex = d.vertices - 1, .indexType = d.index_type};
        g.geometry.triangles.vertexData.deviceAddress = vertices;
        g.geometry.triangles.indexData.deviceAddress = d.index;
        return g;
    };
    // Still things: each shape once, for as long as it is drawn.
    u32 fresh = 0;
    for (const auto& d : now) {
        if (d.moves) continue;
        auto it = shapes.find(d.key);
        if (it == shapes.end()) {
            job->geometry.push_back(triangles(d, d.position.address, d.position.step, d.format));
            job->range.push_back({.primitiveCount = d.indices / 3, .firstVertex = u32(d.base)});
            vk::AccelerationStructureBuildGeometryInfoKHR info{.type = vk::AccelerationStructureTypeKHR::eBottomLevel, .flags = vk::BuildAccelerationStructureFlagBitsKHR::ePreferFastTrace,
                .mode = vk::BuildAccelerationStructureModeKHR::eBuild, .geometryCount = 1, .pGeometries = &job->geometry.back()};
            const u32 count = d.indices / 3;
            const auto size = device.getAccelerationStructureBuildSizesKHR(vk::AccelerationStructureBuildTypeKHR::eDevice, info, count);
            Shape shape; shape.memory = Make(size.accelerationStructureSize, Built, Type::DeviceLocal);
            shape.handle = Check(device.createAccelerationStructureKHR({.buffer = shape.memory.buffer->buffer, .size = size.accelerationStructureSize, .type = vk::AccelerationStructureTypeKHR::eBottomLevel}));
            shape.address = device.getAccelerationStructureAddressKHR({.accelerationStructure = shape.handle});
            info.dstAccelerationStructure = shape.handle; info.scratchData.deviceAddress = scratch; scratch += Up(size.buildScratchSize, scratch_step);
            job->build.push_back(info);
            it = shapes.emplace(d.key, std::move(shape)).first; ++fresh;
        }
        it->second.used = frame;
        vk::AccelerationStructureInstanceKHR i{.transform = place(d.world), .accelerationStructureReference = it->second.address};
        i.mask = 0xff; i.flags = VkGeometryInstanceFlagsKHR(VK_GEOMETRY_INSTANCE_TRIANGLE_FACING_CULL_DISABLE_BIT_KHR);
        instances[instance_count++] = i;
    }
    // What moves: posed anew, one structure for all of it.
    const size_t first = job->geometry.size(); std::vector<u32> counts; u64 net = 1469598103934665603ull;
    std::stable_sort(now.begin(), now.end(), [](const Draw& a, const Draw& b) { return a.net < b.net; });
    for (const auto& d : now) {
        if (!d.moves) continue;
        net = (net ^ d.net) * 1099511628211ull;
        if (d.palette) {
            const auto m = place(d.world); PosePush p{.position = d.position.address, .weight = d.weight.address, .bone = d.bone.address, .palette = d.palette, .result = slot.posed.Address() + posed_at,
                .position_step = d.position.step / 4, .weight_step = d.weight.step / 4, .bone_step = d.bone.step / 4, .count = d.vertices, .wide = d.wide};
            std::memcpy(p.world.data(), &m, sizeof m); job->posed.push_back(p);
            job->geometry.push_back(triangles(d, p.result, 12, vk::Format::eR32G32B32Sfloat)); posed_at += Up(u64(d.vertices) * 12, 16);
        } else {
            job->geometry.push_back(triangles(d, d.position.address, d.position.step, d.format));
            matrix[matrix_at] = place(d.world); job->geometry.back().geometry.triangles.transformData.deviceAddress = slot.upload.Address() + matrix_at * sizeof(vk::TransformMatrixKHR);
            ++matrix_at;
        }
        job->range.push_back({.primitiveCount = d.indices / 3, .firstVertex = u32(d.base)}); counts.push_back(d.indices / 3);
    }
    u64 structures = 0, players_size = 0; bool bend = false;
    if (!counts.empty()) {
        vk::AccelerationStructureBuildGeometryInfoKHR info{.type = vk::AccelerationStructureTypeKHR::eBottomLevel, .flags = vk::BuildAccelerationStructureFlagBitsKHR::ePreferFastBuild | vk::BuildAccelerationStructureFlagBitsKHR::eAllowUpdate,
            .mode = vk::BuildAccelerationStructureModeKHR::eBuild, .geometryCount = u32(counts.size()), .pGeometries = &job->geometry[first]};
        const auto size = device.getAccelerationStructureBuildSizesKHR(vk::AccelerationStructureBuildTypeKHR::eDevice, info, counts);
        players_size = size.accelerationStructureSize; structures = Up(players_size, 256);
        // The same triangles in another pose: the structure is bent, which costs far less than a new one. It grows loose
        // with time, so now and then it is made anew.
        bend = slot.players && slot.net == net && slot.room == players_size && slot.bent < 24;
        if (bend) { info.mode = vk::BuildAccelerationStructureModeKHR::eUpdate; info.srcAccelerationStructure = slot.players; ++slot.bent; ++bends; }
        else { slot.net = net; slot.room = players_size; slot.bent = 0; ++built; }
        info.scratchData.deviceAddress = scratch; scratch += Up(bend ? size.updateScratchSize : size.buildScratchSize, scratch_step); job->build.push_back(info);
    }
    const u32 all = instance_count + (counts.empty() ? 0 : 1);
    job->all = {.geometryType = vk::GeometryTypeKHR::eInstances, .flags = vk::GeometryFlagBitsKHR::eOpaque};
    job->all.geometry.instances = vk::AccelerationStructureGeometryInstancesDataKHR{.arrayOfPointers = false};
    job->all.geometry.instances.data.deviceAddress = slot.upload.Address() + matrices;
    job->scene = {.type = vk::AccelerationStructureTypeKHR::eTopLevel, .flags = vk::BuildAccelerationStructureFlagBitsKHR::ePreferFastTrace, .mode = vk::BuildAccelerationStructureModeKHR::eBuild, .geometryCount = 1, .pGeometries = &job->all};
    const auto top = device.getAccelerationStructureBuildSizesKHR(vk::AccelerationStructureBuildTypeKHR::eDevice, job->scene, all);
    if (slot.players && !bend) device.destroyAccelerationStructureKHR(std::exchange(slot.players, {}));
    const u64 room = structures + top.accelerationStructureSize;
    if (bend && slot.structures.size < room) { // the frame's list of things outgrew the memory the bent structure lies in
        Grow(slot.top, top.accelerationStructureSize, Built, Type::DeviceLocal);
    } else if (!bend) {
        slot.top = {};
        Grow(slot.structures, room, Built, Type::DeviceLocal);
    }
    const bool apart = bool(slot.top.buffer);
    Grow(slot.scratch, scratch + top.buildScratchSize + scratch_step * 2, Plain, Type::DeviceLocal);
    if (!counts.empty()) {
        if (!bend) slot.players = Check(device.createAccelerationStructureKHR({.buffer = slot.structures.buffer->buffer, .size = players_size, .type = vk::AccelerationStructureTypeKHR::eBottomLevel}));
        job->build.back().dstAccelerationStructure = slot.players;
        vk::AccelerationStructureInstanceKHR i{.accelerationStructureReference = device.getAccelerationStructureAddressKHR({.accelerationStructure = slot.players})};
        i.transform.matrix[0][0] = i.transform.matrix[1][1] = i.transform.matrix[2][2] = 1.0f;
        i.mask = 0xff; i.flags = VkGeometryInstanceFlagsKHR(VK_GEOMETRY_INSTANCE_TRIANGLE_FACING_CULL_DISABLE_BIT_KHR);
        instances[instance_count++] = i;
    }
    vmaFlushAllocation(instance.GetAllocator(), slot.upload.buffer->allocation, 0, VK_WHOLE_SIZE);
    slot.scene = Check(device.createAccelerationStructureKHR({.buffer = apart ? slot.top.buffer->buffer : slot.structures.buffer->buffer, .offset = apart ? 0 : structures, .size = top.accelerationStructureSize, .type = vk::AccelerationStructureTypeKHR::eTopLevel}));
    const vk::DeviceAddress work = Up(slot.scratch.Address(), scratch_step);
    for (auto& b : job->build) b.scratchData.deviceAddress += work;
    job->scene.dstAccelerationStructure = slot.scene; job->scene.scratchData.deviceAddress = work + scratch; job->scene_range = {.primitiveCount = all};
    for (size_t i = 0, g = 0; i < job->build.size(); ++i) { job->ranges.push_back(&job->range[g]); g += job->build[i].geometryCount; }

    const std::array<u32, 2> size{(scene_depth.info.size.width + 1) / 2, (scene_depth.info.size.height + 1) / 2};
    const bool renew = own_size != size;
    if (renew) {
        for (auto& o : own) {
            if (o.image.image) scheduler.DeferOperation([image = std::make_shared<Own>(std::move(o))] {});
            o.image = VideoCore::UniqueImage(device, instance.GetAllocator());
            o.image.Create({.imageType = vk::ImageType::e2D, .format = vk::Format::eR16G16B16A16Sfloat, .extent = {size[0], size[1], 1}, .mipLevels = 1, .arrayLayers = 1, .samples = vk::SampleCountFlagBits::e1,
                            .tiling = vk::ImageTiling::eOptimal, .usage = vk::ImageUsageFlagBits::eStorage | vk::ImageUsageFlagBits::eSampled, .initialLayout = vk::ImageLayout::eUndefined});
            o.view = Check(device.createImageViewUnique({.image = o.image.image, .viewType = vk::ImageViewType::e2D, .format = vk::Format::eR16G16B16A16Sfloat,
                .subresourceRange = {.aspectMask = vk::ImageAspectFlagBits::eColor, .levelCount = 1, .layerCount = 1}}));
        }
        own_size = size;
    }
    const TracePush push{.eye = eye, .lens = lens, .size = size, .reach = values.reach, .throwing = values.throwing, .rays = u32(std::clamp(values.rays, 1.0f, 64.0f)), .lamps = u32(std::clamp(values.lamps, 0.0f, 64.0f)), .feet = feet,
                         .rough = values.rough, .more = (values.bounce > 0 ? 1u : 0u) | (values.mirror > 0 ? 2u : 0u)};
    const auto depth = View(scene_depth, vk::ImageAspectFlagBits::eDepth), picture = View(scene, vk::ImageAspectFlagBits::eColor);

    scheduler.EndRendering();
    const Runtime::TransferMark mark{runtime, "NBA 14 rays: trace", scene_depth};
    runtime.Transit(&scene_depth, vk::ImageLayout::eShaderReadOnlyOptimal, vk::PipelineStageFlagBits2::eComputeShader, vk::AccessFlagBits2::eShaderSampledRead);
    runtime.Transit(&scene, vk::ImageLayout::eShaderReadOnlyOptimal, vk::PipelineStageFlagBits2::eComputeShader, vk::AccessFlagBits2::eShaderSampledRead);
    runtime.FlushBarriers();
    scheduler.RecordCrumb({.name = "NBA 14 rays"}, [job, push, depth, picture, renew, images = std::array{own[0].image.image, own[1].image.image, own[2].image.image, own[3].image.image},
                                                    views = std::array{*own[0].view, *own[1].view, *own[2].view, *own[3].view}, scene = slot.scene, pose_pipeline = *pose,
                                                    pose_to = *pose_layout, trace_pipeline = *trace, trace_to = *trace_layout, smooth_pipeline = *smooth, smooth_to = *over_layout](vk::CommandBuffer cmdbuf) {
        using Stage = vk::PipelineStageFlagBits2; using Access = vk::AccessFlagBits2;
        const auto wait = [&](vk::PipelineStageFlags2 from, vk::AccessFlags2 wrote, vk::PipelineStageFlags2 to, vk::AccessFlags2 reads) {
            const vk::MemoryBarrier2 b{.srcStageMask = from, .srcAccessMask = wrote, .dstStageMask = to, .dstAccessMask = reads};
            cmdbuf.pipelineBarrier2({.memoryBarrierCount = 1, .pMemoryBarriers = &b});
        };
        const auto build = Stage::eAccelerationStructureBuildKHR;
        if (renew) {
            std::array<vk::ImageMemoryBarrier2, 4> fresh;
            for (u32 i = 0; i < 4; ++i) fresh[i] = {.srcStageMask = Stage::eAllCommands, .dstStageMask = Stage::eComputeShader, .dstAccessMask = Access::eShaderStorageWrite, .oldLayout = vk::ImageLayout::eUndefined, .newLayout = vk::ImageLayout::eGeneral,
                                                    .image = images[i], .subresourceRange = {vk::ImageAspectFlagBits::eColor, 0, 1, 0, 1}};
            cmdbuf.pipelineBarrier2({.imageMemoryBarrierCount = 4, .pImageMemoryBarriers = fresh.data()});
        }
        wait(Stage::eAllCommands, Access::eMemoryWrite, Stage::eComputeShader | build, Access::eMemoryRead);
        if (!job->posed.empty()) {
            cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, pose_pipeline);
            for (const auto& p : job->posed) {
                cmdbuf.pushConstants(pose_to, vk::ShaderStageFlagBits::eCompute, 0, sizeof p, &p);
                cmdbuf.dispatch((p.count + 63) / 64, 1, 1);
            }
            wait(Stage::eComputeShader, Access::eShaderStorageWrite, build, Access::eShaderRead | Access::eAccelerationStructureReadKHR);
        }
        if (!job->build.empty()) {
            cmdbuf.buildAccelerationStructuresKHR(u32(job->build.size()), job->build.data(), job->ranges.data());
            wait(build, Access::eAccelerationStructureWriteKHR, build, Access::eAccelerationStructureReadKHR);
        }
        const auto* range = &job->scene_range;
        cmdbuf.buildAccelerationStructuresKHR(1, &job->scene, &range);
        wait(build, Access::eAccelerationStructureWriteKHR, Stage::eComputeShader, Access::eAccelerationStructureReadKHR);
        const vk::WriteDescriptorSetAccelerationStructureKHR world{.accelerationStructureCount = 1, .pAccelerationStructures = &scene};
        const vk::DescriptorImageInfo in{.imageView = depth, .imageLayout = vk::ImageLayout::eShaderReadOnlyOptimal}, to{.imageView = views[0], .imageLayout = vk::ImageLayout::eGeneral},
            colours{.imageView = picture, .imageLayout = vk::ImageLayout::eShaderReadOnlyOptimal}, glow{.imageView = views[2], .imageLayout = vk::ImageLayout::eGeneral};
        const std::array<vk::WriteDescriptorSet, 5> writes = {{
            {.pNext = &world, .dstBinding = 0, .descriptorCount = 1, .descriptorType = vk::DescriptorType::eAccelerationStructureKHR},
            {.dstBinding = 1, .descriptorCount = 1, .descriptorType = vk::DescriptorType::eSampledImage, .pImageInfo = &in},
            {.dstBinding = 2, .descriptorCount = 1, .descriptorType = vk::DescriptorType::eStorageImage, .pImageInfo = &to},
            {.dstBinding = 3, .descriptorCount = 1, .descriptorType = vk::DescriptorType::eSampledImage, .pImageInfo = &colours},
            {.dstBinding = 4, .descriptorCount = 1, .descriptorType = vk::DescriptorType::eStorageImage, .pImageInfo = &glow},
        }};
        cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, trace_pipeline);
        cmdbuf.pushDescriptorSetKHR(vk::PipelineBindPoint::eCompute, trace_to, 0, writes);
        cmdbuf.pushConstants(trace_to, vk::ShaderStageFlagBits::eCompute, 0, sizeof push, &push);
        cmdbuf.dispatch((push.size[0] + 7) / 8, (push.size[1] + 7) / 8, 1);
        // The grain out: there and back, so the middle stays in the middle.
        cmdbuf.bindPipeline(vk::PipelineBindPoint::eCompute, smooth_pipeline);
        for (u32 turn = 0; turn < 2; ++turn) {
            wait(Stage::eComputeShader, Access::eShaderStorageWrite, Stage::eComputeShader, Access::eShaderSampledRead | Access::eShaderStorageWrite);
            const vk::DescriptorImageInfo was{.imageView = views[turn], .imageLayout = vk::ImageLayout::eGeneral}, now{.imageView = views[1 - turn], .imageLayout = vk::ImageLayout::eGeneral},
                glow_was{.imageView = views[2 + turn], .imageLayout = vk::ImageLayout::eGeneral}, glow_now{.imageView = views[3 - turn], .imageLayout = vk::ImageLayout::eGeneral};
            const std::array<vk::WriteDescriptorSet, 5> w = {{
                {.dstBinding = 0, .descriptorCount = 1, .descriptorType = vk::DescriptorType::eSampledImage, .pImageInfo = &in},
                {.dstBinding = 1, .descriptorCount = 1, .descriptorType = vk::DescriptorType::eSampledImage, .pImageInfo = &was},
                {.dstBinding = 2, .descriptorCount = 1, .descriptorType = vk::DescriptorType::eStorageImage, .pImageInfo = &now},
                {.dstBinding = 3, .descriptorCount = 1, .descriptorType = vk::DescriptorType::eSampledImage, .pImageInfo = &glow_was},
                {.dstBinding = 4, .descriptorCount = 1, .descriptorType = vk::DescriptorType::eStorageImage, .pImageInfo = &glow_now},
            }};
            const SmoothPush sp{.lens = push.lens, .size = push.size, .feet = push.feet, .first = turn ? -2 : -1, .apart = 1};
            cmdbuf.pushDescriptorSetKHR(vk::PipelineBindPoint::eCompute, smooth_to, 0, w);
            cmdbuf.pushConstants(smooth_to, vk::ShaderStageFlagBits::eCompute, 0, sizeof sp, &sp);
            cmdbuf.dispatch((push.size[0] + 7) / 8, (push.size[1] + 7) / 8, 1);
        }
        wait(Stage::eComputeShader, Access::eShaderStorageWrite, Stage::eComputeShader, Access::eShaderSampledRead);
    });
    lit = true;
    slot.tick = scheduler.CurrentTick(); slot.busy = true; ++traced;

    for (auto it = shapes.begin(); it != shapes.end();) {
        if (it->second.used + 600 >= frame) { ++it; continue; }
        scheduler.DeferOperation([device, handle = it->second.handle, memory = std::move(it->second.memory)]() mutable { device.destroyAccelerationStructureKHR(handle); memory = {}; });
        it = shapes.erase(it);
    }
    static u64 said = 0;
    if ((fresh && frame - said >= 120) || frame - said >= 1800) {
        said = frame; u64 tris = 0; for (u32 c : counts) tris += c;
        std::printf("NBA 14 rays: %zu still shapes (%u new), %zu moving draws, %llu triangles posed or moved, structures %.1f MB, %ux%u, %u rays of %.1f feet, players made %llu times, bent %llu\n", shapes.size(), fresh, counts.size(),
                    (unsigned long long)tris, double(slot.structures.size) / 1048576, push.size[0], push.size[1], push.rays, double(push.reach), (unsigned long long)built, (unsigned long long)bends);
    }
}
} // namespace Vulkan
