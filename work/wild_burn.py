"""Combine Elder speech training with the last two nests and four tails."""

import eight_head as eh
import sub_open as op
from sub_forest import f, rf


def combined(s):
    """Burn ten rats first, then four tails and seven rats en route to Elder."""
    for b, m in ((1, 1), (1, 2), (2, 2), (3, 2), (2, 3), (3, 3), (4, 2)):
        z = op.direct(s, b, m) or rf.stream(s, b, m)
        if not z:
            continue
        z.run('DDDDDS' + 'E' * 10 + 'DDDEEWDDD' + 'T' * 10 + 'AA')
        if z.failed:
            continue
        for hm, extra in ((3, 1), (3, 2), (4, 1), (5, 0), (4, 0),
                          (4, 2), (5, 1), (5, 2), (4, 3), (5, 3)):
            y = z.copy().stat(b + extra, hm, 99, 'TER')
            y.run('WWEESSAAAWWWTTWWEDDDTTAAAESSSSSSA' + 'E' * 11 + 'DWWWWWWEWWWW')
            if y.failed:
                continue
            y.stat(0, hm + 2, 99, 'ER').go((66, 46), 'E', (65, 45), 'TTT',
                                           (60, 46), 'EEE', (52, 48), 'EEE', f.ELDER, 'EEE')
            if y.failed:
                continue
            while True:
                q = y.copy().run('R')
                if q.failed:
                    break
                y = q
            if y.used[f.ELDER, 'R']:
                yield y


class Planner(eh.Planner):
    def pick_late(self, s, rod, crit, hth):
        if s['RodentAffinity'] >= 48 and s['PotionAffinity'] < 2 and s['HandToHand'] >= hth:
            rats = (f.skillxp(rod) - s['RodentAffinity', 'xp']) / 55
            tails = (f.skillxp(crit) - s['CritterAffinity', 'xp']) / 75
            if rats <= 250 and tails <= 60:
                if not s['EatThem']:
                    return super().pick_late(s, rod, 0, hth)
                if rats > 0 or tails > 0:
                    z = max(combined(s), key=lambda x: (x.used[f.ELDER, 'R'] + 2) / (x.ticks + 25),
                            default=None)
                    if z:
                        return z, 'elder'
        return super().pick_late(s, rod, crit, hth)
