"""Offline pre-guard forest policy.

Planner(6, 0, 2, 18, 26) adapts to the latest observed skill and tile levels.
The first few trips compare northern firefly refills, the middle trips burn
rats on the way to Scarecrow, and later trips buy Body at the eastern altar
before starting the second rat fight. No changes to the simulator.
"""
import sub_open as op
from sub_rapid import Trial, f, rf, sub


class Planner(op.Planner):

    def _plan(self, s, rod, crit, hth):
        r = s['RodentAffinity']
        if r < 5:
            z = first(s)
            x = sub.early(s)
            if z and z.burns / x.burns > z.ticks / x.ticks:
                return (z, 'rats')
            return (x, 'rats')
        if r >= self.start and (s['HandToHand'] < min(hth, self.first) or (r >= self.critstart and s['HandToHand'] < hth)):
            route = dual_sc(s) if r >= self.critstart else sc_first(s)
            if route:
                return (route, 'scarecrow')
        if r < self.critstart or s['HandToHand'] < hth or r >= rod or (not s['EatThem'] and r >= min(46, rod)):
            return super()._plan(s, rod, crit, hth)
        if r < 40:
            z = max(double2(s), key=lambda z: z.burns / (z.ticks + 25), default=None)
            if z and z.burns == 20:
                return (z, 'rats')
        else:
            z = max(east2(s), key=lambda z: (z.burns + 5 * z.tails) / (z.ticks + 25), default=None)
            if z and z.burns == 20:
                return (z, 'critters')
        return super()._plan(s, rod, crit, hth)


def burns(z):
    if not z or z.failed:
        return
    n = z.loot['rats']
    for j in range(n + 1):
        if j == n:
            yield z
            break
        if z.mana > 95:
            q = z.copy().run('DDD')
            if not q.failed:
                for boost in (1, 2):
                    q.run('E')
                    x = sub.consume(q.copy().run('AAA'))
                    if x and x.burns > z.burns:
                        yield x
                        if x.burns >= n:
                            break
        z.run('E')
        if z.failed:
            break
        if z.burns:
            yield z.copy()


def prefixes(s):
    for n in range(1, 8):
        z = Trial(s).run('WD' + 'T' * n + 'AA')
        if z.failed:
            break
        for ne in (1, 2, 3):
            z.run('E')
            u = z.copy().run('SS')
            if u.failed or not u.pts:
                continue
            for b, m in ((0, 0), (1, 0), (0, 1), (1, 1), (2, 1)):
                if b + m > u.pts:
                    continue
                j = u.copy().stat(b, m, u.pts - b - m, 'RTE')
                if j.failed:
                    continue
                if n >= 2:
                    yield j
                if ne == 3:
                    continue
                j.run('WWE')
                if j.failed:
                    continue
                if n >= 2:
                    yield j.copy().run('SS')
                for delta in [1, 2]:
                    if delta > 1:
                        if ne == 2:
                            continue
                        j.run('E')
                    t = j.copy().run('DD')
                    for bonus in range(1, 11 - n):
                        t.run('T')
                        if t.failed:
                            break
                        if n + bonus < 4:
                            continue
                        a = t.copy().run('AA')
                        for e in [0, 1] if ne + delta < 3 else [0]:
                            k = a.copy().run('E' * e + 'SS')
                            if not k.failed:
                                yield k


