// SPDX-License-Identifier: GPL-2.0-or-later
#include "nba14_look.h"
#include "nba14_meter.h"
#include "bbport_overlay.h"

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <mutex>
#include <string>
#include <utility>
#include <vector>
#include <unordered_map>

#include <SDL3/SDL.h>
#include <cstdlib>
#include <cstring>
#include "bbport_settings.h"
#include "imgui.h"
#include "imgui_internal.h" // RegisterUserTexture (the trophy icons)
#include "imgui_impl_vulkan.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"

// UFC-72 (runtime_pad.c): the gamepad a player has now.
extern "C" void runtime_pad_player_name(int user, char* out, std::size_t size);

// DejaVu Sans (Cyrillic), embedded (third_party/fonts, Bitstream Vera license).
#ifdef _WIN32
// sacredfire: COFF has no .hidden/.previous and names the read-only data section .rdata.
asm(".section .rdata,\"dr\"\n"
    ".balign 16\n"
    ".global bb_font_ttf\n"
    "bb_font_ttf:\n"
    ".incbin \"" BB_FONT_PATH "\"\n"
    ".global bb_font_ttf_end\n"
    "bb_font_ttf_end:\n"
    ".text\n");
#else
asm(".section .rodata\n"
    ".balign 16\n"
    ".hidden bb_font_ttf\n"
    ".global bb_font_ttf\n"
    "bb_font_ttf:\n"
    ".incbin \"" BB_FONT_PATH "\"\n"
    ".hidden bb_font_ttf_end\n"
    ".global bb_font_ttf_end\n"
    "bb_font_ttf_end:\n"
    ".previous\n");
#endif
extern "C" const unsigned char bb_font_ttf[];
extern "C" const unsigned char bb_font_ttf_end[];

extern "C" void runtime_restart(void); // bb-probe (probe.c)
extern "C" int bbgpu_display_hz(void);
extern "C" void bbgpu_display_size(int* w, int* h);
#ifdef _WIN32
extern "C" void nba14_set_fps(int fps); // src/nba14_settings.h
extern "C" float nba14_speed_percent, nba14_sim_hz;
extern "C" volatile unsigned nba14_cam_next;
extern "C" volatile int nba14_cam_menu[13]; // src/nba14_camera.h
// src/nba14_editor.h
extern "C" int nba14_players(void);
extern "C" const char* nba14_player_name(int i);
extern "C" const char* nba14_player_team(int i);
extern "C" float* nba14_player_shorts(int i);
extern "C" float* nba14_player_body(int i);
extern "C" int nba14_player_changed(int i);
extern "C" void nba14_player_reset(int i, int shorts, int body);
extern "C" int nba14_shorts_kind(int k, const char** name, const float** v);
extern "C" int nba14_players_save(void);
extern "C" volatile int nba14_green_make, nba14_green_tight; // src/nba14_meter.h
extern "C" volatile int nba14_random_look; // src/nba14_settings.h
#endif

