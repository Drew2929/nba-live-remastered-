# Movement of LIVE 14 / 18 / 19

- `vbr.py` reads a VbrAnimationAsset (8-picture blocks, cosine transform; every block after its 3 quality bytes is stored back to front). `enc.py` writes one for LIVE 14. The second number of GD.STRM is the room for the biggest record (big + big/9 + 142): too small = heap damage.
- Bones and channel numbers are the same in 14 and 18; only fingers (14: FingerPoser values, learned in `learn.py`), hand in hip space and ball distances (|ball - (.42,.08,+-.37)|) must be worked out (`move.py`).
- 1830 of 2595 clips with the same job are the same take in both games, 423 are new in 18 (`cmpc.py`).
- `catch.py`: Early exit of the catching clips moved to the touch of the ball + 2/60 s: catch to shot 0.76 -> 0.27 s in matches.
- Dribbling: 14's clips start and end at the bounce, 18's with the ball in the hand. `drb3.py` (End exit moved into the hold, DestinationPhase set): 1.30 -> 1.02 s on paper, but turning round measured the same in game (1.04 / 1.07 s). NOT used.
- `<mods>/anim` or BB_NBA14_MOVES=<dir>: files that come before the archives' data/common/anim.
- Tests: BB_TIME_SLOW_GO=<file> (6: six times slower, -4: four times faster), BB_NBA14_BALLLOG=1 (who has the ball), BB_GPU_SAMPLE=<file>.
- Batch 1 (`gate.py`, `batch.py`, `more.py`): 190 fitting clips into common_clip.cba (tags untouched) + 7 jump shots; in TEST 11 `moves`. Still out: 315 pairs of another length, 174 that go elsewhere (screens are mirrored?), 21 dribbles out of step; Bosh, Garnett, Marion, Lin start in the air.
- Turnovers without a shot (`to.py` on the PC): 6 in 16.0 min with quick catches, 4 in 12.4 min without.
- Next: a hand-phase dribble set; new stars' shots (Harden, Klay, Kawhi, Giannis, Towns, Booker, Tatum ...) need a free bank and the roster's shot id; exits for passes; then the picture rate (CPU: GPU command thread, 340 submits a picture, 12 ms).

## 30 Dec, afternoon
- **Signature slots decoded** (`keys14.py`): the roster's `signature_moves` (1-164) names a slot; key = FNV-1 of a text ending in the number, table in common.cba (AssetMapAsset -> BBallPlayerSignatureMovesAsset): bank file of the shots, free throws, dribble moves. Slot 75 (Harden), 30, 86, 89, 112 name bank files that LIVE 14 never had; 91, 92, 93, 95, 97 name the common shot. A bank file with that name in the movement folder is used.
- **LIVE 18 jump shots of the late kind** are two halves: "TimeWarped" (first ~25 pictures are 2-6 real ones, stretched) and "DynamicLanding" (starts where the ball leaves). `compose.py` makes one clip: LIVE 14's gather, the rise at its real speed, the landing; the ball leaves at LIVE 14's moment. `clone()` gives a bank new identities, so one template (joejohnson) makes any number of banks. Klay's clip has 60 pictures a second.
- `allstars.py`: 41 banks: 28 stars new to LIVE 14 in slots of men who are not in the season (codes: `shotcodes.json`, `shotdb.py` writes them into a copy of the roster), 13 in their own slots. BB_NBA14_DATABASE=<dir>: a roster of its own (lab94).
- Batch 2 (`g4.py`, `g5.py`, `batch2.py`): clips of another length by the piece that fits: 96 more. Off-ball screens: LIVE 18 has P01 and P02 swapped; with that they are the same takes, nothing to gain.
- Dribbles bounce to bounce (`g6.py`): only 11 of 172 fit. Needs a whole set with the ball in the hand at the seams.
- A speed measured while something else uses the graphics card is worthless: 44/s with another program running, about 80/s in the user's own game (ray tracing on).
