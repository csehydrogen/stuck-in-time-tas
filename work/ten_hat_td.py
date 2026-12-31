import ten_run as tr
import json,sys
settings=json.load(open('../outputs/Ending3-td2-pipeline.json'))['settings']
settings.update(va=int(sys.argv[2]),defense=int(sys.argv[3]),upgrade=int(sys.argv[4]))
cfg=tr.setup(**settings)
import ten_hat_tail
ten_hat_tail.install()
tr.rs.forecast('tenhat'+sys.argv[1],seed=124,resume='td2.707',limit=270,capture=100,wait=.15,**cfg)