namespace BbOverlay {

namespace {

std::mutex imgui_mutex; // the ImGui context: window thread (input) and present thread
bool initialized = false;
std::atomic<bool> menu_open{false};
std::atomic<bool> pad_rescan_requested{false}; // SacredFire: the menu's "Rescan controllers"
bool l3_down = false, r3_down = false;
bool dirty = false; // settings changed while open: saved on close
float base_scale = 1.0f;

// The game's text dialog (ImeDialog, the character name), typed on the keyboard: drawn while it
// is open. In fullscreen the window title that showed it is not visible (issues #17, #19).
std::mutex prompt_mutex;
std::atomic<bool> prompt_active{false};
std::string prompt_title, prompt_text;

// UFC-82: trophy toasts, one at a time for ToastSeconds each, queued by ShowTrophy (any thread).
struct TrophyToast {
    int id = -1;
    std::string name;
    std::vector<u8> rgba;
    int w = 0, h = 0;
};
constexpr float ToastSeconds = 4.0f;
constexpr int ToastIconSize = 128; // icons are scaled to this once (PS4 trophy icons: 240x240)
std::mutex toast_mutex;
std::deque<TrophyToast> toast_queue;
std::atomic<bool> toast_waiting{false}, toast_showing{false};
// Present thread (imgui_mutex): the toast on screen and the icon textures, one per trophy id,
// created once and kept (a texture is never rewritten while a frame in flight may sample it).
TrophyToast toast_current;
std::chrono::steady_clock::time_point toast_start{};
std::unordered_map<int, ImTextureData*> toast_icons;

// Present rate for the FPS counter.
std::chrono::steady_clock::time_point last_present{};
float frame_ms_avg = 0.0f;

float PixelDensity(SDL_WindowID id);
void SetOpen(bool value);

// The shot meter (nba14_meter.h).
Nba14Meter meter_now{};
bool meter_on = false;
SDL_AudioStream* meter_audio = nullptr;
void MeterSound() { // a short bright chime
    const char* none = std::getenv("BB_AUDIO");
    if (none && !std::strcmp(none, "none")) return;
    const SDL_AudioSpec spec{SDL_AUDIO_F32, 1, 48000};
    if (!meter_audio && !(meter_audio = SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, &spec, nullptr, nullptr))) return;
    static float wave[14400];
    for (int i = 0; i < 14400; ++i) {
        const float t = float(i) / 48000, e = std::exp(-t * 15) * std::min(1.0f, t * 400);
        wave[i] = 0.16f * e * (std::sin(6.2832f * 1318.5f * t) + 0.6f * std::sin(6.2832f * 1975.5f * t) + 0.3f * std::sin(6.2832f * 2637.0f * t));
    }
    SDL_ClearAudioStream(meter_audio); SDL_PutAudioStreamData(meter_audio, wave, sizeof wave); SDL_ResumeAudioStreamDevice(meter_audio);
}
/// Tests: BB_MENU_GO=<file>, read when it changes: "menu=1" opens this menu, "menu=0" closes it, other lines are settings
/// as in bbport.ini, for this run only.
bool players_open = false, players_dirty = false; int player_at = 0; ///< the player editor
std::string order_shot; ///< "shot=<file>": the whole window with what is drawn here
void MenuOrders() {
    static const char* const path = std::getenv("BB_MENU_GO");
    static unsigned poll = 0;
    if (!path || ++poll % 15) return;
    static std::string was;
    std::string now;
    if (FILE* f = std::fopen(path, "r")) {
        char line[200];
        while (std::fgets(line, sizeof line, f)) now += line;
        std::fclose(f);
    }
    if (now == was) return;
    was = now;
    for (size_t at = 0; at < now.size();) {
        const size_t end = std::min(now.find('\n', at), now.size());
        std::string line = now.substr(at, end - at);
        at = end + 1;
        while (!line.empty() && (line.back() == '\r' || line.back() == ' ')) line.pop_back();
        const size_t cut = line.find('=');
        if (cut == std::string::npos) continue;
        if (line.compare(0, cut, "next") == 0) ++nba14_cam_next;
        else if (line.compare(0, cut, "shot") == 0) order_shot = line.substr(cut + 1);
#ifdef _WIN32
        else if (line.compare(0, cut, "player") == 0) { // the editor at the first player so called
            for (int i = 0; i < nba14_players(); ++i) if (std::strstr(nba14_player_name(i), line.c_str() + cut + 1)) { player_at = i; players_open = true; break; }
        } else if (line.compare(0, cut, "shorts") == 0) { // his shorts, eight numbers
            float* s = nba14_players() > 0 ? nba14_player_shorts(player_at) : nullptr;
            if (s && std::sscanf(line.c_str() + cut + 1, "%f %f %f %f %f %f %f %f", s, s + 1, s + 2, s + 3, s + 4, s + 5, s + 6, s + 7) > 0) nba14_players_save();
        }
#endif
        else if (line.compare(0, cut, "menu") == 0) SetOpen(line[cut + 1] == '1');
        else BbSettings::Order(line.substr(0, cut), line.substr(cut + 1));
    }
}
struct CameraName { int id; const char* name; int height, distance, angle, lens, ball; };
constexpr CameraName Cameras[] = {
    {1, "2K", 16, 50, 0, 27, 70}, {2, "2K Low", 11, 44, 0, 28, 70}, {3, "2K High", 25, 54, 0, 28, 65}, {4, "2K Zoom", 14, 40, 0, 26, 75}, {14, "My camera (place it yourself)", 0, 0, 0, 0, 0},
    {5, "Broadcast", 24, 84, 90, 18, 35}, {6, "Side", 13, 58, 90, 25, 45}, {7, "Skybox", 41, 105, 90, 18, 20}, {12, "NBA Live's own", 0, 0, 0, 0, 0},
    {8, "Baseline", 12, 38, 172, 40, 40}, {9, "Player lock", 9, 19, 8, 42, 100}, {10, "Cinematic", 7, 30, 38, 30, 85}, {11, "From above", 35, 33, 90, 60, 15}, {13, "My camera file", 0, 0, 0, 0, 0}};
constexpr int CamerasOnButton = 9; ///< the button goes round the first of them, the menu has all
std::chrono::steady_clock::time_point camera_said{};
bool CameraSaid() { return std::chrono::steady_clock::now() - camera_said < std::chrono::milliseconds(1600); }
void DrawCameraName(ImVec2 screen, float scale) {
    const char* name = "";
    for (const auto& c : Cameras) if (c.id == BbSettings::Get().nba14_camera) name = c.id == 14 ? "My camera" : c.name;
    char text[64]; std::snprintf(text, sizeof text, "Camera: %s", name);
    ImFont* font = ImGui::GetFont(); const float size = 30 * scale; const ImVec2 box = font->CalcTextSizeA(size, FLT_MAX, 0, text), at((screen.x - box.x) / 2, screen.y * 0.10f), pad(size * 0.6f, size * 0.3f);
    auto* list = ImGui::GetBackgroundDrawList();
    list->AddRectFilled(ImVec2(at.x - pad.x, at.y - pad.y), ImVec2(at.x + box.x + pad.x, at.y + box.y + pad.y), IM_COL32(10, 14, 22, 205), size * 0.25f);
    list->AddText(font, size, at, IM_COL32(235, 243, 255, 255), text);
}
void TellCamera() { // the menu's camera, once a frame
    auto& s = BbSettings::Get();
    static unsigned next = nba14_cam_next;
    if (next != nba14_cam_next) {
        next = nba14_cam_next;
        int at = -1;
        for (int i = 0; i < CamerasOnButton; ++i) if (Cameras[i].id == s.nba14_camera) at = i;
        s.nba14_camera = Cameras[(at + 1) % CamerasOnButton].id;
        camera_said = std::chrono::steady_clock::now();
        if (!std::getenv("BB_MENU_GO")) BbSettings::Save();
    }
    const int now[6] = {s.nba14_camera, s.nba14_camera_zoom, s.nba14_camera_height, s.nba14_camera_key_zoom ? 1 : 0, s.nba14_camera_flip ? 1 : 0, s.nba14_camera_flip_speed};
    for (int i = 0; i < 7; ++i) nba14_cam_menu[6 + i] = s.nba14_camera_own[i];
    for (int i = 5; i >= 0; --i) nba14_cam_menu[i] = now[i];
    nba14_random_look = s.nba14_random_look ? 1 : 0;
    nba14_green_make = s.nba14_green_make ? 1 : 0;
    nba14_green_tight = s.nba14_meter_window == 1 ? 1 : 0;
}
void DrawMeter(ImVec2 screen, float scale) {
    const auto& s = BbSettings::Get();
    const Nba14MeterDraw::Look look{s.nba14_meter, s.nba14_meter_size, s.nba14_meter_place, s.nba14_meter_color, s.nba14_meter_effect, s.nba14_meter_words, s.nba14_meter_window,
                                    s.nba14_meter_free_throws, s.nba14_meter_sound};
    Nba14MeterDraw::Draw(ImGui::GetBackgroundDrawList(), screen, scale, look, meter_now);
    static int rung = 0;
    if (meter_now.phase == 2 && rung != meter_now.serial) {
        rung = meter_now.serial;
        if (look.sound && !(meter_now.free_throw && !look.free_throws) &&
            Nba14MeterDraw::Judge(meter_now, look.window == 1 && !meter_now.free_throw) == Nba14MeterDraw::Excellent) MeterSound();
    }
}

void SetOpen(bool value) {
    if (menu_open.exchange(value) == value) {
        return;
    }
    // The system cursor shows over the menu (window.cpp); ImGui learns where it is now, not at
    // the next motion: mouse motion is not passed on while the menu is closed.
    if (value) {
        if (SDL_Window* window = SDL_GetMouseFocus()) {
            float x = 0.0f, y = 0.0f;
            SDL_GetMouseState(&x, &y);
            const float density = PixelDensity(SDL_GetWindowID(window));
            ImGui::GetIO().AddMousePosEvent(x * density, y * density);
        }
    }
    if (!value && dirty) {
        dirty = false;
        BbSettings::Save();
    }
}

ImGuiKey KeyFromSdl(SDL_Keycode key) {
    switch (key) {
    case SDLK_TAB: return ImGuiKey_Tab;
    case SDLK_LEFT: return ImGuiKey_LeftArrow;
    case SDLK_RIGHT: return ImGuiKey_RightArrow;
    case SDLK_UP: return ImGuiKey_UpArrow;
    case SDLK_DOWN: return ImGuiKey_DownArrow;
    case SDLK_PAGEUP: return ImGuiKey_PageUp;
    case SDLK_PAGEDOWN: return ImGuiKey_PageDown;
    case SDLK_HOME: return ImGuiKey_Home;
    case SDLK_END: return ImGuiKey_End;
    case SDLK_DELETE: return ImGuiKey_Delete;
    case SDLK_BACKSPACE: return ImGuiKey_Backspace;
    case SDLK_SPACE: return ImGuiKey_Space;
    case SDLK_RETURN: return ImGuiKey_Enter;
    case SDLK_KP_ENTER: return ImGuiKey_KeypadEnter;
    case SDLK_ESCAPE: return ImGuiKey_Escape;
    case SDLK_LCTRL: return ImGuiKey_LeftCtrl;
    case SDLK_RCTRL: return ImGuiKey_RightCtrl;
    case SDLK_LSHIFT: return ImGuiKey_LeftShift;
    case SDLK_RSHIFT: return ImGuiKey_RightShift;
    case SDLK_LALT: return ImGuiKey_LeftAlt;
    case SDLK_RALT: return ImGuiKey_RightAlt;
    default: return ImGuiKey_None;
    }
}

ImGuiKey KeyFromGamepad(u8 button) {
    switch (button) {
    case SDL_GAMEPAD_BUTTON_SOUTH: return ImGuiKey_GamepadFaceDown;
    case SDL_GAMEPAD_BUTTON_EAST: return ImGuiKey_GamepadFaceRight;
    case SDL_GAMEPAD_BUTTON_WEST: return ImGuiKey_GamepadFaceLeft;
    case SDL_GAMEPAD_BUTTON_NORTH: return ImGuiKey_GamepadFaceUp;
    case SDL_GAMEPAD_BUTTON_DPAD_UP: return ImGuiKey_GamepadDpadUp;
    case SDL_GAMEPAD_BUTTON_DPAD_DOWN: return ImGuiKey_GamepadDpadDown;
    case SDL_GAMEPAD_BUTTON_DPAD_LEFT: return ImGuiKey_GamepadDpadLeft;
    case SDL_GAMEPAD_BUTTON_DPAD_RIGHT: return ImGuiKey_GamepadDpadRight;
    case SDL_GAMEPAD_BUTTON_LEFT_SHOULDER: return ImGuiKey_GamepadL1;
    case SDL_GAMEPAD_BUTTON_RIGHT_SHOULDER: return ImGuiKey_GamepadR1;
    case SDL_GAMEPAD_BUTTON_START: return ImGuiKey_GamepadStart;
    case SDL_GAMEPAD_BUTTON_BACK: return ImGuiKey_GamepadBack;
    default: return ImGuiKey_None;
    }
}

float PixelDensity(SDL_WindowID id) {
    SDL_Window* window = SDL_GetWindowFromID(id);
    const float density = window ? SDL_GetWindowPixelDensity(window) : 1.0f;
    return density > 0.0f ? density : 1.0f;
}

// Marks the settings dirty when a widget changed them.
template <typename T>
void Store(std::atomic<T>& target, T value, bool changed) {
    if (changed) {
        target = value;
        dirty = true;
    }
}

// BB_MENU_TRACE=1: every key event the menu feeds ImGui and every check box change (diagnostics).
bool MenuTrace() {
    static const bool on = [] { const char* e = std::getenv("BB_MENU_TRACE"); return e && e[0] == '1'; }();
    return on;
}
void Checkbox(const char* label, std::atomic<bool>& value) {
    bool v = value;
    const bool changed = ImGui::Checkbox(label, &v);
    if (changed && MenuTrace()) std::printf("Menu trace: checkbox '%s' -> %d (frame %d)\n", label, v, ImGui::GetFrameCount());
    Store(value, v, changed);
}

void Slider(const char* label, std::atomic<float>& value, float lo, float hi) {
    float v = value;
    Store(value, v, ImGui::SliderFloat(label, &v, lo, hi, "%.2f"));
}

void Hint(const char* text) {
    ImGui::SameLine();
    ImGui::TextDisabled("(?)");
    if (ImGui::BeginItemTooltip()) {
        ImGui::PushTextWrapPos(ImGui::GetFontSize() * 30.0f);
        ImGui::TextUnformatted(text);
        ImGui::PopTextWrapPos();
        ImGui::EndTooltip();
    }
}

#ifdef _WIN32
/// NBA LIVE 14's players: shorts and build, one by one. Kept in <mods>/players.txt.
void PlayerEditor() {
    const int count = nba14_players();
    if (!players_open || count <= 0) return;
    const ImGuiViewport* viewport = ImGui::GetMainViewport();
    ImGui::SetNextWindowPos(ImVec2(viewport->WorkPos.x + 690.0f * base_scale, viewport->WorkPos.y + 40.0f * base_scale), ImGuiCond_Appearing);
    ImGui::SetNextWindowSize(ImVec2(600.0f * base_scale, 0.0f), ImGuiCond_Appearing);
    if (ImGui::Begin("Edit players###nba14_players", &players_open, ImGuiWindowFlags_NoCollapse)) {
        player_at = std::clamp(player_at, 0, count - 1);
        const std::string team = nba14_player_team(player_at);
        if (ImGui::BeginCombo("Team", team.c_str())) {
            std::vector<std::pair<std::string, int>> teams;
            for (int i = 0; i < count; ++i) if (std::none_of(teams.begin(), teams.end(), [&](const auto& t) { return t.first == nba14_player_team(i); })) teams.emplace_back(nba14_player_team(i), i);
            std::sort(teams.begin(), teams.end());
            for (const auto& t : teams) if (ImGui::Selectable(t.first.c_str(), t.first == team)) player_at = t.second;
            ImGui::EndCombo();
        }
        const auto label = [](int i) { return std::string(nba14_player_name(i)) + (nba14_player_changed(i) ? "  (changed)" : ""); };
        if (ImGui::BeginCombo("Player", label(player_at).c_str())) {
            for (int i = 0; i < count; ++i) if (team == nba14_player_team(i) && ImGui::Selectable((label(i) + "##" + std::to_string(i)).c_str(), i == player_at)) player_at = i;
            ImGui::EndCombo();
        }
        const auto step = [&](int by) { for (int i = player_at + by; i >= 0 && i < count; i += by) if (team == nba14_player_team(i)) { player_at = i; return; } };
        if (ImGui::Button("Previous player")) step(-1);
        ImGui::SameLine();
        if (ImGui::Button("Next player")) step(1);

        float* s = nba14_player_shorts(player_at);
        ImGui::SeparatorText("Shorts");
        const char *kind = "His own", *name; const float* v;
        for (int k = 0; nba14_shorts_kind(k, &name, &v); ++k) if (!std::memcmp(v, s, 8 * sizeof(float))) kind = name;
        if (ImGui::BeginCombo("Kind", kind)) {
            for (int k = 0; nba14_shorts_kind(k, &name, &v); ++k) if (ImGui::Selectable(name, name == kind)) { std::memcpy(s, v, 8 * sizeof(float)); players_dirty = true; }
            ImGui::EndCombo();
        }
        const auto whole = [](const char* what, float& x, int low, int high, const char* format) { int n = int(x + 0.5f); if (ImGui::SliderInt(what, &n, low, high, format, ImGuiSliderFlags_AlwaysClamp)) { x = float(n); players_dirty = true; } };
        const auto inches = [](const char* what, float& x, float high) { if (ImGui::SliderFloat(what, &x, 0.0f, high, "%.1f in", ImGuiSliderFlags_AlwaysClamp)) { x = std::round(x * 10.0f) / 10.0f; players_dirty = true; } };
        whole("Length", s[0], 0, 100, "%d");
        Hint("0 is the middle of the thigh, 48 above the knee, 66 at the knee, 100 below it.");
        whole("Fit", s[1], 0, 100, "%d");
        Hint("0 is slim, 100 is baggy.");
        float leg = s[2];
        whole("Leg opening", leg, 0, 100, "%d");
        if (leg != s[2]) s[2] = s[3] = leg;
        whole("Flare", s[4], 0, 100, "%d");
        inches("Higher waist", s[5], 3.0f); inches("Side slit", s[6], 4.0f); inches("Rolled waistband", s[7], 3.0f);
        if (ImGui::Button("Same shorts for his team")) { for (int i = 0; i < count; ++i) if (team == nba14_player_team(i)) std::memcpy(nba14_player_shorts(i), s, 8 * sizeof(float)); players_dirty = true; }
        ImGui::SameLine();
        if (ImGui::Button("For everybody")) { for (int i = 0; i < count; ++i) if (i != player_at) std::memcpy(nba14_player_shorts(i), s, 8 * sizeof(float)); players_dirty = true; }
        ImGui::SameLine();
        if (ImGui::Button("As they were##shorts")) { nba14_player_reset(player_at, 1, 0); players_dirty = true; }

        if (float* b = nba14_player_body(player_at)) {
            ImGui::SeparatorText("Build");
            // places in bodies.txt: heavy, muscular, skinny
            static const struct { const char* name; int heavy, muscle, skinny; } parts[] = {{"Shoulders", 20, 14, 11}, {"Neck and traps", 7, 17, 22}, {"Chest", 18, 19, 9}, {"Upper arms", 13, 6, 15}, {"Forearms", 8, 23, 4}, {"Waist", 0, 21, 2}, {"Thighs", 1, 5, 3}, {"Calves", 12, 16, 10}};
            if (ImGui::BeginTable("build", 3)) {
                ImGui::TableSetupColumn("", ImGuiTableColumnFlags_WidthStretch, 0.8f); ImGui::TableSetupColumn("Thin - heavy", ImGuiTableColumnFlags_WidthStretch, 1.0f); ImGui::TableSetupColumn("Muscle", ImGuiTableColumnFlags_WidthStretch, 1.0f);
                ImGui::TableHeadersRow();
                for (const auto& p : parts) {
                    ImGui::PushID(p.name); ImGui::TableNextRow(); ImGui::TableNextColumn(); ImGui::AlignTextToFramePadding(); ImGui::TextUnformatted(p.name);
                    int size = int(std::lround((b[p.heavy] - b[p.skinny]) * 100.0f)), muscle = int(std::lround(b[p.muscle] * 100.0f));
                    ImGui::TableNextColumn(); ImGui::SetNextItemWidth(-1.0f);
                    if (ImGui::SliderInt("##size", &size, -100, 100, "%+d", ImGuiSliderFlags_AlwaysClamp)) { b[p.heavy] = std::max(size, 0) / 100.0f; b[p.skinny] = std::max(-size, 0) / 100.0f; players_dirty = true; }
                    ImGui::TableNextColumn(); ImGui::SetNextItemWidth(-1.0f);
                    if (ImGui::SliderInt("##muscle", &muscle, 0, 100, "%d", ImGuiSliderFlags_AlwaysClamp)) { b[p.muscle] = muscle / 100.0f; players_dirty = true; }
                    ImGui::PopID();
                }
                ImGui::EndTable();
            }
            if (ImGui::Button("As it was##build")) { nba14_player_reset(player_at, 0, 1); players_dirty = true; }
        }
        ImGui::Separator();
        ImGui::TextWrapped("Saved by itself. You see it the next time a game or practice loads.");
    }
    ImGui::End();
    if (players_dirty && !ImGui::IsAnyItemActive()) { players_dirty = false; if (!nba14_players_save()) std::printf("NBA 14: players.txt could not be written\n"); }
}
#endif

// NBA LIVE 14: the graphics settings (bbport.ini nba14_*; src/nba14_settings.h applies them).
void Nba14Menu() {
    auto& s = BbSettings::Get();
    static const struct Started {
        int w, h, lod, reflections, aniso;
        bool fullscreen;
    } start = [&] {
        return Started{s.nba14_render_w, s.nba14_render_h, s.nba14_lod, s.nba14_reflections, s.nba14_aniso, s.nba14_fullscreen};
    }();
    int screen_w = 0, screen_h = 0;
    bbgpu_display_size(&screen_w, &screen_h);
    const int hz = bbgpu_display_hz();
    ImGui::TextDisabled("Screen: %d x %d, %d Hz", screen_w, screen_h, hz);
#ifdef _WIN32
    if (nba14_sim_hz > 40.0f) {
        ImGui::SameLine();
        ImGui::TextDisabled("   Game speed: %.0f%% (%.0f updates/s)", nba14_speed_percent, nba14_sim_hz);
    }
#endif
    ImGui::SeparatorText("Frame rate (changes at once)");
    static const int rates[] = {0, 60, 90, 120, 144, 165, 240, 1000};
    const auto rate_name = [&](int fps, char* text, size_t size) {
        if (fps == 0) std::snprintf(text, size, "Match my screen (%d Hz)", hz);
        else if (fps >= 1000) std::snprintf(text, size, "Unlimited");
        else std::snprintf(text, size, "%d FPS", fps);
    };
    char label[64];
    rate_name(s.nba14_fps, label, sizeof label);
    if (ImGui::BeginCombo("Frame rate limit", label)) {
        for (int fps : rates) {
            rate_name(fps, label, sizeof label);
            if (ImGui::Selectable(label, fps == s.nba14_fps)) {
                Store(s.nba14_fps, fps, true);
#ifdef _WIN32
                nba14_set_fps(fps);
#endif
            }
        }
        ImGui::EndCombo();
    }
    Checkbox("Show FPS in the corner", s.show_fps);

    ImGui::SeparatorText("Picture (after a restart)");
    struct Size { int w, h; const char* name; };
    static char wide_names[2][64];
    std::vector<Size> sizes;
    if (screen_h > 0 && screen_w * 9 > screen_h * 16 * 1.02) {
        std::snprintf(wide_names[0], 64, "%d x %d  (fills your screen)", screen_w, screen_h);
        std::snprintf(wide_names[1], 64, "%d x %d  (fills your screen, sharpest)", screen_w * 3 / 2, screen_h * 3 / 2);
        sizes.push_back({screen_w * 3 / 2, screen_h * 3 / 2, wide_names[1]});
        sizes.push_back({screen_w, screen_h, wide_names[0]});
    }
    static const Size common[] = {
        {1600, 900, "1600 x 900  (the PS4's)"}, {1920, 1080, "1920 x 1080"}, {2560, 1440, "2560 x 1440"},
        {3840, 2160, "3840 x 2160  (4K)"}, {5120, 2880, "5120 x 2880  (5K)"}};
    sizes.insert(sizes.end(), std::begin(common), std::end(common));
    std::snprintf(label, sizeof label, "%d x %d", s.nba14_render_w.load(), s.nba14_render_h.load());
    const char* current = label;
    for (const auto& size : sizes) if (size.w == s.nba14_render_w && size.h == s.nba14_render_h) current = size.name;
    if (ImGui::BeginCombo("Resolution", current)) {
        for (const auto& size : sizes) {
            if (ImGui::Selectable(size.name, size.w == s.nba14_render_w && size.h == s.nba14_render_h)) {
                Store(s.nba14_render_w, size.w, true);
                Store(s.nba14_render_h, size.h, true);
            }
        }
        ImGui::EndCombo();
    }
    Hint("Above the screen's height the picture is drawn larger and scaled down: the smoothest edges, the sharpest faces and jerseys.");
    int lod = s.nba14_lod;
    if (ImGui::Combo("Draw distance / detail", &lod, "Maximum (always the best models)\0High\0The PS4's\0")) Store(s.nba14_lod, lod, true);
    static const int anisos[] = {0, 2, 4, 8, 16};
    int aniso = 4;
    for (int i = 0; i < 5; ++i) if (anisos[i] == s.nba14_aniso) aniso = i;
    if (ImGui::Combo("Anisotropic filtering", &aniso, "The PS4's\0""2x\0""4x\0""8x\0""16x\0")) Store(s.nba14_aniso, anisos[aniso], true);
    int reflections = s.nba14_reflections;
    if (ImGui::Combo("Court reflections", &reflections, "The PS4's (800 x 450)\0High (1600 x 900)\0Ultra (2560 x 1440)\0")) Store(s.nba14_reflections, reflections, true);
    Checkbox("Full screen", s.nba14_fullscreen);

    static const bool rays = [] { const char* e = std::getenv("BB_NBA14_RT"); return e && *e && *e != '0'; }();
    if (rays) {
        int light = s.nba14_rays;
        if (ImGui::Combo("Ray tracing", &light, "Off\0Natural\0Strong\0")) Store(s.nba14_rays, light, true);
        Hint("Real light on the court: shade where bodies and feet meet, light thrown up from the floor, players mirrored in the wood. Changes at once.");
    }

    static const bool cameras = std::getenv("BB_NBA14_CAMERA") || std::getenv("BB_NBA14_MODS");
    if (cameras) {
        ImGui::SeparatorText("Camera");
        const int id = s.nba14_camera; const char* name = "2K";
        for (const auto& c : Cameras) if (c.id == id) name = c.name;
        if (ImGui::BeginCombo("Camera", name)) {
            for (const auto& c : Cameras) if (ImGui::Selectable(c.name, c.id == id)) Store(s.nba14_camera, c.id, true);
            ImGui::EndCombo();
        }
        const auto slide = [](const char* label, std::atomic<int>& value, int low, int high, const char* format) { int v = value; if (ImGui::SliderInt(label, &v, low, high, format, ImGuiSliderFlags_AlwaysClamp)) Store(value, v, true); };
        const auto flips = [&] {
            Checkbox("Auto flip (always behind the team with the ball)", s.nba14_camera_flip);
            int pace = s.nba14_camera_flip_speed;
            if (s.nba14_camera_flip && ImGui::Combo("Flip speed", &pace, "Slow\0Normal\0Fast\0")) Store(s.nba14_camera_flip_speed, pace, true);
        };
        if (id == 14) {
            auto& own = s.nba14_camera_own;
            slide("Height", own[0], 3, 70, "%d feet"); slide("Distance", own[1], 10, 120, "%d feet");
            slide("Angle", own[2], -180, 180, "%d degrees"); slide("Left / right", own[3], -40, 40, "%d feet");
            slide("Tilt", own[4], -20, 20, "%d"); slide("Lens", own[5], 12, 60, "%d degrees"); slide("Follow the ball", own[6], 0, 100, "%d");
            Checkbox("Key zoom (closer when the ball is near the basket)", s.nba14_camera_key_zoom);
            flips();
            Hint("Angle: 0 is right behind the offense, 90 is from the side, 180 looks back at them. Lens: smaller makes the players bigger.");
        } else if (id < 12) {
            slide("Zoom", s.nba14_camera_zoom, 1, 10, "%d"); slide("Height", s.nba14_camera_height, 1, 10, "%d");
            Checkbox("Key zoom (closer when the ball is near the basket)", s.nba14_camera_key_zoom);
            if (id <= 4 || (id >= 8 && id <= 10)) flips();
            if (ImGui::Button("Place this one myself")) {
                for (const auto& c : Cameras) if (c.id == id) {
                    const int z = s.nba14_camera_zoom - 5, h = s.nba14_camera_height - 5;
                    const int n[7] = {int(c.height * (1 + (h > 0 ? 0.12f : 0.10f) * h) + 0.5f), int(c.distance * (1 - 0.06f * z) + 0.5f), c.angle, 0, 0, c.lens, c.ball};
                    for (int k = 0; k < 7; ++k) Store(s.nba14_camera_own[k], n[k], true);
                    Store(s.nba14_camera, 14, true);
                }
            }
        }
        Hint("Works while you play and stays as you leave it. Replays and cutscenes keep the game's own cameras.");
    }

#ifdef _WIN32
    if (nba14_players() > 0) {
        ImGui::SeparatorText("Players");
        if (ImGui::Button("Edit players (shorts and build)")) players_open = !players_open;
        Checkbox("Random look every game", s.nba14_random_look);
        ImGui::SameLine();
        ImGui::TextDisabled("(?)");
        if (ImGui::IsItemHovered()) ImGui::SetTooltip("Every game that loads, the players wear their shorts a little differently.\nPlayers you changed yourself stay the way you made them.");
    }
#endif

    const auto choose = [](const char* name, std::atomic<int>& value, const char* names) { int v = value; if (ImGui::Combo(name, &v, names)) Store(value, v, true); };
    ImGui::SeparatorText("Net");
    choose("Shape", s.nba14_net_shape, "Short\0NBA game net\0Long\0Bell\0");
    choose("Swing", s.nba14_net_swing, "The game's own\0Lively\0");

    ImGui::SeparatorText("Shot meter");
    Checkbox("Green release always goes in", s.nba14_green_make);
    choose("Meter", s.nba14_meter, "Off\0Upright\0Curved\0Level\0Round\0Arrow\0");
    if (s.nba14_meter != 0) {
        choose("Size", s.nba14_meter_size, "Small\0Medium\0Large\0");
        choose("Place", s.nba14_meter_place, "Beside the player\0Above his head\0At his feet\0");
        choose("Color", s.nba14_meter_color, "Ice blue\0White\0Gold\0Red\0Purple\0");
        choose("Green release", s.nba14_meter_effect, "No effect\0Flash\0Splash\0Flame\0Lightning\0Ring\0");
        choose("Feedback", s.nba14_meter_words, "None\0Timing\0Timing and numbers\0");
        choose("Green window", s.nba14_meter_window, "The game's own\0Tight (only the ideal moment)\0");
        Checkbox("Sound of a green release", s.nba14_meter_sound);
        Checkbox("Free throws", s.nba14_meter_free_throws);
        Hint("The meter shows the game's own timing. The tight window only changes when it turns green, not the shot.");
    }

    if (start.w != s.nba14_render_w || start.h != s.nba14_render_h || start.lod != s.nba14_lod ||
        start.reflections != s.nba14_reflections || start.aniso != s.nba14_aniso || start.fullscreen != s.nba14_fullscreen) {
        ImGui::TextColored(ImVec4(1.0f, 0.75f, 0.3f, 1.0f), "The picture settings apply after a restart");
        if (ImGui::Button("Apply and restart the game")) {
            BbSettings::Save();
            runtime_restart();
        }
        Hint("An unfinished match is lost.");
    }
}

void Menu() {
    auto& s = BbSettings::Get();
    const ImGuiViewport* viewport = ImGui::GetMainViewport();
    // Where it was moved last (bbport.ini menu_pos, a fraction of the screen), kept on screen.
    ImVec2 pos(viewport->WorkPos.x + 40.0f * base_scale, viewport->WorkPos.y + 40.0f * base_scale);
    if (s.menu_x >= 0.0f && s.menu_y >= 0.0f) {
        const float margin = 80.0f * base_scale;
        pos.x = viewport->WorkPos.x +
                std::clamp(s.menu_x * viewport->WorkSize.x, 0.0f, std::max(viewport->WorkSize.x - margin, 0.0f));
        pos.y = viewport->WorkPos.y +
                std::clamp(s.menu_y * viewport->WorkSize.y, 0.0f, std::max(viewport->WorkSize.y - margin, 0.0f));
    }
    ImGui::SetNextWindowPos(pos, ImGuiCond_Appearing);
    ImGui::SetNextWindowSize(ImVec2(620.0f * base_scale, 0.0f), ImGuiCond_Appearing);
    bool keep_open = true;
    // SacredFire: the menu title.
    if (!ImGui::Begin(
            BbSettings::Nba14() ? "NBA LIVE 27 - Graphics and camera  (F1 / Insert / L3+R3)###bbport_settings" :
            BbSettings::MenuText("SacredFire  (Insert / L3+R3)###bbport_settings",
                                 "SacredFire  (Insert / L3+R3)###bbport_settings"),
            &keep_open, ImGuiWindowFlags_NoCollapse)) {
        ImGui::End();
        return;
    }
    // Moved: remembered (saved with the settings when the menu closes).
    if (!ImGui::IsWindowAppearing() && viewport->WorkSize.x > 0.0f && viewport->WorkSize.y > 0.0f) {
        const ImVec2 at = ImGui::GetWindowPos();
        const float fx = (at.x - viewport->WorkPos.x) / viewport->WorkSize.x;
        const float fy = (at.y - viewport->WorkPos.y) / viewport->WorkSize.y;
        if (std::abs(at.x - pos.x) >= 1.0f || std::abs(at.y - pos.y) >= 1.0f) {
            s.menu_x = fx;
            s.menu_y = fy;
            dirty = true;
        }
    }
    // Always readable, even when the rest of the menu is in Russian.
    static const char* languages[] = {"English", "Русский"};
    int language = s.menu_language == BbSettings::MenuLanguage::Russian ? 1 : 0;
    if (!BbSettings::Nba14() && ImGui::Combo("Language", &language, languages, 2)) {
        s.menu_language =
            language == 1 ? BbSettings::MenuLanguage::Russian : BbSettings::MenuLanguage::English;
        BbSettings::Save();
    }
    ImGui::Text(BbSettings::MenuText("%.0f FPS  (%.1f ms)", "%.0f FPS  (%.1f мс)"),
                frame_ms_avg > 0.0f ? 1000.0f / frame_ms_avg : 0.0f, frame_ms_avg);

    // sacredfire: bbport's temporal upscalers, reactive mask and output scaling read the scene of
    // the game bbport was built for and stay off here (bbport_settings.cpp); their sections show
    // only with BB_UPSCALER_MENU=1, for experiments.
    static const bool upscaler_menu = std::getenv("BB_UPSCALER_MENU") != nullptr;
    if (upscaler_menu) {
    ImGui::SeparatorText(BbSettings::MenuText("Temporal upscaler", "Временной апскейлер"));
    const char* upscalers[] = {
        BbSettings::MenuText("Off", "Выкл"), "FSR 3.1", "FSR 4 (INT8)", "FSR 4.1.1 (INT8)",
        BbSettings::MenuText("TAA (native anti-aliasing)", "TAA (нативное сглаживание)")};
    static const char* later[] = {"DLSS", "XeSS"};
    int upscaler = s.upscaler;
    if (ImGui::BeginCombo(BbSettings::MenuText("Upscaler", "Апскейлер"), upscalers[upscaler])) {
        for (int i = 0; i < BbSettings::UpscalerCount; ++i) {
            const bool supported = i == BbSettings::UpscalerFsr4     ? s.fsr4_supported.load()
                                   : i == BbSettings::UpscalerFsr411 ? s.fsr411_supported.load()
                                                                     : true;
            ImGui::BeginDisabled(!supported);
            if (ImGui::Selectable(upscalers[i], i == upscaler)) {
                Store(s.upscaler, i, true);
            }
            ImGui::EndDisabled();
            if (!supported) {
                ImGui::SameLine();
                ImGui::TextDisabled("%s", BbSettings::MenuText("— not supported by this GPU",
                                                         "— не поддерживается видеокартой"));
            }
        }
        for (const char* name : later) {
            ImGui::BeginDisabled();
            ImGui::Selectable(name, false);
            ImGui::EndDisabled();
            ImGui::SameLine();
            ImGui::TextDisabled("%s", BbSettings::MenuText("— in development", "— в работе"));
        }
        ImGui::EndCombo();
    }
    if (const char* problem = s.fsr4_problem.load()) {
        ImGui::PushTextWrapPos();
        ImGui::TextColored(ImVec4(1.0f, 0.5f, 0.3f, 1.0f),
                           BbSettings::MenuText("FSR 4 unavailable: %s", "FSR 4 недоступен: %s"),
                           problem);
        if (!BbSettings::IsFsr4(s.upscaler))
            ImGui::TextUnformatted(BbSettings::MenuText(
                "The mode selected above is active. You can select FSR 4 again.",
                "Активен режим, выбранный выше. FSR 4 можно выбрать снова."));
        ImGui::PopTextWrapPos();
    }
    if (BbSettings::IsFsr4(s.upscaler)) {
        if (s.upscaler == BbSettings::UpscalerFsr411) {
            Hint(BbSettings::MenuText(
                "FSR 4.1.1 in INT8 mode: the model from AMD's 4.1.1 DLL, reproduced in Vulkan "
                "(output matches the DLL). One model for Native through Performance and another "
                "for Ultra Performance. Assets: tools/fsr4cap/build_assets.sh (requires the DLL "
                "and Proton).",
                "FSR 4.1.1 в режиме INT8: модель из DLL AMD 4.1.1, воспроизведённая в Vulkan "
                "(результат совпадает с DLL). Одна модель для Native..Performance и отдельная "
                "для Ultra Performance. Ассеты: tools/fsr4cap/build_assets.sh (нужны DLL и "
                "Proton)."));
        } else {
            Hint(BbSettings::MenuText(
                "FSR 4 in INT8 mode (v07 model from AMD FidelityFX SDK sources). Higher quality "
                "than FSR 3.1, but the pass is more demanding. Changing the preset rebuilds the "
                "model (a brief pause). Assets: tools/fetch_fsr4_assets.sh.",
                "FSR 4 в режиме INT8 (модель v07 из исходников AMD FidelityFX SDK). Качество выше, "
                "чем у FSR 3.1, но проход тяжелее. Смена пресета пересобирает модель (короткая "
                "пауза). Ассеты: tools/fetch_fsr4_assets.sh."));
        }
        Checkbox(BbSettings::MenuText("FSR 4: auto exposure", "FSR 4: авто-экспозиция"),
                 s.fsr4_auto_exposure);
        Checkbox(BbSettings::MenuText("FSR 4: invert jitter sign", "FSR 4: обратный знак jitter"),
                 s.fsr4_invert_jitter);
        Hint(BbSettings::MenuText(
            "For diagnosing ghosting: the FSR 4 network normalizes color by exposure and uses "
            "it to decide when to discard previous frames. Changes apply immediately, without a "
            "restart.",
            "Проверка при гостинге: сеть FSR 4 нормирует цвет по экспозиции и по ней решает, "
            "когда отбросить прошлые кадры. Меняются сразу, без перезапуска."));
    }
    const bool upscaler_on = s.upscaler != BbSettings::UpscalerOff;
    const bool taa = s.upscaler == BbSettings::UpscalerTaa;
    ImGui::BeginDisabled(!upscaler_on);
    ImGui::BeginDisabled(taa);
    int preset = taa ? BbSettings::NativeAA : s.preset.load();
    char preset_label[64];
    std::snprintf(preset_label, sizeof(preset_label), "%s (x%.1f)", BbSettings::PresetName(preset),
                  BbSettings::PresetScale(preset));
    if (ImGui::BeginCombo(BbSettings::MenuText("Preset", "Пресет"), preset_label)) {
        for (int i = 0; i < BbSettings::PresetCount; ++i) {
            char label[64];
            const float scale = BbSettings::PresetScale(i);
            const int output = s.output_res;
            std::snprintf(
                label, sizeof(label),
                BbSettings::MenuText("%s (x%.1f, render %dx%d)", "%s (x%.1f, рендер %dx%d)"),
                BbSettings::PresetName(i), scale,
                int(std::lround(BbSettings::OutputWidths[output] / scale / 2) * 2),
                int(std::lround(BbSettings::OutputHeights[output] / scale / 2) * 2));
            if (ImGui::Selectable(label, i == preset)) {
                Store(s.preset, i, true);
            }
        }
        ImGui::EndCombo();
    }
    ImGui::EndDisabled();
    if (taa) {
        ImGui::TextWrapped("%s", BbSettings::MenuText(
            "TAA anti-aliases the scene at output resolution, without an FSR model or upscaling. "
            "Your saved FSR preset is restored when you select FSR.",
            "TAA сглаживает сцену в разрешении вывода, без модели FSR и апскейлинга. "
            "Сохранённый пресет FSR восстановится при выборе FSR."));
    }
    ImGui::Text(
        BbSettings::MenuText("Active scene render: %d x %d", "Активный рендер сцены: %d x %d"),
        s.active_render_width.load(), s.active_render_height.load());
    if (BbSettings::FixedRenderSession()) {
        ImGui::Text(BbSettings::MenuText("Startup preset: %s", "Пресет при запуске: %s"),
                    BbSettings::PresetName(s.startup_preset));
        if (const char* automatic = std::getenv("BB_AUTO_RENDER_RES");
            automatic && automatic[0] == '1') {
            Hint(BbSettings::MenuText(
                "When output is not 1080p, the entire game renders at the preset resolution "
                "(startup patch): "
                "this is fastest on Steam Deck and weaker GPUs. Preset or output resolution "
                "changes "
                "require a restart. Enable Live resolution changes below to change them without "
                "restarting (post-processing then stays at 1080p, which is slower).",
                "При выводе не 1080p вся игра рисуется в разрешении пресета (патч при запуске): "
                "это быстрее всего на Steam Deck и слабых GPU. Смена пресета или разрешения "
                "вывода — после перезапуска. Пункт «Смена разрешения на лету» ниже включает "
                "смену без перезапуска (постобработка тогда остаётся в 1080p, медленнее)."));
        } else {
            Hint(BbSettings::MenuText(
                "BB_RENDER_RES fixes the scene size at startup. Remove this explicit environment "
                "variable to change resolution and presets without restarting the game.",
                "BB_RENDER_RES фиксирует размер сцены при запуске. Уберите эту явную переменную "
                "для смены разрешения и пресетов без перезапуска игры."));
        }
    } else {
        Hint(BbSettings::MenuText(
            "Native AA: FSR acts as anti-aliasing. Other presets reduce the scene render "
            "resolution "
            "relative to the output. The UI renders at output resolution. "
            "The preset applies from the next frame without restarting the game.",
            "Native AA: FSR работает как сглаживание. Остальные пресеты уменьшают разрешение "
            "отрисовки сцены относительно вывода. Интерфейс рисуется в разрешении вывода. "
            "Пресет применяется со следующего кадра без перезапуска игры."));
    }
    Checkbox(BbSettings::MenuText("Sharpening (RCAS)", "Резкость (RCAS)"), s.sharpen);
    ImGui::BeginDisabled(!s.sharpen);
    Slider(BbSettings::MenuText("Sharpness", "Сила резкости"), s.sharpness, 0.0f, 2.0f);
    Hint(BbSettings::MenuText(
        "Up to 1: the upscaler's own sharpening (RCAS). Above 1 adds another RCAS pass. "
        "Ctrl+click the slider to enter an exact value.",
        "До 1 — резкость самого апскейлера (RCAS). Выше 1 добавляется ещё один проход RCAS. "
        "Ctrl+клик по ползунку — ввести точное значение."));
    ImGui::EndDisabled();
    Checkbox(BbSettings::MenuText("Subpixel jitter", "Субпиксельный сдвиг (jitter)"), s.jitter);
    Hint(BbSettings::MenuText(
        "Each frame shifts the scene by a fraction of a pixel, letting the upscaler reconstruct "
        "more detail from multiple frames. Without it, only history-based anti-aliasing remains.",
        "Каждый кадр сцена сдвигается на долю пикселя, и апскейлер собирает из нескольких "
        "кадров больше деталей. Без него получается только сглаживание по истории."));

    ImGui::SeparatorText(BbSettings::MenuText("Reactive mask", "Маска реактивности"));
    ImGui::BeginDisabled(taa);
    Checkbox(BbSettings::MenuText("Enable mask", "Включить маску"), s.reactive);
    Hint(BbSettings::IsFsr4(s.upscaler)
             ? BbSettings::MenuText(
                   "Marks transparent effects (haze, light, water, particles). FSR 4 takes no "
                   "mask itself: its output is blended with the current frame there, so the "
                   "effects do not drag previous frames along.",
                   "Помечает прозрачные эффекты (дымку, свет, воду, частицы). FSR 4 сам маску не "
                   "принимает: там его результат смешивается с текущим кадром, и эффекты не "
                   "тянут за собой прошлые кадры.")
             : BbSettings::MenuText(
                   "Marks transparent effects (particles, haze) so the upscaler relies less on "
                   "previous frames. Reduces trails behind effects, but shimmering returns "
                   "underneath them.",
                   "Помечает прозрачные эффекты (частицы, дымку), чтобы апскейлер меньше "
                   "опирался на прошлые кадры. Меньше шлейфов за эффектами, но под ними "
                   "возвращается дрожание."));
    ImGui::BeginDisabled(!s.reactive);
    Slider(BbSettings::MenuText("Scale", "Масштаб"), s.reactive_scale, 0.0f, 4.0f);
    Slider(BbSettings::MenuText("Threshold", "Порог"), s.reactive_threshold, 0.0f, 1.0f);
    Slider(BbSettings::MenuText("Maximum", "Максимум"), s.reactive_max, 0.0f, 1.0f);
    bool show_mask = s.debug_view == BbSettings::DebugReactive;
    if (ImGui::Checkbox(BbSettings::MenuText("Show mask (debug)", "Показать маску (отладка)"),
                        &show_mask)) {
        s.debug_view = show_mask ? BbSettings::DebugReactive : BbSettings::DebugNone;
    }
    ImGui::EndDisabled();
    ImGui::EndDisabled();
    Checkbox(BbSettings::MenuText("Character motion vectors", "Векторы движения персонажей"),
             s.object_motion);
    Hint(BbSettings::MenuText(
        "Accurate vectors for animated objects: clothing and weapons break up less "
        "during movement. The static scene does not get an additional pass. "
        "Changes apply after restarting the game.",
        "Точные векторы для анимированных объектов: одежда и оружие меньше рассыпаются "
        "при движении. Статичная сцена не получает дополнительный проход. "
        "Изменение применяется после перезапуска игры."));
    bool show_motion = s.debug_view == BbSettings::DebugMotion;
    if (ImGui::Checkbox(BbSettings::MenuText("Show motion vectors (debug)",
                                             "Показать векторы движения (отладка)"),
                        &show_motion)) {
        s.debug_view = show_motion ? BbSettings::DebugMotion : BbSettings::DebugNone;
    }
    Hint(BbSettings::MenuText(
        "Red/green: horizontal/vertical motion (8 pixels = full brightness). "
        "Blue: the pixel received an accurate object vector, not just camera motion. "
        "The upscaler treats a moving object with no blue or red/green as "
        "stationary, causing trails.",
        "Красный/зелёный: движение по горизонтали/вертикали (8 пикселей = полная яркость). "
        "Синий: пиксель получил точный вектор объекта, а не только движение камеры. "
        "Движущийся предмет без синего и без красного/зелёного апскейлер считает "
        "неподвижным, отсюда шлейф."));
    ImGui::EndDisabled(); // upscaler off

    ImGui::SeparatorText(BbSettings::MenuText("Output resolution", "Разрешение вывода"));
    static const char* outputs[] = {"1280 x 720", "1920 x 1080", "2560 x 1440", "3840 x 2160"};
    int output = s.output_res;
    if (ImGui::BeginCombo(BbSettings::MenuText("Output resolution", "Разрешение вывода"),
                          outputs[output])) {
        for (int i = 0; i < BbSettings::OutputCount; ++i) {
            if (ImGui::Selectable(outputs[i], i == output)) {
                Store(s.output_res, i, true);
            }
        }
        ImGui::EndCombo();
    }
    if (BbSettings::FixedRenderSession()) {
        Hint(BbSettings::MenuText(
            "Size of the final frame and UI. The preset sets the scene size relative to "
            "the output: 4K Performance = 1920x1080. Applies after restarting the game.",
            "Размер готового кадра и интерфейса. Пресет задаёт размер сцены относительно "
            "вывода: 4K Performance = 1920x1080. Применяется после перезапуска игры."));
    } else {
        Hint(BbSettings::MenuText(
            "The final frame and UI size changes at the next frame boundary. "
            "The preset sets the scene size relative to the output: 4K Performance = 1920x1080. "
            "Changing the size resets FSR history and may cause a brief pause.",
            "Размер готового кадра и интерфейса меняется на границе следующего кадра. "
            "Пресет задаёт размер сцены относительно вывода: 4K Performance = 1920x1080. "
            "Смена размера сбрасывает историю FSR и может вызвать короткую паузу."));
    }
    const char* live_modes[] = {BbSettings::MenuText("Auto (based on GPU)", "Авто (по видеокарте)"),
                                BbSettings::MenuText("Off (faster)", "Выключена (быстрее)"),
                                BbSettings::MenuText("On", "Включена")};
    int live = s.live_resolution + 1;
    if (ImGui::BeginCombo(
            BbSettings::MenuText("Live resolution changes", "Смена разрешения на лету"),
            live_modes[live])) {
        for (int i = 0; i < 3; ++i) {
            if (ImGui::Selectable(live_modes[i], i == live)) {
                Store(s.live_resolution, i - 1, true);
            }
        }
        ImGui::EndCombo();
    }
    Hint(BbSettings::MenuText(
        "On: output resolution and preset change without restarting, but game post-processing "
        "stays at 1080p, which is noticeably slower on Steam Deck and older GPUs. "
        "Off: everything renders at the preset resolution, and changes require a restart. Auto "
        "enables this on powerful discrete GPUs. Applies after restarting the game.",
        "Включена: разрешение вывода и пресет меняются без перезапуска, но постобработка игры "
        "остаётся в 1080p — на Steam Deck и старых видеокартах это заметно медленнее. "
        "Выключена: всё рисуется в разрешении пресета, смена — через перезапуск. Авто включает "
        "её на мощных дискретных видеокартах. Применяется после перезапуска игры."));
    }
    if (BbSettings::Nba14()) {
        Nba14Menu();
    } else {
    // Game patches (patches/CrashTeamRacing.xml): bbport's own game-effect patches went with its
    // Bloodborne profile (removed 2026-10-09).
    ImGui::SeparatorText(BbSettings::MenuText("Game patches (restart required)",
                                              "Патчи игры (после перезапуска)"));
    for (int g = 0; g < BbSettings::GamePatchCount; ++g) {
        const auto& patch = BbSettings::GamePatches[g];
        Checkbox(BbSettings::MenuText(patch.label, patch.label_ru), s.game_patches[g]);
    }
    Hint(BbSettings::MenuText("From patches/CrashTeamRacing.xml (illusionyy/PS-Game-Patch), applied to the executable at start.",
                              "Из patches/CrashTeamRacing.xml (illusionyy/PS-Game-Patch), применяются к исполняемому файлу при запуске."));
    // SacredFire: the 60 FPS patch removes the game's cap altogether; the port limits it to 60
    // unless this is on.
    Checkbox(BbSettings::MenuText("Unlocked frame rate (with 60 FPS unlock)", "Без ограничения кадров (с 60 FPS)"), s.fps_unlocked);
    Hint(BbSettings::MenuText("Off: 60 FPS. On: as fast as it renders; above 60 FPS the game's physics misbehave (slopes, ledges).",
                              "Выкл: 60 FPS. Вкл: без ограничения; выше 60 FPS физика игры ведёт себя неверно (склоны, уступы)."));

    bool restart =
        s.object_motion != s.startup_object_motion || s.model_lod != s.startup_model_lod ||
        s.live_resolution != s.startup_live_resolution || BbSettings::ResolutionNeedsRestart();
    for (int e = 0; e < BbSettings::EffectCount; ++e) {
        restart |= s.effects[e] != s.startup_effects[e];
    }
    for (int g = 0; g < BbSettings::GamePatchCount; ++g) {
        restart |= s.game_patches[g] != s.startup_game_patches[g];
    }
    restart |= s.fps_unlocked != s.startup_fps_unlocked;
    if (restart) {
        ImGui::TextColored(ImVec4(1.0f, 0.75f, 0.3f, 1.0f), "%s",
                           BbSettings::MenuText("Changes apply after restarting the game",
                                                "Изменения применятся после перезапуска игры"));
        if (ImGui::Button(
                BbSettings::MenuText("Apply and restart game", "Применить и перезапустить игру"))) {
            BbSettings::Save();
            runtime_restart();
        }
    }

    }
    // SacredFire: controller ports for split screen. Each port takes one connected gamepad; the
    // runtime logs the matching user in and reads that pad for it. Port 1 is the player.
    ImGui::SeparatorText(BbSettings::MenuText("Controllers (local multiplayer)", "Контроллеры (локальная игра)"));
    {
        // UFC-72 (from PORTHEON): one player per controller (runtime_pad.c), and which pad each
        // player has now. Offline only: online the game keeps one local user.
        bool auto_players = s.local_multiplayer.load();
        if (ImGui::Checkbox(BbSettings::MenuText("One player per controller", "Один игрок на контроллер"),
                            &auto_players)) {
            s.local_multiplayer = auto_players;
            BbSettings::Save();
        }
        Hint(BbSettings::MenuText(
            "Every gamepad beyond Player 1's is Player 2, 3 and 4, in the order they were connected "
            "(two identical pads and Parsec's pads too). Off: only the ports bound below, and any "
            "other pad drives Player 1. Offline only: online, Player 1 alone.",
            "Каждый геймпад после первого становится игроком 2, 3 и 4 в порядке подключения. "
            "Выключено: только назначенные ниже порты, остальные геймпады управляют игроком 1. "
            "Только офлайн: в сети играет один игрок."));
        for (int player = 1; player <= BbSettings::ControllerPorts; ++player) {
            char name[128];
            runtime_pad_player_name(player, name, sizeof name);
            ImGui::TextDisabled("%s %d: %s", BbSettings::MenuText("Player", "Игрок"), player,
                                name[0] ? name : BbSettings::MenuText("(none)", "(нет)"));
        }
        int count = 0;
        SDL_JoystickID* ids = SDL_GetGamepads(&count);
        std::vector<std::pair<std::string, std::string>> pads; // guid, label
        for (int i = 0; ids && i < count; ++i) {
            char guid[33];
            SDL_GUIDToString(SDL_GetGamepadGUIDForID(ids[i]), guid, sizeof guid);
            const char* name = SDL_GetGamepadNameForID(ids[i]);
            pads.emplace_back(guid, std::string(name ? name : "gamepad") + "  [" + std::string(guid).substr(0, 8) + "]");
        }
        SDL_free(ids);
        bool changed = false;
        for (int p = 0; p < BbSettings::ControllerPorts; ++p) {
            std::string current;
            {
                std::lock_guard lk{BbSettings::PortsMutex()};
                current = s.ports[size_t(p)].data();
            }
            std::string label = current.empty() ? (p == 0 ? BbSettings::MenuText("(first / last used)", "(первый / последний использованный)") : BbSettings::MenuText("(none)", "(нет)")) : current;
            for (const auto& [guid, text] : pads) {
                if (guid == current) label = text;
            }
            char title[32];
            std::snprintf(title, sizeof title, "%s %d", BbSettings::MenuText("Port", "Порт"), p + 1);
            if (ImGui::BeginCombo(title, label.c_str())) {
                if (ImGui::Selectable(p == 0 ? BbSettings::MenuText("(first / last used)", "(первый / последний использованный)") : BbSettings::MenuText("(none)", "(нет)"), current.empty())) {
                    std::lock_guard lk{BbSettings::PortsMutex()};
                    s.ports[size_t(p)][0] = 0;
                    changed = true;
                }
                for (const auto& [guid, text] : pads) {
                    if (ImGui::Selectable(text.c_str(), guid == current)) {
                        std::lock_guard lk{BbSettings::PortsMutex()};
                        std::snprintf(s.ports[size_t(p)].data(), s.ports[size_t(p)].size(), "%s", guid.c_str());
                        changed = true;
                    }
                }
                ImGui::EndCombo();
            }
        }
        if (changed) {
            BbSettings::Save();
        }
        ImGui::TextDisabled("%s", BbSettings::MenuText("Ports 2-4 log in as Player 2-4 while their gamepad is connected",
                                                 "Порты 2-4 входят как Player 2-4, пока подключён их геймпад"));
    }

    ImGui::SeparatorText(BbSettings::MenuText("Other", "Прочее"));
    if (!BbSettings::Nba14()) Checkbox(BbSettings::MenuText("FPS counter in corner", "Счётчик FPS в углу"), s.show_fps);
    Checkbox(BbSettings::MenuText("Trophy notifications", "Уведомления о трофеях"), s.trophy_notifications);
    Hint(BbSettings::MenuText("Unlocked trophies are saved to trophies.json either way.",
                              "Полученные трофеи сохраняются в trophies.json в любом случае."));
    // SacredFire: the Steam Deck sometimes shows a controller connected after launch only to a
    // fresh enumeration; the runtime restarts SDL's gamepad subsystem on the next input sample.
    if (ImGui::Button(BbSettings::MenuText("Rescan controllers", "Переопознать контроллеры"))) {
        pad_rescan_requested.store(true, std::memory_order_relaxed);
    }
    Hint(BbSettings::MenuText("For a controller connected after the game started and not seen by it.",
                              "Для контроллера, подключённого после запуска игры и не замеченного ею."));

    ImGui::Spacing();
    if (ImGui::Button(BbSettings::MenuText("Close", "Закрыть"))) {
        keep_open = false;
    }
    // bbport 0.51 (issues 74, 116): leaving the game from the pad (this menu opens with L3+R3). A
    // second press confirms; the window thread then closes like the window's own close button.
    static bool quit_armed;
    ImGui::SameLine();
    if (ImGui::Button(quit_armed ? BbSettings::MenuText("Press again to quit", "Нажмите ещё раз для выхода")
                                 : BbSettings::MenuText("Quit game", "Выйти из игры"))) {
        if (quit_armed) {
            SDL_Event quit{};
            quit.type = SDL_EVENT_QUIT;
            SDL_PushEvent(&quit);
        }
        quit_armed = !quit_armed;
    }
    if (quit_armed && !ImGui::IsItemFocused() && !ImGui::IsItemHovered()) {
        quit_armed = false;
    }
    ImGui::SameLine();
    ImGui::TextDisabled("%s", BbSettings::MenuText("Settings are saved to bbport.ini",
                                             "Настройки сохраняются в bbport.ini"));
    ImGui::End();
    if (!keep_open) {
        SetOpen(false);
    }
}

void FpsCounter() {
    const ImGuiViewport* viewport = ImGui::GetMainViewport();
    const float pad = 12.0f * base_scale;
    ImGui::SetNextWindowPos(
        // ufc3: top-left corner
        ImVec2(viewport->WorkPos.x + pad, viewport->WorkPos.y + pad),
        ImGuiCond_Always, ImVec2(0.0f, 0.0f));
    ImGui::SetNextWindowBgAlpha(0.5f);
    ImGui::Begin("##fps", nullptr,
                 ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_AlwaysAutoResize |
                     ImGuiWindowFlags_NoInputs | ImGuiWindowFlags_NoNav |
                     ImGuiWindowFlags_NoFocusOnAppearing);
    const auto& s = BbSettings::Get();
    ImGui::Text(BbSettings::MenuText("%.0f FPS  %.1f ms  %s", "%.0f FPS  %.1f мс  %s"),
                frame_ms_avg > 0.0f ? 1000.0f / frame_ms_avg : 0.0f, frame_ms_avg,
                s.upscaler == BbSettings::UpscalerFsr3     ? "FSR 3.1"
                : s.upscaler == BbSettings::UpscalerFsr4   ? "FSR 4"
                : s.upscaler == BbSettings::UpscalerFsr411 ? "FSR 4.1.1"
                : s.upscaler == BbSettings::UpscalerTaa    ? "TAA"
                                                           : "");
    ImGui::End();
}

void TextPrompt() {
    std::string title, text;
    {
        std::scoped_lock lock{prompt_mutex};
        title = prompt_title;
        text = prompt_text;
    }
    const ImGuiViewport* viewport = ImGui::GetMainViewport();
    ImGui::SetNextWindowPos(ImVec2(viewport->WorkPos.x + viewport->WorkSize.x * 0.5f,
                                   viewport->WorkPos.y + viewport->WorkSize.y * 0.5f),
                            ImGuiCond_Always, ImVec2(0.5f, 0.5f));
    ImGui::SetNextWindowBgAlpha(0.9f);
    ImGui::Begin("##textprompt", nullptr,
                 ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_AlwaysAutoResize |
                     ImGuiWindowFlags_NoInputs | ImGuiWindowFlags_NoNav |
                     ImGuiWindowFlags_NoFocusOnAppearing);
    ImGui::TextUnformatted(title.c_str());
    ImGui::Separator();
    ImGui::Text("%s_", text.c_str());
    ImGui::Separator();
    ImGui::TextUnformatted("Keyboard: type, Backspace = delete, Enter = OK, Esc = cancel");
    ImGui::End();
}

ImTextureData* ToastIcon(const TrophyToast& toast) {
    if (toast.rgba.empty() || toast.w <= 0 || toast.h <= 0) {
        return nullptr;
    }
    if (const auto it = toast_icons.find(toast.id); it != toast_icons.end()) {
        return it->second;
    }
    auto* tex = IM_NEW(ImTextureData)();
    tex->Create(ImTextureFormat_RGBA32, ToastIconSize, ToastIconSize);
    u8* dst = static_cast<u8*>(tex->GetPixels());
    // Box filter: each output pixel averages the source pixels it covers.
    for (int y = 0; y < ToastIconSize; ++y) {
        const int y0 = y * toast.h / ToastIconSize, y1 = std::max(y0 + 1, (y + 1) * toast.h / ToastIconSize);
        for (int x = 0; x < ToastIconSize; ++x) {
            const int x0 = x * toast.w / ToastIconSize, x1 = std::max(x0 + 1, (x + 1) * toast.w / ToastIconSize);
            u32 sum[4] = {};
            for (int sy = y0; sy < y1; ++sy) {
                for (int sx = x0; sx < x1; ++sx) {
                    const u8* src = &toast.rgba[(size_t(sy) * toast.w + sx) * 4];
                    for (int c = 0; c < 4; ++c) sum[c] += src[c];
                }
            }
            const u32 count = u32((y1 - y0) * (x1 - x0));
            for (int c = 0; c < 4; ++c) dst[(size_t(y) * ToastIconSize + x) * 4 + c] = u8(sum[c] / count);
        }
    }
    tex->UseColors = true;
    ImGui::RegisterUserTexture(tex);
    toast_icons.emplace(toast.id, tex);
    return tex;
}

// The next queued toast once the current one has been shown for ToastSeconds.
void NextToast(std::chrono::steady_clock::time_point now) {
    if (toast_showing && std::chrono::duration<float>(now - toast_start).count() < ToastSeconds) {
        return;
    }
    std::scoped_lock lock{toast_mutex};
    toast_showing = !toast_queue.empty();
    if (toast_showing) {
        toast_current = std::move(toast_queue.front());
        toast_queue.pop_front();
        toast_start = now;
        ToastIcon(toast_current); // registered before the frame that draws it
    }
    toast_waiting = !toast_queue.empty();
}

void Toast(std::chrono::steady_clock::time_point now) {
    const float t = std::chrono::duration<float>(now - toast_start).count();
    // Fades in and out over a quarter second.
    const float alpha = std::clamp(std::min(t, ToastSeconds - t) / 0.25f, 0.0f, 1.0f);
    ImTextureData* icon = ToastIcon(toast_current);
    const ImGuiViewport* viewport = ImGui::GetMainViewport();
    const float pad = 24.0f * base_scale;
    ImGui::SetNextWindowPos(ImVec2(viewport->WorkPos.x + viewport->WorkSize.x - pad, viewport->WorkPos.y + pad),
                            ImGuiCond_Always, ImVec2(1.0f, 0.0f));
    ImGui::SetNextWindowBgAlpha(0.85f * alpha);
    ImGui::PushStyleVar(ImGuiStyleVar_Alpha, alpha);
    ImGui::Begin("##trophy", nullptr,
                 ImGuiWindowFlags_NoDecoration | ImGuiWindowFlags_AlwaysAutoResize |
                     ImGuiWindowFlags_NoInputs | ImGuiWindowFlags_NoNav |
                     ImGuiWindowFlags_NoFocusOnAppearing);
    if (icon) {
        const float side = 64.0f * base_scale;
        // GetTexRef, not ImTextureRef(icon): that one is the legacy void* constructor, which took the
        // ImTextureData pointer for a VkDescriptorSet and crashed the driver (UFC-86).
        ImGui::Image(icon->GetTexRef(), ImVec2(side, side));
        ImGui::SameLine();
    }
    ImGui::BeginGroup();
    ImGui::Text(BbSettings::MenuText("Trophy unlocked: #%d", "Трофей получен: #%d"), toast_current.id);
    if (!toast_current.name.empty()) {
        ImGui::TextUnformatted(toast_current.name.c_str());
    }
    ImGui::EndGroup();
    ImGui::End();
    ImGui::PopStyleVar();
}

} // namespace

