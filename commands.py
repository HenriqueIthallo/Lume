"""Local commands. Paths are interpreted only by the workspace file service."""
import shlex,sys,json
import vault as v,projects as pr
from vault import check,Notice
READ={'ls','tree','cat','head','tail','wc','sha256','grep','pwd','stat'}
WRITE={'cp','mv','rm','touch','mkdir'}
def command(argv,j=None):
    import agent
    check(0<len(argv)<=4,'Informe um comando por vez.')
    cmd,*a=argv
    check(cmd in READ|WRITE,'Comando fora da lista permitida.')
    if cmd in WRITE and j:check(j.autonomous and pr.isolated(),'Edição por comando só no projeto autônomo da sessão.')
    if cmd=='pwd':return pr.current()
    if cmd in ('ls','tree','grep'):
        check(len(a)==int(cmd=='grep'))
        if cmd=='grep':return agent.run_tool(j,'buscar',dict(texto=a[0])) if j else grep(a[0])
        return '\n'.join(f"{e['path']}  {e['size']} B" for e in v.files() if permitted(e['path']))[:30000]
    check(len(a)==(2 if cmd in ('cp','mv') else 1),'Quantidade de argumentos inválida.')
    path=pr.safer_file(a[0])
    with v.LOCK:
        if cmd=='mkdir':
            with v.parent(path+'/item',True):pass
            return path
        if cmd=='touch':
            v.write(path,b'','-')
            return path
        data=v.read(path)
        sha=v.digest(data)
        if cmd in ('cp','mv','rm'):
            if j and cmd!='cp':check(j.seen.get(path)==sha,'Leia o arquivo atual antes de mover ou excluir.')
            if cmd!='rm':v.write(pr.safer_file(a[1]),data,'-')
            if cmd!='cp':v.write(path,None,sha)
            return 'OK'
        if cmd=='sha256':return sha
        if cmd=='stat':return f'{len(data)} bytes · '+sha
        text=pr.clean(agent.as_text(data))
        if j and cmd=='cat' and len(text)<=32000:j.seen[path]=sha
        if cmd=='wc':return f'{len(text.splitlines())} linhas · {len(text)} caracteres'
        if cmd=='head':text='\n'.join(text.splitlines()[:20])
        if cmd=='tail':text='\n'.join(text.splitlines()[-20:])
        return text[:32000] if j else text
def permitted(path):
    try:pr.safer_file(path);return True
    except Notice:return False
def grep(term):
    check(0<len(term)<250)
    results=[]
    for f in v.files():
        path=f['path']
        if not permitted(path) or f['size']>4000000:continue
        try:lines=pr.clean(v.read(path).decode()).splitlines()
        except UnicodeError:continue
        for n,line in enumerate(lines,1):
            if term.casefold() in line.casefold():results.append(f'{path}:{n} {line[:200]}')
            if len(results)>=80:break
        if len(results)>=80:break
    return '\n'.join(results)
def cli(cmd,args):
    import agent,atelier
    if cmd in READ|WRITE:
        if cmd in ('mv','rm'):pr.checkpoint()
        print(agent.safe(command([cmd]+args)))
    elif cmd=='nova':print(pr.new_session(' '.join(args)))
    elif cmd=='sessoes':
        for n in pr.names():print('*' if n==pr.current() else '-',n)
    elif cmd=='abrir':
        pr.select(' '.join(args))
        print('Projeto aberto ·',pr.current())
    elif cmd=='historico':
        for row in v.chats():print(row['id'],agent.safe(row['title']))
    elif cmd=='undo':
        check(len(args)==1)
        v.undo(pr.safer_file(args[0]))
    elif cmd=='put':
        check(len(args)==1,'Use lume put arquivo < entrada')
        raw=sys.stdin.buffer.read(v.LIMIT+1)
        check(len(raw)<=v.LIMIT)
        v.write(pr.safer_file(args[0]),raw,'-')
    elif cmd in ('exec','modelar'):
        text=' '.join(args) or sys.stdin.read(60000)
        check(text.strip(),'Informe seu pedido.')
        j=atelier.job(pr.recent(),text) if cmd=='modelar' else agent.Job(pr.recent(),text,'auto' if pr.isolated() else 'work',False,terminal=True)
        j.terminal=True
        j.run()
        if j.t['error']:raise Notice(agent.safe(j.t['error']))
        if not j.phase:print(agent.safe(j.t['answer']))
    else:raise Notice('Use lume ajuda.')
