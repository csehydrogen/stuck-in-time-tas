"""Offline checks only. Run python -B tas_city_test.py from work."""
from pathlib import Path
import unittest, json, zlib
import game
before=game.savepath
import tas_city as c

@unittest.skipUnless(Path(__file__).with_name("baseline.save").is_file(), "optional advanced save fixture")
class CityPlanTests(unittest.TestCase):
    def setUp(self):
        data=Path(__file__).with_name('baseline.save').read_bytes()
        self.a=json.loads(zlib.decompress(data).rstrip(b'\0'))
        self.v=c.parse(self.a)

    def test_import_preserves_game_path(self):
        self.assertEqual(before,game.savepath)

    def test_sewer_directions(self):
        for level in (0,3,9,10,19,20):
            self.v.rows[c.SEWER]['IXp']=7.5*level*(level+19)
            for start,dest,limit in ((c.MINE,c.SEWER,10),(c.SEWER,c.MINE,20)):
                z=c.Run(self.v)
                z.pos=start;z.mx=z.mana=2500
                z.go('E')
                self.assertIsNone(z.failed)
                self.assertEqual(z.pos,dest if level>=limit else start)

    def test_unlocks_override_baseline(self):
        self.a['PlayerData']['ChancelorGhostHasSpoken']=False
        v=c.parse(self.a)
        self.assertFalse(c.castle_prefix(v)['ready'])
        with self.assertRaises(ValueError):c.path(v,c.GHOST,c.ASSASSIN)
        with self.assertRaises(ValueError):c.path(v,c.CITY_ALTAR,c.CHANCELLOR)

    def test_assassin_and_shopping(self):
        z=c.Run(self.v)
        z.pos=c.ASSASSIN;z.body=100;z.mx=z.mana=5000
        z.go('TT')
        self.assertEqual(z.gold,20)
        self.assertEqual(z.xp,5000)
        self.assertIn('CastleDoor',z.opened)
        z.pos=c.BOOTS
        z.go('E')
        self.assertTrue(z.boots)
        z=c.Run(self.v)
        z.pos=c.ASSASSIN;z.spent=5901
        z.go('T')
        self.assertEqual(z.failed,'assassin deadline')
        self.assertNotIn('CastleDoor',z.opened)

    def test_mine_practice(self):
        self.v.rows[c.SEWER]['IXp']=0
        self.v.rows[c.MINE]['IXp']=0
        plan=c.choose(self.v)
        self.assertEqual(plan['action'],'Mine practice')
        z=c._simulate(self.v,plan['keys'])
        self.assertTrue(z.used[c.MINE,'E'])
        self.assertEqual(z.pos,c.MINE)

    def test_assassin_stall_recovery(self):
        # Sparse synthetic snapshot of mean-roll city loop 800. Only skill
        # levels, unlocks and XP on the successful rescue path are retained.
        # No actual game save or live game state is used.
        fixture=json.loads(Path(__file__).with_name('tas_city_fixture.json').read_text())
        v=c.parse(fixture)
        self.assertEqual(v.lv(c.ASSASSIN,'T'),0)
        plan=c.castle_prefix(v)
        z=c._simulate(v,plan['keys'])
        self.assertTrue(z.used[c.ASSASSIN,'T'])
        self.assertLessEqual(z.arrival,5900)
        self.assertIn('CastleDoor',z.opened)
        self.assertEqual(z.used[c.SWORD,'E'],1)
        # A rescue can be followed by an unsuccessful exit. This must not
        # cause the endgame to append actions at the wrong coordinates.
        if z.failed:
            self.assertFalse(plan['ready'])
            self.assertFalse(plan['stable'])

    def test_training_sacrifices(self):
        z=c.Run(self.v)
        z.pos=c.BONFIRE
        z.loot.update(hats=4,tails=4)
        z.mx=z.mana=3000
        z.go('E'*8)
        self.assertIsNone(z.failed)
        self.assertEqual(z.burned['VillagerAffinity'],460)
        self.assertEqual(z.burned['CritterAffinity'],300)
        self.assertEqual(z.loot['hats']+z.loot['tails'],0)

    def test_samurai_gate_and_gold(self):
        z=c.Run(self.v)
        z.pos=c.SAMURAI
        z.gold=1
        self.v.rows[c.SAMURAI]['SXp']=7.5*11*30
        with self.assertRaises(ValueError):z.go('E')
        self.v.rows[c.SAMURAI]['SXp']=7.5*12*31
        z.go('E')
        self.assertEqual(z.gold,0)
        self.assertEqual(z.used[c.SAMURAI,'E'],1)
        with self.assertRaises(ValueError):z.go('E')

    def test_samurai_replay(self):
        plan=c._samurai(self.v,goal=self.v.skills['DefenseEfficiency']+1)
        self.assertIsNotNone(plan)
        z=c._simulate(self.v,plan.keys)
        self.assertIsNone(z.failed)
        self.assertEqual(z.pos,c.SAMURAI)
        self.assertEqual(z.gold,plan.gold)
        self.assertGreater(z.used[c.SAMURAI,'E'],0)

    def test_castle_replay(self):
        v=self.v
        plan=c.castle_prefix(v)
        self.assertTrue(plan['ready'])
        self.assertTrue(plan['stable'])
        self.assertLessEqual(plan['assassin_spent'],5900)
        self.assertTrue(set(plan['keys'])<=set('WASDTER'))
        z=c._simulate(v,plan['keys'])
        self.assertIsNone(z.failed)
        self.assertEqual(z.pos,c.CHANCELLOR)
        self.assertEqual(z.used[c.CHANCELLOR,'T'],0)
        self.assertEqual(z.used[c.CHANCELLOR,'E'],0)
        self.assertAlmostEqual(z.mana,plan['mana'],places=1)
        self.assertEqual(z.hp,plan['hp'])
        self.assertTrue(z.used[c.ASSASSIN,'T'])
        self.assertTrue(z.used[c.MINE,'E'])

if __name__=='__main__':unittest.main()
