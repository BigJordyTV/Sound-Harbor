import personal_music as music
from engine import Cancelled
import json, threading, winsound
from pathlib import Path
import wx
from engine import find_tools,run

ROOT=Path(__file__).resolve().parent
CATALOG=json.loads((ROOT/'catalog.json').read_text(encoding='utf8'))
FILES={x['file']:x for x in CATALOG}

def resolve(t):
    if 'personal' in t:
        item=music.read_item(t['personal'])
        t.update(path=item['path'],title=item['title'])
    elif 'sample' in t:
        item=FILES[t['sample']]
        t['path']=str(ROOT/'Library'/item['file'])
        t['title']=item['title']
    return t

class Browser(wx.Dialog):
    def __init__(self,parent):
        super().__init__(parent,title='Sound library | Built-in sounds and My Music')
        self.parent=parent
        z=wx.BoxSizer(wx.VERTICAL)
        def choice(name,items):
            z.Add(wx.StaticText(self,label=name),0,wx.TOP,8)
            box=wx.Choice(self,choices=items,size=(480,-1))
            box.SetName(name)
            z.Add(box,0,wx.EXPAND)
            return box
        self.kind=choice('Library type',['Soundscapes','Music','My Music'])
        self.group=choice('Category',[])
        self.sample=choice('Sample name and length',[])
        self.kind.SetSelection(parent.last_kind)
        self.kind.Bind(wx.EVT_CHOICE,self.categories)
        self.group.Bind(wx.EVT_CHOICE,self.items)
        self.sample.Bind(wx.EVT_CHOICE,self.stop)
        self.buttons=[]
        for label,handler in [('&Import files into My Music',self.import_files),('&Preview sample',self.play),('&Stop preview',self.stop),('&Add as new track',self.add)]:
            b=wx.Button(self,label=label)
            self.buttons.append(b)
            b.Bind(wx.EVT_BUTTON,handler)
            z.Add(b,0,wx.TOP|wx.EXPAND,7)
        self.categories()
        z.Add(wx.Button(self,wx.ID_CANCEL),0,wx.TOP|wx.EXPAND,7)
        frame=wx.BoxSizer(wx.VERTICAL)
        frame.Add(z,1,wx.ALL|wx.EXPAND,16)
        self.SetSizerAndFit(frame)
        self.kind.SetFocus()
    def categories(self,event=None):
        self.parent.last_kind=self.kind.GetSelection()
        self.pool=[x for x in CATALOG if x['kind']==self.kind.GetStringSelection()]
        if self.kind.GetSelection()==2: self.pool=music.library()
        self.group.SetItems(list(dict.fromkeys(x['group'] for x in self.pool)) or ['All imported tracks'])
        self.group.SetSelection(0)
        self.items()
    def items(self,event=None):
        self.stop()
        self.options=[x for x in self.pool if x['group']==self.group.GetStringSelection()]
        labels=[f"{x['title']}, {x['seconds']} seconds" for x in self.options]
        if self.kind.GetSelection()==2:
            from collections import Counter
            counts=Counter(x['title'].casefold() for x in self.options)
            labels=[name+(', ID '+x['file'][:6] if counts[x['title'].casefold()]>1 else '') for name,x in zip(labels,self.options)]
        self.sample.SetItems(labels or ['My Music is empty. Press Alt I to import files.'])
        for b in self.buttons[1:]: b.Enable(bool(labels))
        self.sample.SetSelection(0)
    def stop(self,event=None):
        winsound.PlaySound(None,0)
    def add(self,event):
        self.item=self.options[self.sample.GetSelection()]
        self.EndModal(wx.ID_OK)
    def play(self,event):
        self.stop()
        item=self.options[self.sample.GetSelection()]
        src=Path(item['path']) if 'path' in item else ROOT/'Library'/item['file']
        dst=Path(self.parent.temp.name)/(Path(item['file']).stem+'.wav')
        try:
            if not dst.exists():
                run([find_tools()[0],'-v','error','-y','-i',src,'-map','0:a:0','-t','30','-af','volume=0.45','-c:a','pcm_s16le',dst],threading.Event())
            winsound.PlaySound(str(dst),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
        except Exception as exc:
            dst.unlink(missing_ok=True)
            wx.MessageBox(str(exc),'Preview unavailable',wx.OK|wx.ICON_ERROR,self)

    def import_files(self,event=None):
        self.stop()
        with wx.FileDialog(self,'Import one or more files into My Music',wildcard='Audio files|'+music.FORMATS,style=wx.FD_OPEN|wx.FD_FILE_MUST_EXIST|wx.FD_MULTIPLE) as picker:
            if picker.ShowModal()!=wx.ID_OK: return False
            paths=picker.GetPaths()
        cancel=threading.Event()
        added=[]; duplicates=[]; failed=[]; selected=[]
        def worker():
            for path in paths:
                if cancel.is_set(): break
                try:
                    item,fresh=music.add_file(path,cancel)
                    selected.append(item['file'])
                    (added if fresh else duplicates).append(path)
                except Cancelled: break
                except Exception as exc: failed.append(Path(path).name+' — '+str(exc)[:300])
        progress=wx.ProgressDialog('My Music','Importing music files. Please wait.',maximum=len(paths)+1,parent=self,style=wx.PD_APP_MODAL|wx.PD_CAN_ABORT)
        try:
            job=threading.Thread(target=worker)
            job.start()
            while job.is_alive():
                done=len(selected)+len(failed)
                if not progress.Update(done,f'Importing music. {done} of {len(paths)} processed.')[0]: cancel.set()
                job.join(.08)
        finally: progress.Destroy()
        self.kind.SetSelection(2)
        self.categories()
        if selected:
            index=next((i for i,x in enumerate(self.options) if x['file']==selected[0]),0)
            self.sample.SetSelection(index)
        msg=f'{len(added)} added. {len(duplicates)} already in My Music. {len(failed)} failed.'
        if cancel.is_set(): msg+=' Import stopped. Completed imports were kept.'
        if failed: msg+='\n'+'\n'.join(failed[:4])
        if selected: msg+='\nPress Alt A to add the selected music to your project.'
        wx.MessageBox(msg,'My Music',wx.OK,self)
        self.sample.SetFocus()
        return True