void ShowTrophy(int id, std::string name, std::vector<u8> rgba, int w, int h) {
    if (!BbSettings::Get().trophy_notifications) {
        return;
    }
    std::scoped_lock lock{toast_mutex};
    if (toast_queue.size() >= 16) {
        return; // a burst (a save unlocking many at once): the rest stay in the log
    }
    toast_queue.push_back({id, std::move(name), std::move(rgba), w, h});
    toast_waiting = true;
}

void SetTextPrompt(bool active, const std::string& prompt, const std::string& text) {
    {
        std::scoped_lock lock{prompt_mutex};
        prompt_title = prompt;
        prompt_text = text;
    }
    prompt_active = active;
}

void Init(const Vulkan::Instance& instance, vk::Format format, u32 image_count) {
    std::scoped_lock lock{imgui_mutex};
    if (initialized) {
        return;
    }
    IMGUI_CHECKVERSION();
    ImGui::CreateContext();
    ImGuiIO& io = ImGui::GetIO();
    io.IniFilename = nullptr; // window positions are not kept
    io.ConfigFlags |= ImGuiConfigFlags_NavEnableKeyboard | ImGuiConfigFlags_NavEnableGamepad;
    io.BackendFlags |= ImGuiBackendFlags_HasGamepad;
    io.BackendPlatformName = "bbport";

    ImGui::StyleColorsDark();
    ImGuiStyle& style = ImGui::GetStyle();
    style.WindowRounding = 6.0f;
    style.FrameRounding = 4.0f;
    style.GrabRounding = 4.0f;
    style.Colors[ImGuiCol_WindowBg].w = 0.92f;

    ImFontConfig font_config;
    font_config.FontDataOwnedByAtlas = false;
    io.Fonts->AddFontFromMemoryTTF(const_cast<unsigned char*>(bb_font_ttf),
                                   int(bb_font_ttf_end - bb_font_ttf), 18.0f, &font_config);

    const vk::Instance vk_instance = instance.GetInstance();
    ImGui_ImplVulkan_LoadFunctions(
        instance.ApiVersion(),
        [](const char* name, void* user) {
            return VULKAN_HPP_DEFAULT_DISPATCHER.vkGetInstanceProcAddr(
                *static_cast<const vk::Instance*>(user), name);
        },
        const_cast<vk::Instance*>(&vk_instance));

    const VkFormat color_format = static_cast<VkFormat>(format);
    ImGui_ImplVulkan_InitInfo info{};
    info.ApiVersion = instance.ApiVersion();
    info.Instance = vk_instance;
    info.PhysicalDevice = instance.GetPhysicalDevice();
    info.Device = instance.GetDevice();
    info.QueueFamily = instance.GetGraphicsQueueFamilyIndex();
    info.Queue = instance.GetGraphicsQueue();
    info.DescriptorPoolSize = 16 + 128; // UFC-82: + one icon per trophy (ORBIS_NP_TROPHY_NUM_MAX)
    info.MinImageCount = std::max(image_count, 2u);
    info.ImageCount = std::max(image_count, 2u);
    info.UseDynamicRendering = true;
    info.PipelineInfoMain.PipelineRenderingCreateInfo = {
        .sType = VK_STRUCTURE_TYPE_PIPELINE_RENDERING_CREATE_INFO_KHR,
        .colorAttachmentCount = 1,
        .pColorAttachmentFormats = &color_format,
    };
    if (!ImGui_ImplVulkan_Init(&info)) {
        std::printf("Overlay: ImGui Vulkan backend init failed\n");
        ImGui::DestroyContext();
        return;
    }
    initialized = true;
    std::printf("Overlay: menu ready (Insert or L3+R3)\n");

    // UFC-86: BB_TROPHY_TEST=1 queues two toasts with icons back to back at startup, to check the
    // toast path without unlocking anything (trophies.json is not touched).
    if (const char* test = std::getenv("BB_TROPHY_TEST"); test && *test && *test != '0') {
        for (const int id : {1000, 1001}) {
            constexpr int side = 240;
            std::vector<u8> rgba(size_t(side) * side * 4);
            for (int y = 0; y < side; ++y) {
                for (int x = 0; x < side; ++x) {
                    u8* p = &rgba[(size_t(y) * side + x) * 4];
                    p[0] = u8(id == 1000 ? x : 255 - x);
                    p[1] = u8(y);
                    p[2] = u8(id == 1000 ? 255 - y : x);
                    p[3] = 255;
                }
            }
            ShowTrophy(id, "BB_TROPHY_TEST", std::move(rgba), side, side);
        }
        std::printf("Overlay: BB_TROPHY_TEST: two trophy toasts queued\n");
    }
}

