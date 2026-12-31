// SPDX-License-Identifier: GPL-2.0-or-later
#include "bbport_settings.h"

#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <system_error>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace BbSettings {

namespace {

const char* Path() {
    const char* env = std::getenv("BB_CONFIG");
    return env && env[0] ? env : "bbport.ini";
}

float Clamp(float v, float lo, float hi) {
    return std::clamp(v, lo, hi);
}

void Set(Values& v, const std::string& key, const std::string& value) {
    const float f = float(std::atof(value.c_str()));
    const int i = std::atoi(value.c_str());
    if (key.size() == 6 && key.rfind("port.", 0) == 0 && key[5] >= '1' && key[5] <= '4') {
        std::lock_guard lk{PortsMutex()};
        auto& slot = v.ports[size_t(key[5] - '1')];
        std::snprintf(slot.data(), slot.size(), "%s", value.c_str());
    } else if (key == "local_multiplayer") {
        v.local_multiplayer = i != 0;
    } else if (key == "menu_language") {
        if (value == "en") v.menu_language = MenuLanguage::English;
        else if (value == "ru") v.menu_language = MenuLanguage::Russian;
        else std::printf("Settings: unknown menu_language '%s' (expected en or ru)\n", value.c_str());
    } else if (key == "upscaler") {
        for (int u = 0; u < UpscalerCount; ++u) {
            if (value == UpscalerName(u)) {
                v.upscaler = u;
            }
        }
    } else if (key == "preset") {
        v.preset = std::clamp(i, 0, PresetCount - 1);
    } else if (key == "sharpen") {
        v.sharpen = i != 0;
    } else if (key == "sharpness") {
        v.sharpness = Clamp(f, 0.0f, 2.0f);
    } else if (key == "jitter") {
        v.jitter = i != 0;
    } else if (key == "reactive") {
        v.reactive = i != 0;
    } else if (key == "object_motion") {
        v.object_motion = i != 0;
    } else if (key == "reactive_scale") {
        v.reactive_scale = Clamp(f, 0.0f, 16.0f);
    } else if (key == "reactive_threshold") {
        v.reactive_threshold = Clamp(f, 0.0f, 1.0f);
    } else if (key == "reactive_max") {
        v.reactive_max = Clamp(f, 0.0f, 1.0f);
    } else if (key == "debug_view") {
        v.debug_view = std::clamp(i, 0, DebugViewCount - 1);
    } else if (key == "show_fps") {
        v.show_fps = i != 0;
    } else if (key == "trophy_notifications") {
        v.trophy_notifications = i != 0;
    } else if (key == "fps_unlocked") {
        v.fps_unlocked = i != 0;
    } else if (key == "nba14_render") {
        int w = 0, h = 0;
        if (std::sscanf(value.c_str(), "%dx%d", &w, &h) == 2) {
            v.nba14_render_w = w;
            v.nba14_render_h = h;
        }
    } else if (key == "nba14_fps") {
        v.nba14_fps = std::clamp(i, 0, 1000);
    } else if (key == "nba14_lod") {
        for (int l = 0; l < 3; ++l) if (value == Nba14Lods[l]) v.nba14_lod = l;
    } else if (key == "nba14_reflections") {
        for (int r = 0; r < 3; ++r) if (value == Nba14Reflections[r]) v.nba14_reflections = r;
    } else if (key == "nba14_aniso") {
        v.nba14_aniso = std::clamp(i, 0, 16);
    } else if (key == "nba14_fullscreen") {
        v.nba14_fullscreen = i != 0;
    } else if (key == "nba14_meter") {
        v.nba14_meter = std::clamp(i, 0, 5);
    } else if (key == "nba14_meter_size") {
        v.nba14_meter_size = std::clamp(i, 0, 2);
    } else if (key == "nba14_meter_place") {
        v.nba14_meter_place = std::clamp(i, 0, 2);
    } else if (key == "nba14_meter_color") {
        v.nba14_meter_color = std::clamp(i, 0, 4);
    } else if (key == "nba14_meter_effect") {
        v.nba14_meter_effect = std::clamp(i, 0, 5);
    } else if (key == "nba14_meter_words") {
        v.nba14_meter_words = std::clamp(i, 0, 2);
    } else if (key == "nba14_camera") {
        v.nba14_camera = std::clamp(i, 1, 14);
    } else if (key == "nba14_camera_own") {
        int n[7];
        if (std::sscanf(value.c_str(), "%d,%d,%d,%d,%d,%d,%d", n, n + 1, n + 2, n + 3, n + 4, n + 5, n + 6) == 7) {
            static const int low[7] = {3, 10, -180, -40, -20, 12, 0}, high[7] = {70, 120, 180, 40, 20, 60, 100};
            for (int k = 0; k < 7; ++k) v.nba14_camera_own[k] = std::clamp(n[k], low[k], high[k]);
        }
    } else if (key == "nba14_camera_zoom") {
        v.nba14_camera_zoom = std::clamp(i, 1, 10);
    } else if (key == "nba14_camera_height") {
        v.nba14_camera_height = std::clamp(i, 1, 10);
    } else if (key == "nba14_camera_flip_speed") {
        v.nba14_camera_flip_speed = std::clamp(i, 0, 2);
    } else if (key == "nba14_camera_key_zoom") {
        v.nba14_camera_key_zoom = i != 0;
    } else if (key == "nba14_green_make") {
        v.nba14_green_make = i != 0;
    } else if (key == "nba14_random_look") {
        v.nba14_random_look = i != 0;
    } else if (key == "nba14_camera_flip") {
        v.nba14_camera_flip = i != 0;
    } else if (key == "nba14_net_shape") {
        v.nba14_net_shape = std::clamp(i, 0, 3);
    } else if (key == "nba14_net_swing") {
        v.nba14_net_swing = std::clamp(i, 0, 1);
    } else if (key == "nba14_rays") {
        v.nba14_rays = std::clamp(i, 0, 2);
    } else if (key == "nba14_meter_window") {
        v.nba14_meter_window = std::clamp(i, 0, 1);
    } else if (key == "nba14_meter_free_throws") {
        v.nba14_meter_free_throws = i != 0;
    } else if (key == "nba14_meter_sound") {
        v.nba14_meter_sound = i != 0;
    } else if (key == "menu_pos") {
        float x = -1.0f, y = -1.0f;
        if (std::sscanf(value.c_str(), "%f,%f", &x, &y) == 2 && x >= 0.0f && x <= 1.0f && y >= 0.0f &&
            y <= 1.0f) {
            v.menu_x = x;
            v.menu_y = y;
        }
    } else if (key == "fsr4_auto_exposure") {
        v.fsr4_auto_exposure = i != 0;
    } else if (key == "fsr4_invert_jitter") {
        v.fsr4_invert_jitter = i != 0;
    } else if (key == "model_lod") {
        v.model_lod = std::clamp(i, -2, 2);
    } else if (key == "live_resolution") {
        v.live_resolution = value == "auto" ? -1 : std::clamp(i, 0, 1);
    } else if (key == "output_res") {
        for (int r = 0; r < OutputCount; ++r) {
            if (value == std::to_string(OutputWidths[r]) + "x" + std::to_string(OutputHeights[r])) {
                v.output_res = r;
            }
        }
    } else {
        for (int e = 0; e < EffectCount; ++e) {
            if (key == Effects[e].key) {
                v.effects[e] = i != 0;
            }
        }
        for (int g = 0; g < GamePatchCount; ++g) {
            if (key == GamePatches[g].key) {
                v.game_patches[g] = i != 0;
            }
        }
    }
}

} // namespace

