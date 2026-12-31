"""Only test artifacts and local game metadata. No launch, input or live save."""
from pathlib import Path
import os,random,re,unittest
import numpy as np
import tas_ui as ui, tas_io as io
import tas_run as run
from tas_chain_test import load_checkpoint,checkpoint_path,initial
from tas_city_test import CityPlanTests
from tas_late_test import CastleTests
from tas_forest_test import smoke
from tas_final_chain import run as project

def mock_route(keys):
    names=dict(W='up',S='down',A='left',D='right',T='Fight',E='Interact',R='Speak')
    return [dict(Type='o_AL_'+names[m[1]],RepeatNumber=float(len(m[0]))) for m in re.finditer(r'(.)\1*',keys)]

class Controls(unittest.TestCase):
    def test_clean_start_guards(self):
        a,_=initial()
        a['SavedActionListData']=[0.]*12
        with self.assertRaises(io.Stop):run.clean(a)
        for item in a['TerrainData']+a['ElementData']:
            for key in ('SXp','CXp','FXp','IXp'):item[key]=0
        for s in a['SkillsData']['Skills'].values():s.update(Lvl=0,Xp=0)
        a['PlayerData']['HasPassword']=False
        a['StatsData']['LoopCounter']=0
        a['SavedActionListData']=[0.]*12;a['ActionListData']=[]
        run.clean(a)
        a['SavedActionListData'][7]=mock_route('WE')
        with self.assertRaises(io.Stop):run.clean(a)
    def test_input_edits(self):
        r=random.Random(330)
        def seq():
            return ''.join(r.choice('WASDTER')*r.randrange(1,40) for _ in range(12))
        old=run.RATS
        for i in range(250):
            new=old[:r.randrange(0,len(old))]+seq()
            self.assertEqual(io.apply_fake(old,io.changes(old,new)),new)
            old=new
        self.assertEqual(io.changes('WD','WD'+'T'*20),[('T',True)]*2)
        self.assertEqual(io.changes('DT','DT'),[])
    def test_input_mismatch(self):
        class Replay:
            period=min_period=.02
            good_steps=0
            def events(self,*args,**kwargs):pass
            def idle(self):pass
            wait=move=events
            def enter(self,steps):
                self.buf=io.apply_fake(self.buf,steps[:-1] if self.period==.02 else steps)
            def snapshot(self):return {'ActionListData':mock_route(self.buf)}
        r=Replay();r.buf='AATTE'
        p=io.Game.edit(r,r.snapshot(),run.RATS)
        self.assertEqual(io.active(p),run.RATS)
        self.assertGreater(r.period,.02)
        keys='WAT'*220+'T'*4600+'WS'
        p=io.Game.edit(r,p,keys)
        self.assertEqual(io.active(p),keys)
    def test_marker(self):
        # End screen templates are in memory only. No animation is generated.
        for i,m in enumerate(ui.markers()):
            a=np.zeros((720,1280,3),dtype=np.int16)
            a[300:436,1059:1255]=m[:,:,:3]
            self.assertEqual(ui.third_ending(a),i==3)
    def test_capture_states(self):
        self.assertTrue((io.ROOT/'tas_calibration.npz').exists())
        if not (io.ROOT.parent/'outputs/Ending3-pilot-1440p60.mp4').exists():self.skipTest('prior video not present')
        for sec,label,s in [(2,'menu','unknown'),(35,'tutorial','ready'),(77,'panel7','busy'),(101,'panel7','ready'),(105,'panel8','unknown'),(110,'cleared','ready')]:
            a=ui.ref_frame(sec)
            self.assertEqual(ui.match(a),label)
            self.assertEqual(ui.title_type(a),'new' if label=='menu' else 'unknown')
            self.assertEqual(ui.state(a),s)
            self.assertFalse(ui.third_ending(a))
    def test_forest(self):smoke()
    def test_campaign_dispatch(self):
        pilots=io.ROOT.parent/'outputs/Ending3-pilot-end.save'
        if not pilots.is_file() or not all(checkpoint_path(n).is_file() for n in (1,537)):
            self.skipTest('Optional original pilot and route checkpoints')
        a=io.read_snapshot(pilots)[0]
        plan=run.decide(a)
        self.assertEqual(io.stats(a)['loop'],20)
        self.assertGreaterEqual(plan['rat_burns'],5)
        self.assertEqual(run.decide(load_checkpoint(1))['phase'],'city')
        self.assertEqual(run.decide(load_checkpoint(537))['phase'],'city')
    def test_bonfire(self):
        if not checkpoint_path(876,'def').is_file():self.skipTest('Optional castle checkpoint')
        plans=project(876,'def',20,limit=10)
        self.assertIn('Four crystals',[x['action'] for x in plans])
        self.assertTrue(plans[-1]['final'])
        self.assertEqual(plans[-1]['checkpoints'][-2]['name'],'Bonfire')
        self.assertTrue(all(not p['final'] for p in plans[:-1]))
def audit():
    print('Offline regression only. Model-based checkpoints are not a recorded clear.',flush=True)
    suite=unittest.TestSuite()
    for cls in [Controls,CityPlanTests,CastleTests]:
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(cls))
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():raise SystemExit(1)
if __name__=='__main__':audit()