void UpdateTextInput(SDL_Window* window) {
    bool want = false;
    {
        std::scoped_lock lock{imgui_mutex};
        want = initialized && menu_open && ImGui::GetIO().WantTextInput;
    }
    if (want != SDL_TextInputActive(window)) {
        if (want) {
            SDL_StartTextInput(window);
        } else {
            SDL_StopTextInput(window);
        }
    }
}

bool HandleEvent(const SDL_Event& event) {
    std::scoped_lock lock{imgui_mutex};
    if (!initialized) {
        return false;
    }
    ImGuiIO& io = ImGui::GetIO();
    const bool is_open = menu_open;
    switch (event.type) {
    case SDL_EVENT_KEY_DOWN:
    case SDL_EVENT_KEY_UP: {
        const bool down = event.type == SDL_EVENT_KEY_DOWN;
        if (down && !event.key.repeat &&
            (event.key.key == SDLK_INSERT || (event.key.key == SDLK_F1 && BbSettings::Nba14()) ||
             (is_open && event.key.key == SDLK_ESCAPE))) {
            SetOpen(event.key.key != SDLK_ESCAPE ? !is_open : false);
            return true;
        }
        if (down && !event.key.repeat && (event.key.key == SDLK_F9 || event.key.key == SDLK_F10) &&
            Nba14Look::Key(event.key.key == SDLK_F9 ? 9 : 10)) {
            return true;
        }
        if (!is_open) {
            return false;
        }
        io.AddKeyEvent(ImGuiMod_Ctrl, (event.key.mod & SDL_KMOD_CTRL) != 0);
        io.AddKeyEvent(ImGuiMod_Shift, (event.key.mod & SDL_KMOD_SHIFT) != 0);
        io.AddKeyEvent(ImGuiMod_Alt, (event.key.mod & SDL_KMOD_ALT) != 0);
        if (const ImGuiKey key = KeyFromSdl(event.key.key); key != ImGuiKey_None) {
            if (MenuTrace()) std::printf("Menu trace: key %d %s repeat=%d (frame %d)\n", int(key), down ? "down" : "up", int(event.key.repeat), ImGui::GetFrameCount());
            io.AddKeyEvent(key, down);
        }
        return true;
    }
    case SDL_EVENT_GAMEPAD_BUTTON_DOWN:
    case SDL_EVENT_GAMEPAD_BUTTON_UP: {
        const bool down = event.type == SDL_EVENT_GAMEPAD_BUTTON_DOWN;
        const u8 button = event.gbutton.button;
        if (button == SDL_GAMEPAD_BUTTON_LEFT_STICK) {
            l3_down = down;
        } else if (button == SDL_GAMEPAD_BUTTON_RIGHT_STICK) {
            r3_down = down;
        }
        if (down && !is_open && button == SDL_GAMEPAD_BUTTON_BACK && BbSettings::Nba14()) {
            ++nba14_cam_next; // Share / Create / View: the next camera
            return true;
        }
        if (down && l3_down && r3_down) {
            SetOpen(!is_open);
            return true;
        }
        if (!is_open) {
            return false;
        }
        if (const ImGuiKey key = KeyFromGamepad(button); key != ImGuiKey_None) {
            if (MenuTrace()) std::printf("Menu trace: gamepad %u button %u %s (frame %d)\n", unsigned(event.gbutton.which), unsigned(button), down ? "down" : "up", ImGui::GetFrameCount());
            io.AddKeyEvent(key, down);
        }
        return true;
    }
    case SDL_EVENT_TEXT_INPUT: {
        // Typed characters (Ctrl+click on a slider, a text field): key events alone erase but
        // do not type. SDL sends them while text input is on (UpdateTextInput).
        if (!is_open) {
            return false;
        }
        io.AddInputCharactersUTF8(event.text.text);
        return true;
    }
    case SDL_EVENT_MOUSE_MOTION: {
        if (!is_open) {
            return false;
        }
        const float density = PixelDensity(event.motion.windowID);
        io.AddMousePosEvent(event.motion.x * density, event.motion.y * density);
        return true;
    }
    case SDL_EVENT_MOUSE_BUTTON_DOWN:
    case SDL_EVENT_MOUSE_BUTTON_UP: {
        if (!is_open) {
            return false;
        }
        const int button = event.button.button == SDL_BUTTON_LEFT    ? 0
                           : event.button.button == SDL_BUTTON_RIGHT  ? 1
                           : event.button.button == SDL_BUTTON_MIDDLE ? 2
                                                                      : -1;
        if (button >= 0) {
            io.AddMouseButtonEvent(button, event.type == SDL_EVENT_MOUSE_BUTTON_DOWN);
        }
        return true;
    }
    case SDL_EVENT_MOUSE_WHEEL:
        if (!is_open) {
            return false;
        }
        io.AddMouseWheelEvent(event.wheel.x, event.wheel.y);
        return true;
    default:
        return false;
    }
}

