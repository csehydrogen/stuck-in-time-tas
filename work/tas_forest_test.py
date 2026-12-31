"""Synthetic forest regression and timing, no live game or save. python -B tas_forest_test.py 20 14 26 random"""
from pathlib import Path
import random
import sys
from tas_forest import *
def post_tutorial():
    # Pilot log on build 8499478. Unlisted crossing XP starts conservatively at 0.
    s=Counter({'RodentAffinity':0,('RodentAffinity','xp'):110,(RAT,'T'):77,(FIRE,'E'):67,
               ((60,50),'E'):88,(SOUTH,'E'):82,(ALT,'T'):66,(ALT,'E'):45,((61,53),'T'):60})
    return s

def snapshot(s):
    tiles={}
    for k,v in s.items():
        if not isinstance(k,tuple) or not isinstance(k[0],tuple):continue
        (x,y),action=k
        t=tiles.setdefault((x,y),dict(X=x,Y=y))
        t[dict(T='FXp',E='IXp',C='CXp',R='SXp')[action]]=v
    return {'SkillsData':{'Skills':{k:{'Lvl':s[k],'Xp':s[k,'xp']-skillxp(s[k]) if s[k,'xp'] else 0} for k in SKILLS}},
            'PlayerData':{'HasPassword':False},'ElementData':[v for p,v in tiles.items() if elements[p]],
            'TerrainData':[v for p,v in tiles.items() if not elements[p]]}

def smoke():
    a=snapshot(post_tutorial())
    result=choose(a)
    assert result['action']=='rats' and result['phase']=='forest' and result['keys']==BASE.replace(' ','')
    print('post-tutorial loop zero',result['keys'],result['seconds'])
    a['PlayerData']['HasPassword']=True
    assert choose(a) is None
    pilot=Path(__file__).resolve().parent.parent/'outputs'/'Ending3-pilot-end.save'
    if pilot.exists():
        from pilotcheck import read_snapshot
        p=choose(read_snapshot(pilot)[0])
        print('archived pilot end',p['action'],p['seconds'],p['keys'])
        assert p['phase']=='forest' and p['rat_burns']>=5

def campaign(mode='20',limit=800):
    rng=random.Random(124)
    delta=(lambda:round(rng.uniform(14,26))) if mode=='random' else int(mode)
    s=post_tutorial()
    curr=''
    secs=0
    for n in range(limit):
        raw=snapshot(s)
        z=choose(raw)
        assert z['phase']=='forest' and z['keys'] and set(z['keys'])<=set('WASDTER')
        s,r=replay(s,z['keys'],delta)
        if curr!=z['action'] or n%100==0:
            curr=z['action']
            print(mode,'loop',n+1,curr,round(secs),'s','Rodent',s['RodentAffinity'],'H2H',s['HandToHand'],
                  'Critter',s['CritterAffinity'],'Heart',z['heart'],'guard S',level(s[GUARD,'R']),flush=True)
        secs+=r.ticks/60
        # Simulate guard's pre-action level check, not HasPassword or a game win.
        if level(s[GUARD,'R'])>=20 and r.talks and r.loot['booze']:
            extra=choose(snapshot(s))
            s,r=replay(s,extra['keys'],delta)
            assert r.talks
            secs+=r.ticks/60
            print(mode,'guard S20 + another approach',n+2,'loops',round(secs),'s','last',r.info(),flush=True)
            return s
    raise AssertionError('guard training never reached S20')

if __name__=='__main__':
    smoke()
    for mode in sys.argv[1:] or ['20']:
        campaign(mode)
