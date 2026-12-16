import rate
import socket,ssl,http.client,ipaddress,urllib.parse,re,time,json,html.parser
import vault as v
from vault import check,Notice,js

FREE='deepseek/deepseek-v4.1-flash:free'
NEW='deepseek/deepseek-v4.1-flash-1214'
PRESETS={
'SandBase':'api.sandbase.ai/v1',
'DeepSeek':'api.deepseek.com/v1',
'OpenAI':'api.openai.com/v1',
'OpenRouter':'openrouter.ai/api/v1',
'Google Gemini':'generativelanguage.googleapis.com/v1beta/openai',
'Groq':'api.groq.com/openai/v1',
'Mistral':'api.mistral.ai/v1',
'Together':'api.together.xyz/v1',
'Fireworks':'api.fireworks.ai/inference/v1',
'Cerebras':'api.cerebras.ai/v1',
'Perplexity':'api.perplexity.ai',
'xAI':'api.x.ai/v1',
'Hugging Face':'router.huggingface.co/v1',
'NVIDIA':'integrate.api.nvidia.com/v1',
'GitHub Models':'models.github.ai/inference',
'Moonshot':'api.moonshot.ai/v1',
'Z.ai':'api.z.ai/api/paas/v4',
'SiliconFlow':'api.siliconflow.com/v1',
'DashScope':'dashscope-intl.aliyuncs.com/compatible-mode/v1',
'SambaNova':'api.sambanova.ai/v1',
'Nebius':'api.studio.nebius.ai/v1'}
PRESETS={k:'https://'+url for k,url in PRESETS.items()}
DEFAULT=dict(name='SandBase',base=PRESETS['SandBase'],model=FREE,key='',stream=True,
             limit=8192,steps=10,prompt='',temp='',auth='Bearer',legacy=False)
def config():
    db=v.get('providers',{})
    return {**DEFAULT,**db.get(v.get('active','SandBase'),{})}
def public():
    db=v.get('providers',{})
    db.setdefault('SandBase',DEFAULT)
    return dict(profiles={k:{**{f:x for f,x in p.items() if f!='key'},'ready':bool(p['key']) or p['auth']=='Nenhuma'} for k,p in db.items()},
                active=config()['name'],presets=PRESETS,models=[FREE,NEW,'deepseek/deepseek-v4.1-flash','deepseek/deepseek-v4-pro','deepseek/deepseek-v4-flash'])
def profile(d,save=False):
    name=d['name'].strip()
    check(re.fullmatch(r'[\w .()+-]{1,48}',name) and name not in ['__proto__','constructor','prototype'],'Escolha outro nome.')
    base=d['base'].strip().rstrip('/')
    urlparts(base,True)
    check(name not in PRESETS or base==PRESETS[name],'Para uma URL diferente, crie um perfil personalizado.')
    db=v.get('providers',{})
    old=db.get(name,{})
    auth=d.get('auth','Bearer')
    check(auth in ['Bearer','api-key','x-api-key','Nenhuma'])
    key=d.get('key','').strip()
    if not key and not d.get('clear') and base==old.get('base') and auth==old.get('auth'):
        key=old['key']
    if auth=='Nenhuma': key=''
    check(not key or re.fullmatch(r'[!-~]{1,2048}',key),'Chave inválida.')
    model=d['model'].strip()
    check(bool(re.fullmatch(r'[A-Za-z0-9_./:@+~-]{1,200}',model)) or not save,'Informe o ID do modelo.')
    temp=d.get('temp','')
    if temp!='':
        temp=float(temp)
        check(0<=temp<=2,'Temperatura de 0 a 2.')
    p=dict(name=name,base=base,model=model,key=key,auth=auth,stream=bool(d.get('stream',True)),
        limit=int(d.get('limit',8192)),steps=int(d.get('steps',10)),prompt=d.get('prompt','')[:4000],
        temp=temp,legacy=bool(d.get('legacy',False)))
    check(1<=p['limit']<=2_000_000,'Saída deve estar entre 1 e 2.000.000. Consulte a capacidade do provedor.')
    check(0<=p['steps']<=2**63-1,'Use um inteiro positivo, ou 0 para execução contínua.')
    p['effort']=d.get('effort','')
    check(isinstance(p['effort'],str) and re.fullmatch('[a-z0-9_-]{0,32}',p['effort']),'Esforço inválido.')
    p['quality']=d.get('quality','detalhado')
    check(p['quality'] in ('rascunho','detalhado','refinado','ultra'))
    p['visionLive']=d.get('visionLive') is True
    p['autoBlend']=bool(d.get('autoBlend',True))
    p['budget']=int(d.get('budget',0))
    check(p['budget']>=0,'Orçamento inválido.')
    p['showReason']=bool(d.get('showReason',True))
    p['reportUsage']=bool(d.get('reportUsage',False))
    p['context']=int(d.get('context',100000))
    check(1000<=p['context']<=3000000,'Histórico de 1.000 a 3 milhões de caracteres.')
    raw=str(d.get('rpm',30))
    maximum=rate.ceiling(p)
    check(re.fullmatch('[0-9]{1,6}',raw) and 1<=int(raw)<=maximum,f'{name} · escolha entre 1 e {maximum} chamadas por minuto no Lume.')
    p['rpm']=int(raw)
    if save:
        db[name]=p
        v.put('providers',db)
        v.put('active',name)
    return p

