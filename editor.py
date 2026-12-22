from harbor_library import Browser,resolve
import wx, json, tempfile, threading, os, copy
from pathlib import Path
from engine import export, Cancelled

def pick(parent,title,formats,default=''):
    flags=wx.FD_SAVE|wx.FD_OVERWRITE_PROMPT if default else wx.FD_OPEN|wx.FD_FILE_MUST_EXIST
    with wx.FileDialog(parent,title,defaultFile=default,wildcard=formats,style=flags) as d:
        if d.ShowModal()==wx.ID_OK: return d.GetPath()

class Clip(wx.Dialog):
    def __init__(self,parent,t):
        super().__init__(parent,title='Edit '+(t.get('title') or Path(t['path']).name))
        z=wx.BoxSizer(wx.VERTICAL)
        self.fields={}
        for key,title in [('trim','Skip from original start, seconds'),('length','Seconds to keep, zero for rest'),('start','Place at project second'),('volume','Volume percent'),('fadein','Fade in, seconds'),('fadeout','Fade out, seconds')]:
            z.Add(wx.StaticText(self,label=title),0,wx.TOP,6)
            c=wx.SpinCtrlDouble(self,min=0,max=200 if key=='volume' else 86400,initial=t.get(key,0),inc=1 if key=='volume' else .1)
            c.SetDigits(0 if key=='volume' else 2)
            c.SetName(title)
            self.fields[key]=c
            z.Add(c,0,wx.EXPAND)
        for key,title in [('foreground','Foreground voice or main audio'),('loop','Repeat trimmed clip to project end')]:
            c=wx.CheckBox(self,label=title)
            c.SetValue(t.get(key,False))
            self.fields[key]=c
            z.Add(c,0,wx.TOP,8)
        z.Add(self.CreateButtonSizer(wx.OK|wx.CANCEL),0,wx.ALL,10)
        layout=wx.BoxSizer(wx.VERTICAL)
        layout.Add(z,1,wx.ALL|wx.EXPAND,16)
        self.SetSizerAndFit(layout)
        self.fields['trim'].SetFocus()

