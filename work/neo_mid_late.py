import json,sys,gzip,eight_late as base,eight_late_final as final,ten_run
ten_run.setup(royal=4)
a=json.load(gzip.open('neo_mid'+sys.argv[1]+'.json.gz','rt',encoding='utf8'))
base.test(a=a,policy=final.simple,trace=30)
