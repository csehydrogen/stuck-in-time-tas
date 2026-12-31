"""Offline forest route search from the tutorial to Password.

Use Planner(4, 0, 2, 17, 26). Training at the second nest en route to
the scarecrow reduces the time of later cycles. All transitions and
resource costs are evaluated by the unchanged forest simulator.
"""
import sub_rapid as sr
from sub_rapid import f, rf, Trial, sub, east_sc


def direct(s, b, m):
    base = Trial(s).run('WD' + 'T' * 10 + 'AAESS')
    if base.failed or b + m > base.pts:
        return
    base.stat(b, m, base.pts - b - m, 'RET')
    for path in ('DSTSS', 'WWEDSSSTSS'):
        z = base.copy().run(path)
        if z.failed:
            continue
        while z.mana < z.mx - 110 and z.used[f.SOUTH, 'E'] < 3 and (not z.failed):
            z.run('E')
        if not z.failed:
            return z
        break


def sc(s):
    opts = []
    for b, m in ((0, 2), (0, 3), (0, 4), (0, 5), (1, 2), (1, 3), (1, 4), (2, 3), (2, 4)):
        y = direct(s, b, m)
        if not y:
            continue
        for a in (0, 1, 2, 4, 6):
            z = y.copy()
            if a:
                z.run('DDDDDS' + 'E' * a + 'WDWWWWW')
            else:
                z.run('DDDDDDWWWWW')
            if z.failed:
                continue
            for m2 in range(m, min(5, z.pts + m + 1) + 1):
                w = z.copy().run('EEEWWWW').stat(0, m2, 99, 'ER').run('AEAAAAAA')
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


class Planner(sr.Planner):

    def pick_late(self, s, rod, crit, hth):
        z, phase = self._plan(s, rod, crit, hth)
        # Earlier nest schedules benefit from moving some purchases forward.
        # Keep the original 28-threshold benchmark reproducible.
        if self.critstart <= 26 and phase in ('rats', 'critters', 'scarecrow', 'fisher'):
            z = _eastern_altar(s, _first_heart(s, z))
        return z, phase

    def _plan(self, s, rod, crit, hth):
        r = s['RodentAffinity']
        if r < self.start:
            return (split_stack(s) if 9 <= r <= 15 else sub.early(s), 'rats')
        if s['HandToHand'] < min(hth, self.first) or (r >= self.critstart and s['HandToHand'] < hth):
            z = (mixed_training(s) if r >= self.critstart and f.level(s[(72, 55), 'T']) < 18 else None) or sc(s) or east_sc(s)
            if z:
                return (z, 'scarecrow')
            return (sub.early(s), 'rats')
        if s['Medicine'] < self.med and (not s['EatThem']):
            med = sr.medicine(s)
            if med:
                return (med, 'med')
        if r < self.critstart:
            return (single(s), 'rats')
        if not s['EatThem'] and r >= min(rod, 46):
            y = fisher(s)
            if y:
                return (y, 'fisher')
        if r < min(rod, 40) and f.level(s[(72, 55), 'T']) >= 10:
            d = max(double(s), key=lambda q: q.burns / (q.ticks + 25), default=None)
            if d:
                return (d, 'rats')
        if r < rod and (r < 46 or s['EatThem']) and (r >= 40):
            z = max(critters(s), key=lambda z: (z.burns + self.weight * z.tails) / (z.ticks + 25), default=None)
            if z:
                return (z, 'critters')
        return super().pick_late(s, rod, crit, hth)


def mixed_training(s):
    opts = []
    for b, m in [(2, 2), (2, 3), (3, 3), (3, 2), (4, 3)]:
        z = direct(s, b, m)
        if not z:
            continue
        z.run('DDDDDS')
        for burn in (0, 2, 3):
            y = z.copy().run('E' * burn + 'DDDE')
            if y.mana < y.mx - 220:
                y.run('E')
            y.run('WDDD')
            if y.failed:
                continue
            for n in [10, 8, 6, 4]:
                x = y.copy().run('T' * n + 'AA')
                if x.failed:
                    continue
                for theta in (3, 4):
                    a = x.copy().stat(0, theta, 99, 'ER').run('WWEESSAAAWWWWWEEEWWWW')
                    if a.failed:
                        continue
                    w = a.stat(0, theta, 99, 'R').run('AEAAAAAAEEESAA')
                    if w.failed:
                        continue
                    q = rf.hold(w, 10)
                    if q and q.trained:
                        opts.append(q)
                if opts:
                    break
    return max(opts, key=lambda z: (z.trained + 0.35 * z.burns) / (z.ticks + 30), default=None)


