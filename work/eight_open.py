"""Offline early woodland search; no game input or save access."""
from collections import Counter
from math import ceil
import random, time
import sub_west as w, ten_earlier as early, sub_forest as base, ten_wine as tw
from sub_west import West, GUARD, SOUTH, ELDER, BEAST, MANA, BOTTLE, WEST, FIREBAT, level, stream, f
from ten_wine import E, K, P, C, X, B, U, L, M, Q, D, H, F, G

def stats(z):
    return (z.pos, z.failed, z.body, z.spirit, z.heart, z.pts, z.hp, round(z.mana), z.pots, round(z.ticks / 60, 2), z.talks)

def report(s):
    return tuple((s[k] for k in ('RodentAffinity', 'CritterAffinity', 'HandToHand', 'EatThem', 'PotionAffinity', 'Medicine', 'SpiritControl'))) + tuple((level(s[p, k]) for p, k in [(f.RAT, 'T'), (f.FIRE, 'E'), ((72, 55), 'T'), ((67, 52), 'T'), (GUARD, 'R'), (BEAST, 'T')]))

def stage1(s):
    for b, m in [(5, 3), (6, 2), (4, 4), (4, 3), (5, 2), (5, 4), (6, 3), (4, 2), (3, 3), (6, 4), (5, 5), (7, 3), (3, 2)]:
        a = stream(s, b, m)
        if not a:
            continue
        z = West(s).run(a.keys.rstrip('E'))
        for k in (2, 1):
            x = z.copy().go('E' * k, K, 'T', SOUTH, 'E' * (3 - k))
            if x.failed:
                continue
            yield x

def second(s):
    for x in stage1(s):
        wood = x.copy().run('DDDDWWESSDDDDS' + 'EEWDDD' + 'T' * 10 + 'AA')
        if not wood.failed:
            yield wood
        y = x.copy().go('DDDDDS')
        for j in (10, 7, 4):
            t = y.copy().run('E' * j + 'DDDEEWDDD' + 'T' * 10 + 'AA')
            if not t.failed:
                yield t

def sortpool(opts, key=lambda q: (q.heart, q.spirit, q.pts + q.body, q.sword)):
    """Retain a high-health, high-mana approach for each weapon and allocation."""
    table = {}
    for a in opts:
        if a.failed:
            continue
        k = key(a)
        rank = a.mana + a.pots * 620 + a.hp * 140 - a.ticks * 0.02
        if k not in table or rank > table[k][0]:
            table[k] = (rank, a)
    return [y for _, y in table.values()]

def third(s):
    for y in sortpool(second(s)):
        for m in range(3, 8):
            for h in range(y.heart, min(10, y.pts + 1)):
                x = y.copy().stat(99, m, h, 'ERT')
                if x.spirit < m or x.heart < h or x.body < 6:
                    continue
                z = x.go('WWEESSAAAWWWTTWW')
                if z.failed:
                    continue
                for n in (1, 2):
                    q = z.copy().go('E' * n, X, 'TT', MANA, 'E' * (3 - n), U).stat(99)
                    if not q.failed:
                        yield q
                    y2 = z.copy().go('E' * n, X, 'TT', C, 'E', MANA, 'E' * (3 - n), U).stat(99)
                    if not y2.failed:
                        yield y2

def step4(s, early=0):
    for z in sortpool(third(s)):
        for chest in (True, False):
            x = z.copy().go(B, 'E')
            if chest and x.sword == 0.5:
                continue
            if chest:
                x.go(C, 'E')
            x.go(M, 'TTT', L, 'EEE', P, 'E', ELDER, 'EEE', P, 'EE')
            if not x.failed:
                yield x
REV = (48, 48)

def pool(s):
    for y in sortpool(step4(s)):
        x = y.copy().go(D, 'TT', H, 'E')
        if x.failed:
            continue
        q = max(tw.pickup(x), key=lambda a: a.mana + a.pots * 650, default=None)
        if not q:
            continue
        q.go(Q).stat(99)
        if q.failed:
            continue
        for needs in ([0, 1] if q.hp >= 19 else []) + [ceil((24 - q.hp) / 2)]:
            v = q.copy().go(WEST, 'TEE' + 'T' * (needs - 1) if needs else 'EEE')
            if v.failed:
                continue
            v.go(BEAST, 'T', REV)
            if v.failed:
                if v.used[BEAST, 'T']:
                    yield v
                continue
            yield v

