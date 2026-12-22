from pathlib import Path
import os
import re


def install(shell, desktop, root):
    exe = root/'.venv'/'Scripts'/'pythonw.exe'
    args = '"'+str(root/'launcher.pyw')+'"'
    
    name='Sound Harbor'
    paths = []
    for path in desktop.glob('*.lnk'):
        try:
            link=shell.CreateShortcut(str(path))
            target=Path(link.TargetPath)
            if (target==exe and link.Arguments==args) or (
                path.stem=='Sound Harbor' and target.is_relative_to(root.parent)
                and target.name.lower()=='pythonw.exe' and 'launcher.pyw' in link.Arguments):
                paths.append(path)
        except Exception:
            continue
    main=desktop/(name+'.lnk')
    n=1
    while main.exists() and main not in paths:
        n+=1
        main=desktop/f'{name} ({n}).lnk'
    for path in [main]+[p for p in paths if p!=main]:
        try:
            link=shell.CreateShortcut(str(path))
            link.TargetPath=str(exe)
            link.Arguments=args
            link.WorkingDirectory=str(root)
            link.Description='Sound Harbor 2.1.0'
            link.IconLocation=str(exe)+',0'
            link.Save()
            check=shell.CreateShortcut(str(path))
            if Path(check.TargetPath)!=exe or check.Arguments!=args or Path(check.WorkingDirectory)!=root:
                raise RuntimeError('Could not verify shortcut')
            print('Ready:',path.stem)
        except Exception as exc:
            if path==main: raise
            print('Could not update',path.stem,exc)
    print('Use the desktop shortcut named',main.stem)
    return main

if __name__=='__main__':
    import win32com.client
    from editor import Main
    from harbor_library import FILES,ROOT
    if len(FILES)!=499 or any(not (ROOT/'Library'/f).is_file() for f in FILES):
        raise RuntimeError('Incomplete sound library. Extract the full ZIP and run Setup again.')
    shell=win32com.client.Dispatch('WScript.Shell')
    main=install(shell,Path(shell.SpecialFolders('Desktop')),Path(__file__).resolve().parent)
    os.startfile(str(main))
