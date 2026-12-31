"""Test a forest policy in the existing offline forecast without changing the live TAS."""
import json
import neo_run as prev, wild_burn
from neo_run import rs
setup_default=prev.setup
prev.BASE.update(json.loads((rs.OUT/'Ending3-new-route/policy.json').read_text()),joint=1,recover=0,duo=0)
def setup(joint=1,recover=0,duo=0,**o):
    result=setup_default(**o)
    if joint:
        rs.wild.prev=wild_burn.Planner(when=o.get('begin4',35))
    if recover:
        import wild_refill
        prev.prev.sc.east_sewer=wild_refill.pick
    # The recorded run included duo=0, reserved for old command compatibility.
    return result
if __name__=='__main__':
    prev.setup=setup
    prev.main()
