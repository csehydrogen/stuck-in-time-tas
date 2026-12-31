import eight_town as ext
import eight_town_talk as tk
import sub_market as m
from eight_town import *
def install(mode=1):
    orig=m.burns
    def burn(v):
        z=orig(v)
        if not z:return z
        while z.loot['tails']:
            b=z.copy().go('E')
            if b.failed:break
            z=b
        return z
    if mode&2:m.burns=burn
    if mode&4:tk.install(1)
    ext.install(1)
