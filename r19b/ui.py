"""Use a disposable X11 display. Keep screenshots temporary."""
from pathlib import Path
import subprocess as sp,time,tempfile,sys,os
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'r17'))
from scale import window,xdo
os.environ['OMP_THREAD_LIMIT']='1'
with tempfile.TemporaryDirectory() as tmp,tempfile.TemporaryFile() as log:
    path=Path(tmp)/'cobaltmark'
    path.symlink_to(here.parent/'r17/worker')
    child=sp.Popen([path])
    try:
        with window(here/'resources',log) as (p,w,_):
            def page(y):
                xdo('mousemove','--window',w,70,y,'click',1)
                time.sleep(.45)
            def read():
                image=sp.check_output(['import','-window',w,'png:-'])
                return sp.check_output(['tesseract','stdin','stdout','--psm','6'],input=image,stderr=sp.DEVNULL).decode().lower()
            time.sleep(1.4)
            page(130)
            xdo('key','ctrl+f')
            time.sleep(.4)
            xdo('type','--delay',0,'CoBaLt')
            time.sleep(.35)
            result=read()
            assert 'cobaltmark' in result and 'processid' in result.replace(' ',''), result
            print('Mixed-case process name and Processes header visible')
            xdo('key','F6')
            time.sleep(.25)
            xdo('type','--delay',0,'xxx')
            time.sleep(.25)
            assert 'cobaltmark' not in read()
            print('Search focus retained while paused, miss removed the fixture')
            xdo('key','ctrl+a','BackSpace')
            xdo('type','--delay',0,'cobalt')
            time.sleep(.25)
            page(135)
            result=read()
            assert "cobaltmark" in result and "apps" in result and 'processid' not in result.replace(' ',''),result
            print('Apps synchronized on switch')
            page(181)
            result=read()
            assert 'cobaltmark' in result and 'processid' in result.replace(' ',''),result
            print('Processes synchronized on return')
            xdo('key','ctrl+f')
            time.sleep(.4)
            xdo('key','F6')
            child.terminate()
            child.wait()
            time.sleep(2.4)
            assert 'cobaltmark' not in read()
            print('Exited fixture removed after resume')
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait()