std::mutex& PortsMutex() { static std::mutex m; return m; }

Values& Get() {
    static Values values;
    return values;
}

bool Nba14() {
    static const bool on = [] { const char* e = std::getenv("BB_NBA14"); return e && e[0] == '1'; }();
    return on;
}

const char* MenuText(const char* english, const char* russian) {
    return Get().menu_language == MenuLanguage::Russian ? russian : english;
}

void Order(const std::string& key, const std::string& value) {
    Set(Get(), key, value);
}

void Load() {
    auto& v = Get();
    for (int e = 0; e < EffectCount; ++e) {
        v.effects[e] = Effects[e].default_on;
    }
    // bbport: the menu's language until one is chosen in it (menu_language in bbport.ini): the
    // launcher's (BB_MENU_LANGUAGE), else the system's, as the launcher picks its own.
    {
        const char* lang = std::getenv("BB_MENU_LANGUAGE");
        if (!lang || !*lang) {
            for (const char* key : {"LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"}) {
                if (const char* value = std::getenv(key); value && *value) {
                    lang = value;
                    break;
                }
            }
        }
        v.menu_language = lang && (lang[0] == 'r' || lang[0] == 'R') && (lang[1] == 'u' || lang[1] == 'U')
                              ? MenuLanguage::Russian
                              : MenuLanguage::English;
    }
    if (FILE* file = std::fopen(Path(), "r")) {
        char line[256];
        while (std::fgets(line, sizeof(line), file)) {
            std::string text{line};
            text.erase(text.find_last_not_of(" \t\r\n") + 1);
            const auto eq = text.find('=');
            if (text.empty() || text[0] == '#' || eq == std::string::npos) {
                continue;
            }
            Set(v, text.substr(0, eq), text.substr(eq + 1));
        }
        std::fclose(file);
        std::printf("Settings: %s\n", Path());
    }
    // SacredFire: bbport's temporal upscalers and object motion vectors read the scene of the game
    // bbport was built for (its render targets, constants and vertex streams), not this one; they
    // stay off. BB_UPSCALER / BB_OBJECT_MOTION below still turn them on for experiments.
    v.upscaler = UpscalerOff;
    v.object_motion = false;
    // Environment overrides (scripts, A/B tests).
    if (const char* env = std::getenv("BB_UPSCALER")) {
        v.upscaler = UpscalerOff;
        for (int u = 0; u < UpscalerCount; ++u) {
            if (std::strcmp(env, UpscalerName(u)) == 0) v.upscaler = u;
        }
    }
    const std::pair<const char*, const char*> env_keys[] = {
        {"BB_FSR_SHARPNESS", "sharpness"},        {"BB_JITTER", "jitter"},
        {"BB_REACTIVE", "reactive"},              {"BB_REACTIVE_SCALE", "reactive_scale"},
        {"BB_REACTIVE_THRESHOLD", "reactive_threshold"}, {"BB_REACTIVE_MAX", "reactive_max"},
        {"BB_NBA14_RENDER", "nba14_render"}, {"BB_NBA14_FPS", "nba14_fps"}, {"BB_NBA14_LOD", "nba14_lod"},
        {"BB_NBA14_REFLECTIONS", "nba14_reflections"}, {"BB_ANISO", "nba14_aniso"}, {"BB_FULLSCREEN", "nba14_fullscreen"},
        {"BB_NBA14_METER", "nba14_meter"}, {"BB_NBA14_METER_WORDS", "nba14_meter_words"},
        {"BB_UPSCALE_PRESET", "preset"},            {"BB_OBJECT_MOTION", "object_motion"},
    };
    for (const auto& [env, key] : env_keys) {
        if (const char* value = std::getenv(env)) {
            Set(v, key, value);
        }
    }
    v.startup_preset = v.preset;
    v.startup_upscaler = v.upscaler;
    v.startup_object_motion = v.object_motion;
    for (int e = 0; e < EffectCount; ++e) {
        v.startup_effects[e] = v.effects[e];
    }
    for (int g = 0; g < GamePatchCount; ++g) {
        v.startup_game_patches[g] = v.game_patches[g];
    }
    v.startup_fps_unlocked = v.fps_unlocked;
    v.startup_model_lod = v.model_lod;
    v.startup_output_res = v.output_res;
    v.startup_live_resolution = v.live_resolution;
}