def first(s):
    keep = {}
    for y in prefixes(s):
        if y.failed:
            continue
        p = (y.loot['rats'], y.heart, y.pts, y.spirit, y.body, y.used[(60, 50), 'E'])
        r = y.ticks - 0.35 * min(y.mana, 315)
        if p not in keep or r < keep[p][0]:
            keep[p] = (r, y)
    pool = {}
    for _, y in keep.values():
        if not y or y.failed:
            continue
        for m in range(max(1, y.spirit), min(y.pts + y.spirit, 3) + 1):
            z = y.copy().stat(0, m, y.heart + y.pts + y.spirit - m, 'RE')
            if z.failed:
                continue
            for path in ('DSTSS', 'WWEDSSSTSS', 'WWEEDSSSTSS'):
                q = z.copy().run(path)
                if q.failed:
                    continue
                for _ in range(3):
                    q.run('E')
                    if q.failed:
                        break
                    t = q.copy().run('DDDDDS')
                    if not t.failed:
                        p = (t.loot['rats'], t.spirit, t.heart, int(t.mana / 32))
                        if p not in pool or t.ticks < pool[p].ticks:
                            pool[p] = t
                    if q.mana >= q.mx - 5:
                        break
                break
    opts = [v for q in pool.values() for v in burns(q) if v and (not v.failed) and v.burns]
    return max(opts, key=lambda z: z.burns / (z.ticks + 35), default=None)


def dual_sc(s):
    opts = []
    for b, m in [(2, 2), (2, 3), (3, 3), (3, 2), (4, 3), (4, 2)]:
        z = op.direct(s, b, m)
        if not z:
            continue
        z.run('DDDDDS')
        for burn in (0, 2, 4, 6):
            y = z.copy().run('E' * burn + 'DDDE')
            if y.mana < y.mx - 195:
                y.run('E')
            y.run('WDDD')
            if y.failed:
                continue
            for n in [10, 8, 6, 4]:
                x = y.copy().run('T' * n + 'AA')
                if x.failed:
                    continue
                for theta in (3, 4, 5):
                    a = x.copy().stat(0, theta, 99, 'ER').run('WWEESS')
                    if a.failed:
                        continue
                    for detour in ['AAAWWWWW', 'ASEAAA', 'ASEEAAA']:
                        t = a.copy().run(detour)
                        if t.failed:
                            continue
                        for extra in (2, 4, 6, 8) if detour != 'AAAWWWWW' else (0,):
                            if extra > t.loot['rats']:
                                continue
                            u = t.copy()
                            if extra:
                                u.run('E' * extra + 'DWWWWWW')
                            u.run('EEEWWWW').stat(0, theta, 99, 'R').run('AEAAAAAAEEESAA')
                            if u.failed:
                                continue
                            q = rf.hold(u, 10)
                            if q and q.trained:
                                opts.append(q)
                if opts:
                    break
    return max(opts, key=lambda z: (z.trained + z.burns * 0.4) / (z.ticks + 25), default=None)


def sc_first(s):
    opts = []
    for b, m in ((0, 3), (0, 4), (1, 3), (1, 4), (2, 3), (2, 4), (1, 2)):
        y = op.direct(s, b, m) or rf.stream(s, b, m)
        if not y:
            continue
        u = y.copy().run('DDDDDS')
        if u.failed:
            continue
        for burn in [0, 1, 3, 5, 7]:
            z = u.copy().run('E' * burn)
            if z.failed:
                break
            for bonus in [0, 3, 5, 7]:
                if bonus > z.loot['rats']:
                    continue
                a = z.copy()
                if bonus:
                    a.run('DDDEEAAA' + 'E' * bonus)
                a.run('DWWWWWW')
                if a.failed:
                    continue
                for m2 in range(m, min(5, a.pts + m + 1) + 1):
                    w = a.copy().run('EEEWWWW').stat(0, m2, 99, 'ER').run('AEAAAAAA')
                    if w.failed:
                        continue
                    for pre in (0, 1, 2, 3):
                        v = w.copy()
                        if pre:
                            v.run('SAA' + 'E' * pre + 'DDW')
                        v.run('EEESAA')
                        if v.failed:
                            continue
                        q = rf.hold(v, 10 - v.trained)
                        if q and q.trained:
                            opts.append(q)
    return max(opts, key=lambda z: (z.trained + 0.28 * z.burns) / (z.ticks + 35), default=None)