def urlparts(url,base=False):
    check(isinstance(url,str) and len(url)<=2048 and re.fullmatch(r'[!-~]+',url) and '\\' not in url,'URL HTTPS inválida. Use caracteres ASCII e codifique espaços.')
    u=urllib.parse.urlsplit(url)
    check(u.scheme=='https' and u.hostname and u.port in (443,None) and '@' not in u.netloc and
          not u.fragment and not (base and u.query) and
          re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+',u.hostname)
          and not u.hostname.endswith(('.localhost','.local','.internal','.home.arpa','.onion','.lan')),
          'Apenas HTTPS público na porta 443, sem credenciais ou fragmentos.')
    return u

NAT64=ipaddress.ip_network('64:ff9b::/96')
def allowed(ip):
    i=ipaddress.ip_address(ip)
    if i.version==6 and i in NAT64:
        # RFC 6052. The embedded IPv4 address must pass the regular public-only policy.
        i=ipaddress.IPv4Address(i.packed[-4:])
    if not i.is_global or i.is_multicast or i.is_reserved or i.is_loopback or i.is_link_local: return False
    if i.version==6:
        return i in ipaddress.ip_network('2000::/3') and not i.sixtofour and not i.teredo and not i.is_site_local
    return True

def resolve(host):
    addresses=socket.getaddrinfo(host.rstrip('.')+'.',443,type=socket.SOCK_STREAM)
    check(addresses and all(allowed(a[4][0]) for a in addresses),'O DNS retornou um destino local, privado ou reservado. Confira o provedor e execute lume rede no Termux.')
    return addresses
def network_report():
    for label,host in [('Provedor ativo',urlparts(config()['base'],True).hostname),('GitHub','api.github.com'),('Atualizações','raw.githubusercontent.com')]:
        try:
            records=resolve(host)
            kinds=set()
            for rec in records:
                ip=ipaddress.ip_address(rec[4][0])
                kinds.add('NAT64' if ip in NAT64 else 'IPv'+str(ip.version))
            print(label,'· DNS público ·',', '.join(sorted(kinds)))
        except Notice:print(label,'· DNS bloqueado pela política de rede')
        except OSError:print(label,'· falha na consulta DNS')
    print('Diagnóstico DNS. Não testa chave, TLS ou disponibilidade do modelo.')
def connect(host,timeout):
    addresses=resolve(host)
    # Use the validated numeric sockaddr directly. TLS still authenticates the original name.
    for fam,typ,proto,_,addr in addresses[:5]:
        s=socket.socket(fam,typ,proto)
        try:
            s.settimeout(8)
            s.connect(addr)
            s.settimeout(timeout)
            return s
        except OSError: s.close()
    raise Notice('Não consegui conectar ao destino.')

