"""Dependency checks and fixed Blender invocation. CLI-only package management."""
import os,sys,shutil,subprocess,tempfile,threading,contextlib
from pathlib import Path
import vault as v
from vault import check,Notice
render_lock=threading.Lock()
def binary(name):
    for p in (Path(sys.prefix)/'bin',Path('/usr/bin'),Path('/usr/local/bin')):
        if (p/name).is_file() and os.access(p/name,os.X_OK):return str(p/name)
def engine():
    native=binary('blender')
    if native:return native
    if binary('proot-distro') and (v.PRIVATE/'blender-proot').is_file():return 'debian'
def run(cmd,timeout=90,visible=False,env=None,cwd=None):
    result=subprocess.run(cmd,timeout=timeout,stdin=subprocess.DEVNULL,env=env,cwd=cwd or v.PRIVATE,
        stdout=None if visible else subprocess.DEVNULL,stderr=None if visible else subprocess.DEVNULL)
    return result.returncode==0
def login(path=None):
    cmd=[binary('proot-distro'),'login','lume-3d','--isolated']
    if path:cmd+=['--bind',str(path)+':/mnt']
    return cmd+['--']
def pkg(names):
    if names:
        check(binary('pkg'),'Use o gerenciador do sistema para instalar '+' '.join(names))
        check(run([binary('pkg'),'install','-y',*names],2400,True),'Falha do gerenciador de pacotes.')
def cli(cmd,args):
    kind=args[0] if args else 'base'
    check(kind in ('base','blender','video','avisos'),'Use lume install blender, video ou avisos.')
    required={'base':{'openssl':'openssl-tool','zstd':'zstd'},'blender':{},'video':{'ffmpeg':'ffmpeg'},'avisos':{'termux-notification':'termux-api'}}[kind]
    missing=[p for n,p in required.items() if not binary(n)]
    if cmd=='repair':
        import studio
        if not studio.xml_ready():
            print('pyexpat falhou. Conferindo versões de python e libexpat pelo Termux.',flush=True)
            missing.extend(['python','libexpat'])
    pkg(missing)
    if cmd=='repair':
        test=[sys.executable,'-I','-c',"import pyexpat;pyexpat.ParserCreate().Parse(b'<ok/>',True)"]
        check(run(test,visible=True),'O XML continua indisponível. Confira os pacotes do Termux. Chat e exportação continuam disponíveis.')
        print('Leitura XML funcionando.')
    if kind=='avisos':print('Instale também o aplicativo Termux:API compatível e permita notificações no Android.')
    if kind!='blender':
        check(all(binary(n) for n in required),'Dependências ausentes.')
        print('Dependências conferidas.')
        return
    local=binary('blender')
    if local:
        check(run([local,'--version']),'Blender local indisponível.')
        print('Blender local pronto.')
        return
    if binary('proot-distro') and run(login()+['/usr/bin/blender','--version']):
        (v.PRIVATE/'blender-proot').touch()
        print('Blender já instalado.')
        return
    check(shutil.disk_usage(v.PRIVATE).free>=2200*1024*1024,'Reserve ao menos 2,2 GiB para iniciar a instalação opcional.')
    pkg([] if binary('proot-distro') else ['proot-distro'])
    if not run(login()+['/bin/true']):
        check(run([binary('proot-distro'),'install','debian:trixie','--name','lume-3d'],2400,True),'Não consegui preparar o Debian. Atualize proot-distro e tente novamente.')
    if not run(login()+['/usr/bin/blender','--version']):
        check(run(login()+['apt-get','update'],1200,True))
        check(run(login()+['env','DEBIAN_FRONTEND=noninteractive','apt-get','install','-y','--no-install-recommends','blender'],3000,True))
    check(run(login()+['/usr/bin/blender','--version']),'O Blender não iniciou.')
    (v.PRIVATE/'blender-proot').touch()
    print('Blender configurado. Use 3D para testar o primeiro render.')
def render(d,kind):
    exe=engine()
    check(exe,'Use lume install blender, ou exporte como GLB.')
    check(kind!='mp4' or binary('ffmpeg'),'Use lume install video.')
    guest=exe=='debian'
    path='/mnt' if guest else str(d)
    cmd=(login(d)+['/usr/bin/blender'] if guest else [exe])+['-b','--factory-startup','--disable-autoexec','--python-exit-code','1','-t','2','-P',path+'/gerar.py','--',path,kind]
    env={k:os.environ[k] for k in ('PATH','PREFIX','LD_LIBRARY_PATH','LANG','ANDROID_ROOT','ANDROID_DATA','TMPDIR','HOME','TERM','PROOT_TMP_DIR') if k in os.environ}
    if not guest:env.update(HOME=path,TMPDIR=path,XDG_CONFIG_HOME=path)
    with render_lock:
        try:
            check(run(cmd,1200 if kind=='mp4' else 360,env=env,cwd=d),'Falha do Blender. Confira memória, versão e instalação.')
            if kind=='mp4':
                check(run([binary('ffmpeg'),'-v','error','-nostdin','-framerate','12','-i','f%04d.png','-c:v','libx264','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart','giro.mp4'],180,cwd=d),'Falha ao codificar o vídeo.')
        except subprocess.TimeoutExpired:raise Notice('Tempo de renderização esgotado.')
        if kind=='views':
            files=[d/('view%d.png'%n) for n in range(3)]
            check(all(f.is_file() and not f.is_symlink() and f.stat().st_size<=1024*1024 for f in files))
            return [f.read_bytes() for f in files]
        out=d/{'bake':'baked.json','mp4':'giro.mp4','blend':'modelo.blend','png':'render.png'}[kind]
        check(out.is_file() and not out.is_symlink() and out.stat().st_size<=v.LIMIT)
        return out.read_bytes()

