"""One-loop Stuck in Time planner for the ordinary keyboard controller.

Call decide(decoded_snapshot) after the tutorial or a completed loop. predict
is optional speculative input only. Always recheck with a fresh decide before GO.
This module neither opens a character save nor sends game input. It loads the
existing local terrain model and numeric policy settings, never an action log.
"""
from bisect import bisect_right
from contextlib import contextmanager
from pathlib import Path
from threading import RLock
import json
import math
import re
import wild_run
import rapid_sim as rs
import sub_pipe

_POLICY = Path(__file__).resolve().parents[1] / 'outputs/Ending3-forest/policy.json'
_LOCK = RLock()
_SETTINGS = None
_ACTIONS = {
    'rats':'Hunt rats and burn the loot', 'fisher':'Learn Eat Them',
    'scarecrow':'Train Hand to Hand', 'critters':'Hunt critters and rats',
    'elder':'Visit the Elder and train Potion Affinity', 'west':'Reach the western guards',
    'guards':'Bring wine and learn the password', 'Potions':'Train Potion Affinity',
    'Mine':'Train the mine entrance', 'East':'Reach the eastern route',
    'Sewer':'Unlock the sewer', 'Forge':'Train at the blacksmith',
    'Caporal':'Learn Mana Kill', 'Mana3':'Improve Mana Kill',
    'Priest':'Raise maximum health', 'Return sewer':'Unlock the return passage',
    'Town':'Burn hats for Villager Affinity', 'SamuraiTalk':'Talk to the Samurai',
    'Samurai':'Train Defense Efficiency', 'Swamp':'Cross the swamp',
    'Necro':'Reach the Necromancer', 'NecroTalk':'Learn Ghost Vision',
    'Ghost':'Speak to the Chancellor’s ghost', 'Boxes':'Clear the approach to the castle',
    'Fallback':'Practice the castle approach', 'Assassin':'Defeat the Assassin',
    'Chancellor':'Train on the Chancellor', 'Castle':'Practice the castle route',
    'Altar':'Farm stat points at the altar', 'Finish':'Defeat the King and burn the slug',
}

def _setup():
    global _SETTINGS
    if _SETTINGS is None:
        _SETTINGS = wild_run.setup(**json.loads(_POLICY.read_text(encoding='utf-8-sig')))
    return _SETTINGS


@contextmanager
def _planning():
    # The legacy simulator installs the forest, town and castle strategies once.
    # Serialize them and do not carry cached route costs between snapshots.
    with _LOCK:
        cfg = _setup()
        previous = rs.c._report
        paths = rs.city._paths
        def handoff(z):
            report = previous(z)
            # The training model marks the gate as soon as the key is looted.
            # Pawn sells the key. Only a gate already crossed stays open.
            if z.used[rs.c.PAWN,'E'] and not z.used[(54,50),'C']:
                report['opened'] = [x for x in report.get('opened',()) if x != 'OldManGate']
            return report
        rs.city._paths = {}
        rs.c._report = handoff
        try:
            yield cfg
        finally:
            rs.c._report = previous
            rs.city._paths = paths


def _reason(a, kind):
    s = a['SkillsData']['Skills']
    def level(k):
        return int(s.get(k,{}).get('Lvl',0))
    if not a['PlayerData']['HasPassword']:
        if kind == 'guards':
            return 'Password pending. Guard speech level %d.' % rs.f.level(rs.f.parse(a)[rs.f.GUARD,'R'])
        return ('Rodent %d/52, Critter %d/21, Hand to Hand %d/7, Eat Them %d/1, Potion Affinity %d/2.'
                % tuple(level(k) for k in ('RodentAffinity','CritterAffinity','HandToHand','EatThem','PotionAffinity')))
    if not a['PlayerData'].get('ChancelorGhostHasSpoken'):
        return ('Mana Kill %d/4, Villager %d/12, Defense Efficiency %d/7, Ghost Vision %d/1.'
                % tuple(level(k) for k in ('ManaKill','VillagerAffinity','DefenseEfficiency','GhostVision')))
    if kind == 'Finish':
        return 'The projected route includes all four crystals, the slug, love, the King and the bonfire.'
    return 'Castle access unlocked. Testing the Chancellor and the return trip to the altar.'