class PublicHTTPS(http.client.HTTPSConnection):
    def connect(self):
        sock=connect(self.host,self.timeout)
        try: self.sock=self._context.wrap_socket(sock,server_hostname=self.host)
        except Exception:
            sock.close()
            raise

def request(url,body=None,p=None):
    u=urlparts(url)
    headers={'User-Agent':'Lume/2.0','Accept':'application/json, text/event-stream' if p else 'text/plain, text/html, application/json'}
    if p and p['auth']!='Nenhuma':
        check(p['key'],'Configure a chave do provedor.')
        if p['auth']=='Bearer': headers['Authorization']='Bearer '+p['key']
        else: headers[p['auth']]=p['key']
    if body is not None: headers['Content-Type']='application/json'
    conn=PublicHTTPS(u.hostname,timeout=120 if p else 14,context=ssl.create_default_context())
    try:
        conn.request('POST' if body is not None else 'GET',(u.path or '/')+('?'+u.query if u.query else ''),
                     js(body).encode() if body is not None else None,headers)
        r=conn.getresponse()
        if r.status==429: raise rate.RateLimited(r.getheader('Retry-After'))
        if r.status!=200:
            hint={400:'Confira o ID, parâmetros e suporte a ferramentas. Tente Conversa ou desative o streaming.',
                401:'Confira a chave de API.',402:'Confira o saldo e a rota selecionada.',403:'Acesso negado.',
                404:'Confira o endereço e o modelo.',429:'Limite atingido. Aguarde antes de repetir.'}.get(r.status,'Redirecionamento bloqueado.' if 300<=r.status<400 else 'Falha no serviço.')
            raise Notice(f'HTTP {r.status} · {hint}')
        return conn,r
    except Exception:
        conn.close()
        raise

def catalog(p):
    rate.reserve(p=p)
    try: conn,r=request(p['base']+'/models',p=p)
    except rate.RateLimited as e:
        rate.block(e.delay,p)
        raise
    try:
        a=json.loads(r.read(4000000))['data']
        return [x for x in a if isinstance(x,dict) and isinstance(x.get('id'),str)]
    finally: conn.close()

def models(p):return sorted(x['id'] for x in catalog(p))[:6000]
def capabilities(p):
    check(p.get('model'),'Escolha um modelo.')
    row=next((x for x in catalog(p) if x['id']==p['model']),None)
    check(row is not None,'ID ausente no catálogo desta rota. Confira o ID exato.')
    return metadata(row)
def metadata(row):
    sources=[row]+[row[k] for k in ('top_provider','limits','capabilities','metadata','model_info') if isinstance(row.get(k),dict)]
    def number(*names):
        for x in sources:
            for k in names:
                n=x.get(k)
                if re.fullmatch('[1-9][0-9]{0,9}',str(n)):return int(n)
    levels=[]
    for x in sources:
        schemas=[x]+[x[k] for k in ('parameters','supported_parameters') if isinstance(x.get(k),dict)]
        for schema in schemas:
            for key in ('reasoning_effort','reasoning_efforts','supported_reasoning_efforts','reasoning_effort_levels','supported_reasoning_effort','reasoning_levels','reasoning'):
                a=schema.get(key)
                if isinstance(a,dict):a=a.get('enum') or a.get('levels') or a.get('supported_efforts') or a.get('values')
                if isinstance(a,list):
                    for val in a:
                        if isinstance(val,str) and re.fullmatch('[a-z0-9_-]{1,32}',val) and val not in levels and len(levels)<20:levels.append(val)
    return dict(context=number('context_length','context_window','max_context_length','max_context_tokens','context_window_size'),
                output=number('max_completion_tokens','max_output_tokens','max_tokens_out','max_output_length'),efforts=levels)
