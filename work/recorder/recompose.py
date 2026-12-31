"""Rebuild the post-run movie in a new folder using only the three exported sources."""
import argparse,csv,datetime,os,re,shutil
from pathlib import Path
if __package__:
    from . import sidebar as sb,ls_render as panels,ls_splits as ls
else:
    import sidebar as sb,ls_render as panels,ls_splits as ls

def rebuild(video,preview=None):
    video=Path(video).resolve(strict=True)
    if not video.name.endswith('-game.mkv'):raise ValueError('Choose the original *-game.mkv')
    tag=video.name[:-9]
    if not re.fullmatch('[a-zA-Z0-9_-]{1,48}',tag):raise ValueError('Unrecognized recording tag')
    p=video.parent
    dest=p/(tag+'-edit-'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    sources={p/(tag+'-tas.jsonl'):'tas.jsonl',p/(tag+'-sync.json'):'sync.json'}
    for src in sources:
        if not src.is_file():raise FileNotFoundError(src)
    dest.mkdir()
    for src,target in sources.items():shutil.copy2(src,dest/target)
    zero,n,events=sb.read(dest)
    data=ls.build(dest)
    names=p/(tag+'-splits.csv')
    if names.is_file():
        with names.open(encoding='utf-8-sig',newline='') as f:
            text=[row['Segment'].strip() for row in csv.DictReader(f)]
        if len(text)!=len(data['times']) or not all(text):raise ValueError('Keep all split names and rows in the CSV')
        data['names'][:len(text)]=text
    ls.write_files(dest,data)
    states=ls.layouts(data)
    def feed(z,e,idx):return panels.generate(data,states,z,e,idx)
    if preview is not None:
        k=round(preview*sb.FPS)
        if not 0<=k<n:raise ValueError('Time outside recording')
        panel=panels.Image.frombytes('RGB',(512,1440),b''.join(next(feed(zero,events,[k]))))
        panel.save(dest/'preview.png')
        return dest
    # Give FFmpeg a private working directory without changing any original media.
    try:os.link(video,dest/'capture.mkv')
    except OSError:
        sb.rg.ensure_space(dest,video.stat().st_size+sb.rg.RESERVE+sb.rg.export_bytes(n/sb.FPS))
        shutil.copy2(video,dest/'capture.mkv')
    try:sb.render(dest,zero,n,events,source=feed,basename='livesplit')
    finally:(dest/'capture.mkv').unlink(missing_ok=True)
    return dest

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video',type=Path)
    parser.add_argument('--preview',type=float)
    args=parser.parse_args()
    print(rebuild(args.video,args.preview))