def _finish_cost(plan):
    """Estimate the final edit and GO in wall seconds for this PC.

    The v0 editor stalled as its list grew. Price Shift+10 taps by how many
    distinct runs have been entered (c/733 and e/733), then scale the GO by
    the measured f/733 time to first ending. The city prefix is shared.
    """
    breaks = (414, 571, 637, 715, 972, 1103, 1356, 1382)
    rates = (.088, .150, .203, .454, .450, 1.014, .537, .633, .769)
    seconds = plan['seconds'] * (1541.0 / 1463.95)
    for i, run in enumerate(re.finditer(r'(.)\1*', plan['keys'])):
        tens, singles = divmod(len(run[0]), 10)
        seconds += (tens + singles) * rates[bisect_right(breaks, i)]
    return seconds


def _shorter_finish(a, original):
    """Try the lower-input profiles from the exact same simulated arrival."""
    import neo_skip
    base = original.get('_projection')
    if not isinstance(base, neo_skip.Agile) or rs.late.has_crystals(a):
        return original
    old_cost = _finish_cost(original)
    bosses = {rs.late.QUEEN, rs.c.NECRO, rs.c.CAPORAL, rs.c.SAMURAI}
    for heart in (215, 230):
        try:
            trial = neo_skip.trial(a, base.z, type(base), 234, heart, 550, 640)
        except rs.late.Budget:
            continue
        if not (trial and trial.fuse and bosses <= trial.bosses and trial.love
                and rs.late.KING in trial.defeated and trial.p == rs.late.FIRE
                and rs.late.level(trial.f(rs.late.NEC, 'S')) >= 70
                and trial.hp >= 8 and trial.m >= 2500 and trial.checkpoints
                and trial.checkpoints[-1]['name'] == 'Ending 3'
                and all(c['hp'] > 0 and c['mana'] > 0 for c in trial.checkpoints)):
            continue
        candidate = trial.result(original['action'], original['reason'], True)
        if (candidate['keys'].startswith(base.z['keys']) and candidate['keys'].endswith('E')
                and candidate['input_taps'] < original['input_taps']
                and _finish_cost(candidate) < old_cost):
            candidate['_projection'] = trial
            return candidate
    return original


def _select(a, cfg):
    z, kind, plan, end = rs.select(a, **cfg)
    if kind == 'Finish' and end and end.get('final'):
        end = plan = _shorter_finish(a, end)
    keys = plan['keys']
    if not re.fullmatch('[WASDTER]{1,150000}', keys):
        raise ValueError('No valid action list for '+kind)
    seconds = float(end['seconds']) if end else round(z.ticks/60, 3)
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError('Invalid timing for '+kind)
    final = kind == 'Finish'
    checkpoints = plan.get('checkpoints', [])
    if final and not (end and end.get('final') and keys.endswith('E') and checkpoints
                      and checkpoints[-1]['name']=='Ending 3' and end['hp']>0 and end['mana']>0):
        raise ValueError('The projected ending is incomplete')
    result = dict(phase='%02d' % rs.PHASE[kind], kind=kind, action=_ACTIONS.get(kind,kind),
                  keys=keys, seconds=seconds, final=final, checkpoints=checkpoints,
                  reason=_reason(a,kind))
    if end:
        result.update(hp=end['hp'],mana=end['mana'])
    return result, z, plan, end


def decide(a):
    """Return the next action list from measured unlocks, levels and tile XP."""
    with _planning() as cfg:
        return _select(a,cfg)[0]


def predict(a,p,allow=None):
    """Best-effort next list under mean XP. A mismatch means no preparation."""
    try:
        if p.get('final'):
            return ''
        with _planning() as cfg:
            current,z,plan,end = _select(a,cfg)
            if current['keys'] != p.get('keys') or end is not None or z.failed:
                return ''
            # preview makes private copies of player, stats, skills and tile rows.
            # Guesses such as the password or a skill unlock never go into decide.
            shadow = sub_pipe.preview(a,z,plan,end)
            if shadow is None:
                return ''
            rs.city._paths.clear()
            following=_select(shadow,cfg)[0]
            return following['keys'] if allow is None or allow(following) else ''
    except Exception:
        return ''
