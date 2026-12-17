"""Boot the same audited CLI archive in the app-private Android process."""
import os,sys,threading,zipfile
def start(service,root,archive):
    os.environ['HOME']=root
    os.environ['LUME_NATIVE']=str(service.getApplicationInfo().nativeLibraryDir)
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
    if service.getApplicationInfo().flags & 2:
        def probe():
            from java import jclass
            log=jclass("android.util.Log")
            try:
                import ocengine as oc,subprocess
                with oc.runtime('') as (exe,wd,env):
                    out=subprocess.run([exe,'--version'],cwd=wd,env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=20)
                    if out.returncode or not out.stdout.strip():raise ValueError('version')
                    log.i('LumeTest','ENGINE_OK')
                models=oc.settings(dict(action='models'))['models']
                log.i('LumeTest','CATALOG_OK '+str(len(models)))
            except Exception as exc:
                log.e('LumeTest','ENGINE_FAIL '+type(exc).__name__)
        threading.Thread(target=probe,daemon=True).start()
    def notify(job,kind):
        if h.options()['notify']:service.notice(str(kind)[:70])
    h.notify=notify
    h.notifier=lambda:None
    mod['serve'](False,service)
