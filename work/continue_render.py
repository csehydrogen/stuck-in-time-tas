"""Render just the tail after a verified keyframe and keep the uninterrupted AAC track."""
from assemble_continue import *
from recorder import ls_render as v
import sys
d=RUNS/sys.argv[1]
cut=36564*60
zero,n,events=sb.read(d)
assert n==2377610 and d.name=='sit_ending3_resumed_20261231'
if sys.argv[2]=='tail':
    data,states=v.prepare(d,save=False)
    def feed(z,e,idx):return v.generate(data,states,z,e,idx)
    sb.render(d,zero,n,events,source=feed,basename='tail',start_frame=cut)
elif sys.argv[2]=='head':
    run(['-loglevel','warning','-y','-i','livesplit.partial.mp4','-map','0:v:0','-an','-c:v','copy','-frames:v',str(cut),'-video_track_timescale','600','-moov_size',str(cut*32),'head.mp4'],d/'head.log')
    probe_frames(d,'head.mp4',cut,'head-count')
    print('Verified head',cut,flush=True)
elif sys.argv[2]=='join':
    assert (d/'head-count.txt').is_file() and (d/'tail.mp4').is_file()
    assert not (d/'livesplit.mp4').exists()
    assert int(re.findall(r'(?m)^frame=(\d+)',(d/'head-count.txt').read_text())[-1])==cut
    assert int(re.findall(r'(?m)^frame=(\d+)',(d/'tail.progress').read_text())[-1])==n-cut
    (d/'resume-video.ffconcat').write_text(f"ffconcat version 1.0\nfile 'head.mp4'\nduration {cut/60:.9f}\nfile 'tail.mp4'\n",encoding='utf-8')
    run(['-y','-stats_period','3','-nostats','-progress','joined.progress','-f','concat','-safe','1','-i','resume-video.ffconcat','-i','livesplit.partial.mp4','-map','0:v:0','-map','1:a:0','-map_metadata','1','-c','copy','-video_track_timescale','600','-moov_size',str(4000000+n*52),'joined.mp4'],d/'joined.log')
    end=(d/'joined.progress').read_text()
    assert int(re.findall(r'(?m)^frame=(\d+)',end)[-1])==n
    assert abs(int(re.findall(r'(?m)^out_time_us=(\d+)',end)[-1])/1e6-n/60)<.05
    assert 'Non-monoton' not in (d/'joined.log').read_text(errors='ignore')
    (d/'livesplit.progress').rename(d/'original-render.progress')
    (d/'joined.progress').rename(d/'livesplit.progress')
    (d/'joined.mp4').rename(d/'livesplit.mp4')
    print('Joined',n,'frames')
