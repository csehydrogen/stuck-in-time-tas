"""Map calculations shared by the TAS planners for a fresh 103 x 84 world.
Read-only game metadata, no desktop access, save, slot or prior character data."""
from math import floor, sqrt, inf
from game import u, layers, objs, names, start, grid, tileidx

td = {(x,y) for x in range(103) for y in range(84)}
tile_ids = {u(p-4)&65535: objs[u(p-16)&65535].replace('o_WV_Terrain_', '')
            for p,n in sorted(names.items()) if n=='TileIndexToTerrainType'
            and start(55)<p<start(56) and (u(p-16)&65535)<len(objs)}
width = u(layers[17]+52)
terrain = {(x,y):tile_ids.get(u(layers[17]+60+4*(y*width+x))&65535,'Grass') for x,y in td}
elements = {p:tileidx.get(grid[p]) for p in td}
terrain_costs = dict(Grass=75, SmallPath=55, RoyalCarpet=70, FlattenGrass=40,
                     CityTiles=70, FloodedGrassFireflies=2000, MuddyGrass=400,
                     Snow=100, WaterTunnel=60, Fields=80, Path=65, SewerDrain=70,
                     FloodedGrass=2000, MountainPath=4000,
                     Woods=inf, Water=inf, Cliff=inf, Rock=inf)
boots_costs = dict(MuddyGrass=150, FloodedGrass=380, FloodedGrassFireflies=450)
element_costs = dict(
    CaporalTop=70, Chancellor=70, ChancelorBarrels=400, Villager=75, Rat=75,
    Chancellor_Head=70, EnemyLvl1=50, DrunkGuardsTop=75, EnemyLvl2=200,
    EnemyLvl3=400, OldManCritter=200, EnemyLvl4=100000, EnemyLvl5=100000,
    EnemyLvl6Hydra=100000, FenceMoldy=100000, KingDemon=100000, Guards=150,
    ChancellorDeadBody=70, Pilori=70, BlacksmithTop=70, AltarGreen=65,
    SecretPassageMountain=75, NecroGirlDog=75,
    **{'Fireflies'+str(i):65 for i in range(1,4)},
    **{name+str(i):75 for name in ('Stash0','Ghost0') for i in range(1,6)})
defeated_costs = dict(EnemyLvl2=75, EnemyLvl3=75, OldManCritter=75,
                      EnemyLvl4=100, EnemyLvl5=75, EnemyLvl6Hydra=300,
                      FenceMoldy=35, KingDemon=200)
permanent_walls = {'Blocked','Fence','PiloriBlocked'}
conditional_walls = {'CastleDoor','SecretPassageLeft','SecretPassageRight',
                     'OldManGate','KingDoor','KingDemon','Guards',
                     'ChancelorBarrels','SecretPassageMountain'}
blocked_elements = permanent_walls | conditional_walls
def entry_blocked(p, opened=()):
    """Pass additional element names or coordinates as opened for transient unlocks."""
    if p not in terrain: return True
    e=elements[p]
    if not e: return terrain_costs[terrain[p]]==inf
    return e in permanent_walls or (e in blocked_elements and e not in opened and p not in opened)

def crossing(pt, boots=False, research=0, defeated=False):
    """Base cost before familiarity and Found Love. Check entry_blocked separately."""
    e=elements[pt]
    if e:
        if defeated and e in defeated_costs: return defeated_costs[e]
        return inf if e in permanent_walls else element_costs.get(e,100)
    t=terrain[pt]
    if t=='MountainPath': return 4000-2*research
    if boots and t in boots_costs: return boots_costs[t]
    return terrain_costs[t]

def level(xp):
    return floor(-9.5 + sqrt((8*xp+5415)/60))