def effort_test(p):
    check(p['effort'] and p['model'],'Selecione modelo e esforço.')
    body=dict(model=p['model'],messages=[dict(role='user',content='Responda OK.')],reasoning_effort=p['effort'],stream=False)
    body['max_completion_tokens' if p['legacy'] else 'max_tokens']=min(32,p['limit'])
    rate.reserve(p=p)
    try:conn,r=request(p['base']+'/chat/completions',body,p)
    except rate.RateLimited as e:
        rate.block(e.delay,p)
        raise
    try:
        data=json.loads(r.read(256000))
        check(data.get('choices') and not data.get('error'),'Resposta inconclusiva.')
        return dict(ok=True)
    finally:conn.close()

def frames(r,stop):
    if 'text/event-stream' not in r.getheader('Content-Type','').lower():
        yield json.loads(r.read(4500000))
        return
    used=0
    start=time.monotonic()
    while True:
        stop()
        line=r.readline(1024*512)
        if not line: break
        used+=len(line)
        check(used<132000000 and time.monotonic()-start<3600,'Resposta acima do limite.')
        if not line.startswith(b'data:'): continue
        raw=line[5:].strip()
        if raw==b'[DONE]': break
        if raw: yield json.loads(raw)

class StreamLost(ConnectionError):pass

class EmptyReply(Exception):
    def __init__(self,usage,reason):
        self.usage=usage
        self.reason=reason

def complete(p,messages,tools,job):
    for attempt in range(2):
        try:return receive(p,messages,tools,job)
        except EmptyReply as e:
            job.check()
            job.t['tokens']+=e.usage
            job.budget_used+=e.usage or job.est
            job.t['budget_used']=job.budget_used
            why='O provedor enviou apenas raciocínio.' if e.reason else 'O provedor terminou sem texto nem ferramentas.'
            if attempt or not p['stream'] or job.partial.strip() or (p.get('budget') and job.budget_used>=p['budget']) or not p['model'].endswith((':free','-free')):
                raise Notice(why+' Nenhum corte por limite foi informado. Verifique a compatibilidade do modelo com imagens e ferramentas.') from None
            job.event('Resposta vazia',why+' Uma tentativa sem streaming, sem repetir edições.','warn')
            p=dict(p,stream=False)
            job.est=0
            job.first=None
            job.thinking=job.arguments=job.phase=''
            job.metrics={}
            job.t.pop('ttft',None)
            job.gate()
        except ssl.SSLCertVerificationError:
            raise Notice('Certificado TLS do provedor inválido. Confira a data e a hora.')
        except (OSError,http.client.HTTPException) as e:
            job.check()
            if isinstance(e,socket.gaierror):why='Falha ao resolver o domínio do provedor.'
            elif isinstance(e,TimeoutError):why='O provedor demorou demais para enviar dados.'
            elif isinstance(e,ssl.SSLError):why='Conexão TLS com o provedor interrompida.'
            elif isinstance(e,(ConnectionError,http.client.IncompleteRead)):why='Conexão com o provedor interrompida.'
            else:why='Falha durante a consulta ao provedor.'
            why+=' ('+type(e).__name__+')'
            if attempt or job.partial or not p['model'].endswith((':free','-free')) or not isinstance(e,(ConnectionError,TimeoutError,http.client.IncompleteRead,ssl.SSLEOFError)):
                raise Notice(why+' Pedido registrado. Para retomar, envie “Continua”.') from None
            job.event('Reconectando ao provedor',why+' Uma nova tentativa em 2 s.','warn')
            job.current='Reconectando ao provedor…'
            job.cancel.wait(2)
            job.gate()
            job.thinking=job.arguments=job.phase=''
            job.est=0
            job.first=None
            job.metrics={}
            job.t.pop('ttft',None)

