"""Compare two shopping orders from the same archived synthetic city state.

From the workspace root, run
    python -B work/tas_necro_compare.py

The only fixture is work/tas_chain_latest_300.json.gz. This is an offline
projection with fixed 20 familiarity and inferred permanent skill gains.
No game, UI, save, or live planner changes. Time excludes typing, planners,
and later route effects. It ends on the first projected Necromancer speech 10.
"""
from collections import Counter
from types import FunctionType

import tas_city as c
from tas_chain_test import city_xp, load_checkpoint

ITEMS = (c.MANA, c.BOOTS, c.LIFE, c.SWORD)
START = 300


def isolated_necro(extra_mana):
    """Share the route algorithm, but give its copy a local shopping policy."""
    def buy(z, original_order):
        # _town already purchased one mana potion before this shop visit.
        # Both branches use the same donations, gold checks, limits and prices.
        if extra_mana:
            order = [c.MANA, c.MANA, c.BOOTS, c.LIFE, c.SWORD, c.LIFE]
        else:
            order = [c.MANA]
            if z.v.lv((88, 70), 'T') < 6:
                order.append(c.MANA)
            order += [c.BOOTS] + [c.LIFE] * 5
        return c._shops(z, order)

    original = c._necro
    namespace = dict(original.__globals__, _shops=buy)
    return FunctionType(original.__code__, namespace, original.__name__,
                        original.__defaults__, original.__closure__)


def project(extra_mana):
    a = load_checkpoint(START, 'latest')
    choose = isolated_necro(extra_mana)
    baskets = Counter()
    ticks = 0
    label = 'Extra mana' if extra_mana else 'Baseline'
    for index in range(START + 1, START + 401):
        v = c.parse(a)
        assert v.lv(c.NECRO, 'R') < 10
        z = choose(v)
        if not z or not z.keys:
            raise RuntimeError(f'No modeled route at city loop {index}')
        # Count completed purchases, not the unfiltered wish list or potions
        # still held at the end of the loop. This includes the first purchase.
        basket = tuple(z.used[p, 'E'] for p in ITEMS)
        baskets[basket] += 1
        if index == START + 1:
            print(label, 'first basket', basket, 'gold left', z.gold, flush=True)
        ticks += z.ticks
        city_xp(a, v.rows, z, 20, spirit=True)
        if v.lv(c.NECRO, 'R') >= 10:
            print(label, 'through city loop', index, 'loops', index - START,
                  'game seconds', round(ticks / 60, 2), flush=True)
            for basket, n in sorted(baskets.items()):
                print('  purchased', basket, 'on', n, 'loops', flush=True)
            return index - START, ticks
    raise RuntimeError(f'{label} never reached projected Necromancer speech 10')


if __name__ == '__main__':
    print('OFFLINE estimate only. Basket order is (mana, boots, life, sword).')
    print('First mana is shared. Additional baseline order is mana, optional'
          ' mana if (88,70) F < 6, boots, up to 5 life.')
    print('Additional test order is mana, mana, boots, life, sword, life.'
          ' Purchases skip unaffordable or capped items.', flush=True)
    n0, t0 = project(False)
    n1, t1 = project(True)
    print('Difference', n0 - n1, 'loops and', round((t0 - t1) / 60, 2),
          'modeled game seconds saved')