void ConfigureUpscalerSupport(bool fsr4, bool fsr411) {
    auto& v = Get();
    v.fsr4_supported = fsr4;
    v.fsr411_supported = fsr4 && fsr411;
    const int requested = v.upscaler;
    if ((requested == UpscalerFsr4 && !v.fsr4_supported) ||
        (requested == UpscalerFsr411 && !v.fsr411_supported)) {
        v.fsr4_problem = "GPU does not support the selected FSR 4 shaders; using FSR 3.1";
        std::printf("Upscaler: %s unsupported on this GPU; falling back to FSR 3.1 before the first frame\n",
                    UpscalerName(requested));
        v.upscaler = UpscalerFsr3;
    }
}

bool FixedRenderSession() {
    const char* size = std::getenv("BB_RENDER_RES");
    return size && size[0];
}

int RenderPreset() {
    const auto& v = Get();
    return FixedRenderSession() ? v.startup_preset :
        v.upscaler == UpscalerTaa ? NativeAA : v.preset.load();
}

bool ResolutionNeedsRestart() {
    const auto& v = Get();
    // TAA needs the live path (native guest targets): run.sh selects it on restart.
    return FixedRenderSession() &&
        (v.preset != v.startup_preset || v.output_res != v.startup_output_res ||
         (v.upscaler == UpscalerOff) != (v.startup_upscaler == UpscalerOff) ||
         (v.upscaler == UpscalerTaa) != (v.startup_upscaler == UpscalerTaa));
}

