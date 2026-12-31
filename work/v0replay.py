"""Offline replay of the fixed wg0 campaign using the keys in Ending3-wg0.jsonl.

python -B v0replay.py                         # compare final poison models
python -B v0replay.py --check                 # also verify loops 495..732
python -B v0replay.py --loop 641             # reconstruct from nearest fixture
python -B v0replay.py --loop 733 --poison 420

Functions accept decoded, in-memory pre-loop states. No UI, save discovery,
writes or route searches. The conservative city and castle model uses 14 for
in-loop familiarity, with the forecast's sampled XP applied between loops.
This is a projection, not a record of actual game progress or RNG.
"""
from collections import Counter
from contextlib import redirect_stdout
import csv
from functools import lru_cache
import io
import json
from math import ceil
from pathlib import Path
import random

import eight_open
import eight_town
import fast_city
import sub_west
import tas_chain_test as tt
import tas_city as city
import tas_forest as forest
import tas_late as late
import ten_cycle

OUT = Path(__file__).resolve().parent.parent / 'outputs'
ROOT = OUT / 'Ending3-wg0'
PREFIX = 912  # first recorded handoff, after 30 Chancellor kills
CH, NEC, FIRE = late.CH, late.NEC, late.FIRE
PORTALS = {city.SEWER: city.MINE, city.MINE: city.SEWER}
LEGEND = 'Offline projection of frozen keys. No menu, typing, save or recording time.'


