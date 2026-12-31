"""Offline east approach after Password, including low-cost practice trips.

Only the supplied synthetic state is inspected. Runs use ordinary movement
keys. The score is a search heuristic, with 14 XP per roll within each trip.
"""
from math import ceil

import fast_city as fc
import tas_city as c
from rapid_city import sewer as default_sewer
from fast_city import (f, BEAST, BAT, WOLF, EAST, ALTAR, FLY, MINE, ELDER, SEWER,
                       VILLAGERS, PAWN, MANA, CITY_ALTAR)


def _prune(candidates, group, score):
    best = {}
    for route in candidates:
        key = group(route)
        if key not in best or score(route) > score(best[key]):
            best[key] = route
    return best.values()


def _altars(v):
    # Gain the old man's key (and the critter XP), then take both rat stacks.
    for early_heart in (0, 2, 4):
        start = f.Route(v.s).run('WD' + 'T' * 10 + 'AAESS')
        start.stat(b=6, s=3, h=early_heart, order='RET')
        start.run('DSTSSEEAAAATDDDDEDDDDWWESSDDDDSEEWDDD' + 'T' * 10 + 'AA')
        if start.failed:
            continue
        for heart in range(early_heart, early_heart + 3):
            for spirit in (6, 7, 8):
                y = start.copy().stat(b=99, s=spirit, h=heart, order='ERT')
                if y.failed or y.heart < heart:
                    continue
                # Start the shield-aware model at the instant the cape unlocks.
                z = fc.Fast(v, y)
                z.opened.add('OldManGate')
                z.go('WWEESSAAAWWWTTWWE', (70, 50), 'TT', f.MANA, 'EE', ALTAR)
                if not z.failed:
                    yield z, spirit


def _supply(v):
    for z, initial_spirit in _altars(v):
        for spirit in range(max(7, initial_spirit), min(12, z.pts + z.spirit) + 1):
            w = z.copy().stats(b=99, s=spirit, order='ET')
            w.go((66, 46), 'E', MINE, 'TTT', FLY)
            if w.failed:
                continue
            # Delay part of the refill until after the three potion trades.
            for count in (1, 2):
                u = w.copy().go('E' * count, (52, 48), 'EEE', ELDER, 'EEE',
                                FLY, 'E' * (3 - count))
                if u.failed:
                    continue
                for north in (True, False):
                    q = u.copy()
                    if north:
                        q.go((60, 50), 'EE')
                    q.go((71, 44), 'E', (79, 52))
                    if not q.failed:
                        yield q


def _cross(v):
    sources = _prune(_supply(v), lambda z: (z.body, z.spirit, z.heart),
                     lambda z: z.bank() + max(z.hp - 10, 0) * 104 - .1 * z.ticks)
    for z in sources:
        for heal in (False, True):
            q = z.copy()
            if heal:
                q.heal(q.pos)
            else:
                q.go('EEE')
            q.go((80, 56), 'E', (82, 56), 'T', (86, 58), 'TT')
            if q.failed:
                continue
            for bat in (True, False):
                w = q.copy()
                if bat:
                    w.go(BAT, 'T')
                w.go(WOLF, 'T', EAST)
                if not w.failed and w.hp > .35:
                    yield w


def _reach(v):
    sources = _prune(_cross(v), lambda z: (z.heart, z.spirit, z.pts + z.body),
                     lambda z: z.bank() + z.hp * 17 - .08 * z.ticks)
    for q in sources:
        for body in range(max(11, q.body), min(18, q.pts + q.body) + 1):
            base = q.copy().stats(b=body, s=99, order='TE')
            for extra_tail in (False, True):
                w = base.copy()
                if extra_tail:
                    # The ninth tail brings the guaranteed sale up to 24 gold.
                    w.go((96, 57), 'T')
                w.go((97, 56), 'EE', (96, 55), 'EE').heal((94, 55)).go(BEAST, 'T')
                if not w.failed and w.hp > .5:
                    yield w


def _shops(z, limit):
    for extra in (0, 1, 2, 3):
        y = z.copy()
        for p in (VILLAGERS[2], VILLAGERS[1], VILLAGERS[3])[:extra]:
            y.go(p, 'T')
        y.go(PAWN, 'E', MANA)
        if y.failed or y.hp < .5:
            continue
        c._shops(y, [MANA] * 5)
        y.go(CITY_ALTAR).stats(h=99)
        if y.failed:
            continue
        q = c.advance(y, SEWER, 'E', limit)
        if q.used[SEWER, 'E']:
            yield q


def sewer(v):
    """Return an ordinary city Run. Warmups learn the first shop approach."""
    limit = max(1, ceil((2175 - v.xp(SEWER, 'E')) / 20))
    groups = _prune(_reach(v), lambda z: (z.heart, int(z.hp / 3), z.loot['tails']),
                    lambda z: z.bank() - .1 * z.ticks + z.hp * 3)
    good, warm = [], []
    for z in groups:
        y = z.copy().go(VILLAGERS[2], PAWN, SEWER)
        if not y.failed:
            y = c.advance(y, SEWER, 'E', limit)
            if y.used[SEWER, 'E']:
                good.append(y)
        # Before shops become affordable, prioritize speed and one early
        # Spirit Control level. The simulation retains the final failed move.
        bonus = 500 if z.burned['SpiritControl'] and v.skills['SpiritControl'] < 1 else 0
        warm.append((min(800, z.bank()) - .35 * z.ticks + bonus, y))
        if z.bank() > 2150:
            good.extend(_shops(z, limit))
    if good:
        return max(good, key=lambda z: (z.used[SEWER, 'E'] ** 1.1 / z.ticks, z.hp))
    if warm:
        return max(warm, key=lambda pair: pair[0])[1]
    return default_sewer(v)
