"""Wait for the game window to respond after key edges before sending the next one."""
import time, ctypes as ct
from pathlib import Path
from tas_io import Stop, active, DEFAULT
from v0liveio import Live,log
from v0late_edit import plan_chunk
import shutil

TAIL=22000

def tail_chunk(a,keys,cap):
    # In very long lists an edit may still be processing when the next
    # modifier changes. Isolate Backspace, x10 and each new action.
    steps,expected=plan_chunk(a,keys,cap)
    if not steps:return steps,expected
    n=next((i for i,s in enumerate(steps) if s!=steps[0]),len(steps))
    return plan_chunk(a,keys,n) if n<len(steps) else (steps,expected)

def remaining_edits(a,keys):
    # Track real edit effort too: removing a wrong group can leave the
    # matching prefix unchanged, or remove part of the last correct run.
    return len(plan_chunk(a,keys,len(a['ActionListData'])+len(keys)+1)[0])

class Sync(Live):
    def edge_wait(self,seconds=None):
        self.wait(self.period if seconds is None else seconds)
        # WM_NULL is a no-op. If the window is still busy rendering the preview,
        # let its message loop run before changing any further keyboard states.
        received=ct.c_size_t()
        t=time.perf_counter()
        result=self.u.SendMessageTimeoutW(ct.c_void_p(self.h),0,0,0,2,2500,ct.byref(received))
        if not result:raise Stop('Game window not responsive')
        dt=time.perf_counter()-t
        self.lags.append(dt)
        if dt>.009:self.wait(.015)
        self.check()
    def synced(self,steps,tail=False):
        self.lags=[]
        try:
            shift=False
            for i,(key,ten) in enumerate(steps):
                if ten!=shift:
                    self.key('SHIFT',ten);self.wait(.009)
                    if tail:self.edge_wait(.38)
                    shift=ten
                self.key(key,True)
                self.edge_wait()
                self.key(key,False)
                nxt=steps[i+1] if i+1<len(steps) else None
                if not nxt or key==nxt[0] or nxt[1]!=ten or key=='BACK' or self.period>.1:
                    self.edge_wait()
            if tail:self.edge_wait(.60)
            else:self.wait(.04)
        finally:self.release()
    def edit(self,a,keys):
        self.move(710,16);self.idle()
        retry=0;good=0
        initial=active(a)
        best_prefix=next((i for i,(x,y) in enumerate(zip(initial,keys)) if x!=y),min(len(initial),len(keys)))
        best_cost=remaining_edits(a,keys)
        self.period=.50 if len(initial)>=TAIL else .033
        folder=self.events.folder
        for chunk in range(3200):
            cur=active(a)
            if cur==keys:return a
            tail=len(cur)>=TAIL
            if tail:
                self.period=max(.42,self.period)
                cap=16 if not retry else 4 if retry<3 else 1
                steps,expected=tail_chunk(a,keys,cap)
            else:
                cap=40 if not retry else 16
                steps,expected=plan_chunk(a,keys,cap)
            if not steps:raise Stop('Editor did not produce input')
            # Finish long series before switching keys, so missed identical
            # key events need only be appended, never undone.
            same=next((i for i,p in enumerate(steps) if p!=steps[0]),len(steps))
            if same>=8 and steps[0][0]!='BACK':steps,expected=plan_chunk(a,keys,same)
            self.events('input',groups=len(steps),pass_no=retry+1,period_ms=self.period*1000)
            start=time.monotonic()
            self.synced(steps,tail)
            self.idle();a=self.snapshot()
            actual=active(a)
            exact=keys.startswith(actual)
            ok=actual==expected
            prefix=next((i for i,(x,y) in enumerate(zip(keys,actual)) if x!=y),min(len(keys),len(actual)))
            left=remaining_edits(a,keys)
            improved=prefix>best_prefix or left<best_cost
            best_prefix=max(best_prefix,prefix)
            best_cost=min(best_cost,left)
            self.events('verified',length=len(actual),prefix=prefix,ok=ok,elapsed=time.monotonic()-start,
                        lag=max(self.lags),remaining=left,progress=improved,isolated=tail)
            log('input',prefix,len(actual),'/',len(keys),'%.0fms'%(self.period*1000),len(steps),ok,'wait %.3f'%max(self.lags))
            if exact:
                if getattr(self,'archive_exact',True):shutil.copy2(DEFAULT,folder/'exact.save')
                if actual==keys:return a
            if improved:retry=0
            else:retry+=1
            if retry>=16:raise Stop('No progress across 16 verified input chunks')
            if ok or (exact and len(actual)>len(cur)):
                good+=len(steps)
                if good>=220:
                    self.period=max(.033,self.period*.92);good=0
                continue
            good=0;self.period=min(.60,max(.060,self.period*1.4))
        raise Stop('Unable to verify actions')