def critters(s):
    for b, m in ((0, 2), (1, 1), (1, 2), (2, 2), (2, 3), (3, 3)):
        x = direct(s, b, m)
        if not x:
            continue
        y = x.copy().run('DDDDDS')
        if y.failed:
            continue
        for burn in (6, 8, 9, 10):
            r = y.copy().run('E' * burn + 'DDD')
            if r.failed:
                break
            if r.mana < 640:
                r.run('E')
            if r.mana < 435:
                r.run('E')
            r.run('WDDD' + 'T' * 10 + 'AA')
            if r.failed:
                continue
            for add in range(max(0, 2 - b), min(4, 6 - b)):
                if b + add > 5:
                    continue
                for sp in range(m, 4):
                    q = r.copy().stat(b + add, sp, 99, 'TER')
                    if q.failed:
                        continue
                    if q.mana < 700:
                        q.run('WWEESS')
                    q.run('AAAWWWTTWW')
                    if q.failed:
                        continue
                    while q.mana < q.mx - 115 and q.used[f.MANA, 'E'] < 3 and (not q.failed):
                        q.run('E')
                    o = sub.consume(q.run('SSSSSSA'))
                    if o and (not o.failed) and o.tails:
                        yield o


def fisher(s):
    opts = []
    for m in range(3, 8):
        z = direct(s, 0, m)
        if not z:
            continue
        z.run('DDDSSSSSAAAAAAAEE').go((57, 59)).stat(0, 0, 99, 'R').go(f.FISH)
        if z.failed:
            continue
        while True:
            y = z.copy().run('R')
            if y.failed:
                break
            z = y
        if z.used[f.FISH, 'R']:
            opts.append(z)
    return max(opts, key=lambda z: (2 + z.used[f.FISH, 'R']) / (z.ticks + 25), default=None)


def burn_first_stack(z):
    if z.failed:
        return
    u = z.copy()
    while u.loot['rats'] and (not u.failed):
        u.run('E')
    if u.failed:
        u = Trial(z.s).run(u.keys)
    if u.burns:
        yield u
    if not u.loot['rats']:
        return
    while z.loot['rats'] and (not z.failed):
        if z.mana < 470:
            break
        z.run('E')
    while not z.failed and z.loot['rats']:
        if z.mana < 140:
            break
        y = z.copy().run('DDD')
        for n in (1, 2):
            y.run('E')
            v = sub.consume(y.copy().run('AAA'))
            if v and (not v.failed) and (v.burns > u.burns):
                yield v
                if not v.loot['rats']:
                    return
        z.run('E')


def direct_rats(s):
    a = Trial(s).run('WD' + 'T' * 10 + 'AAESS')
    if a.failed:
        return
    for m in (0, 1, 2, 3, 4):
        q = a.copy().stat(0, m, a.pts - m, 'RE')
        for p in ('DSTSS', 'WWEDSSSTSS'):
            z = q.copy().run(p)
            if not z.failed:
                break
        if z.failed:
            continue
        for k in range(3):
            z.run('E')
            if z.failed:
                break
            y = z.copy().run('DDDDDS')
            yield from burn_first_stack(y)
            if z.mana >= z.mx - 10:
                break


def single(s):
    a = sub.early(s)
    return max((a, *direct_rats(s)), key=lambda z: z.burns / (z.ticks + 42))


