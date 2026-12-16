"""Boot the same audited CLI archive in the app-private Android process."""
import os,sys,threading,zipfile
def start(service,root,archive):
    os.environ['HOME']=root
    os.environ['LUME_ANDROID']='1'
    sys.argv=[archive]
    sys.path.insert(0,archive)
    with zipfile.ZipFile(archive) as z:
        source=z.read('__main__.py')
    mod={'__name__':'lume_mobile','__file__':archive+'/__main__.py'}
    exec(compile(source,mod['__file__'],'exec'),mod)
    v,h=mod['v'],mod['hub']
    v.init()
    h.init()
    def notify(job,kind):
        if h.options()['notify']:service.notice(str(kind)[:70])
    h.notify=notify
    h.notifier=lambda:None
    mod['serve'](False,service)
