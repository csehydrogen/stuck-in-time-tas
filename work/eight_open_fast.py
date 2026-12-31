"""Alternative 1x opening with a second critter pair and early guard access."""
import eight_open as e
import sub_forest as sub
import sub_open as op
import ten_first as tf
from ten_earlier import Planner as Earlier
import tas_forest as f

def four(s):
    """Burn 8 or 10 rats before the next altar and collect both pairs of tails."""
    for b, m in [(0, 1), (1, 1), (1, 2), (2, 2), (3, 2)]:
        a = op.direct(s, b, m)
        if not a:
            continue
        a.run('DDDDDS')
        if a.failed:
            continue
        for n in [10, 8]:
            x = a.copy().run('E' * n + 'DDDEEWD')
            if x.failed:
                continue
            for b1 in [b + 1]:
                y = x.copy().stat(b1, 0, 99, 'TR').run('DD' + 'T' * 10 + 'AA')
                if y.failed:
                    continue
                for b2 in range(max(3, b1), 8):
                    for m2 in (2, 3):
                        q = y.copy().stat(b2, m2, 99, 'TER').run('WWEESSAAAWWWTTWW')
                        if q.failed:
                            continue
                        for xt in (0, 1):
                            z = q.copy().run('E' * xt + 'DDDTTAAA')
                            if z.failed:
                                continue
                            while not z.failed and z.mana < z.mx - 90 and (z.used[f.MANA, 'E'] < 3):
                                z.run('E')
                            v = sub.consume(z.run('SSSSSSA'))
                            if v and v.tails == 4:
                                yield v

class More(Earlier):

    def __init__(self, when=35, maxi=35):
        super().__init__(5, 0, 2, 18, 26)
        self.when = when
        self.maxi = maxi

    def _plan(self, s, rod, crit, hth):
        if s['RodentAffinity'] >= self.when and s['CritterAffinity'] < crit and (s['HandToHand'] >= hth):
            rats = max(0, (f.skillxp(rod) - s['RodentAffinity', 'xp']) / 55)
            tails = max(0, (f.skillxp(crit) - s['CritterAffinity', 'xp']) / 75)
            if tails * 5 + 19 >= rats or s['RodentAffinity'] >= self.maxi:
                z = max(four(s), key=lambda q: (q.burns + 4 * q.tails) / (q.ticks + 20), default=None)
                if z and z.burns == 20:
                    return (z, 'critters')
        if s['RodentAffinity'] >= 27 and s['RodentAffinity'] < self.when and (s['HandToHand'] >= hth):
            z = max(tf.double2(s), key=lambda z: z.burns / (z.ticks + 25), default=None)
            if z and z.burns == 20:
                return (z, 'rats')
        return super()._plan(s, rod, crit, hth)

class Planner(e.Planner):

    def __init__(self, when=35):
        self.prev = More(when, when)