@lru_cache(None)
def _records():
    with ROOT.with_suffix('.jsonl').open(encoding='utf-8-sig') as f:
        events = [None] + [json.loads(text) for text in f]
    with ROOT.with_suffix('.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = [None] + list(csv.DictReader(f))
    if len(events) != 734 or len(rows) != 734:
        raise ValueError('Expected the 733-loop wg0 archive.')
    for i in range(1, 734):
        if events[i]['loop'] != i or int(rows[i]['loop']) != i:
            raise ValueError('Inconsistent frozen key file')
        if len(events[i]['keys']) != int(rows[i]['steps']):
            raise ValueError('Inconsistent frozen action count')
    return events, rows


def _rng(index):
    # All wg0 action sequences before the final loop complete successfully.
    events, _ = _records()
    seed = json.loads((OUT / 'Ending3-wg0-pipeline.json').read_text(encoding='utf-8-sig'))['seed']
    source = random.Random(seed)
    for _ in range(sum(len(e['keys']) for e in events[1:index])):
        source.random()
    return lambda: round(source.uniform(14, 26))


def _stats(z):
    return dict(pos=list(z.pos), stats=[z.body, z.spirit, z.heart],
                hp=round(z.hp, 6), mana=round(z.mana, 6), steps=len(z.keys),
                ticks=z.ticks, seconds=round(z.ticks / 60, 6), error=z.failed or None)


def _delta(result, index):
    row = _records()[1][index]
    result['delta_archive'] = {k: round(result[k] - float(row[name]), 6)
                               for k, name in [('hp','HP'), ('mana','MP'), ('seconds','game_s')]}
    result['match'] = (all(abs(v) <= .002 for v in result['delta_archive'].values())
                       and result['stats'] == [int(row[k]) for k in ('Body','Spirit','Heart')]
                       and (result['error'] or 'ok') == row['end']
                       and result['steps'] == int(row['steps']))
    return result


def _city(a, keys, kind):
    # Keep all model handoffs from the frozen policy, without selecting a route.
    v = city.parse(a)
    if kind == 'Sewer':
        i = keys.index('TTTTTTTTTTAA', 16) + 12
        q = forest.Route(v.s).run(keys[:i])
        if q.failed:
            return q
        z = eight_town.Strong(v, q)
        if q.loot['key']:
            z.opened.add('OldManGate')
        return z.go(keys[i:])
    if keys.startswith('WDTTTTAA'):
        i = keys.index('DDDTTAAAEEWWWW') + 14
        return fast_city.Fast(v, forest.Route(v.s).run(keys[:i])).go(keys[i:])
    if kind == 'NecroTalk':
        i = keys.index('DDDTTAAAEEWWWW') + 14
        z = eight_town.Collect(v).go(keys[:i])
        z.__class__ = eight_town.Full
        return z.go(keys[i:])
    return ten_cycle.Round(v).go(keys)


def _prior(a, index, roll, advance=False):
    event = _records()[0][index]
    kind, text = event['kind'], event['keys']
    if kind == 'guards':
        s = sub_west.parse(a)
        before = forest.level(s[forest.GUARD,'R'])
        if advance:
            s, z = eight_open.replay(s, text, roll)
            s['SpiritControl','xp'] += tt.ff_xp(z)
            s['SpiritControl'] = forest.skilllevel(s['SpiritControl','xp'])
            if before >= 15 and z.talks:
                s['RodentCape'] = 1
            tt.update_forest(a, city.parse(a).rows, s, z)
            if before >= 20 and z.talks and z.loot['booze']:
                a['PlayerData']['HasPassword'] = True
        else:
            z = eight_open.West(s, roll).run(text)
    else:
        z = _city(a, text, kind)
        if advance and not z.failed:
            with redirect_stdout(io.StringIO()):
                tt.city_xp(a, z.v.rows, z, roll, True)
    return _delta(dict(loop=index, kind=kind, planned=len(text), **_stats(z)), index)


def prestate(index):
    """Return an independent synthetic state immediately before loop index."""
    if not 495 <= index <= 733:
        raise ValueError('Expected loop 495 through 733')
    n = next(k for k in range(index-1, 493, -1) if tt.checkpoint_path(k, 'wg0').is_file())
    a = tt.load_checkpoint(n, 'wg0')
    roll = _rng(n+1)
    for i in range(n+1, index):
        row = _prior(a, i, roll, advance=True)
        if not row['match']:
            raise ValueError(('intermediate replay diverged', row))
    return a


def replay_loop(a, index):
    """Replay one wg0 loop from a caller-supplied pre-loop state, without mutation."""
    if index == 733:
        return replay_final(a)
    if not 495 <= index <= 732:
        raise ValueError('Expected loop 495 through 733')
    return _prior(a, index, _rng(index) if index <= 515 else 14)


def check_prior():
    a = tt.load_checkpoint(494, 'wg0')
    roll = _rng(495)
    failures, states = [], []
    for i in range(495, 733):
        r = _prior(a, i, roll, advance=True)
        if not r['match']:
            failures.append(r)
        if tt.checkpoint_path(i, 'wg0').is_file():
            if a != tt.load_checkpoint(i, 'wg0'):
                raise ValueError(('checkpoint divergence', i))
            states.append(i)
    return dict(loops=238, matches=238-len(failures), mismatches=failures, checkpoint_matches=states)


def _clock(value, speed, ticks, cost):
    """Game step 1161 charges net mana, zeroing the air clock at each crossing."""
    hits = 0
    for i in range(ticks):
        value += speed if i + 1 < ticks else cost - (ticks-1)*speed
        if value >= 600:
            value = 0
            hits += 1
    return value, hits


def _toxic(p):
    return p[0]*16 < 332 and 353 < p[1]*16 < 650


class Frozen(late.Journey):
    """Interpret the stored suffix directly, preserving the forecast's cost model."""

    def __init__(self, a, z, mode, air):
        pre = z.info('Castle approach', 'Frozen route')
        pre['ready'] = True
        super().__init__(a, pre, roll=14)
        self.nch = z.used[CH,'T']
        for (p,k), amount in z.x.items():
            if amount:
                action = {'T':'F','E':'I','R':'S','C':'C'}[k]
                self.fam[p, action] = self.base(p, action) + amount
        self.mode = mode
        self.air = air
        self.deadline = z.arrival
        self.purchased = z.used[city.LIFE,'E']
        self.gold = z.gold
        self.crystals_hit = set()
        self.items = set()
        self.done = False
        self.n = PREFIX
        self.low_hp = self.hp
        self.low_mana = self.m
        self.poison_hits = self.potions_used = self.one_tick = 0
        self.by_action = Counter()
        self.audit = []

    def hit(self, damage):
        before = self.heals
        super().hit(damage)
        self.potions_used += before - self.heals
        self.low_hp = min(self.low_hp, self.hp)

    def state(self, name):
        row = dict(name=name, step=self.n, seconds=round(self.time, 4), pos=list(self.p),
                   hp=round(self.hp, 4), mana=round(self.m, 4), stats=[self.b,self.s,self.h],
                   fights=self.nch, heals=self.heals, poison_hits=self.poison_hits)
        self.audit.append(row)

    def act(self, ch, base, *args, **kwargs):
        key = {'T':'F','R':'S','E':'I'}.get(ch,'C')
        speed = self.speed()
        cost = self.predict(self.p, key, base)
        ticks = max(1, ceil(cost/speed))
        if self.mode == 'effective':
            # Zero the inherited tick-rounded charge. Advance the separate
            # air clock below using the mana left after the final tick refund.
            self.poison = -ticks*speed
        elif _toxic(self.p):
            self.poison_hits += int((self.poison + ticks * speed) // 600)
        super().act(ch, base, *args, **kwargs)
        self.low_mana = min(self.low_mana, self.m)
        self.by_action[key] += ticks
        self.one_tick += int(ticks == 1)
        if self.mode == 'effective':
            for i in range(ticks):
                self.air += speed if i+1 < ticks else cost-(ticks-1)*speed
                if self.air >= 600:
                    self.air = 0
                    pos = self.p
                    if i+1 == ticks and ch in city.DIRECT:
                        dx,dy = city.DIRECT[ch]
                        pos = pos[0]+dx,pos[1]+dy
                    if _toxic(pos):
                        self.poison_hits += 1
                        self.hit(1)

    def step(self, key):
        self.n += 1
        p = self.p
        tile = city.tr.elements.get(p)
        if key in city.DIRECT:
            dx, dy = city.DIRECT[key]
            q = p[0]+dx, p[1]+dy
            if city._blocked(q, self.passages) or (tile in late.BLOCK and p not in self.defeated):
                raise late.Budget('blocked movement')
            self.act(key, city.tr.crossing(p, self.boots, self.research, p in self.defeated))
            self.p = q
        elif tile == 'AltarGreen':
            self.point(key)
        elif key == 'E' and p in PORTALS:
            if late.level(self.f(city.SEWER, 'I')) < 20:
                raise late.Budget('sewer')
            self.act('E', 800)
            self.p = PORTALS[p]
        elif key == 'T' and p == CH:
            self.ch()
        elif key == 'T' and p == city.ASSASSIN:
            self.act('T', 15000, 1.3)
            self.gold += 10
        elif key == 'E' and p in (city.LIFE, city.BOOTS):
            if self.gold < city.SHOP[p] or (p == city.LIFE and self.purchased >= 5):
                raise late.Budget('shop')
            self.act('E', 250)
            self.gold -= city.SHOP[p]
            if p == city.LIFE:
                self.purchased += 1
                self.heals += 1
            else:
                self.boots = True
        elif key == 'R' and p == NEC:
            if 'wine' in self.items:
                if late.level(self.f(NEC, 'S')) < 70:
                    raise late.Budget('insufficient speech')
                self.act('R', 15000)
                self.love = True
                self.passages.add('KingDemon')
                self.state('Love')
            else:
                self.act('R', 300)
                self.chats += 1
        elif key == 'E' and tile == 'CastleMaps':
            if self.ed[p]['Xtra'] + self.book_spend[p] >= 100:
                raise late.Budget('map shelf exhausted')
            self.act('E', 200)
            self.research += 1
            self.book_spend[p] += 1
        elif key == 'T' and tile in late.BLOCK:
            self.act('T', *late.BLOCK[tile])
            self.defeated.add(p)
        elif key == 'T' and p == city.CAPORAL:
            n = self.used[p, 'F']
            self.act('T', (7000,13000,30000,45000)[n], (.5,1,1.5,2.5)[n], rate=46.66)
            if n == 3:
                self.bosses.add(p)
                self.state('Caporal')
        elif key == 'T' and p in (city.SAMURAI, NEC, late.QUEEN):
            if p == late.QUEEN:
                self.act('T', 30000, 2, 5000, 15000)
            else:
                self.act('T', 10000 if p == city.SAMURAI else 35000, 3)
            self.bosses.add(p)
        elif key == 'T' and p in late.CRYSTALS:
            if len(self.bosses) != 4:
                raise late.Budget('missing blood')
            self.act('T', 600000)
            self.crystals_hit.add(p)
            self.state('Crystal ' + str(len(self.crystals_hit)))
            if len(self.crystals_hit) == 4:
                self.fuse = True
                self.passages.add('SecretPassageMountain')
        elif key == 'E' and p in ((14,28), (45,10), (47,7), CH, (55,66)):
            cost, item = {(14,28):(350,'slug'), (45,10):(300,'amulet'), (47,7):(200,'lever'),
                          CH:(2500,'key'), (55,66):(150,'wine')}[p]
            if item == 'slug' and not self.fuse:
                raise late.Budget('closed time stream')
            if item == 'key' and 'amulet' not in self.items:
                raise late.Budget('missing amulet')
            self.act('E', cost)
            self.items.add(item)
            if item == 'lever':
                self.passages.update(('SecretPassageLeft', 'SecretPassageRight'))
            elif item == 'key':
                self.passages.add('KingDoor')
            self.state(item)
        elif key == 'T' and p == late.KING and self.love:
            self.act('T', 100000, 3, rate=53.33)
            self.defeated.add(p)
            self.state('King')
        elif key == 'E' and p == FIRE:
            if not self.love or late.KING not in self.defeated or 'slug' not in self.items:
                raise late.Budget('third ending conditions unmet')
            self.act('E', 5000)
            self.done = True
            self.state('Ending 3')
        else:
            raise late.Budget(f'unrecognized {key} on {tile}')

def replay_final(a, *, mode='effective', initial_toxin=0):
    """Execute exactly #733 at 1x. initial_toxin describes the unknown clock on GO."""
    if mode not in ('effective', 'archive') or not 0 <= initial_toxin < 600:
        raise ValueError('mode must be archive/effective and the air clock in [0,600)')
    event = _records()[0][733]
    keys = event['keys']
    z = ten_cycle.Round(city.parse(a))
    air = float(initial_toxin)
    minimum_hp = z.hp
    for step, key in enumerate(keys[:PREFIX], 1):
        before, cost, speed = z.ticks, z.spent, 1 + .3*z.heart
        try:
            z.go(key)
        except (ValueError, KeyError) as err:
            z.failed = str(err)
        minimum_hp = min(minimum_hp, z.hp)
        if z.failed:
            return _delta(dict(loop=733, kind='Finish', mode=mode, planned=len(keys),
                               failed_step=step, **_stats(z)), 733)
        air, _ = _clock(air, speed, z.ticks-before, z.spent-cost)
    if z.pos != CH or z.used[CH,'T'] != 30 or 'CastleDoor' not in z.opened:
        raise ValueError('The frozen prefix no longer reaches the expected handoff.')
    j = Frozen(a, z, mode, air)
    j.state('Chancellor')
    error = None
    try:
        for key in keys[PREFIX:]:
            j.step(key)
        if not j.done or ''.join(j.path) != keys:
            raise late.Budget('incomplete key stream')
    except (late.Budget, ValueError, KeyError) as exc:
        error = str(exc)
    result = dict(loop=733, kind='Finish', mode=mode, planned=len(keys), steps=j.n,
                  pos=list(j.p), ticks=round(j.time*60), seconds=round(j.time,6),
                  stats=[j.b,j.s,j.h], hp=round(j.hp,6), mana=round(j.m,6),
                  error=error, failed_step=j.n if error else None, ending=j.done,
                  prefix_ticks=z.ticks, prefix_min_hp=round(minimum_hp,4),
                  prefix_min_mana=round(z.low,4), assassin_spend=z.arrival,
                  late_min_hp=round(j.low_hp,4), late_min_mana=round(j.low_mana,4),
                  late_one_tick=j.one_tick, late_ticks=dict(j.by_action), heals_left=j.heals,
                  late_potions_used=j.potions_used, poison_hits=j.poison_hits,
                  initial_toxin=initial_toxin if mode == 'effective' else None,
                  prefix_air=round(air,4) if mode == 'effective' else None,
                  speech=late.level(j.f(NEC,'S')), kills=j.nch,
                  maps=j.research, checkpoints=j.audit)
    return _delta(result, 733)


def compare_poison(a, *, initial_toxin=0):
    """Compare original and refunded-mana poison clocks with identical frozen keys."""
    old = replay_final(a, mode='archive')
    new = replay_final(a, mode='effective', initial_toxin=initial_toxin)
    fields = ('seconds','ticks','hp','mana','late_min_hp','heals_left','poison_hits')
    return dict(note=LEGEND, archive=old, effective=new,
                effective_minus_archive={k: round(new[k]-old[k], 6) for k in fields if k in new and k in old})


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--loop', type=int, default=733)
    parser.add_argument('--poison', type=float, default=0)
    args = parser.parse_args()
    out = {}
    if args.check:
        out['prior'] = check_prior()
    a = prestate(args.loop)
    if args.loop == 733:
        out.update(compare_poison(a, initial_toxin=args.poison))
    else:
        out.update(replay_loop(a, args.loop))
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main()
