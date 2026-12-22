"""Version-independent, local personal audio store."""
import hashlib, json, math, os, re, tempfile, shutil
from pathlib import Path
from engine import find_tools, run, Cancelled

HOME=Path(os.environ.get('LOCALAPPDATA',Path.home()))/'SoundHarbor'/'My Music'
FORMATS='*.mp3;*.wav;*.m4a;*.flac;*.ogg;*.aac;*.wma;*.opus;*.aif;*.aiff;*.mp4'
def read_item(key):
    if not re.fullmatch('[0-9a-f]{64}',key): raise ValueError('Invalid personal music ID.')
    folder=HOME/key
    try:
        item=json.loads((folder/'info.json').read_text(encoding='utf8'))
        if item['ext'] not in [s[1:] for s in FORMATS.split(';')]: raise ValueError()
        src=folder/('audio'+item['ext'])
        if not src.is_file() or not isinstance(item['title'],str) or not float(item['seconds'])>0: raise ValueError()
    except (OSError,TypeError,KeyError,ValueError) as e:
        raise ValueError('Personal track unavailable. Reimport the original file or restore My Music.') from e
    return dict(item,file=key,path=str(src),kind='My Music',group='All imported tracks')

def library():
    rows=[]
    for f in HOME.glob('*/info.json'):
        try: rows.append(read_item(f.parent.name))
        except ValueError: continue
    rows.sort(key=lambda x:(x['title'].casefold(),x['file']))
    return rows

def add_file(source,cancel):
    src=Path(source)
    ext=src.suffix.lower()
    if '*'+ext not in FORMATS.split(';'): raise ValueError('Unsupported file extension.')
    HOME.mkdir(parents=True,exist_ok=True)
    tmp=Path(tempfile.mkdtemp(dir=HOME,prefix='incoming-'))
    try:
        dest=tmp/('audio'+ext)
        h=hashlib.sha256()
        with src.open('rb') as f, dest.open('wb') as out:
            while block:=f.read(1048576):
                if cancel.is_set(): raise Cancelled()
                h.update(block)
                out.write(block)
        key=h.hexdigest()
        if (HOME/key).exists(): return read_item(key),False
        ff,probe=find_tools()
        result=json.loads(run([probe,'-v','error','-select_streams','a:0','-show_entries','stream=duration:format=duration','-of','json',dest],cancel))
        if not result.get('streams'): raise ValueError('No audio stream found.')
        duration=float(result['streams'][0].get('duration') or result['format'].get('duration',0))
        if not math.isfinite(duration) or duration<=0: raise ValueError('Unable to read duration.')
        run([ff,'-nostdin','-v','error','-xerror','-i',dest,'-map','0:a:0','-t','1','-f','null','-'],cancel)
        meta=dict(ext=ext,title=src.name,seconds=max(.01,round(duration,2)))
        (tmp/'info.json').write_text(json.dumps(meta),encoding='utf8')
        if cancel.is_set(): raise Cancelled()
        tmp.rename(HOME/key)
        return read_item(key),True
    finally:
        if tmp.exists(): shutil.rmtree(tmp,ignore_errors=True)