def route(s, verbose=0):
    """Visit the western guards, favoring bat kills until Spirit Control reaches two."""
    best = None
    rank = -999
    before = level(s[GUARD, 'R'])
    need = 1 if before >= 20 else max(1, ceil((5850 - s[GUARD, 'R']) * (1 + before // 10 / 3) / 20) + 2)
    for x in pool(s):
        if rank < 0 and x.used[BEAST, 'T']:
            q = -9 + x.pos[1] * -0.01 - x.ticks * 1e-06
            if q > rank:
                rank = q
                best = x
        if x.failed:
            continue

        def consider(z, bat):
            nonlocal best, rank
            if z.failed:
                return
            z = tw.say(z)
            if not z.talks:
                return
            bonus = (22 if s['SpiritControl'] < 2 else 8 if s['SpiritControl'] < 3 else 2) if bat else 0
            q = (min(z.talks, need) + bonus + 2) / (z.ticks + 90)
            if q > rank:
                rank = q
                best = z
        z = x.copy().go('EEE', GUARD)
        consider(z, False)
        for heal in (False, True):
            if heal and x.eaten >= 2 * s['EatThem']:
                continue
            z = x.copy().go('TEE' + 'T' * max(0, ceil((11 - x.hp) / 2) - 1) if heal else 'EEE')
            if z.failed:
                continue
            if z.hp < 3:
                continue
            q = z.copy().go(FIREBAT, 'T', GUARD)
            if not q.failed:
                consider(q, True)
            z.go(GUARD)
            if z.failed:
                continue
            # Cache dialogue states to try a bat detour without repeating the whole path.
            mouths = [z]
            for _ in range(80):
                a = mouths[-1].copy().run('R')
                if a.failed:
                    break
                mouths.append(a)
            for p in reversed(mouths[-7:]):
                v = p.copy().go('SAAAAATDDDDDW')
                if not v.failed:
                    consider(v, True)
                    break
    if best and best.failed:
        best = West(s).run(best.keys)
    if best and before >= 20 and best.talks:
        a = best.keys.rstrip('R')
        if best.used[FIREBAT, 'T'] and 'SAAAAATDDDDDW' in a:
            a = a.split('SAAAAATDDDDDW')[0].rstrip('R')
        best = West(s).run(a + 'R')
    return best

def repeat(s, z, roll):
    """Count a FireBat approached directly or after talking, plus all normal burns."""
    if not z.used[FIREBAT, 'T']:
        return w.replay(s, z.keys, roll)
    q = West(s, roll).run(z.keys)
    assert not q.failed and q.used[FIREBAT, 'T']
    out = s.copy()
    out.update(q.x)
    out['SpiritControl', 'xp'] += 50
    for k, x in [('RodentAffinity', 55 * q.burns), ('CritterAffinity', 75 * q.tails), ('HandToHand', 25 * q.trained)]:
        if x:
            out[k, 'xp'] += x
            out[k] = f.skilllevel(out[k, 'xp'])
    return (out, q)

def replay(s, keys, roll=20):
    if 'DDDDDW' in keys and 'AAAAA' in keys:
        q = West(s).run(keys)
        if q.used[FIREBAT, 'T']:
            return repeat(s, q, roll)
    return w.replay(s, keys, roll)

class Planner:
    replay = staticmethod(replay)

    def __init__(self, hth=6):
        self.prev = early.Planner(min(6, hth), 0, 2, 18, 26)

    def pick_late(self, s, rod, crit, hth):
        if s['PotionAffinity'] >= 2 and s['EatThem'] and (s['HandToHand'] >= hth) and (s['RodentAffinity'] >= rod) and (s['CritterAffinity'] >= crit):
            z = route(s)
            if z:
                return (z, 'guards')
        return self.prev.pick_late(s, rod, crit, hth)

def checkpoint(rod=42, crit=10, hth=6, seed=124, label='eightopen', plan=None):
    """Replay the tutorial to Password in memory and optionally export a simulation checkpoint."""
    import tas_chain_test as tt
    rng = random.Random(seed)
    a, rows = tt.initial()
    roll = lambda: round(rng.uniform(14, 26))
    policy = plan or Planner(hth)
    total = 57.575
    seen = Counter()
    prev = ''
    stamp = time.perf_counter()
    for i in range(1, 610):
        s = w.parse(a)
        before = level(s[GUARD, 'R'])
        z, kind = policy.pick_late(s, rod, crit, hth)
        s, z = policy.replay(s, z.keys, roll)
        s['SpiritControl', 'xp'] += tt.ff_xp(z)
        s['SpiritControl'] = f.skilllevel(s['SpiritControl', 'xp'])
        if before >= 15 and z.talks:
            s['RodentCape'] = 1
        tt.update_forest(a, rows, s, z)
        total += z.ticks / 60 + 0.15
        seen[kind] += z.ticks / 60 + 0.15
        if kind != prev and kind not in ('critters', 'rats') or i % 80 == 0 or (kind == 'guards' and i % 3 == 0):
            print(i, kind, round(total), report(s), z.talks, z.used[FIREBAT, 'T'], round(time.perf_counter() - stamp, 1), flush=True)
        prev = kind
        if before >= 20 and z.talks and z.loot['booze']:
            a['PlayerData']['HasPassword'] = True
            if label:
                tt.save_checkpoint(a, i, total, label)
            print('WEST', i, round(total), report(s), {k: round(v) for k, v in seen.items()}, round(time.perf_counter() - stamp, 1), flush=True)
            return a
    raise ValueError('No western transition')
