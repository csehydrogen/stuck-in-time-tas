"""In-memory test fixture preparation. Never opens the game or writes any files.

All skill levels, tile XP, password, ghost and ending state are left untouched.
Order of nonessential narrative entries and fog intensity are approximations.
Pass the list of simulated loop dicts through this checkpoint as 'events' for
speech counts. Exact random exploration and unlock timestamps are unavailable.
"""
from collections import Counter
from copy import deepcopy
from math import floor, sqrt
import time


# Storybook index order from the game's existing chapter data. Speech level
# thresholds from InfosGatheringInstructions. A None marks a non-level unlock.
CHAPTERS = [
    ('PotionAffinity', (53, 48), (8,20,35,47,56), (0,1,16,25,32,12,41,52)),
    ('EatThem', (59, 59), (11,20,32,41,52), (0,2,6,15,24,36,47)),
    ('Medicine', (67, 66), (10,19,31,42,54), (0,1,6,12,25,36,48)),
    ('RodentCape', (41, 47), (15,26,34,42,53), (0,1,None,10,20,30,47)),
    ('MaxHealth', (67, 29), (7,17,28,37,46,55), (0,2,12,24,32,43,50)),
    ('DirtyJokes', (68, 34), (10,21,32,43,55), (0,3,15,25,37,48)),
    ('ManaKill', (58, 31), (10,21,31,41,52), (0,3,16,25,36,46)),
    ('GhostVision', (88, 78), (10,21,32,43,53), (0,4,16,27,38,48,70)),
    ('FireflyFriend', (33, 75), (11,21,31,41,51), (0,3,16,26,36)),
    ('ChancellorsGold', (63, 12), (11,21,31,42,50), (0,4,15,26,36)),
]
DIR = {'W':(0,-1), 'D':(1,0), 'A':(-1,0), 'S':(0,1)}
SEWER = {(65,45):(72,28), (72,28):(65,45)}


def _talks(events, limit):
    counts = Counter()
    for event in events:
        if event['loop'] > limit:
            break
        x, y = 61, 51
        for key in event['keys']:
            if key in DIR:
                dx, dy = DIR[key]
                x, y = x + dx, y + dy
            elif key == 'E' and (x,y) in SEWER:
                x, y = SEWER[x,y]
            elif key == 'R':
                counts[x,y] += 1
    return counts


def _unlock(ch, key):
    entry = ch['_stories'][key]
    if not entry['IsUnlocked']:
        # Exact loop/time of an unlock cannot be inferred from the final XP.
        entry.update(IsUnlocked=True, EntryNumber='')
    if key not in ch['_storyOrder']:
        ch['_storyOrder'].append(key)


def _level(row):
    return floor(-9.5 + sqrt((8 * row['SXp'] + 5415) / 60))


def audit(a):
    """Compare level-gated buffs to their projected speech levels."""
    tiles = {(r['X'],r['Y']):r for r in a['ElementData']}
    result = {}
    for skill, pos, thresholds, _ in CHAPTERS:
        lv = _level(tiles[pos])
        earned = sum(lv >= n for n in thresholds)
        credited = int(a['SkillsData']['Skills'][skill]['Lvl'])
        if earned != credited:
            result[skill] = dict(speech=lv, expected=earned, credited=credited)
    return result


def prepare(a, events=(), *, fog=True):
    """Return an independent synthetic test state, with credited buffs locked in."""
    out = deepcopy(a)
    tiles = {(r['X'],r['Y']):r for r in out['ElementData']}
    counts = _talks(events, out['StatsData']['LoopCounter'])
    for pos, row in tiles.items():
        if row['SXp'] > 0:
            row['TT'] = max(1, row['TT'], counts[pos])
    chapters = out['StoryData']
    player = out['PlayerData']
    for i, (skill, pos, buffs, stories) in enumerate(CHAPTERS, 1):
        level = int(out['SkillsData']['Skills'][skill]['Lvl'])
        ch = chapters[i]
        row = tiles[pos]
        tags = [(n, 'Buff' + str(j)) for j, n in enumerate(buffs, 1) if j <= level]
        if row['SXp'] > 0:
            tags += [(n, 'Story' + str(j)) for j, n in enumerate(stories, 1)
                     if n is not None and _level(row) >= n]
        for _, tag in sorted(tags):
            _unlock(ch, tag)
    if player['HasPassword']:
        _unlock(chapters[4], 'Story3')
        _unlock(chapters[0], 'GuardPassword')
    if player['ChancelorGhostHasSpoken']:
        _unlock(chapters[0], 'ChancellorGhost')
    if fog:
        sector_ids = set()
        for row in out['TerrainData']:
            pos = (row['X'], row['Y'])
            if any(data[k] > 0 for data in (row, tiles[pos]) for k in ('CXp','IXp','SXp','FXp')):
                row['Xplor'] = max(row['Xplor'], 1101)
                sector_ids.add((pos[0] // 25, pos[1] // 21))
        for sector in out['SectorListData']:
            sector['IsUnlocked'] = (sector['PosX'], sector['PosY']) in sector_ids
    # GameMaker UTC, days from 1899-12-30, verified against archived timestamps.
    out['BonusSecondsData']['SaveFileDate'] = 25569 + (int(time.time()) + .5) / 86400
    return out
