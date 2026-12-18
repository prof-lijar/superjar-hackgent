"""ProofPost: turn a public proof event into one reviewable founder post."""
import hashlib, json, re, sqlite3
from urllib.parse import urlsplit

PROFILES={'schools':{'angles':['classroom','outcome'],'cta':{
 'ko':'학교에서 AI 실습을 준비 중이라면, 학생들이 첫 프로젝트로 어떤 문제를 풀어 봤으면 하나요?',
 'en':'If you are planning a hands-on AI course, what would you have students build first?'}},
 'builders':{'angles':['build','outcome'],'cta':{
 'ko':'엣지에서 첫 AI 프로젝트를 배포한다면, 어떤 워크플로부터 시험해 보고 싶으세요?',
 'en':'If you were deploying your first edge AI project, which workflow would you try first?'}}}
HOOKS={
 'classroom':{'ko':'AI 수업에서 도구를 써 보는 것과, 내가 만든 에이전트를 직접 배포해 보는 건 다릅니다.', 'en':'Trying an AI tool in class is one thing. Deploying something you built is another.'},
 'build':{'ko':'AI 에이전트가 노트북의 데모를 벗어나 작은 기기에서 돌아가면, 다음에 만들고 싶은 것이 달라집니다.', 'en':'The interesting part of an AI demo is what people build once it leaves the laptop.'},
 'outcome':{'ko':'좋은 데모는 무엇을 만들 수 있는지 보여 줍니다. 더 궁금한 건 사람들이 실제로 무엇을 만들었느냐입니다.', 'en':'A demo shows what could be built. I care more about what people actually built.'}}

def pack(o): return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(o): return hashlib.sha256(pack(o).encode('utf-8')).hexdigest()

def source_url(url):
    p=urlsplit(url)
    return p.scheme=='https' and p.hostname=='super-jar.com' and p.username is None and p.port is None and not p.query and not p.fragment

class Engine:
    def __init__(self, path, catalog, select):
        self.db=sqlite3.connect(path, timeout=15)
        self.db.execute('CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS workspace (id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL)')
        self.catalog=catalog
        self.select=select

    def accept(self,e,ref):
        event_id=e['id']
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,60}',event_id): raise ValueError('invalid event ID')
        h=digest(e)
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            prior=self.db.execute('SELECT fingerprint FROM events WHERE id=?',(event_id,)).fetchone()
            row={'event':event_id,'input':ref,'published':False}
            if prior:
                return dict(row,outcome='duplicate-event' if prior[0]==h else 'id-conflict')
            raw=self.db.execute('SELECT data FROM workspace WHERE id=1').fetchone()
            s=json.loads(raw[0]) if raw else {'audience':'schools','language':'ko','active':{},'seen':{},'withdrawn':[]}
            row.update(self.reduce(e,s))
            self.db.execute('INSERT OR REPLACE INTO workspace VALUES (1,?)',(pack(s),))
            self.db.execute('INSERT INTO events VALUES (?,?)',(event_id,h))
        return row

    def reduce(self,e,s):
        kind=e['kind']
        if kind=='profile':
            a,l=e['audience'],e['language']
            if a not in PROFILES or l not in ('ko','en'): raise ValueError('unsupported profile')
            if (a,l)==(s['audience'],s['language']): return {'outcome':'profile-unchanged'}
            s.update(audience=a,language=l,active={})
            return {'outcome':'profile-saved','audience':a,'language':l}
        if kind in ('approve','reject'):
            did=e['draft_id']
            if did not in s['active']: return {'outcome':'stale-review'}
            draft=s['active'].pop(did)
            return {'outcome':'approved-local-copy','copy':draft['copy']} if kind=='approve' else {'outcome':'rejected'}
        pid=e['proof']
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,60}',pid): raise ValueError('invalid proof ID')
        if kind=='withdraw':
            if pid not in s['withdrawn']: s['withdrawn'].append(pid)
            s['active']={k:v for k,v in s['active'].items() if v['proof']!=pid}
            return {'outcome':'withdrawn'}
        if kind!='proof': raise ValueError('unknown event kind')
        if pid in s['withdrawn']: return {'outcome':'quiet-withdrawn'}
        p=self.catalog.get(pid,{})
        if p.get('visibility')!='public' or not p.get('reviewed'):
            return {'outcome':'quiet-unverified'}
        if not source_url(p['url']): return {'outcome':'quiet-invalid-source'}
        audience,lang=s['audience'],s['language']
        if audience not in p.get('audiences',[]): return {'outcome':'quiet-off-goal'}
        key=digest([pid,p['url'],p['facts'],audience,lang])
        if key in s['seen']: return {'outcome':'quiet-repeated-proof'}
        allowed=PROFILES[audience]['angles']
        brief={'audience':audience,'language':lang,'angles':allowed,'public_fact':p['facts'][lang]}
        result=self.select(brief)
        angle=result['angle']
        if angle not in allowed:
            return {'outcome':'needs-human-review','agent':result}
        fact=p['facts'][lang]
        copy='\n\n'.join((HOOKS[angle][lang],fact,PROFILES[audience]['cta'][lang],p['url']))
        did='post-'+e['id']+'-'+key[:8]
        draft={'id':did,'proof':pid,'language':lang,'audience':audience,'angle':angle,'channel':'LinkedIn',
               'copy':copy,'source_url':p['url'],'verified_fact':fact}
        s['active'][did]=draft
        s['seen'][key]=did
        return {'outcome':'draft-for-review','draft':draft,'agent':result}
