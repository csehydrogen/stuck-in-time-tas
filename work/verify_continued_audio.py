"""Decode a continued recording and check every stereo sample against the source clock."""
import argparse, json, re, subprocess as sp
from pathlib import Path
from recorder.capture import FF, RUNS

def compare(d):
    meta=json.loads((d/'continuation.json').read_text(encoding='utf-8'))
    args=[FF,'-nostdin','-loglevel','error','-xerror','-i',str(d/'capture.mkv'),
          '-map','0:a:0','-f','s16le','pipe:1']
    total=0
    with sp.Popen(args,stdout=sp.PIPE,creationflags=sp.CREATE_NO_WINDOW) as child:
        def read(samples,source=None):
            nonlocal total
            while samples>0:
                n=min(samples,262144)
                data=child.stdout.read(n*4)
                expected=bytes(n*4) if source is None else source.read(n*4)
                if len(data)!=n*4 or len(expected)!=n*4 or data!=expected:
                    diff=next((i for i,(a,b) in enumerate(zip(data,expected)) if a!=b),min(len(data),len(expected)))
                    raise ValueError(('Stereo frame mismatch',total+diff//4))
                total+=n
                samples-=n
        try:
            for k,name in enumerate(meta['parts']):
                p=RUNS/name
                info=json.loads((p/'sync.json').read_text())
                n=info['video_frames']*800
                shift=info['audio_delay_samples']
                lead=max(0,shift)
                read(lead)
                with (p/'audio.s16').open('rb') as f:
                    f.seek(4*max(0,-shift))
                    available=(p/'audio.s16').stat().st_size//4-max(0,-shift)
                    length=min(n-lead,available)
                    read(length,f)
                    read(n-lead-length)
                if k<len(meta['gaps']):read(meta['gaps'][k]*800)
                print('Matched',name,'through stereo frame',total,flush=True)
            if total!=meta['total_frames']*800 or child.stdout.read(1):raise ValueError('Incorrect audio length')
            if child.wait():raise RuntimeError('Decoding failed')
        finally:
            child.stdout.close()
            if child.poll() is None:child.terminate()
    evidence={'stereo_frames_matched':total,'sample_rate':48000,'equivalent_video_frames':total//800,
              'parts':meta['parts'],'silence_frames':[n*800 for n in meta['gaps']],'matched':True}
    (d/'audio-comparison.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
    return evidence

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('run')
    args=parser.parse_args()
    if not re.fullmatch('[a-zA-Z0-9_-]{1,48}',args.run):parser.error('Bad run tag')
    print(compare(RUNS/args.run))
