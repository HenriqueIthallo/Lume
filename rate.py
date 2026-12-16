"""One conservative SandBase quota for all local profiles, persisted across launches."""
import email.utils, math, time, urllib.parse
import vault as v

CAP=30
WINDOW=60.0
GAP=2.05
STORE='sandbase_clock_v1'

class RateLimited(v.Notice):
    def __init__(self,header):
        self.delay=retry_seconds(header)
        super().__init__(f'HTTP 429 · Limite do provedor. Aguarde {self.delay} s.')

def retry_seconds(header):
    try:
        n=float(header)
        if not math.isfinite(n): return 61
        return max(1,math.ceil(n))
    except (ValueError,TypeError):
        try: return max(1,math.ceil(email.utils.parsedate_to_datetime(header).timestamp()-time.time()))
        except (TypeError,ValueError,AttributeError,OverflowError,IndexError): return 61

def matches(p):
    return urllib.parse.urlsplit(p['base']).hostname=='api.sandbase.ai'

def window(now):
    d=v.get(STORE,{})
    log=[x for x in d.get('log',[]) if x>now-WINDOW]
    due=max(d.get('until',0),log[-1]+GAP if log else 0,log[0]+WINDOW+.1 if len(log)>=CAP else 0)
    return log,max(0,due-now)

def meter():
    with v.LOCK:
        log,wait=window(time.time())
        return dict(used=len(log),cap=CAP,wait=math.ceil(wait))

def block(seconds):
    with v.LOCK:
        d=v.get(STORE,{})
        d['until']=max(d.get('until',0),time.time()+seconds+.25)
        v.put(STORE,d)

def reserve(job=None):
    announced=False
    while True:
        if job: job.check()
        with v.LOCK:
            now=time.time()
            log,delay=window(now)
            if delay<=0:
                v.put(STORE,dict(log=log+[now]))
                return
        secs=math.ceil(delay)
        if not job or delay>600:
            raise v.Notice(f'Limite SandBase · aguarde {secs} s para consultar novamente.')
        job.current=f'Limite SandBase · {len(log)}/{CAP} · retomando em {secs} s'
        if job.terminal and not announced:
            print(job.current)
            announced=True
        job.cancel.wait(min(delay,1))

def send(p,job,request):
    sand=matches(p)
    for attempt in range(3):
        if sand: reserve(job)
        job.check()
        if hasattr(job,"gate"): job.gate()
        job.current=f"Consultando {p['name']} · {job.t['step']}/{p['steps'] or '∞'}"
        job.t['requests']=job.t.get('requests',0)+1
        try: return request()
        except RateLimited as e:
            if not sand: raise
            block(e.delay)
            if attempt>=2 or e.delay>599 or not p['model'].endswith((':free','-free')): raise
            job.event('HTTP 429 · SandBase',f'Retomada automática em pelo menos {e.delay} s. Tentativa {attempt+1}/2.','warn')
