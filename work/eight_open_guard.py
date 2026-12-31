"""Offline alternative western route. Supply parse() and Planner() together.

This branch detours for the second fire bat while Spirit Control is low,
then compares mana saved by speaking before and after the northern bat.
"""
from collections import deque
from math import ceil, floor
import random
import time
from eight_open import (FIREBAT, GUARD, West, early, f, level, pool, route,
                        sortpool, tw, w)
import tas_chain_test as tt

def tg(n=573):
    return w.parse(tt.load_checkpoint(n, 'tg0'))
WALT = (40, 53)
WBAR = (43, 54)
WBAR2 = (44, 54)
BAT2 = (32, 59)
WB3 = (31, 56)
WRAT = (30, 54)
FLY2 = (31, 57)
FLY1 = (34, 57)
WCRIT = (42, 54)

class Sw(West):
    """Apply the northern bat's combat rule to the southwest bat as well."""

    def copy(self):
        z = super().copy()
        z.__class__ = Sw
        return z

    def step(self, k):
        if k != 'T' or self.pos != BAT2:
            return super().step(k)
        assert not self.used[BAT2, k]
        lv = level(self.s[BAT2, k])
        speed = 1 + 0.3 * self.heart
        atk = (1 + self.body * 0.5) * (1 + self.sword) + 0.1 * self.s['HandToHand']
        cost = 3000 / atk / (1 + lv / 20) ** 0.8
        ticks = ceil(cost / speed)
        while self.pots and self.mana - (ticks - 1) * speed < self.mx * 0.1:
            self.mana += 500 * (1 + 0.15 * self.s['PotionAffinity'])
            self.pots -= 1
        if self.mana - (ticks - 1) * speed <= 0:
            self.failed = 'mana'
            return
        hits = floor((self.timer + (ticks - 1) * speed + 1e-07) / 50)
        self.timer = (self.timer + ticks * speed) % 50
        eff = (self.body + sum((2 * 0.66 ** (0 if i < 2 else 1 + (i - 2) // 4) for i in range(self.body)))) / 100
        sh = self.shield
        for _ in range(hits):
            blocked = 2 * eff if sh > 0 else 0
            self.hp -= 2 - blocked
            sh -= blocked * 0.5
        if self.hp < 0.001:
            self.failed = 'hp'
            return
        self.spent += cost
        self.mana = min(self.mx - speed, self.mana - cost + 3000)
        self.ticks += ticks
        self.keys += k
        self.x[BAT2, k] += 3 * (self.roll() if callable(self.roll) else self.roll)
        self.used[BAT2, k] += 1
        self.add(2000)

def arrivals(s):
    for y in pool(s):
        if y.failed:
            continue
        y.__class__ = Sw
        for heal in (0, 1):
            if heal and y.eaten >= 2 * s['EatThem']:
                continue
            z = y.copy().go('TEE' + 'T' * max(0, ceil((19 - y.hp) / 2) - 1) if heal else 'EEE')
            if z.failed:
                continue
            yield z

def gather(y, former=False, wr=False, cr=False, extra=0):
    z = y.copy()
    if former and (not z.used[FIREBAT, 'T']):
        z.go(FIREBAT, 'T')
    if cr:
        z.go(WALT).stat(0, 0, 99, 'R').go(WCRIT, 'TT', WBAR, 'E', WBAR2, 'E')
    z.go(FLY1, 'E' * extra, BAT2, 'T')
    if z.failed:
        return z
    z.go(WB3, 'E')
    if wr:
        z.go(WRAT, 'T' * 10)
    z.go(FLY2, 'E' * min(3, max(0, ceil((z.mx - z.mana - 55) / 410))))
    z.go(FLY1, 'E' * min(3 - extra, max(0, ceil((z.mx - z.mana - 55) / 410))))
    return z

def prefixes(x):
    u = deque(maxlen=17)
    for i in range(80):
        if x.failed:
            break
        u.appendleft(x)
        x = x.copy().go('R')
    return u

def detours(y, former, mode):
    if y.failed:
        return
    for n in (0, 1, 2, 3):
        x = gather(y, former, mode >= 2, mode == 3, n)
        if x.failed:
            continue
        if mode:
            x.go(WALT).stat(0, 0, 99, 'R')
        if not former:
            x.go(FIREBAT, 'T')
        x.go(GUARD)
        if not x.failed:
            yield x
            break

def choice(s, keep=1, maxside=5):
    """Consider both bats below the given Spirit Control level, then use only the north."""
    before = level(s[GUARD, 'R'])
    if before >= 20:
        return route(s)
    opt = []
    sides = []
    for x in arrivals(s):
        y = x.copy().go(GUARD)
        hist = prefixes(y)
        if hist:
            opt.append(hist[0])
        if x.hp < 3:
            continue
        u = x.copy().go(FIREBAT, 'T')
        if not u.failed:
            opt.append(tw.say(u.copy().go(GUARD)))
        north = None
        for v in hist:
            a = v.copy().go(FIREBAT, 'T')
            if not a.failed:
                north = a
                opt.append(tw.say(a.copy().go(GUARD)))
                break
        if x.hp >= 8:
            sides.append((x, False))
            if north and north.hp >= 3:
                sides.append((north, True))
            elif not u.failed and u.hp >= 3:
                sides.append((u, True))
    if not opt:
        return route(s)

    def rank(z):
        extra = 0
        if s['SpiritControl'] < 2:
            extra = 5
        elif s['SpiritControl'] < keep:
            extra = 2.0
        return (min(max(1, (5850 - s[GUARD, 'R']) * (1 + before // 10 / 3) / 20) + 1, z.talks) + 2 + extra * (z.used[FIREBAT, 'T'] + z.used[BAT2, 'T'])) / (z.ticks + 50)
    if s['SpiritControl'] < keep:
        for former in (False, True):
            side = sortpool([x for x, b in sides if b == former], key=lambda q: (q.spirit, q.heart))
            side.sort(key=lambda q: -(q.spirit + q.heart * 2 + q.talks + min(1, q.hp / 10) + q.pots * 0.4))
            for x in side[:maxside]:
                for mode in (0, 1, 2, 3):
                    for p in detours(x, former, mode):
                        opt.append(tw.say(p))
    return max([z for z in opt if not z.failed and z.talks], key=rank, default=None) or route(s)

def replay_guard(s, keys, roll=20):
    z = Sw(s, roll).run(keys)
    assert not z.failed, z.failed
    out = s.copy()
    out.update(z.x)
    total = z.used[FIREBAT, 'T'] + z.used[BAT2, 'T']
    out['SpiritControl', 'xp'] += 50 * total
    for k, x in [('RodentAffinity', 55 * z.burns), ('CritterAffinity', 75 * z.tails)]:
        if x:
            out[k, 'xp'] += x
            out[k] = f.skilllevel(out[k, 'xp'])
    return (out, z)

def sim(s=None, keep=1, chooser=choice, seed=124):
    if s is None:
        s = tg()
    rng = random.Random(seed)
    total = 0
    calc = time.perf_counter()
    roll = lambda: round(rng.uniform(14, 26))
    bc = 0
    wc = 0
    for i in range(1, 45):
        before = level(s[GUARD, 'R'])
        z = chooser(s, keep)
        s, z = replay_guard(s, z.keys, roll)
        s['SpiritControl', 'xp'] += tt.ff_xp(z)
        s['SpiritControl'] = f.skilllevel(s['SpiritControl', 'xp'])
        bc += z.used[FIREBAT, 'T']
        wc += z.used[BAT2, 'T']
        total += z.ticks / 60
        if i < 6 or i % 3 == 0 or before >= 20:
            print('sample', i, before, z.talks, z.body, z.spirit, z.heart, s['SpiritControl'], bc, wc, round(total), round(time.perf_counter() - calc, 1), flush=True)
        if before >= 20:
            break
    print('END', keep, round(total), bc, wc, s['SpiritControl'], flush=True)

def parse(a):
    s = w.parse(a)
    for src in ('ElementData', 'TerrainData'):
        for row in a[src]:
            p = (int(row['X']), int(row['Y']))
            if not (29 <= p[0] < 37 and 46 <= p[1] <= 59):
                continue
            if bool(f.elements.get(p)) != (src == 'ElementData'):
                continue
            for k, field in tt.ATTR.items():
                if row.get(field):
                    s[p, k] = row[field]
    return s

def replay(s, keys, roll=20):
    if 'AAAAA' in keys or 'DDDDDW' in keys:
        p = Sw(s).run(keys)
        if p.used[BAT2, 'T'] or p.used[FIREBAT, 'T']:
            return replay_guard(s, keys, roll)
    return w.replay(s, keys, roll)

class Planner:
    replay = staticmethod(replay)

    def __init__(self, prev=None, keep=1):
        self.prev = prev if prev else early.Planner(6, 0, 2, 18, 26)
        self.keep = keep

    def pick_late(self, s, rod, crit, hth):
        if s['PotionAffinity'] >= 2 and s['EatThem'] and (s['HandToHand'] >= hth) and (s['RodentAffinity'] >= rod) and (s['CritterAffinity'] >= crit):
            z = choice(s, self.keep)
            if z:
                return (z, 'guards')
        return self.prev.pick_late(s, rod, crit, hth)
