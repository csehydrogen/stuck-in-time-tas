from ten_hat_tail import *
import ten_run as tr
import ten_town_combo as combo
import sys
settings=tr.DEFAULTS.copy()
settings.update(opening=6,trim=1,mid=0,va=int(sys.argv[2]),defense=int(sys.argv[3]),upgrade=int(sys.argv[4]))
cfg=tr.setup(**settings)
combo.install(1)
install()
tr.rs.forecast('tenhat'+sys.argv[1],seed=124,resume='tb0.708',limit=270,capture=100,wait=.15,**cfg)