bool Visible() {
#ifdef _WIN32
    if (BbSettings::Nba14() && initialized) MenuOrders();
    if (BbSettings::Nba14()) TellCamera();
    meter_on = initialized && BbSettings::Nba14() && BbSettings::Get().nba14_meter != 0 && nba14_meter(&meter_now) != 0;
#endif
    return initialized && (meter_on || CameraSaid() || !order_shot.empty() || menu_open || prompt_active || BbSettings::Get().show_fps || toast_waiting || toast_showing);
}

bool MenuOpen() {
    return menu_open;
}

bool TakePadRescan() {
    return pad_rescan_requested.exchange(false, std::memory_order_relaxed);
}

bool CapturesInput() {
    // The text dialog too: keys typed into it (Backspace is the touchpad) stay out of the game.
    return menu_open || prompt_active;
}

void Render(vk::CommandBuffer cmdbuf, vk::ImageView view, vk::Extent2D extent) {
    // Present interval for the FPS readout (measured also while nothing is drawn).
    const auto now = std::chrono::steady_clock::now();
    const float ms = std::chrono::duration<float, std::milli>(now - last_present).count();
    last_present = now;
    if (ms > 0.0f && ms < 1000.0f) {
        frame_ms_avg = frame_ms_avg == 0.0f ? ms : frame_ms_avg * 0.95f + ms * 0.05f;
    }
    if (!Visible()) {
        return;
    }
    std::scoped_lock lock{imgui_mutex};
    ImGuiIO& io = ImGui::GetIO();
    io.DisplaySize = ImVec2(float(extent.width), float(extent.height));
    io.DeltaTime = ms > 0.0f && ms < 1000.0f ? ms / 1000.0f : 1.0f / 60.0f;
    // UI scale follows the display height (1080p = 1).
    const float scale = std::max(float(extent.height) / 1080.0f, 0.75f);
    if (std::abs(scale - base_scale) > 0.01f) {
        ImGuiStyle& style = ImGui::GetStyle();
        style.ScaleAllSizes(scale / base_scale);
        style.FontScaleMain = scale;
        base_scale = scale;
    }

    NextToast(now);
    ImGui_ImplVulkan_NewFrame();
    ImGui::NewFrame();
    if (menu_open) {
        Menu();
#ifdef _WIN32
        if (BbSettings::Nba14()) PlayerEditor();
#endif
    }
    if (BbSettings::Get().show_fps && !menu_open) {
        FpsCounter();
    }
    if (prompt_active && !menu_open) {
        TextPrompt();
    }
    if (toast_showing) {
        Toast(now);
    }
    if (meter_on) DrawMeter(io.DisplaySize, scale);
    if (CameraSaid()) DrawCameraName(io.DisplaySize, scale);
    ImGui::Render();

    const vk::RenderingAttachmentInfo attachment{
        .imageView = view,
        .imageLayout = vk::ImageLayout::eColorAttachmentOptimal,
        .loadOp = vk::AttachmentLoadOp::eLoad,
        .storeOp = vk::AttachmentStoreOp::eStore,
    };
    cmdbuf.beginRendering(vk::RenderingInfo{
        .renderArea = {{0, 0}, extent},
        .layerCount = 1,
        .colorAttachmentCount = 1,
        .pColorAttachments = &attachment,
    });
    {
        // Font atlas uploads submit to the graphics queue themselves.
        std::scoped_lock submit_lock{Vulkan::Scheduler::submit_mutex};
        ImGui_ImplVulkan_RenderDrawData(ImGui::GetDrawData(), cmdbuf);
    }
    cmdbuf.endRendering();
}

