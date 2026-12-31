"""Offline ranking for the western guard path in eight_open.

Run python -B neo_pwd.py 124 for the simulation from checkpoint ek0.505.
Import and call install() after eight_run.setup to select the same ranking.
No change to movement, XP, unlock rules, or the handling of inventory.
"""
import random
import sys
import time
import eight_open as e
import tas_chain_test as tt


def allocation(z):
    return z.heart, z.spirit, z.pts + z.body, z.sword


def rank_first(opts, key=allocation):
    """Keep the quicker early altar purchase when surplus HP has little value."""
    table = {}
    for z in opts:
        if z.failed:
            continue
        signature = key(z)
        value = z.mana + z.pots * 650 + min(4, z.hp) * 100 + z.hp * 4 - z.ticks * .40
        if signature not in table or value > table[signature][0]:
            table[signature] = (value, z)
    return [z for _, z in table.values()]


def install():
    """Select this ranking for the current process's western search."""
    e.sortpool = rank_first


def benchmark(seed=124):
    install()
    s = e.w.parse(tt.load_checkpoint(505, 'ek0'))
    rng = random.Random(seed)
    def roll():
        return round(rng.uniform(14, 26))
    total = 0
    clock = time.perf_counter()
    for visit in range(1, 50):
        before = e.level(s[e.GUARD, 'R'])
        z = e.route(s)
        if not z:
            raise RuntimeError('No available western approach')
        s, z = e.replay(s, z.keys, roll)
        assert not z.failed and z.hp > 0 and z.mana > 0
        s['SpiritControl', 'xp'] += tt.ff_xp(z)
        s['SpiritControl'] = e.f.skilllevel(s['SpiritControl', 'xp'])
        total += z.ticks / 60
        if before >= 20 and z.talks and z.loot['booze']:
            print(seed, visit, round(total, 2), s['SpiritControl'],
                  round(time.perf_counter() - clock, 2), flush=True)
            return total
    raise RuntimeError('Guard training did not finish')


if __name__ == '__main__':
    benchmark(int(sys.argv[1]) if len(sys.argv) > 1 else 124)
