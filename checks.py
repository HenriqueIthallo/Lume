"""Local regression tests. No network, no API key and no edits to a user's data."""
from pathlib import Path
import errno, stat, os, io, json, time, zipfile, threading, tempfile
from unittest.mock import patch
import vault as v, gateway as g, agent, rate

def test_hardlink(other,ok,reject):
    # Exercise the same read, write and listing checks even when Android
    # omits os.link or the file system refuses to create a hard link.
    path=v.WORK/'hard'
    create=getattr(os,'link',None)
    native=False
    if callable(create):
        try:
            create(other,path)
            native=True
        except NotImplementedError:pass
        except OSError as exc:
            if exc.errno not in (errno.EPERM,errno.EACCES,errno.ENOSYS,errno.EOPNOTSUPP,errno.EXDEV):
                raise
    def verify():
        reject(v.read,'hard')
        reject(v.write,'hard',b'bad',v.digest(b'protected'))
        ok(not v.files())
        ok(path.read_bytes()==b'protected')
    if native:
        ok(path.stat().st_nlink>=2)
        verify()
        path.unlink()
        print('Links físicos · teste nativo.')
        return
    path.write_bytes(b'protected')
    original=os.stat
    def multiple(name,*args,**kwargs):
        record=original(name,*args,**kwargs)
        if name=='hard' and kwargs.get('dir_fd') is not None:
            fields=list(record)
            fields[stat.ST_NLINK]=2
            return os.stat_result(fields)
        return record
    ok(v.read('hard')==b'protected')
    with patch.object(os,'stat',multiple):
        verify()
    path.unlink()
    print('Links físicos · contagem simulada neste aparelho.')