def single_candidates(s):
    r = s['RodentAffinity']
    for n in range(2, 7 if r < 10 else 8):
        z = Trial(s).run('WD' + 'T' * n + 'AAESS')
        if z.failed:
            continue
        opts = [(1, 0), (1, 1)]
        if r >= 11:
            opts.extend(((0, 1), (0, 0)))
        if r < 9:
            opts.extend(((2, 0), (2, 1)))
        for b, m in opts:
            if b + m > z.pts:
                continue
            y = z.copy().stat(b, m, z.pts - b - m, 'RTE').run('WWEDD')
            if y.failed:
                continue
            for count in [10, 9, 8] if r >= 12 else range(10, max(3, n), -1):
                v = y.copy().run('T' * (count - n) + 'AAESS')
                if v.failed:
                    continue
                for m2 in range(max(m, 1), 4):
                    if v.pts < m2 - m:
                        continue
                    q = v.copy().stat(b, m2, v.heart + v.pts + m - m2, 'RE')
                    for path in ('DSTSS', 'WWEDSSSTSS'):
                        w = q.copy().run(path)
                        if w.failed:
                            continue
                        while w.mana < w.mx - 100 and w.used[f.SOUTH, 'E'] < 3 and (not w.failed):
                            w.run('E')
                        w.run('DDDDDS')
                        yield from burn_first_stack(w)
                        break
                if count >= 9:
                    break


def split_stack(s):
    a = sub.early(s)
    if s['RodentAffinity'] < 3:
        return a
    return max((a, *single_candidates(s)), key=lambda z: z.burns / (z.ticks + 30))


def double(s):
    for b, m in ((0, 1), (0, 2), (1, 1), (1, 2), (2, 2), (2, 3), (3, 2), (3, 3)):
        u = direct(s, b, m)
        if not u:
            continue
        u.run('DDDDDS')
        if u.failed:
            continue
        y = u.copy()
        for i in (0, 2, 4, 6, 8, 10):
            if i:
                y.run('EE')
            if y.failed:
                break
            v = y.copy().run('DDD')
            if v.failed:
                break
            if v.mana < 550:
                v.run('E')
            if v.mana < 390:
                v.run('E')
            v.run('WDDD' + 'T' * 10 + 'AA')
            if v.failed:
                continue
            for sp in range(m, 5):
                w = v.copy().stat(0, sp, 99, 'ER')
                if w.failed:
                    continue
                for upgrade in ('', 'WWESS', 'WWEESS'):
                    q = w.copy().run(upgrade + 'AS')
                    if q.failed:
                        continue
                    while not q.failed and q.mana < q.mx - 210 and (q.used[f.EAST, 'E'] < 2):
                        q.run('E')
                    opt = sub.consume(q.run('AAA'))
                    if opt and opt.burns >= 16:
                        yield opt


def _first_heart(s, z):
    """Split the first fight without using fireflies on the first return."""
    prefix = 'WD' + 'T' * 10 + 'AAESS'
    if not z or z.failed or not z.keys.startswith(prefix + 'R'):
        return z
    tail = z.keys[len(prefix):]
    heart = len(tail) - len(tail.lstrip('R'))
    for count in (2, 3, 4, 5, 6, 7):
        q = Trial(s).run('WD' + 'T' * count + 'AASS')
        if q.failed:
            continue
        buy = min(q.pts, heart)
        q.run('R' * buy + 'WWDD' + 'T' * (10 - count) + 'AAESS' + tail[buy:])
        if not q.failed and q.ticks < z.ticks and q.mana >= 2:
            z = q
    return z


def _eastern_altar(s, z):
    """Spend XP from the first burns when crossing the second altar."""
    marker = 'WDDD' + 'T' * 10 + 'AA'
    if not z or z.failed or z.pos != f.FIRE or marker not in z.keys:
        return z
    old = z.keys
    start = old.index(marker) + 2
    end = start + len(marker) - 2
    q = Trial(s).run(old[:start])
    if q.failed or q.pos != (70, 55) or not q.pts:
        return z
    actions = ''
    for key in old[end:]:
        if key not in 'TER':
            break
        actions += key
    for key in 'RT':
        buy = min(actions.count(key), q.pts)
        if buy:
            keys = old[:start] + key * buy + old[start:end] + old[end:].replace(key, '', buy)
            alt = Trial(s).run(keys)
            if not alt.failed and alt.ticks < z.ticks and alt.mana >= 2:
                z = alt
    return z
