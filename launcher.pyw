import os, sys, traceback
from pathlib import Path
try:
    import wx
    from editor import Main
    app=wx.App(False)
    frame=Main(); frame.Show(); app.MainLoop()
except Exception:
    log=Path(os.environ.get('LOCALAPPDATA',str(Path.home()))) / 'SoundHarbor' / 'startup-error.txt'
    log.parent.mkdir(parents=True,exist_ok=True)
    log.write_text(traceback.format_exc(),encoding='utf-8')
    import ctypes
    ctypes.windll.user32.MessageBoxW(None,'The program could not start. Run Setup.bat again. Error details: '+str(log),'Sound Harbor',0x10)
