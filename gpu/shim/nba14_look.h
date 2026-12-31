// NBA LIVE 14: lighting shaders of our own in place of the game's (share/nba14_look, bbport.ini
// nba14_look=1). The game's pipeline is always built and kept; ours is a second one beside it, so
// the two can be switched while the game runs, and a shader without a file is the game's.
//
// Files: fs_<the game's shader>_<XXH3 of its translation>.spv. A translation that changed (another
// build of the port) has another name: a shader made for other inputs is never used.
#pragma once
#include <atomic>
#include <cstdint>
#include <span>
#include <string>
#include <vector>

namespace Nba14Look {

/// BB_NBA14_LOOK, and the switch while the game runs.
extern std::atomic<bool> enabled;
/// Counts up when the files are read again (BB_NBA14_LOOK_TRIGGER, for trying shaders).
extern std::atomic<std::uint32_t> generation;
/// The numbers our shaders read (PushData::motion_param): four bytes, 0..255 each.
extern std::atomic<std::uint32_t> values;

/// Whether the feature is on at all in this run (else nothing is noted or read).
bool Available();
/// Remembers which translation a Vulkan module was made from.
void Note(void* module, std::uint64_t hash, std::span<const std::uint32_t> spv);
/// Our shader for a module of the game's (empty: none).
std::vector<std::uint32_t> Find(void* module);
/// Once a frame: the trigger file, and the players' sweat.
void Poll();
/// A player was drawn with our skin: the time on court goes on.
void OnCourt();
/// The test keys (BB_NBA14_SHOTS=<folder>; else they do nothing). F10: a picture with the game's
/// lighting and one with ours, of the same moment, then back to what was on. F9: one picture.
/// Returns whether the key was used.
bool Key(int f);
/// The presenter: where to write the frame it shows now ("": nowhere).
std::string DueShot();
/// Lines for the log: pipelines that have one of ours.
void CountPipeline(bool failed);

} // namespace Nba14Look
