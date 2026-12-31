"""Offline XP sensitivity check from the archived Chancellor arrival.

The route is compiled once at the minimum familiarity gain. During replay
the moves, shopping, stat allocations and combat targets stay fixed. Recompute
mana, poison, damage, potion use and the speech gate for each XP stream.
"""
from random import Random
from live_policy import _planning, _select, rs
from live_policy_checks import SLOTS, read_snapshot
import neo_skip


class Trace(neo_skip.Rush):
    def __init__(self, a, pre):
        super().__init__(a, pre)
        self.actions = []

    def act(self, key, *args, **kwargs):
        self.actions.append((self.p, self.b, self.s, self.h, self.love, key, args, kwargs))
        return super().act(key, *args, **kwargs)


def replay(route, roll):
    actor = neo_skip.Rush(route.a, route.z)
    lowest = actor.hp
    for pos, body, spirit, heart, love, key, args, kwargs in route.actions:
        actor.hp = min(actor.maxhp, actor.hp + 2*(body - actor.b))
        actor.b, actor.s, actor.h = body, spirit, heart
        actor.p, actor.love = pos, love
        if pos == rs.c.NECRO and key == 'R' and args[0] == 15000:
            assert rs.late.level(actor.f(pos, 'S')) >= 70
        actor.roll = roll()
        actor.act(key, *args, **kwargs)
        if pos == rs.c.LIFE and key == 'E':
            actor.heals += 1
        lowest = min(lowest, actor.hp)
    assert actor.p == rs.late.FIRE and actor.love and actor.hp > 0 and actor.m > 0
    assert actor.path == route.path
    return round(actor.time, 2), round(actor.hp, 2), int(actor.m), round(lowest, 2)


def main():
    state = read_snapshot(SLOTS[733])[0]
    with _planning() as cfg:
        plan, _, _, end = _select(state, cfg)
        pre = end['_projection'].z
        for heart in (215, 230):
            route = neo_skip.trial(state, pre, Trace, 234, heart, 550, 640)
            if heart == 215:
                assert ''.join(route.path) == plan['keys']
            samples = [replay(route, lambda: gain) for gain in (14, 20, 26)]
            assert samples[0][:3] == (round(route.time, 2), round(route.hp, 2), int(route.m))
            for seed in range(1, 9):
                rng = Random(seed)
                samples.append(replay(route, lambda: round(rng.uniform(14, 26))))
            print(f'Heart {heart}, {len(samples)} passed, lowest HP {min(s[3] for s in samples)}')


if __name__ == '__main__':
    main()
