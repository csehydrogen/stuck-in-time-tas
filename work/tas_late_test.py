"""Regression checks for keyboard-only castle, map and ending routes."""
from tas_late import *
import zlib,json,time,unittest

def fixture():
    a=json.loads(zlib.decompress(Path(__file__).with_name('baseline.save').read_bytes()).rstrip(b'\0'))
    z=dict(keys='',ready=True,pos=CH,hp=24,mana=5000,health=5,big=3,body=45,spirit=9,heart=13,weapon=.8,forge=6,shield=7,xp=348600,seconds=115)
    return a,z

@unittest.skipUnless(Path(__file__).with_name("baseline.save").is_file(), "optional advanced save fixture")
class CastleTests(unittest.TestCase):
    def test_missing_castle_gate(self):
        a,z=fixture();z['ready']=False
        with self.assertRaises(Budget):choose(a,z)
    def test_missing_portal(self):
        a,z=fixture();a['PlayerData']['EndCristal01']=False
        with self.assertRaises(Budget):Journey(a,z).finish()
    def test_missing_speech(self):
        a,z=fixture();a['PlayerData']['EndCristal01']=True
        for v in a['ElementData']:
            if (v['X'],v['Y'])==NEC:v['SXp']=46724
        with self.assertRaises(Budget):Journey(a,z).finish()
    def test_existing_advanced_campaign(self):
        from tas_run import decide
        a,z=fixture()
        p=decide(a)
        self.assertTrue(p['final'])
        self.assertEqual([x['name'] for x in p['checkpoints']][-5:],['Time slug','Found Love','King','Bonfire','Ending 3'])
        self.assertTrue(p['keys'].endswith('E'))
        self.assertGreater(p['hp'],0)
        self.assertGreater(p['mana'],0)

if __name__=='__main__':unittest.main()
