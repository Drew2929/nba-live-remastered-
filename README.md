# NBA LIVE 14 on PC: Next Generation Remastered (work in progress)

NBA LIVE 14 (PlayStation 4, `CUSA00114`) running as a native Windows program, with new light and ray tracing,
new cameras, a new shot meter, a 2018-19 season and smoother movement.

> **Bring your own game.** There are **no game files here**: no game program, no rosters database, no faces, jerseys, courts,
> sounds, videos or animations. You need your own dump of NBA LIVE 14, and your own dump of NBA LIVE 18 for the
> tools that work with its movements. Nothing here helps you get a game or breaks its copy protection.
> Not made, endorsed or supported by Electronic Arts, the NBA, the NBPA or Sony. All names belong to their owners.

![LeBron and Green](docs/pictures/01_LeBron_vs_Green.jpg)
![Curry on the drive](docs/pictures/04_Curry_drive.jpg)
![Curry and Rondo](docs/pictures/03_Curry_vs_Rondo.jpg)
![The arena](docs/pictures/09_Staples_Center.jpg)

## Where the work comes from

This is a fork. The runtime and the renderer are the work of others: [SacredFire](https://github.com/T3CHNOLOG1C/SacredFire),
[bbport](https://github.com/deadinside28/bloodborne_pc), [shadPS4](https://github.com/shadps4-emu/shadPS4),
Gregori Sobrevía's [UFC 3 port](https://github.com/GNSB/UFC-3-PS4-PORT-LINUX-WINDOWS) and
[danilenko22's NBA LIVE 19 port](https://github.com/danilenko22/nba-live-19-ps4-port-windows). See [`AUTHORS`](AUTHORS).
Their descriptions are [`README-NBA-LIVE-19.md`](README-NBA-LIVE-19.md) and [`README-UFC3.md`](README-UFC3.md).

## What this fork adds for NBA LIVE 14

| Where | What |
|---|---|
| `src/nba14_*.h` | settings menu, cameras, shot meter and timing, player builds, season year, replacement files from a folder beside the game |
| `gpu/shim/nba14_*` | light, ray traced reflections and shadows, nets, sweat |
| `tools/nba14an`, `tools/nba14_moves` | reading and writing the game's animation files, moving LIVE 18 clips over, quicker handoffs, contact a ball handler can win |
| `tools/nba14_season` | roster and season tools |
| `tools/nba14_assets`, `tools/nba14_screens`, `tools/nba14_look` | jersey, court, menu and shader tools |

The tools write new files from **your** dumps into a folder beside the game. They never change the game's own folder.
Many still have the folders of the PC they were written on in their first lines: change these to yours.

## Build

On Linux: `git submodule update --init --recursive`, then `bash scripts/build-windows.sh`. It makes `sacredfire-game.exe`.
There is no installer for LIVE 14 yet.

## Not working yet

- After a MyCareer game the game stays on the court and does not go back to the career menu.
- The season uses LIVE 14's own schedule, moved to 2018-19. The draft order is still the one of 2013.
- Some dribble, contact and off-ball movements still stop too suddenly.
- EA's servers for LIVE 14 are gone: no online modes.

## Licence

GPL-2.0-or-later, see [`LICENSE`](LICENSE).
