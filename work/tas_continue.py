"""Capture an in-game Continue after an interrupted final edit. No reset or injection."""
import argparse,json,re,time,datetime
import tas_standalone as ts
import tas_displays,live_policy
from tas_io import Stop,stats,DEFAULT,read_snapshot,active
from tas_run import signature
from tas_play import check_plan,campaign
from tas_ui import title_type,state

def validate(a,prior):
    if stats(a)['loop']!=prior['loop']:raise Stop('Different saved loop')
    if not a['PlayerData'].get('ChancelorGhostHasSpoken'):raise Stop('Castle not unlocked')
    if (a.get('BonusSecondsData') or {}).get('IsBonusTimeOn'):raise Stop('Offline time enabled')
    if any(a['ButtonData'].get(k) for k in ('AutoLoop','RepeatLast')):raise Stop('Unexpected toggle')
    p=check_plan(live_policy.decide(a))
    if not p['final'] or p['keys']!=prior['route']:raise Stop('The proposed ending has changed')
    cur=active(a)
    if len(cur)<22000 or cur[:22000]!=prior['route'][:22000]:raise Stop('Unexpected pending route')
    return p

def previous(tag):
    if not re.fullmatch('[A-Za-z0-9_-]{1,48}',tag):raise Stop('Invalid tag')
    d=ts.cap.RUNS/tag
    report=json.loads((d/'tas-result.json').read_text(encoding='utf8'))
    if not report.get('game_closed') or report.get('verified') or not report.get('muxed'):raise Stop('Original recording not ready')
    if report['mode'] not in ('run','resume'):raise Stop('Not a full run')
    data=[json.loads(s) for s in (d/'tas.jsonl').read_text(encoding='utf8').splitlines()]
    decision=[e for e in data if e['event']=='decision'][-1]
    if not decision.get('checkpoints') or decision['checkpoints'][-1]['name']!='Ending 3':raise Stop('Not the ending')
    if any(e['event'] in ('finish','play') and e['qpc_ns']>decision['qpc_ns'] for e in data):
        raise Stop('Previous final GO already sent')
    a=read_snapshot(DEFAULT)[0]
    result=dict(tag=tag,loop=decision['loop']-1,route=decision['route'],signature=signature(a),keys=active(a))
    validate(a,result)
    return result

def continue_final(g,prior):
    if title_type(g.frame('title'))!='existing':raise Stop('Continue not confirmed')
    g.events('resume',prior=prior['tag'],loop=prior['loop'])
    g.click(641,347)
    g.wait(1.3)
    g.park()
    deadline=time.monotonic()+45
    while time.monotonic()<deadline:
        if state(g.frame())=='ready':break
        g.wait(.15)
    g.idle()
    a=g.snapshot()
    if active(a)!=prior['keys'] or signature(a)!=prior['signature']:raise Stop('Continue does not match save')
    validate(a,prior)
    g.events('resume_checked',**stats(a))
    return campaign(g,a)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('prior')
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--tag')
    args=parser.parse_args()
    tas_displays.select_virtual(True)
    ts.guard()
    prior=previous(args.prior)
    print('Verified prior loop',prior['loop'],'expanded actions',len(prior['keys']),'target',len(prior['route']),flush=True)
    if args.check:return 0
    tag=args.tag or 'sit_resume_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    if not re.fullmatch('[A-Za-z0-9_-]{1,48}',tag) or (ts.cap.RUNS/tag).exists():raise Stop('Invalid new tag')
    ts.check_capacity('run')
    print('TAS Continue',tag,'F7 stops input',flush=True)
    complete=ts.session_run('resume',tag,0,resume=prior)
    path=ts.cap.RUNS/tag/'tas-result.json'
    result=json.loads(path.read_text(encoding='utf8'))
    if result.get('muxed'):
        result['raw_video']=str(ts.publish_raw(tag))
        print('Game-only video available:',result['raw_video'],flush=True)
    result['continuation_complete']=complete
    ts.write_json(path,result)
    return 0 if complete else 1
if __name__=='__main__':raise SystemExit(main())