def east2(s):
    lv = f.level(s[(67, 52), 'T'])
    for b, m in ((0, 1), (1, 1), (1, 2), (0, 2)) if lv >= 20 else ((0, 1), (0, 2), (1, 2), (2, 2), (2, 3), (1, 3)):
        z = op.direct(s, b, m)
        if not z:
            continue
        z.run('DDDDDS')
        if z.failed:
            continue
        for j in (10, 9, 8) if lv >= 15 else (10, 9, 8, 7):
            x = z.copy().run('E' * j + 'DDD')
            if x.failed:
                continue
            if x.mana < x.mx - 300:
                x.run('E')
            if x.mana < 480:
                x.run('E')
            x.run('WD')
            if x.failed:
                continue
            for b2 in [b, b + 1] if b < 2 else [b]:
                y = x.copy().stat(b2, 0, 99, 'TR').run('DD' + 'T' * 10 + 'AA')
                if y.failed:
                    continue
                for b3 in range(max(1 if lv > 36 else 2 if lv > 10 else 3, b2), 4 if lv >= 23 else 6):
                    for m2 in range(max(1 if lv >= 23 else 2, m), 3 if lv >= 23 else 4):
                        u = y.copy().stat(b3, m2, 99, 'TER')
                        if u.failed:
                            continue
                        for path in ('WWEESS', 'WWESS') if lv >= 22 else ('WWEESS',):
                            q = u.copy().run(path + 'AAAWWWTTWW')
                            if q.failed:
                                continue
                            while not q.failed and q.used[f.MANA, 'E'] < 3 and (q.mana < q.mx - 55):
                                q.run('E')
                            v = sub.consume(q.run('SSSSSSA'))
                            if v and v.tails == 2:
                                yield v


def double2(s):
    lv = f.level(s[(72, 55), 'T'])
    for b, m in ((0, 1), (0, 2), (1, 1), (1, 2), (2, 2)) if lv > 30 else ((1, 2), (2, 2), (2, 3), (3, 3)):
        z = op.direct(s, b, m)
        if not z:
            continue
        z.run('DDDDDS')
        if z.failed:
            continue
        for j in (0, 3, 5, 7, 9, 10):
            x = z.copy().run('E' * j + 'DDD')
            if x.failed:
                break
            if x.mana < x.mx - 300:
                x.run('E')
            if x.mana < 480:
                x.run('E')
            x.run('WD')
            if x.failed:
                continue
            for b2 in [b, b + 1] if b < 2 else [b]:
                y = x.copy().stat(b2, 0, 99, 'TR').run('DD' + 'T' * 10 + 'AA')
                if y.failed:
                    continue
                for m2 in range(m, 5):
                    u = y.copy().stat(0, m2, 99, 'ER')
                    if u.failed:
                        continue
                    for path in ('WWEESS', 'WWESS', ''):
                        q = u.copy().run(path + 'AS')
                        if q.failed:
                            continue
                        while not q.failed and q.mana < q.mx - 220 and (q.used[f.EAST, 'E'] < 2):
                            q.run('E')
                        v = sub.consume(q.run('AAA'))
                        if v and v.burns >= 16:
                            yield v


def benchmark(seed=124, first=6, start=18, second=26):
    """Synthetic replay to 58/18/8. Includes the tutorial and 150 ms per loop."""
    import random
    from tas_forest_test import post_tutorial

    random_source = random.Random(seed)
    def roll():
        return round(random_source.uniform(14, 26))

    state = post_tutorial()
    timer = 57.575
    policy = Planner(first, 0, 2, start, second)
    tag = f'first{first}_{start}_{second}_{seed}'
    for loop in range(1, 800):
        trial, phase = policy.pick_late(state, 58, 18, 8)
        state, trial = policy.replay(state, trial.keys, roll)
        timer += trial.ticks / 60 + .15
        status = tuple(state[k] for k in ('RodentAffinity', 'CritterAffinity', 'HandToHand'))
        done = all(value >= goal for value, goal in zip(status, (58, 18, 8)))
        if done or loop % 100 == 0:
            print(tag, loop, phase, status, round(timer, 1), flush=True)
        if done:
            return timer
    raise RuntimeError('Forest milestone not reached')


if __name__ == '__main__':
    import sys
    benchmark(*map(int, sys.argv[1:]))