def local():
    counter=0
    def ok(cond):
        nonlocal counter
        if not cond: raise AssertionError('Verificação '+str(counter+1))
        counter+=1
    def reject(fn,*args):
        try: fn(*args)
        except (v.Notice,ValueError,OSError): ok(True)
        else: raise AssertionError('Bloqueio ausente em '+fn.__name__)
    with tempfile.TemporaryDirectory(dir=v.PRIVATE) as td:
        # The CLI exits immediately after this test.
        os.close(v.root)
        v.db.close()
        v.WORK=Path(td)/'work'
        v.PRIVATE=Path(td)/'private'
        v.init()
        for name in ('../private/data.sqlite','/etc/passwd','nested/../../file','./test','a\\b','.env','sub/.git/HEAD','~/x','a/b/','x\0'):
            reject(v.read,name,True)
            reject(v.write,name,b'bad','-')
        other=v.PRIVATE/'outside'
        other.write_bytes(b'protected')
        (v.WORK/'link').symlink_to(other)
        (v.WORK/'folder').symlink_to(v.PRIVATE)
        for name in ('link','folder/outside'):
            reject(v.read,name)
            reject(v.write,name,b'bad',v.digest(b'protected'))
        test_hardlink(other,ok,reject)
        ok(other.read_bytes()==b'protected' and not v.files())
        name='src/coração.json'
        v.write(name,b'{}','-')
        ok(v.read(name)==b'{}')
        reject(v.write,name,b'x','-')
        v.write(name,b'[]',v.digest(b'{}'))
        v.undo(name)
        ok(v.read(name)==b'{}')
        with zipfile.ZipFile(io.BytesIO(v.archive())) as z:
            ok(z.namelist()==[name] and z.read(name)==b'{}')
        for url in ('http://example.com','https://localhost','https://a.local','https://test.net:123/','file:///tmp/x','https://a@a.net','https://a.net#foo'):
            reject(g.urlparts,url)
        for ip in ('127.0.0.1','::1','10.0.0.1','172.16.0.1','192.168.1.2','100.64.0.1','169.254.169.254','::ffff:127.0.0.1','fe80::1','fc00::','224.0.0.1','2002:7f00:1::'):
            ok(not g.allowed(ip))
        ok(g.allowed('1.1.1.1') and g.allowed('2606:4700:4700::1111'))
        for x in ('7f00:1','a00:1','ac10:1','c0a8:1','6440:1','a9fe:a9fe','e000:1','ffff:ffff','c000:201'):
            ok(not g.allowed('64:ff9b::'+x))
        ok(g.allowed('64:ff9b::101:101'))
        a=(2,1,6,'',('1.1.1.1',443))
        b=(10,1,6,'',('64:ff9b::101:101',443,0,0))
        with patch.object(g.socket,'getaddrinfo',return_value=[b,a]),patch.object(g.socket,'socket') as sock:
            g.connect('example.org',5)
            ok(sock.return_value.connect.call_args.args[0]==b[4])
        with patch.object(g.socket,'getaddrinfo',return_value=[a,(10,1,6,'',('64:ff9b::7f00:1',443,0,0))]),patch.object(g.socket,'socket') as sock:
            reject(g.connect,'example.org',5)
            ok(not sock.called)
        import releases
        reject(releases.repo,'DONO/REPO')
        reject(releases.repo,'DONO/Lume')
        with patch.object(g.socket,'getaddrinfo',return_value=[(2,1,6,'',('10.0.0.1',443))]):
            reject(g.connect,'test.invalid',1)
        for base in g.PRESETS.values(): ok(g.urlparts(base,True).scheme=='https')
        key='SENTINEL_FAKE_KEY'
        p=g.profile(dict(g.DEFAULT,key=key),True)
        ok(key not in v.js(g.public()))
        reject(g.profile,dict(p,base='https://other.example/v1'))
        custom=g.profile(dict(p,name='Custom'),True)
        ok(not g.profile(dict(custom,key='',base='https://other.example/v1'))['key'])
        g.profile(p,True)
        j=agent.Job('','Teste','read',False)
        reject(agent.run_tool,j,'escrever',{})
        reject(agent.run_tool,j,'abrir_url',{})
        reject(agent.run_tool,j,'shell',{})
        ok(agent.run_tool(j,'validar_json',{'arquivo':name})=='JSON válido')
        ok('src/' in agent.run_tool(j,'buscar',{'texto':'{}'}))
        ok(not agent.Job('','Oi','chat',False).tools)
        class Stream(io.BytesIO):
            def getheader(self,*args): return 'text/event-stream'
        def frame(d,finish=None):
            return 'data: '+v.js(dict(choices=[dict(delta=d,finish_reason=finish)]))+'\n\n'
        def testcall(accept):
            calls=[]
            def fake(url,body,profile):
                calls.append(body)
                if len(calls)==1:
                    s=frame(dict(tool_calls=[dict(index=0,id='call1',function=dict(name='escrever',arguments='{"arquivo":"teste.txt",'))]))
                    s+=frame(dict(tool_calls=[dict(index=0,function=dict(arguments='"conteudo":"Olá!"}'))]),'tool_calls')
                else:
                    s=frame(dict(content='Fei'))+frame(dict(content='to'),'stop')
                return io.BytesIO(),Stream((s+'data: [DONE]\n\n').encode())
            job=agent.Job('','Teste','work',True)
            with patch.object(g,'request',fake):
                t=threading.Thread(target=job.run,daemon=True)
                t.start()
                for _ in range(250):
                    if job.pending or job.done: break
                    time.sleep(.01)
                ok(job.pending and job.pending['target']=='teste.txt' and 'Olá!' in job.pending['preview'])
                reject(job.decide,'wrong',True)
                job.decide(job.pending['id'],accept)
                t.join(3)
                ok(job.done and job.t['answer']=='Feito' and not job.t['error'])
                ok(calls[1]['messages'][-1]['role']=='tool')
                ok(v.read('teste.txt',True)==('Olá!'.encode() if accept else None))
                ok(key not in v.js(job.state()) and v.history(job.chat)[0]['answer']=='Feito')
        with patch.object(rate,'GAP',0):
            testcall(False)
            testcall(True)
        v.put(rate.STORE,{})
        with patch.object(g,'request',return_value=(io.BytesIO(),io.BytesIO(b'{"data":[{"id":"abc"}]}'))):
            ok(g.models(p)==['abc'])
        with patch.object(rate.time,'time',return_value=2000):
            v.put(rate.STORE,dict(log=[1941+i for i in range(30)]))
            ok(rate.meter()['used']==30)
            reject(rate.reserve)
            v.put(rate.STORE,{})
            rate.reserve()
            reject(rate.reserve)
            ok(rate.retry_seconds('17')==17 and rate.retry_seconds(None)==61)
            ok(rate.retry_seconds('Thu, 01 Jan 1970 00:33:45 GMT')==25)
        with patch.object(rate.time,'time',return_value=2061):
            ok(rate.meter()['used']==0)
            rate.block(7)
            ok(rate.meter()['wait']==8)
        job=agent.Job('','Teste','chat',False)
        job.t['step']=1
        v.put(rate.STORE,{})
        clock=[10000.]
        def advance(delay): clock[0]+=delay
        with patch.object(rate.time,'time',side_effect=lambda:clock[0]), patch.object(job.cancel,'wait',side_effect=advance):
            attempts=[]
            def request():
                attempts.append(clock[0])
                if len(attempts)==1: raise rate.RateLimited('10')
                return 'ok'
            ok(rate.send(p,job,request)=='ok' and len(attempts)==2 and attempts[1]-attempts[0]>=10)
            ok(rate.meter()['used']==2 and job.t['requests']==2)
            for _ in range(32): rate.reserve(job)
            ok(rate.meter()['used']<=30)
            job.stop()
            reject(rate.reserve,job)
            v.put(rate.STORE,{})
            other=agent.Job('','Teste','chat',False)
            other.t['step']=1
            def fail(): raise rate.RateLimited('7')
            with patch.object(other.cancel,'wait',side_effect=advance): reject(rate.send,p,other,fail)
            ok(other.t['requests']==3)
        ok(agent.safe('\x1b[31m').startswith('�'))
        import struct,projects as pr,studio,scene,roblox,extension
        from unittest.mock import Mock
        v.put(rate.STORE,{})
        ok(g.profile(dict(p,steps=5000000,limit=132000))['steps']==5000000)
        ok(g.profile(dict(p,steps=0))['steps']==0)
        reject(g.profile,dict(p,steps=-1))
        stream=frame({'reasoning_content':'fase'})+frame({'content':'abc'},'stop')
        w=agent.Job('','Teste','work',True)
        with patch.object(g,'request',return_value=(io.BytesIO(),Stream(stream.encode()))):
            answer,_=g.complete(p,[],[],w)
        ok(answer['content']=='abc' and w.state()['thought']=='fase')
        handler=Mock()
        handler.wfile=io.BytesIO()
        def done(_):
            w.done=True
        with patch.object(extension.time,'sleep',side_effect=done):
            extension.stream(handler,w)
        packets=[json.loads(x[6:]) for x in handler.wfile.getvalue().splitlines() if x]
        ok(packets[0]['thought']=='fase' and packets[0]['partial']=='abc' and packets[1]['done'])
        original=pr.current()
        pr.select('Teste',True)
        ok(not v.files() and not v.chats() and not v.history(w.chat))
        content=io.BytesIO()
        with zipfile.ZipFile(content,'w') as z: z.writestr('../private.txt',b'bad')
        reject(pr.unpack,content.getvalue())
        for f in ('ids/secret.key','foo/.env','id_ed25519','tokens.json','privado.sqlite','prod.env'):
            reject(pr.safer_file,f)
        v.write('cena.json',v.js(scene.SAMPLE).encode(),'-')
        point=pr.checkpoint()
        v.write('temp.txt',key.encode(),'-')
        ok(key not in agent.run_tool(w,'ler',dict(arquivo='temp.txt')))
        ok('temp.txt' not in agent.run_tool(w,'buscar',dict(texto='SENTINEL')))
        reject(pr.sanitized,key)
        pr.restore(point)
        ok(v.read('temp.txt',True) is None)
        glb=scene.generate(scene.SAMPLE,'glb')
        ok(glb[:4]==b'glTF' and len(glb)==int.from_bytes(glb[8:12],'little'))
        with zipfile.ZipFile(io.BytesIO(scene.generate(scene.SAMPLE,'zip'))) as z:
            ok(z.read('modelo.glb')==glb and 'gerar.py' in z.namelist())
        reject(scene.validate,{'objects':[{'type':'python'}]})
        def num(i): return struct.pack('<I',i)
        def field(s): return num(len(s))+s
        def block(kind,b): return kind+num(0)+num(len(b))+num(0)+b
        xml=b'<roblox><Item class="Script"><Properties><ProtectedString name="Source">abc</ProtectedString></Properties></Item></roblox>'
        binary=b'<roblox!\x89\xff\r\n\x1a\n'.ljust(32,b'\0')+block(b'INST',num(1)+field(b'Script')+b'\0'+num(1)+num(0))+block(b'PROP',num(1)+field(b'Source')+b'\1'+field(b'abc'))
        for sample in (binary,xml):
            if sample==xml:
                try: import pyexpat
                except ImportError: continue
            ok(studio.scripts(sample,0)=='abc')
            ok(studio.scripts(studio.scripts(sample,0,'return 42'),0)=='return 42')
        reject(studio.scripts,b'<!DOCTYPE roblox><roblox/>')
        fake='example_local_value'
        roblox.configure(dict(universe='1',place='2',key=fake))
        ok(fake not in v.js(roblox.info()) and fake not in roblox.public_answer(dict(description=fake,private=fake)))
        ok(fake not in pr.clean('prefix '+fake))
        v.write('novo.rbxlx',xml,'-')
        with patch.object(roblox,'transport',side_effect=[{},binary,{'versionNumber':3}]) as net:
            posted=roblox.execute('publicar',{'arquivo':'novo.rbxlx'})
            ok(posted['versionNumber']==3 and roblox.backup_file(posted['backup'])==binary)
            ok([x.args[0] for x in net.call_args_list]==['GET','GET','POST'])
        with patch.object(roblox,'transport',side_effect=[{},b'invalid']) as net:
            reject(roblox.execute,'publicar',{'arquivo':'novo.rbxlx'})
            ok(net.call_count==2)
        ok('roblox_cloud' not in agent.Job('','Teste','work',False).names)
        v.put(pr.setting('rights'),{'rbx':True})
        ok('roblox_cloud' in agent.Job('','Teste','work',False).names)
        pr.select(original)
        ok(not roblox.info()['hasKey'] and v.read('cena.json',True) is None)
        import tests3; tests3.local(ok,reject)

        os.close(v.root)
        v.db.close()
    print(f'Lume · {counter} verificações passaram. Teste local sem consultas externas.')
