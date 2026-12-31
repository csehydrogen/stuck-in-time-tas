"""Inspect a Stuck In Time disk snapshot. No game input or save writes.

python -B pilotcheck.py [--json] [--record] [--expect WDTTAAE] [--save test_A.save]
Disk data only reflects the last successful save, not the current game frame.
"""
import argparse
import csv
from datetime import datetime
import hashlib
import json
from math import floor, sqrt
import os
from pathlib import Path
import sys
import time
import zlib

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "pilotlog.csv"
DEFAULT = Path(os.environ.get("LOCALAPPDATA", ".")) / "LoopOdyssey" / "LoopOdyssey_savedgame.save"
KEYS = {"up":"W", "left":"A", "down":"S", "right":"D", "fight":"T", "speak":"R", "interact":"E"}
TILES = {
    "rat": (62, 50, "FXp"), "bonfire": (66, 56, "IXp"),
    "fly": (60, 50, "IXp"), "south_fly": (61, 55, "IXp"),
    "altar_body": (60, 52, "FXp"), "altar_spirit": (60, 52, "IXp"),
    "altar_heart": (60, 52, "SXp"), "fence": (61, 53, "FXp"),
    "scarecrow": (58, 47, "IXp"), "guards": (41, 47, "SXp"),
}
SKILLS = ("HandToHand", "BodyControl", "SpiritControl", "DefenseEfficiency",
          "DefenseParry", "CritterAffinity", "BeastAffinity", "VillagerAffinity",
          "FireflyFriend", "ManaKill", "GhostVision")

def read_snapshot(path):
    """Retry transient autosave races, and reject short or incomplete streams."""
    for attempt in range(6):
        try:
            a = path.stat()
            if not 8 <= a.st_size <= 64*1024**2:
                raise ValueError("save length invalid or still changing")
            blob = path.read_bytes()
            b = path.stat()
            if (a.st_mtime_ns, a.st_size, a.st_ino) != (b.st_mtime_ns, b.st_size, b.st_ino) or len(blob)!=b.st_size:
                raise ValueError("file changed during read")
            dec = zlib.decompressobj()
            raw = dec.decompress(blob, 64*1024**2)
            if not dec.eof or dec.unused_data or not raw.endswith(b"\0"):
                raise ValueError("save incomplete or invalid")
            return json.loads(raw[:-1]), b.st_mtime_ns, hashlib.sha256(blob).hexdigest()
        except (OSError, zlib.error, ValueError):
            if attempt==5:
                raise
            time.sleep(.12)

def route(actions):
    out, unknown, n = [], [], 0
    for i, a in enumerate(actions):
        if not isinstance(a, dict):
            raise ValueError(f"invalid ActionListData item {i}")
        item = str(a.get("Type", "?"))
        key = KEYS.get(item.removeprefix("o_AL_").lower())
        count = int(a.get("RepeatNumber", 1))
        if count != a.get("RepeatNumber", 1) or count < 0 or n+count>1000000:
            raise ValueError(f"invalid repeat count at item {i}")
        n += count
        if key:
            out.append(key*count)
        else:
            unknown.append(item)
            out.append(f"[unknown {len(unknown)} x{count}]")
    return "".join(out), n, unknown

def timestamp(t):
    return datetime.fromtimestamp(t).astimezone().isoformat(timespec="milliseconds")

def measure(path=DEFAULT):
    a, ns, digest = read_snapshot(path)
    sk = a["SkillsData"]["Skills"]
    rod = sk["RodentAffinity"]
    lvl = int(rod["Lvl"])
    if not 0 <= lvl <= 100000: raise ValueError("invalid skill level")
    xp = rod["Xp"]
    tiles = {(int(t["X"]),int(t["Y"])):t for t in a["ElementData"]}
    keys, count, unknown = route(a["ActionListData"])
    player = a["PlayerData"]
    now = time.time()
    row = dict(measured=timestamp(now), saved=timestamp(ns/1e9), mtime_ns=ns,
               age_seconds=round(now - ns/1e9, 2), sha256=digest,
               loops=int(a["StatsData"]["LoopCounter"]),
               rodent_level=lvl, rodent_xp=xp, rodent_next=rod["NextLvlXp"],
               rodent_total_xp=xp+sum(floor(150*(1+i**1.2)) for i in range(lvl)),
               body=int(player["Body"]), spirit=int(player["Spirit"]), heart=int(player["Heart"]),
               heart_speed=round(1 + .3*player["Heart"], 2),
               bonus_bank_seconds=round(a["BonusSecondsData"]["BonusSeconds"], 2),
               health=player["CurrentHealth"], password=bool(player["HasPassword"]),
               autoloop=bool(a["ButtonData"]["AutoLoop"]), repeat_last=bool(a["ButtonData"]["RepeatLast"]))
    for name, (x,y,k) in TILES.items():
        v = tiles[x,y][k]
        row[name+"_xp"] = v
        row[name+"_level"] = floor(-9.5 + sqrt((8*v+5415)/60))
    for name in SKILLS:
        row[name] = int(sk[name]["Lvl"])
    row.update(actions=count, keys=keys, unknown=unknown)
    return row

def record(row, path=LOG):
    with path.open("a+", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(row))
        if out.tell() == 0:
            writer.writeheader()
        writer.writerow({**row, "unknown":json.dumps(row["unknown"], ensure_ascii=False)})

def summary(r):
    report = [f"{k} L{r[k+'_level']} {r[k+'_xp']:g}" for k in ("rat","bonfire","fly","south_fly")]
    keys = r["keys"]
    if len(keys)>175:
        keys = keys[:120]+"..."+keys[-40:]
    return (f"save {r['saved']} age {r['age_seconds']:.1f}s loop {r['loops']} "
            f"Rodent L{r['rodent_level']} {r['rodent_xp']:g}/{r['rodent_next']:g} total {r['rodent_total_xp']:g}\n"
            + " | ".join(report) + "\n"
            + f"B/S/H {r['body']}/{r['spirit']}/{r['heart']} base x{r['heart_speed']:g} "
              f"bonus bank {r['bonus_bank_seconds']:g}s H2H {r['HandToHand']} BC {r['BodyControl']} "
              f"SC {r['SpiritControl']} DEF {r['DefenseEfficiency']} parry {r['DefenseParry']} "
              f"auto {int(r['autoloop'])} last {int(r['repeat_last'])}\n"
              f"{r['actions']} actions {keys}" + (f" unknown={r['unknown'][:3]}" if r["unknown"] else ""))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--save", type=Path, default=DEFAULT)
    p.add_argument("--record", action="store_true", help="append this measurement to work/pilotlog.csv")
    p.add_argument("--json", action="store_true")
    p.add_argument("--expect", help="expected keys, ignoring spaces and letter case")
    args = p.parse_args()
    try:
        row = measure(args.save)
        if args.record:
            record(row)
        print(json.dumps(row, ensure_ascii=False) if args.json else summary(row))
        if args.expect is not None and (row["unknown"] or row["keys"] != "".join(args.expect.upper().split())):
            print("ActionListData mismatch", file=sys.stderr)
            return 2
        return 0
    except (OSError, zlib.error, ValueError, KeyError, TypeError) as e:
        print(f"Could not inspect save: {e}", file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())
