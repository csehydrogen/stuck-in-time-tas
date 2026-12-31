"""Foreground TAS for rehearsal. Re-read game-created group boundaries after each chunk."""
import time
from PIL import Image
from tas_io import Game, Stop, active, state, third_ending
from v0late_edit import plan_chunk
from v0late_marker import detect as end_panel
def log(*args):print(time.strftime('%H:%M:%S'),*args,flush=True)
class Live(Game):
    def snapshot(self):
        try:return super().snapshot()
        except Stop as ex:
            if 'Missing fresh in-game save' not in str(ex):raise
            self.check()
            self.wait(.18)
            self.idle()
            return super().snapshot()
    def edit(self,a,keys):
        self.move(710,16);self.idle()
        retry=0;good=0
        cap=310
        for chunk in range(1250):
            steps,expected=plan_chunk(a,keys,cap)
            if not steps:return a
            self.events('input',groups=len(steps),pass_no=retry+1,period_ms=self.period*1000)
            self.enter(steps)
            self.wait(max(.045,2*self.period));self.idle();a=self.snapshot()
            actual=active(a)
            match=actual==expected
            log('input',len(actual),'/',len(keys),'%.0fms'%(self.period*1000),len(a['ActionListData']),match)
            if actual==keys:return a
            if match:
                retry=0
                good+=len(steps)
                if good>=600:
                    self.period=max(self.min_period,self.period*.92)
                    cap=min(400,int(cap*1.5))
                    good=0
                continue
            mismatch=next((i for i,(k,x) in enumerate(zip(expected,actual)) if k!=x),min(len(expected),len(actual)))
            retry+=1
            if retry>=7:break
            good=0
            self.period=max(.030,min(.18,self.period*1.45))
            cap=max(65,int(cap*.58))
            self.events('status',status='Mismatch at %d, retrying at %.0f ms'%(mismatch,self.period*1000))
        raise Stop('Action list mismatch')
    def play(self,p):
        self.idle()
        self.events('play')
        start=time.monotonic()
        self.tap('SPACE',max(self.period*2,.045))
        busy=False;unknown=None;ready=None;markers=0;last=-1;final=p['final']
        while time.monotonic()-start<max(120,2*p['seconds']+100):
            self.wait(.06 if not busy else .26 if final else .16)
            im=self.frame()
            elapsed=time.monotonic()-start
            q=state(im)
            if final and int(elapsed/30)>last:
                last=int(elapsed/30)
                log('final',round(elapsed),q)
                Image.fromarray(im.astype('uint8')).save(self.events.folder/('at%04ds.png'%(last*30)))
            if q=='busy':busy=True
            if not busy and elapsed>5:raise Stop('No busy state after GO')
            if not busy:continue
            if final and (q!='busy' or elapsed>p['seconds']*.85):
                panel=end_panel(im) if q!='busy' else None
                if panel or (q!='busy' and third_ending(im)):
                    markers+=1
                    if markers==1:
                        Image.fromarray(im.astype('uint8')).save(self.events.folder/'marker.png')
                    if markers>=2 and (not panel or panel['settled'] or markers>=30):
                        self.events('finish',verified_ns=time.perf_counter_ns(),panel=panel)
                        self.wait(3 if panel and panel['settled'] else 16)
                        return True
                    continue
                markers=0
            if q=='ready':
                if ready is None:ready=elapsed
                if (not final and state(self.frame())=='ready') or elapsed-ready>2:return False
            else:ready=None
            if q in ('busy','ready'):unknown=None
            elif unknown is None:
                unknown=elapsed
                Image.fromarray(im.astype('uint8')).save(self.events.folder/'unclassified.png')
            elif elapsed-unknown>(80 if final else 3):raise Stop('Unrecognized screen')
        raise Stop('Loop exceeded timeout')
