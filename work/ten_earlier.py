"""Offline adaptive forest policy for alternate Rodent and Critter targets.

Aim for a pair of tails on every trip once 20 rats and two tails per visit
would reach both targets together. Recompute from observed XP on each trip.
"""
import sub_rapid as sr
import ten_first as tf
from sub_rapid import f


class Earlier(tf.Planner):
    def _plan(self, s, rod, crit, hth):
        r = s['RodentAffinity']
        if (r < self.critstart or s['HandToHand'] < hth or r >= rod
                or not s['EatThem'] and r >= min(rod, 46)):
            return super()._plan(s, rod, crit, hth)
        rats = max(0, (f.skillxp(rod) - s['RodentAffinity', 'xp']) / 55)
        tails = max(0, (f.skillxp(crit) - s['CritterAffinity', 'xp']) / 75)
        if tails > 0 and (tails * 10 + 19 >= rats or r >= 40):
            z = max(tf.east2(s), key=lambda z: (z.burns + 4 * z.tails) / (z.ticks + 20), default=None)
            if not z or z.burns < 15:
                alternate = sr.route(s, 22)
                if alternate and alternate.tails:
                    z = alternate
            if z and z.tails:
                return z, 'critters'
        z = max(tf.double2(s), key=lambda z: z.burns / (z.ticks + 25), default=None)
        if z and z.burns == 20:
            return z, 'rats'
        return super()._plan(s, rod, crit, hth)


Planner = Earlier
