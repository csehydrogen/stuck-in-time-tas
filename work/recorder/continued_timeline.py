"""Build an offline playback journal for a recorded TAS resumed on the same boot.

Inputs are finalized sync.json and tas.jsonl files. The capture files and the
source journals stay untouched. No elapsed time is removed at a restart.
"""
from heapq import merge
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

if __package__:
    from . import ls_splits, sidebar
else:
    import ls_splits, sidebar


NS, FPS, RATE = 1_000_000_000, 60, 48_000
NAMES = ("tas.jsonl", "sync.json", "continuation.json")
NOTICE = ("Resumed TAS. Recording stopped between sessions. The marked gaps "
          "contain no game footage. The real-time clock includes every gap.")


def _ns(frame):
    return (frame * NS + FPS // 2) // FPS


def _timing(parts):
    src = [json.loads((p / "sync.json").read_text(encoding="utf-8-sig")) for p in parts]
    zeros = [int(s["video_zero_qpc_ns"]) for s in src]
    frames = [int(s["video_frames"]) for s in src]
    for s, n in zip(src, frames):
        if n < 1 or s.get("video_fps", FPS) != FPS or s.get("sample_rate", RATE) != RATE:
            raise ValueError("Expected nonempty 60 fps, 48 kHz sources")
        if (s.get("video_width", 2560), s.get("video_height", 1440)) != (2560, 1440):
            raise ValueError("Expected 2560 x 1440 game captures")
    # Round each absolute offset once. Rounding each separate gap can move
    # the last session by multiple frames when there are several restarts.
    offsets = [((z - zeros[0]) * FPS + NS // 2) // NS for z in zeros]
    ends = [z + _ns(n) for z, n in zip(zeros, frames)]
    details = []
    for i in range(1, len(parts)):
        first, stop = offsets[i-1] + frames[i-1], offsets[i]
        count = stop - first
        if count < 0 or zeros[i] < ends[i-1]:
            raise ValueError("Overlapping, reversed or incompatible QPC timelines")
        details.append(dict(
            before=parts[i-1].name, after=parts[i].name,
            start_frame=first, end_frame=stop, frames=count, seconds=count / FPS,
            start_ns=ends[i-1], end_ns=zeros[i], measured_gap_ns=zeros[i] - ends[i-1],
            visible_start_ns=zeros[0]+_ns(first), visible_end_ns=zeros[0]+_ns(stop),
            silence_samples=count * (RATE // FPS)))
    total = offsets[-1] + frames[-1]
    sync = dict(video_zero_qpc_ns=zeros[0], video_fps=FPS, video_frames=total,
                video_width=2560, video_height=1440, sample_rate=RATE,
                duration_sec=total / FPS, audio_delay_samples=0, audio_delay_sec=0,
                resumed=True, note=NOTICE)
    if "video_zero_wall_ns" in src[0]:
        sync["video_zero_wall_ns"] = src[0]["video_zero_wall_ns"]
    info = dict(continuous=False, resumed=True, disclaimer=NOTICE,
                clock="Absolute QPC nanoseconds. Frame intervals use an exclusive end.",
                parts=[p.name for p in parts], frames=frames, offsets=offsets,
                video_zeros_ns=zeros, total_frames=total, recorded_seconds=sum(frames) / FPS,
                game_seconds=total / FPS, gaps=[g["frames"] for g in details], gap_details=details)
    return sync, info


def _events(path, index, info):
    first, last = index == 0, index == len(info["frames"]) - 1
    zero = info["video_zeros_ns"][index]
    stop = zero + _ns(info["frames"][index])
    for event in sidebar.iter_events(path):
        kind, at = event["event"], event["qpc_ns"]
        if kind == "test_end":
            raise ValueError("A test recording cannot be part of a resumed run")
        if kind in ("start", "finish"):
            key = kind + "_ns"
            if key in info or not (first if kind == "start" else last) or not zero <= at < stop:
                raise ValueError(f"Unexpected or out-of-capture {kind} in {path.name}")
            info[key] = at
        elif kind in ("interrupted", "error") and not last:
            # Keep the full original diagnostic. Only the combined playback
            # must not stop its timer at an intermediate interruption.
            event = dict(event, event="part_" + kind, original_event=kind, part=path.name)
        yield event


def _gap_events(info):
    for i, gap in enumerate(info["gap_details"], 1):
        for kind, key in (("gap_start", "start_ns"), ("gap_end", "end_ns")):
            yield dict(event=kind, qpc_ns=gap[key], gap=i, frames=gap["frames"],
                       duration_ns=gap["measured_gap_ns"])


def build_timeline(parts: list[Path], dest: Path) -> dict:
    """Write three new sidecars. game_seconds includes visible cards and menu footage."""
    parts = [Path(p).resolve(strict=True) for p in parts]
    dest = Path(dest).resolve()
    if len(parts) < 2 or len(set(parts)) != len(parts) or dest in parts:
        raise ValueError("Use distinct source parts and a separate output folder")
    for name in NAMES:
        if (dest / name).exists():
            raise FileExistsError(dest / name)
    sync, info = _timing(parts)
    dest.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=dest) as tmp:
        stage = Path(tmp)
        sources = [_events(p, i, info) for i, p in enumerate(parts)]
        # Launch events can precede the first frame and shutdown can follow
        # the last. Keep them, as well as the confirmed, backdated ending.
        with (stage / "tas.jsonl").open("x", encoding="utf-8") as out:
            for e in merge(_gap_events(info), *sources, key=lambda e: e["qpc_ns"]):
                out.write(json.dumps(e, ensure_ascii=False) + "\n")
        if "start_ns" not in info or "finish_ns" not in info:
            raise ValueError("Expected a New Game start and a confirmed final finish")
        info["timer_seconds"] = (info["finish_ns"] - info["start_ns"]) / NS
        for name, contents in (("sync.json", sync), ("continuation.json", info)):
            (stage / name).write_text(json.dumps(contents, ensure_ascii=False, indent=2),
                                      encoding="utf-8")
        splits = ls_splits.build(stage)
        if (splits["mode"] != "finish" or splits["start"] != info["start_ns"]
                or splits["end"] != info["finish_ns"] or splits["times"][-1] != splits["end"]
                or len(splits["times"]) != len(splits["names"])):
            raise ValueError("Combined journal does not reproduce the completed splits")
        for name in NAMES:
            with (stage / name).open("rb") as src, (dest / name).open("xb") as out:
                shutil.copyfileobj(src, out)
    return info
