"""Offline opening benchmarks, independent of the running game.

Run python -B neo_start.py 52 21 7 35 0 124. Set the fifth argument to
13 or 19 for an experimental Medicine detour. A level-0 detour is disabled.
"""
from collections import Counter, deque
import random, sys
import tas_forest_test as ft
import eight_open_fast as eo
import sub_rapid as sr
import sub_open as op
from sub_rapid import f, rf

def reachable():
    """Enumerate tiles reachable before the first fence is defeated."""
    queue = deque([(61, 51)])
    seen = set(queue)
    while queue:
        x, y = queue.popleft()
        for dx, dy in f.directions.values():
            p = (x + dx, y + dy)
            if p in seen or f.entry_blocked(p, ()) or f.elements[p] == 'FenceMoldy':
                continue
            seen.add(p)
            queue.append(p)
    return seen

def via(s):
    """Practice at the scarecrow via the Old Man's gate. Optional speech at the Elder."""
    for b, m in ((2, 2), (3, 2), (2, 3), (3, 3), (4, 2), (4, 3), (3, 4), (4, 4), (5, 2), (5, 3)):
        z = op.direct(s, b, m) or rf.stream(s, b, m)
        if not z:
            continue
        for pre in [0, 1, 2, 3]:
            q = z.copy().go((57, 55), 'T', f.WEST) if not pre else z.copy().go(f.WEST, 'E' * pre, (57, 55), 'T', f.WEST)
            if q.failed:
                continue
            q.go('E' * (3 - pre), (54, 53))
            if q.failed:
                continue
            for m2 in range(m, min(5, q.pts + m) + 1):
                x = q.copy().stat(0, m2, 99, 'ER').go((52, 48), 'EEE', f.ELDER)
                if x.failed:
                    continue
                for chat in [0, 1, 2, 3, 4, 5]:
                    if chat:
                        x.run('R')
                    if x.failed:
                        break
                    y = x.copy().go(f.SC)
                    if y.failed:
                        break
                    for use in range(4):
                        if use:
                            y.run('E')
                        if y.failed:
                            break
                        t = y.copy().go((60, 46), 'EEE', f.SC)
                        if t.failed:
                            break
                        u = rf.hold(t, 10 - use)
                        if u and u.trained:
                            yield u

def quality(z):
    return (z.trained + 0.28 * z.burns + 0.25 * z.used[f.ELDER, 'R']) / (z.ticks + 25)

def sc(s):
    return max(via(s), key=quality, default=None)

def retreat(s):
    m = sr.medicine(s)
    if m:
        yield m
    for b, t in ((1, 3), (1, 4), (0, 3), (0, 4), (2, 3), (2, 4)):
        z = op.direct(s, b, t) or rf.stream(s, b, t)
        if not z:
            continue
        z = sr.Med(s).run(z.keys).run('DDDDDS')
        if z.failed:
            continue
        for n in (0, 3, 6, 8, 10):
            y = z.copy().run('E' * n + 'DDDEEAAA')
            if y.failed:
                break
            for j in (0, max(0, 10 - n)):
                x = y.copy().run('E' * j).go((57, 60), 'EE', (57, 59))
                if x.failed:
                    continue
                for m2 in [4, 5, 6]:
                    a = x.copy().stat(0, m2, 99, 'ER').go((59, 68), 'EEE', sr.SAM)
                    if a.failed:
                        continue
                    while 1:
                        v = a.copy().run('R')
                        if v.failed:
                            break
                        a = v
                    if a.used[sr.SAM, 'R']:
                        yield a

def med(s):
    return max(retreat(s), key=lambda y: (y.used[sr.SAM, 'R'] + 2 + y.burns * 0.28) / (y.ticks + 25), default=None)

class Med(eo.More):

    def __init__(self, threshold=13, when=35):
        super().__init__(when, when)
        self.threshold = threshold

    def pick_late(self, s, rod, crit, hth):
        if self.threshold and s['RodentAffinity'] >= self.threshold and (s['Medicine'] < 1):
            z = med(s)
            if z:
                return (z, 'medicine')
        return super().pick_late(s, rod, crit, hth)

def measure(rod=52, crit=21, hth=7, when=35, medicine=0, seed=124):
    """Estimate 1x elapsed through the specified skills. Add a 150 ms loop boundary."""
    s = ft.post_tutorial()
    policy = Med(medicine, when)
    rng = random.Random(seed)

    def roll():
        return round(rng.uniform(14, 26))
    elapsed = Counter(tutorial=57.575)
    for i in range(710):
        if s['RodentAffinity'] >= rod and s['CritterAffinity'] >= crit and (s['HandToHand'] >= hth) and (rod < 46 or s['EatThem']):
            print('Complete', i, round(sum(elapsed.values()), 2), {k: round(v) for k, v in elapsed.items()}, flush=True)
            return (s, elapsed)
        z, kind = policy.pick_late(s, rod, crit, hth)
        replay = sr.replay if kind == 'medicine' else policy.replay
        s, z = replay(s, z.keys, roll)
        assert not z.failed
        elapsed[kind] += z.ticks / 60 + 0.15
    raise RuntimeError('Forest target not reached')
if __name__ == '__main__':
    print('Accessible starting tiles', len(reachable()))
    measure(*map(int, sys.argv[1:]))
