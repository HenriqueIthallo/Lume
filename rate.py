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

def key(p):
    return STORE if not p or matches(p) else 'rate3/'+urllib.parse.urlsplit(p['base']).hostname
def ceiling(p):return 30 if not p or matches(p) else 6000
def cap(p):
    return min(ceiling(p),max(1,int((p or {}).get('rpm',30))))
def window(now,p=None):
    d=v.get(key(p),{})
    log=[x for x in d.get('log',[]) if x>now-WINDOW]
    due=max(d.get('until',0),log[-1]+(GAP if cap(p)==30 else 60/cap(p)) if log else 0,log[-cap(p)]+WINDOW+.1 if len(log)>=cap(p) else 0)
    return log,max(0,due-now)

def meter(p=None):
    with v.LOCK:
        log,wait=window(time.time(),p)
        return dict(used=len(log),cap=cap(p),wait=math.ceil(wait))

def block(seconds,p=None):
    with v.LOCK:
        d=v.get(key(p),{})
        d['until']=max(d.get('until',0),time.time()+seconds+.25)
        v.put(key(p),d)

def reserve(job=None,p=None):
    announced=False
    while True:
        if job: job.gate()
        with v.LOCK:
            now=time.time()
            log,delay=window(now,p)
            if delay<=0:
                v.put(key(p),dict(log=log+[now]))
                return
        secs=math.ceil(delay)
        if not job or delay>600:
            raise v.Notice(f'Cota do provedor · aguarde {secs} s para consultar novamente.')
        job.current=f'Cota do provedor · {len(log)}/{cap(p)} · retomando em {secs} s'
        if job.terminal and not announced:
            print(job.current)
            announced=True
        job.cancel.wait(min(delay,1))

def send(p,job,request):
    for attempt in range(3):
        reserve(job,p)
        job.check()
        if job.paused.is_set():
            job.gate()
            reserve(job,p)
        job.clock=time.monotonic()
        job.current=f"Aguardando primeiro token · {p['name']} · {job.t['step']}/{p['steps'] or '∞'}"
        job.t['requests']=job.t.get('requests',0)+1
        try: return request()
        except RateLimited as e:
            block(e.delay,p)
            if attempt>=2 or e.delay>599 or not p['model'].endswith((':free','-free')): raise
            job.event('HTTP 429 · Provedor',f'Retomada automática em pelo menos {e.delay} s. Tentativa {attempt+1}/2.','warn')
