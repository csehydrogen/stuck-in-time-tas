# Stuck in Time TAS

[Route planner](work/live_policy.py) · [Input controller](work/tas_play.py) · [Recorder](work/recorder/capture.py)

A Windows tool-assisted speedrun of *Stuck in Time* from New Game to Ending 3. The planner chooses the next loop from the actual XP and unlocks earned in the game. The controller enters actions in the in-game editor, checks them before GO, and records the game with its own audio. After the game closes, it adds a LiveSplit Core panel to the right of the video.

> [!WARNING]
> **A full run deletes the current save and all 12 action slots through the game's Delete Save menu. There is no automatic backup.** Copy `%LOCALAPPDATA%\LoopOdyssey` somewhere safe first. Rehearsals temporarily keep the old files in memory and try to restore them after the game closes. A crash or forced exit can lose the old progress. Use the offline tests to try the planner without touching a save.

## Recorded result

| Metric | Result |
| --- | --- |
| New Game to the first confirmed ending transition | **10:59:56.952** real time |
| Loop that reached Ending 3 | 729 |
| Final route | 24,198 actions, 27:07.066 from GO |
| Game capture | 2560 × 1440 at 60 fps, stereo game audio |
| Finished video | 3072 × 1440 at 60 fps, 11:00:26.833 |

The recorded attempt was **resumed once**. While entering the final route, the old retry counter stopped the controller even though the correct part of the list was getting longer. After a fix the controller used Continue on the same save. The clock includes all 4:59.875 between recordings. The final edit passed 265 verification steps after resuming. The version in this repository includes that fix. There has been no new uninterrupted full-length recording with this version.

## Set up on Windows

- Tested on Windows 11 x64 with 64-bit CPython 3.13, the .NET Framework 4.x x64 C# compiler and an NVIDIA GPU with H.264 NVENC.
- Install [Stuck in Time on Steam](https://store.steampowered.com/app/1814010/) locally. The map and UI readers target build `8499478` and use the installed `data.win`. A different build can break recognition or routing. No game executable, game data archive, player saves or recordings are included.
- For live runs, sign in to Steam, disable Steam Cloud for this game and close the game. Use a 2560 × 1440 display at 100% scaling and an active Windows audio output. The recorded run used a 120 Hz virtual display. A virtual display is optional and shares the Windows desktop, mouse and keyboard.
- Allow about 157 GB free on the project drive for the conservative full-run space check. Keep the session unlocked and the display arrangement stable. Disable unwanted overlays before recording.

Run these commands in PowerShell from the project root.

```powershell
.\setup.ps1
.\test.ps1 -FullRoute
```

The setup script installs [pinned Python wheels](requirements.txt) in a local virtual environment, verifies FFmpeg and [LiveSplit Core 0.13.0](https://github.com/LiveSplit/livesplit-core/releases/tag/v0.13.0), and builds both C# programs. It uses the Python launcher or a local Python 3.13 installation. For a custom interpreter, run `.\setup.ps1 -PythonPath 'D:\Python313\python.exe'`. The launcher is `work\Stuck-in-Time-TAS.exe`.

By default Steam is under `C:\Program Files (x86)\Steam` and the game is under `steamapps\common\Loop Odyssey`. For a different install, set the corresponding variables in the same PowerShell session before running tests or starting the launcher. Either one can be set independently.

```powershell
$env:SIT_STEAM_DIR = 'D:\Steam'
$env:SIT_GAME_DIR = 'E:\SteamLibrary\steamapps\common\Loop Odyssey'
```

## Try the planner first

`.\test.ps1` checks the editor, planner, screen regions, timing, recovery and splits. Checks that require historical personal saves, screenshots or footage skip when those files are absent. `-FullRoute` also simulates a campaign from a synthetic tutorial state using seed 124. The simulation reads the installed map. It sends no inputs, starts no game, and does not use your current save. A simulation seed only controls the offline model.

To simulate another seed or check the desktop configuration, run these commands from the project root.

```powershell
Push-Location work
$py = '.\recordlab_deps\venv\Scripts\python.exe'
& $py -B live_policy_chain.py 42
& $py -B tas_standalone.py check
# Only for a configured virtual screen
& $py -B tas_standalone.py check --virtual
Pop-Location
```

## Launch and record

Choose **Check setup** in the launcher to verify the selected display, game files and available disk space. The command files below use the same controller. **The RUN scripts start immediately and clear the current save.** Back up your saves first.

| Command | What happens |
| --- | --- |
| `TEST-Recording.cmd` | Tutorial and six loops with recording. Attempts to restore old progress. |
| `TEST-Three-Phases.cmd` | Stops after the second Scarecrow block. Attempts to restore old progress. |
| `TEST-Virtual-Monitor.cmd` | Six-loop rehearsal on the virtual display. |
| `RUN-NewGame-Record.cmd` | Clears existing progress, starts a new game on the selected physical display and keeps the new save. |
| `RUN-Virtual-Record.cmd` | Same full reset and run on a virtual display. Requires a configured [Virtual Display Driver](https://github.com/VirtualDrivers/Virtual-Display-Driver). |
| `RENDER-LiveSplit.cmd` | Rebuilds a finished recording from its game MKV and accompanying journal and sync files. |

Keep the game focused. **F7 stops TAS input** and starts cleanup. Leave the console open through the video export. When the game closes, the desktop is free to use during rendering. The final files go to `outputs/TAS-recordings/`. Session data, including the input journal and intermediate media, stays in `work/recorder/runs/`. Keep these private unless you have reviewed them.

## How the route works

1. [live_policy.py](work/live_policy.py) chooses an action list after each loop. The route trains rats, the scarecrow and critters, then heads to town for Mana Kill and castle access. The [active settings](outputs/Ending3-forest/policy.json) and four earlier parameter sets are tracked under `outputs/`.
2. The final route repeatedly fights the Chancellor for stat points, collects the crystals, completes the story objectives and returns to the bonfire. The planner optimizes elapsed time, including the cost of entering routes. XP varies between runs.
3. [tas_play.py](work/tas_play.py) and [v0sync.py](work/v0sync.py) send ordinary keyboard and mouse inputs and check the game's saved action list. At 22,000 actions the controller isolates key and Shift changes. It resets the retry count when the matching prefix grows or the estimated edit count falls. Sixteen consecutive checks without progress stop the editor.
4. [tas_regions.py](work/tas_regions.py) reads small UI regions. For predictable stretches of gameplay the controller waits before resuming these checks. The recorder captures continuously. The ending detector confirms the result panel before accepting the earlier transition time.
5. [ProcessAudio.cs](work/recorder/ProcessAudio.cs) captures only the game process. [ls_render.py](work/recorder/ls_render.py) uses LiveSplit Core timing and layout data plus the input journal to render the panel and mouse marker. It exports an MP4, an LSS and a split CSV.

### Recovery and research scripts

[The Continue tool](work/tas_continue.py) is limited to an interrupted **final edit before GO**. It requires a matching save, route and existing session directory. It checks the previous session with `--check` and uses a virtual screen. [assemble_continue.py](work/assemble_continue.py) joins recordings made on the same Windows boot and marks the gap in both the video and timer. [continue_render.py](work/continue_render.py) documents the original session's one-off partial render recovery and uses its exact frame counts.

For the current path start with `tas_standalone.py`, `live_policy.py` and `live_policy_chain.py`. The other route search modules preserve earlier strategies, experiments and diagnostics. Several are imported by the current planner. Some standalone research commands expect the historical trial files that produced the original results. Run experiments in a separate working copy because some regenerate local route presets.