def receive(p,messages,tools,job):
    body=dict(model=p['model'],messages=messages,stream=p['stream'])
    body['max_completion_tokens' if p['legacy'] else 'max_tokens']=p['limit']
    if p.get('effort'):body['reasoning_effort']=p['effort']
    if p['temp']!='': body['temperature']=p['temp']
    if p["stream"] and p.get("reportUsage"): body["stream_options"]={"include_usage":True}
    if tools: body['tools']=tools
    conn,r=rate.send(p,job,lambda: request(p['base']+'/chat/completions',body,p))
    job.response=r
    job.current='Conectado · aguardando dados'
    text=reason=''
    calls={}
    finish=None
    usage=0
    try:
        for x in frames(r,job.check):
            job.check()
            check('error' not in x,'Erro no fluxo da API. Confira as configurações.')
            metrics=x.get('usage') or {}
            usage=int(metrics.get('total_tokens') or usage)
            if metrics:
                job.metrics={k:int(metrics.get(k) or 0) for k in ['completion_tokens','prompt_tokens','total_tokens']}
                job.metrics['cached']=int((metrics.get('prompt_tokens_details') or {}).get('cached_tokens') or metrics.get('prompt_cache_hit_tokens') or 0)
            if not x.get('choices'): continue
            c=x['choices'][0]
            finish=c.get('finish_reason') or finish
            d=c.get('delta') or c.get('message') or {}
            if d.get('content'):
                if isinstance(d['content'],list):
                    d=dict(d,content=''.join(t['text'] for t in d['content'] if isinstance(t,dict) and t.get('type') in ('text','output_text') and isinstance(t.get('text'),str)))
                text+=d['content']
                check(len(text)<2400000,'Limite local da resposta atingido.')
                job.delta(d['content'],False)
            extra=d.get('reasoning_content') or d.get('reasoning') or ''
            if isinstance(extra,str) and extra:
                reason+=extra
                check(len(reason)<1800000,'Fluxo de raciocínio extenso demais.')
                if p.get('showReason',True): job.delta(extra,True)
            for n,tc in enumerate(d.get('tool_calls') or []):
                item=calls.setdefault(tc.get('index',n),dict(id='',type='function',function=dict(name='',arguments='')))
                if tc.get('id'): item['id']=tc['id']
                fn=tc.get('function') or {}
                for k in ['name','arguments']: item['function'][k]+=fn.get(k) or ''
                check(len(calls)<=20 and len(item['function']['arguments'])<=1000000,'Chamada extensa demais.')
                if item['function']['name']:
                    job.current='Preparando · '+item['function']['name'][:50]
                    job.arguments=item['function']['arguments'][-2400:]
                    if item['function']['name']=='modelar':job.draft3=item['function']['arguments']
        if finish is None and p['stream'] and 'text/event-stream' in r.getheader('Content-Type','').lower():raise StreamLost()
        check(finish!='content_filter','O provedor interrompeu a resposta por filtragem.')
        check(finish!='length' or (text.strip() and not calls),'O provedor informou corte por limite (length). Confira o contexto e o teto real de saída da API.')
        if not text.strip() and not calls:
            check(finish not in ('tool_calls','function_call'),'O provedor anunciou uma ferramenta sem enviar os argumentos.')
            raise EmptyReply(usage,bool(reason))
        if finish=='length': text+='\n\n[Resposta cortada pelo limite de saída.]'
        m=dict(role='assistant',content=text or None)
        if calls:
            check(len(calls)<=20,'Muitas ferramentas em um só passo.')
            m['tool_calls']=list(calls.values())
            for c in m['tool_calls']:
                if not c['id']: c['id']='call_'+v.uid()
            if reason: m['reasoning_content']=reason
        return m,usage
    finally:
        job.draft3=''
        job.response=None
        r.close()
        conn.close()

class Extract(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip=0
        self.out=[]
    def handle_starttag(self,tag,attrs):
        if tag in ['script','style','noscript','svg']: self.skip+=1
    def handle_endtag(self,tag):
        if tag in ['script','style','noscript','svg']: self.skip=max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip: self.out.append(data.strip())

def webpage(url):
    conn,r=request(url)
    try:
        typ=r.headers.get_content_type()
        check(typ in ('text/plain','text/html','application/json','text/markdown','application/xml','text/xml','text/csv'),'A página precisa ser de texto.')
        raw=r.read(700000).decode('utf-8','replace')
        if typ=='text/html':
            h=Extract()
            h.feed(raw)
            raw=' '.join(' '.join(h.out).split())
        return raw[:24000]
    finally: conn.close()