void Save() {
    const auto& v = Get();
    // The keys the menu writes, in this order; the rest of the file stays as it is: the
    // launcher's controls (key.* / pad.*) and its other keys, comments.
    std::vector<std::pair<std::string, std::string>> keys;
    const auto put = [&](const char* key, std::string value) { keys.emplace_back(key, std::move(value)); };
    const auto fixed = [](float value, int digits) {
        char text[32];
        std::snprintf(text, sizeof(text), "%.*f", digits, value);
        return std::string(text);
    };
    const auto flag = [](bool value) { return std::string(value ? "1" : "0"); };
    {
        std::lock_guard lk{PortsMutex()};
        for (int p = 0; p < ControllerPorts; ++p) {
            put(("port." + std::to_string(p + 1)).c_str(), std::string(v.ports[size_t(p)].data()));
        }
    }
    put("local_multiplayer", flag(v.local_multiplayer));
    put("menu_language", v.menu_language == MenuLanguage::Russian ? "ru" : "en");
    put("upscaler", UpscalerName(v.upscaler));
    put("preset", std::to_string(v.preset.load()));
    put("sharpen", flag(v.sharpen));
    put("sharpness", fixed(v.sharpness, 2));
    put("jitter", flag(v.jitter));
    put("reactive", flag(v.reactive));
    put("object_motion", flag(v.object_motion));
    put("reactive_scale", fixed(v.reactive_scale, 2));
    put("reactive_threshold", fixed(v.reactive_threshold, 2));
    put("reactive_max", fixed(v.reactive_max, 2));
    put("debug_view", std::to_string(v.debug_view.load()));
    put("show_fps", flag(v.show_fps));
    put("trophy_notifications", flag(v.trophy_notifications));
    put("fps_unlocked", flag(v.fps_unlocked)); // read by run.sh and the Windows launcher at start
    put("fsr4_auto_exposure", flag(v.fsr4_auto_exposure));
    put("fsr4_invert_jitter", flag(v.fsr4_invert_jitter));
    // Read by patches.py at start.
    for (int e = 0; e < EffectCount; ++e) {
        put(Effects[e].key, flag(v.effects[e]));
    }
    for (int g = 0; g < GamePatchCount; ++g) {
        put(GamePatches[g].key, flag(v.game_patches[g]));
    }
    put("model_lod", std::to_string(v.model_lod.load()));
    put("output_res", std::to_string(OutputWidths[v.output_res]) + "x" +
                          std::to_string(OutputHeights[v.output_res]));
    // Read by run.sh at start.
    put("live_resolution", v.live_resolution < 0 ? "auto" : flag(v.live_resolution != 0));
    if (Nba14()) {
        put("nba14_render", std::to_string(v.nba14_render_w) + "x" + std::to_string(v.nba14_render_h));
        put("nba14_fps", std::to_string(v.nba14_fps));
        put("nba14_lod", Nba14Lods[std::clamp(v.nba14_lod.load(), 0, 2)]);
        put("nba14_reflections", Nba14Reflections[std::clamp(v.nba14_reflections.load(), 0, 2)]);
        put("nba14_aniso", std::to_string(v.nba14_aniso));
        put("nba14_fullscreen", flag(v.nba14_fullscreen));
        put("nba14_meter", std::to_string(v.nba14_meter));
        put("nba14_meter_size", std::to_string(v.nba14_meter_size));
        put("nba14_meter_place", std::to_string(v.nba14_meter_place));
        put("nba14_meter_color", std::to_string(v.nba14_meter_color));
        put("nba14_meter_effect", std::to_string(v.nba14_meter_effect));
        put("nba14_meter_words", std::to_string(v.nba14_meter_words));
        put("nba14_camera", std::to_string(v.nba14_camera));
        std::string own;
        for (const auto& n : v.nba14_camera_own) own += (own.empty() ? "" : ",") + std::to_string(n.load());
        put("nba14_camera_own", own);
        put("nba14_camera_zoom", std::to_string(v.nba14_camera_zoom));
        put("nba14_camera_height", std::to_string(v.nba14_camera_height));
        put("nba14_camera_flip_speed", std::to_string(v.nba14_camera_flip_speed));
        put("nba14_camera_key_zoom", flag(v.nba14_camera_key_zoom));
        put("nba14_camera_flip", flag(v.nba14_camera_flip));
        put("nba14_green_make", flag(v.nba14_green_make));
        put("nba14_random_look", flag(v.nba14_random_look));
        put("nba14_net_shape", std::to_string(v.nba14_net_shape));
        put("nba14_net_swing", std::to_string(v.nba14_net_swing));
        put("nba14_rays", std::to_string(v.nba14_rays));
        put("nba14_meter_window", std::to_string(v.nba14_meter_window));
        put("nba14_meter_free_throws", flag(v.nba14_meter_free_throws));
        put("nba14_meter_sound", flag(v.nba14_meter_sound));
    }
    if (v.menu_x >= 0.0f && v.menu_y >= 0.0f) {
        put("menu_pos", fixed(v.menu_x, 4) + "," + fixed(v.menu_y, 4));
    }

    std::string out;
    bool had_lines = false;
    std::vector<bool> written(keys.size());
    if (FILE* file = std::fopen(Path(), "r")) {
        char line[512];
        while (std::fgets(line, sizeof(line), file)) {
            had_lines = true;
            std::string text{line};
            text.erase(text.find_last_not_of("\r\n") + 1);
            const auto eq = text.find('=');
            if (!text.empty() && text[0] != '#' && eq != std::string::npos) {
                std::string key = text.substr(0, eq);
                key.erase(key.find_last_not_of(" \t") + 1);
                key.erase(0, key.find_first_not_of(" \t"));
                const auto it = std::find_if(keys.begin(), keys.end(),
                                             [&](const auto& k) { return k.first == key; });
                if (it != keys.end()) {
                    out += it->first + "=" + it->second + "\n";
                    written[size_t(it - keys.begin())] = true;
                    continue;
                }
            }
            out += text + "\n";
        }
        std::fclose(file);
    }
    if (!had_lines) {
        out = "# bbport settings (in-game menu: Insert / L3+R3)\n";
    }
    for (size_t k = 0; k < keys.size(); ++k) {
        if (!written[k]) {
            out += keys[k].first + "=" + keys[k].second + "\n";
        }
    }
    // Replaced whole: a crash while writing leaves the old file.
    const std::string temporary = std::string(Path()) + ".tmp";
    FILE* file = std::fopen(temporary.c_str(), "w");
    bool ok = file && std::fwrite(out.data(), 1, out.size(), file) == out.size();
    ok = file && std::fclose(file) == 0 && ok;
    // sacredfire: std::filesystem::rename replaces an existing file on every host; the C
    // rename does on POSIX only (on Windows the menu's changes never reached the file).
    std::error_code error;
    if (ok) {
        std::filesystem::rename(temporary, Path(), error);
    }
    if (!ok || error) {
        std::printf("Settings: cannot write %s%s%s\n", Path(), error ? ": " : "", error ? error.message().c_str() : "");
        std::remove(temporary.c_str());
    }
}

float PresetScale(int preset) {
    static constexpr float scales[PresetCount] = {1.0f, 1.5f, 1.7f, 2.0f, 3.0f};
    return scales[std::clamp(preset, 0, PresetCount - 1)];
}

const char* PresetName(int preset) {
    static constexpr const char* names[PresetCount] = {"Native AA", "Quality", "Balanced",
                                                       "Performance", "Ultra Performance"};
    return names[std::clamp(preset, 0, PresetCount - 1)];
}

const char* UpscalerName(int upscaler) {
    static constexpr const char* names[UpscalerCount] = {"off", "fsr3", "fsr4", "fsr411", "taa"};
    return names[std::clamp(upscaler, 0, UpscalerCount - 1)];
}

} // namespace BbSettings