std::string DueShot(u32 width, u32 height, u32& x, u32& y, u32& w, u32& h) {
    if (!order_shot.empty()) { x = y = 0; w = width; h = height; return std::exchange(order_shot, {}); }
    static const char* folder = std::getenv("BB_METER_SHOTS");
    static int serial = -1, step = 0, count = 0;
    if (!folder || !meter_on || count > 60) return {};
    if (serial != meter_now.serial) serial = meter_now.serial, step = 0;
    const bool due = (step == 0 && meter_now.phase == 1 && meter_now.held > 0.6f * meter_now.ideal) || (step <= 1 && meter_now.phase == 2 && meter_now.ago > 0.10f) || (step == 2 && meter_now.phase == 2 && meter_now.ago > 0.30f);
    if (!due) return {};
    step = meter_now.phase == 1 ? 1 : step < 2 ? 2 : 3;
    w = std::min(width, 1000u); h = std::min(height, 900u);
    x = u32(std::clamp(meter_now.head[0] * float(width) - float(w) * 0.5f, 0.0f, float(width - w))); y = u32(std::clamp(meter_now.head[1] * float(height) - float(h) * 0.45f, 0.0f, float(height - h)));
    ++count;
    std::printf("NBA 14 meter picture %d_%d: type %d free throw %d phase %d held %.1f ideal %.1f timing %.3f window %.1f to %.1f end %.1f best %.2f feet %.1f defence %.2f chance %.2f head %.3f %.3f foot %.3f %.3f\n", serial, step, meter_now.type, meter_now.free_throw, meter_now.phase, double(meter_now.held), double(meter_now.ideal), double(meter_now.timing),
                double(meter_now.from), double(meter_now.to), double(meter_now.end), double(meter_now.best), double(meter_now.feet), double(meter_now.defence), double(meter_now.chance), double(meter_now.head[0]), double(meter_now.head[1]), double(meter_now.foot[0]), double(meter_now.foot[1]));
    return std::string(folder) + "/meter_" + std::to_string(serial) + "_" + std::to_string(step) + ".bmp";
}

} // namespace BbOverlay
