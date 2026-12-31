"""Validate the v0.1 ending detour using the archived loop 733, offline only.

Run python -B v0gate.py to compare the original and patched routes. Uses the
archived pre-loop state and, separately, the observed gate failure's permanent
progress and HP. Neither snapshot includes current mana or potion inventory.
No saves, route files or game data are modified.
"""
import json
import zlib

import v0alt
import v0replay as r

ARCHIVE = r.OUT / 'Ending3-v0-live' / 'e' / '733'
START, END = 25155, 25178
OLD_GATE = (54, 50)
CRITTER = (57, 55)
BLOOD = {(11,30): r.city.SAMURAI, (11,26): r.city.CAPORAL,
         (15,26): r.NEC, (15,30): r.late.QUEEN}


def snapshot(name):
    if name not in ('entered', 'after'):
        raise ValueError(name)
    raw = zlib.decompress((ARCHIVE / (name + '.save')).read_bytes())
    return json.loads(raw.rstrip(b'\0'))


def corrected(keys=None):
    """Return the ordinary WASDTER sequence. Do not change the original."""
    base = r._records()[0][733]
    if keys is not None:
        base = dict(base, keys=keys)
    fixed = v0alt.corrected(base)['keys']
    if len(fixed) != len(base['keys']) or fixed[:START] != base['keys'][:START] or fixed[END:] != base['keys'][END:]:
        raise ValueError('The v0.1 splice changed other actions.')
    return fixed


def prefix(a, text, air=0.0):
    """Trace defensive gear and the single old key using actual pawn rules."""
    z = r.ten_cycle.Round(r.city.parse(a))
    key, opened = False, False
    obtained, sold = [], []
    for n, action in enumerate(text[:r.PREFIX], 1):
        p = z.pos
        ticks, spent, v = z.ticks, z.spent, 1 + .3 * z.heart
        if p == OLD_GATE and action in r.city.DIRECT and not opened:
            if not key:
                raise r.late.Budget('closed Old Man gate')
            opened, key = True, False
        z.go(action)
        if z.failed:
            raise r.late.Budget(f'prefix failed at {n} on {p}: {z.failed}')
        if p == CRITTER and action == 'T':
            key = True
            obtained.append(n)
        if p == r.city.PAWN and action == 'E' and key:
            # Scripts 577 and 578 sell item 88 on every Pawn interaction.
            key = False
            z.gold += 3
            sold.append(n)
        if not opened and not key:
            z.opened.discard('OldManGate')
        air, _ = r._clock(air, v, z.ticks-ticks, z.spent-spent)
    if z.pos != r.CH or z.used[r.CH,'T'] != 30:
        raise ValueError('Unexpected prefix')
    j = r.Frozen(a, z, 'effective', air)
    if not opened and not key:
        j.passages.discard('OldManGate')
    return j, dict(key_at=obtained, sold_at=sold, key_kept=key, already_open=opened)


def reconcile(j, observed):
    """Apply only permanent progress and measured HP to the rerouted section.

    The branch point is 19 movement commands before the original failure.
    Those steps did not include combat, interactions or any stat spending.
    Ignore extra crossing XP on the discarded path and keep projected mana.
    """
    data = observed['PlayerData']
    if [j.b,j.s,j.h] != [data['Body'],data['Spirit'],data['Heart']]:
        raise ValueError('Saved state is from a different point')
    j.hp = data['CurrentHealth']
    j.research = int(data['MountainMapResearch'])
    j.skill = {name:int(detail['Lvl']) for name,detail in observed['SkillsData']['Skills'].items()}
    for row in observed['ElementData']:
        p = row['X'], row['Y']
        if p == r.NEC:
            j.fam[p, 'S'] = row['SXp']
        if p == r.CH:
            j.fam[p, 'F'] = row['FXp']
    if not all('KilledChara' in observed['StoryData'][i]['_storyOrder'] for i in (3,7,8)):
        raise ValueError('Missing a confirmed blood fight')


def replay(a=None, text=None, *, observed=None, initial_toxin=0, heals=None, mana=None):
    """Compare gates, poison and ending conditions. Supply a decoded pre-loop dict."""
    if a is None:
        a = snapshot('entered')
    if text is None:
        text = corrected()
    j, key = prefix(a, text, initial_toxin)
    branch = None
    error = None
    milestone = []
    for n, action in enumerate(text[r.PREFIX:], r.PREFIX+1):
        try:
            if n == START+1:
                if j.p != (67,48):
                    raise ValueError('detour start')
                if observed is not None:
                    reconcile(j, observed)
                if heals is not None:
                    j.heals = heals
                if mana is not None:
                    j.m = mana
                j.state('Detour start')
                branch = j.audit[-1]
            if action == 'T' and j.p in BLOOD and BLOOD[j.p] not in j.bosses:
                raise r.late.Budget('missing blood for crystal')
            if action in r.city.DIRECT:
                dx,dy = r.city.DIRECT[action]
                dest = j.p[0]+dx,j.p[1]+dy
                tile = r.city.tr.elements.get(dest)
                if dest == OLD_GATE and tile not in j.passages:
                    raise r.late.Budget('Old Man gate is closed')
                if tile in r.city.tr.conditional_walls and n > START:
                    milestone.append((n,tile))
            j.step(action)
            if n == END and text[START] == 'S' and j.p != (52,52):
                raise ValueError('detour did not rejoin')
        except (r.late.Budget, KeyError, ValueError) as exc:
            error = dict(step=n, pos=list(j.p), key=action, reason=str(exc))
            break
    return dict(ending=j.done and not error and ''.join(j.path) == text, failure=error,
                length=len(text), key=key, checkpoint=branch, measured_stats=observed is not None,
                seconds=round(j.time,3), hp=round(j.hp,4), mana=round(j.m,4), heals=j.heals,
                speech=r.late.level(j.f(r.NEC,'S')), poison_hits=j.poison_hits,
                crystal_count=len(j.crystals_hit), opened=milestone, events=j.audit)


def main():
    a, obs = snapshot('entered'), snapshot('after')
    before = replay(a, r._records()[0][733]['keys'])
    after = replay(a)
    anchored = replay(a, observed=obs)
    if not before['failure'] or before['failure']['step'] != 25174:
        raise ValueError('The original route did not reproduce the archived failure.')
    if not after['ending'] or not anchored['ending']:
        raise ValueError('The patched ending route did not pass both projections.')
    def brief(x):
        return {k:v for k,v in x.items() if k not in ('events','opened')}
    print(json.dumps(dict(original=brief(before), corrected=after,
                          with_observed_stats=brief(anchored)), indent=2))


if __name__ == '__main__':
    main()
