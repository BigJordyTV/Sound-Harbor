import json, math, os, shutil, subprocess, tempfile, threading, wave, textwrap
from pathlib import Path
ROOT = Path(__file__).resolve().parent

class Cancelled(Exception): pass

def find_tools():
    for folder in (ROOT / 'ffmpeg' / 'bin', ROOT / 'bin', ROOT):
        a, b = folder / 'ffmpeg.exe', folder / 'ffprobe.exe'
        if a.is_file() and b.is_file(): return str(a), str(b)
    a, b = shutil.which('ffmpeg'), shutil.which('ffprobe')
    if a and b: return a, b
    if os.name == 'nt':
        local = Path(os.environ.get('LOCALAPPDATA',''))
        candidates = list((local/'Microsoft'/'WinGet'/'Packages').glob('Gyan.FFmpeg*/*/bin/ffmpeg.exe'))
        candidates += list((local/'Microsoft'/'WinGet'/'Links').glob('ffmpeg.exe'))
        for a in candidates:
            b = a.with_name('ffprobe.exe')
            if b.is_file(): return str(a), str(b)
    raise RuntimeError('FFmpeg and FFprobe were not found. Run Setup.bat, then restart the app. Or put both executables in the app folder under ffmpeg\\bin.')


def run(args, cancel):
    if cancel.is_set(): raise Cancelled()
    p = subprocess.Popen([str(a) for a in args], stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    try:
        while True:
            if cancel.is_set():
                p.kill(); p.communicate(); raise Cancelled()
            try: out, err = p.communicate(timeout=.2); break
            except subprocess.TimeoutExpired: pass
        if p.returncode:
            raise RuntimeError(err.decode('utf-8','replace').strip()[-3500:] or f'External program failed ({p.returncode}).')
        return out
    finally:
        if p.poll() is None: p.kill(); p.communicate()

def mix(project, narration, seconds, tmp, cancel):
    ff,probe=find_tools()
    base=[ff,'-v','error','-nostdin','-y']
    tracks=list(project.get('tracks',[]))
    if project.get('music'):
        tracks.append(dict(path=project['music'],volume=project['music_volume'],loop=True))
    clips=[]
    for i,t in enumerate(tracks):
        path=tmp/f'layer{i}.wav'
        args=base+['-i',t['path'],'-ss',t.get('trim',0),'-map','0:a:0']
        length=t.get('length',0) or seconds
        if length: args+=['-t',length]
        run(args+['-ar',48000,'-ac',2,'-c:a','pcm_s16le',path],cancel)
        with wave.open(str(path)) as f: duration=f.getnframes()/48000
        if not duration: raise ValueError('No audio after trim in '+t['path'])
        clips.append((path,t,duration))
    if not seconds:
        if not clips: raise ValueError('Add an audio clip or music first.')
        seconds=max(t.get('start',0)+d for _,t,d in clips)
    args=base+(['-i',narration] if narration else ['-f','lavfi','-t',seconds,'-i','anullsrc=r=48000:cl=stereo'])
    filters=['[0:a]aformat=channel_layouts=stereo[main]']
    groups={'main':['[main]'],'bed':[]}
    for i,(path,t,d) in enumerate(clips,1):
        start=t.get('start',0)
        if start>=seconds: raise ValueError('Clip starts after project end. Adjust start time for '+t['path'])
        args+=['-i',path]
        span=min(seconds-start,seconds if t.get('loop') else d)
        repeat=f'aloop=loop=-1:size={round(d*48000)},' if t.get('loop') and d<span else ''
        chain=f'[{i}:a]{repeat}asetpts=N/SR/TB,atrim=duration={span:.8f},volume={t["volume"]/100}'
        for kind,key in [('in','fadein'),('out','fadeout')]:
            fade=min(span,t.get(key,0))
            if fade: chain+=f',afade=t={kind}:st={(0 if kind=="in" else span-fade):.8f}:d={fade:.8f}'
        filters.append(chain+f',adelay={round(start*1000)}:all=1[c{i}]')
        groups['main' if t.get('foreground') else 'bed'].append(f'[c{i}]')
    def combine(key,target):
        items=groups[key]
        filters.append(''.join(items)+f'amix=inputs={len(items)}:normalize=0:duration=longest[{target}]')
    combine('main','voice')
    if groups['bed']:
        combine('bed','bg')
        if project.get('duck'):
            filters.extend(['[voice]asplit[v][key]','[bg][key]sidechaincompress=threshold=0.015:ratio=12:attack=15:release=350[b]'])
        else: filters.extend(['[voice]anull[v]','[bg]anull[b]'])
        filters.append('[v][b]amix=inputs=2:duration=first:normalize=0[m]')
    else: filters.append('[voice]anull[m]')
    filters.append('[m]alimiter=limit=0.95:latency=1[a]')
    out=tmp/'mix.wav'
    run(args+['-filter_complex',';'.join(filters),'-map','[a]','-t',seconds,out],cancel)
    return out,seconds

def write_audio(path,output,seconds,cancel):
    dst=Path(output)
    fd,name=tempfile.mkstemp(dir=dst.parent,suffix=dst.suffix)
    os.close(fd)
    try:
        codec=['-c:a','libmp3lame','-b:a','192k'] if dst.suffix.lower()=='.mp3' else ['-c:a','pcm_s16le']
        run([find_tools()[0],'-v','error','-y','-i',path]+codec+[name],cancel)
        if cancel.is_set(): raise Cancelled()
        os.replace(name,dst)
    finally:
        Path(name).unlink(missing_ok=True)
    return seconds

def export(project,dst,stop):
    import hashlib
    dst=Path(dst).resolve()
    video=project.get('video')
    if any(Path(p).resolve()==dst for p in [video]+[t['path'] for t in project['tracks']] if p):
        raise ValueError('Choose a different file name to protect your originals.')
    ff,probe=find_tools()
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        voice=seconds=None
        if video:
            data=json.loads(run([probe,'-v','error','-show_streams','-show_format','-of','json',video],stop))
            stream=next((s for s in data['streams'] if s['codec_type']=='video'),None)
            if not stream: raise ValueError('Choose an MP4 with video.')
            seconds=float(stream.get('duration') or data['format']['duration'])
            if any(s['codec_type']=='audio' for s in data['streams']):
                voice=tmp/'original.wav'
                run([ff,'-v','error','-i',video,'-map','0:a:0','-af','apad','-t',seconds,'-ar',48000,'-ac',2,voice],stop)
        mixed,seconds=mix(project,voice,seconds,tmp,stop)
        if dst.suffix.lower()!='.mp4': return write_audio(mixed,dst,seconds,stop)
        if not video: raise ValueError('Attach a slideshow MP4 first.')
        movie=tmp/'FRAME.mp4'
        run([ff,'-v','error','-i',video,'-i',mixed,'-map','0:v:0','-map','1:a:0',
             '-vf','scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1',
             '-r',30,'-c:v','libx264','-pix_fmt','yuv420p','-profile:v','baseline','-level','3.1','-preset','veryfast',
             '-maxrate','4M','-bufsize','8M','-c:a','aac','-b:a','192k','-movflags','+faststart','-t',seconds,movie],stop)
        streams=json.loads(run([probe,'-v','error','-show_streams','-of','json',movie],stop))['streams']
        if {s['codec_name'] for s in streams}!={'aac','h264'} or any(abs(float(s['duration'])-seconds)>.2 for s in streams):
            raise ValueError('Output format or duration check failed.')
        with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as f: stage=Path(f.name)
        try:
            def digest(src,target=None):
                h=hashlib.sha256()
                with open(src,'rb') as source:
                    while block:=source.read(1048576):
                        if stop.is_set(): raise Cancelled()
                        h.update(block)
                        if target: target.write(block)
                return h.digest()
            with stage.open('wb') as out: expected=digest(movie,out)
            if digest(stage)!=expected: raise IOError('Copy check failed.')
            if stop.is_set(): raise Cancelled()
            os.replace(stage,dst)
        finally: stage.unlink(missing_ok=True)
        return seconds