class Main(wx.Frame):
    def __init__(self):
        super().__init__(None,title='Sound Harbor 2.1.0 | Audio editor',size=(860,680))
        self.data=dict(tracks=[],video='',duck=True)
        self.temp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.busy=self.dirty=False
        self.last_kind=0
        p=wx.Panel(self)
        z=wx.BoxSizer(wx.VERTICAL)
        z.Add(wx.StaticText(p,label='Sound Harbor   /   Audio tracks in seconds'),0,wx.ALL,10)
        self.list=wx.ListBox(p)
        self.list.SetName('Audio tracks. Control I imports. Control L opens library. Control E edits.')
        z.Add(self.list,1,wx.ALL|wx.EXPAND,8)
        self.duck=wx.CheckBox(p,label='Lower music and soundscapes during foreground audio')
        self.duck.SetValue(True)
        self.duck.Bind(wx.EVT_CHECKBOX,self.toggle)
        z.Add(self.duck,0,wx.ALL,8)
        self.note=wx.TextCtrl(p,style=wx.TE_READONLY)
        self.note.SetName('Attached video')
        z.Add(self.note,0,wx.EXPAND|wx.ALL,8)
        grid=wx.GridSizer(0,2,5,5)
        menu=wx.Menu()
        bar=wx.MenuBar()
        self.controls=[]
        for name,key,action in [
          ('Add main audio','Ctrl+I',lambda:self.add(True)),('Import background file','Ctrl+B',lambda:self.add(False)),
          ('Sound library','Ctrl+L',self.library),('Layer all tracks and save','Ctrl+Shift+M',self.layer),
          ('Preview selected track','Ctrl+Shift+P',lambda:self.render('wav',True,True)),('Mute or unmute track','Ctrl+U',self.mute),
          ('Edit selected clip','Ctrl+E',self.edit),('Remove selected clip','Ctrl+Delete',self.remove),
          ('Attach slideshow MP4','Ctrl+Shift+I',self.attach),('Detach video','Ctrl+D',lambda:self.video('')),
          ('Preview audio','Ctrl+P',lambda:self.render('wav',True)),('Save MP3','Ctrl+M',lambda:self.render('mp3')),
          ('Save WAV','Ctrl+W',lambda:self.render('wav')),('Export frame MP4 to USB or folder','Ctrl+Shift+F',lambda:self.render('mp4')),
          ('Save project','Ctrl+S',self.save),('Open project','Ctrl+O',self.load),
          ('New project','Ctrl+N',self.new),('User guide','F1',lambda:os.startfile(str(Path(__file__).with_name('README.txt'))))]:
            b=wx.Button(p,label=name+' ('+key+')')
            grid.Add(b,0,wx.EXPAND)
            handler=lambda e,a=action:self.invoke(a)
            b.Bind(wx.EVT_BUTTON,handler)
            self.Bind(wx.EVT_MENU,handler,menu.Append(wx.ID_ANY,name+'\t'+key))
            self.controls.append(b)
        self.Bind(wx.EVT_MENU,lambda e:self.invoke(lambda:self.library(True)),menu.Append(wx.ID_ANY,'Import files into My Music\tCtrl+Shift+L'))
        for name,key,action in [('Project summary','F2',lambda:self.review(False)),('Selected track details','F3',lambda:self.review(True)),('Go to audio tracks','F4',self.focus_tracks),('Cancel export','F8',self.abort)]:
            self.Bind(wx.EVT_MENU,lambda e,a=action:a(),menu.Append(wx.ID_ANY,name+'\t'+key))
        bar.Append(menu,'&Actions')
        self.SetMenuBar(bar)
        z.Add(grid,0,wx.ALL|wx.EXPAND,8)
        self.cancel=wx.Button(p,label='Cancel export')
        self.cancel.Bind(wx.EVT_BUTTON,lambda e:self.stop.set())
        self.cancel.Disable()
        z.Add(self.cancel,0,wx.ALL,8)
        p.SetSizer(z)
        self.Bind(wx.EVT_CLOSE,self.close)
        self.list.Bind(wx.EVT_LISTBOX_DCLICK,lambda e:self.invoke(self.edit))
        self.refresh()
        self.controls[0].SetFocus()
    def abort(self):
        if self.busy: self.stop.set()
    def focus_tracks(self):
        if self.busy: self.cancel.SetFocus()
        elif self.list.GetCount(): self.list.SetFocus()
        else: self.controls[0].SetFocus()
    def review(self,selected):
        tracks=self.data['tracks']
        i=self.list.GetSelection()
        title='Track details' if selected else 'Project summary'
        if selected and i>=0:
            t=tracks[i]
            length=t['length'] or 'rest of file'
            message=(self.list.GetString(i)+f". Skip {t['trim']:g} seconds. Keep {length}. "
                     f"Fade in {t['fadein']:g} seconds. Fade out {t['fadeout']:g} seconds. "
                     f"Repeat {'on' if t['loop'] else 'off'}. File {t['path']}")
        elif selected: message='No track selected. Control I adds audio. F4 goes to tracks.'
        else:
            message=(f"{len(tracks)} audio tracks. "+('Export running. F8 cancels. ' if self.busy else 'Ready. ')+
                     ('Unsaved changes. ' if self.dirty else 'No unsaved changes. ')+
                     ('Automatic background lowering on. ' if self.data['duck'] else 'Automatic background lowering off. ')+self.note.GetValue())
        with wx.Dialog(self,title=title,size=(550,300)) as d:
            z=wx.BoxSizer(wx.VERTICAL)
            report=wx.TextCtrl(d,value=message,style=wx.TE_READONLY|wx.TE_MULTILINE)
            report.SetName(title)
            z.Add(report,1,wx.ALL|wx.EXPAND,10)
            z.Add(d.CreateButtonSizer(wx.CANCEL),0,wx.ALL,8)
            d.SetSizer(z)
            report.SetInsertionPoint(0)
            report.SetFocus()
            d.ShowModal()
    def invoke(self,action):
        if self.busy: return
        try: action()
        except Exception as ex: wx.MessageBox(str(ex),'Sound Harbor',wx.OK|wx.ICON_ERROR,self)
    def toggle(self,e):
        self.data['duck']=self.duck.GetValue()
        self.dirty=True
    def refresh(self,i=0):
        self.list.Clear()
        for n,t in enumerate(self.data['tracks'],1):
            kind='Main' if t['foreground'] else 'Background'
            if t.get('mute'): kind='Muted '+kind
            self.list.Append(f"{n}. {kind} | {t.get('title') or Path(t['path']).name} | starts at {t['start']:g} seconds | {t['volume']:g}%"+(' | repeats' if t['loop'] else ''))
        if self.list.GetCount(): self.list.SetSelection(min(i,self.list.GetCount()-1))
        self.note.ChangeValue(self.data['video'] or 'No video attached. Audio only.')
        self.duck.SetValue(self.data['duck'])
        self.focus_tracks()
    def library(self,import_now=False):
        with Browser(self) as dialog:
            try:
                if import_now: wx.CallAfter(dialog.import_files)
                if dialog.ShowModal()!=wx.ID_OK: return
                sample=dialog.item
            finally: dialog.stop()
        if sample['kind']=='My Music':
            self.edit(resolve(dict(personal=sample['file'],foreground=False,loop=False,volume=20)))
        else:
            self.edit(resolve(dict(sample=sample['file'],foreground=False,loop=True,volume=20)))
    def layer(self):
        with wx.SingleChoiceDialog(self,'Mix all unmuted tracks into one file','Layer all tracks',['MP3 audio','WAV audio','MP4 for picture frame']) as d:
            d.SetSelection(0)
            if d.ShowModal()==wx.ID_OK: self.render(['mp3','wav','mp4'][d.GetSelection()])
    def mute(self):
        i=self.selected()
        t=self.data['tracks'][i]
        t['mute']=not t.get('mute')
        self.dirty=True
        self.refresh(i)
    def add(self,main):
        path=pick(self,'Choose audio','Audio|*.wav;*.mp3;*.flac;*.m4a;*.aac;*.ogg;*.wma;*.mp4|All files|*.*')
        if path: self.edit(dict(path=path,foreground=main,volume=100 if main else 20))
    def selected(self):
        i=self.list.GetSelection()
        if i<0: raise ValueError('Select a track first.')
        return i
    def edit(self,t=None):
        tracks=self.data['tracks']
        i=len(tracks) if t else self.selected()
        t=t or tracks[i]
        with Clip(self,t) as d:
            if d.ShowModal()!=wx.ID_OK: return
            t.update({k:v.GetValue() for k,v in d.fields.items()})
        if i==len(tracks): tracks.append(t)
        self.dirty=True
        self.refresh(i)
    def remove(self):
        i=self.selected()
        self.data['tracks'].pop(i)
        self.dirty=True
        self.refresh(i)
    def attach(self):
        path=pick(self,'Attach narrated video','MP4 video|*.mp4')
        if path: self.video(path)
    def video(self,path):
        self.data['video']=path
        self.dirty=True
        self.refresh()
    def discard(self):
        return not self.dirty or wx.MessageBox('Discard unsaved edits?','Sound Harbor',wx.YES_NO|wx.NO_DEFAULT,self)==wx.YES
    def close(self,e):
        if self.busy or not self.discard(): e.Veto()
        else: e.Skip()
    def new(self):
        if self.discard():
            self.data=dict(tracks=[],video='',duck=True)
            self.dirty=False
            self.refresh()
    def save(self):
        path=self.destination('shpjson','Project')
        if path:
            Path(path).write_text(json.dumps(self.data,indent=2),encoding='utf8')
            self.dirty=False
    def load(self):
        if not self.discard(): return
        path=pick(self,'Open project','Sound Harbor project|*.shpjson')
        if path:
            obj=json.loads(Path(path).read_text(encoding='utf8'))
            if not isinstance(obj.get('tracks'),list) or 'video' not in obj or 'duck' not in obj: raise ValueError('Invalid project.')
            for track in obj['tracks']: resolve(track)
            self.data=obj
            self.dirty=False
            self.refresh()
    def destination(self,ext,name):
        path=pick(self,'Save '+name,ext.upper()+'|*.'+ext,name+'.'+ext)
        if path and not path.lower().endswith('.'+ext):
            path+='.'+ext
            if Path(path).exists() and wx.MessageBox('Replace '+path+'?','Confirm',wx.YES_NO|wx.NO_DEFAULT,self)!=wx.YES: return
        return path
    def render(self,ext,preview=False,solo=False):
        if ext=='mp4' and not self.data['video']: raise ValueError('Attach a slideshow with Control Shift I first.')
        path=tempfile.mktemp(dir=self.temp.name,suffix='.wav') if preview else self.destination(ext,'FRAME' if ext=='mp4' else 'Mix')
        if not path: return
        data=copy.deepcopy(self.data)
        if solo:
            track=data['tracks'][self.selected()]
            track.update(start=0,loop=False,mute=False)
            data.update(video='',tracks=[track],duck=False)
        else:
            data['tracks']=[t for t in data['tracks'] if not t.get('mute')]
        if not data['tracks'] and not data['video']: raise ValueError('Add or unmute a track first.')
        self.busy=True
        self.stop=threading.Event()
        for c in self.controls+[self.duck]: c.Disable()
        self.cancel.Enable()
        self.cancel.SetFocus()
        self.SetTitle('Sound Harbor | Preparing '+ext.upper())
        def work():
            try: seconds=export(data,path,self.stop)
            except Cancelled: wx.CallAfter(self.done,'Export canceled.')
            except Exception as ex: wx.CallAfter(self.done,'Export failed. '+str(ex))
            else: wx.CallAfter(self.done,f'Saved {seconds:.2f} seconds to {path}',path if preview else None)
        threading.Thread(target=work,daemon=True).start()
    def done(self,message,play=None):
        self.busy=False
        self.SetTitle('Sound Harbor 2.1.0 | Audio editor')
        for c in self.controls+[self.duck]: c.Enable()
        self.cancel.Disable()
        self.focus_tracks()
        if play: self.invoke(lambda:os.startfile(play))
        else: wx.MessageBox(message,'Sound Harbor',wx.OK,self)
