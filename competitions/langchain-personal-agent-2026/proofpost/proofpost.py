"""ProofPost command: replay public-evidence and editorial-review events."""
import argparse, html, json
from pathlib import Path
from engine import Engine, pack
from editor import editor


def run(catalog,events,port=None,db=':memory:',demo=False):
    engine=Engine(db,json.loads(catalog.read_text(encoding='utf-8')),editor(port))
    result=[]; last=None
    try:
        for n,line in enumerate(events.read_text(encoding='utf-8').splitlines(),1):
            if not line.strip(): continue
            ref=f'{events.name}:{n}'
            try:
                e=json.loads(line)
                if demo and e.get('draft_id')=='$last': e=dict(e,draft_id=last)
                r=engine.accept(e,ref)
            except (AttributeError,TypeError,ValueError,KeyError) as error:
                r={'outcome':'invalid-input','input':ref,'published':False,'error':type(error).__name__}
            if 'draft' in r: last=r['draft']['id']
            result.append(r)
        return result
    finally: engine.db.close()


def html_report(rows):
    esc=lambda o:html.escape(str(o),quote=True)
    cards=[]
    for i,r in enumerate(rows,1):
        d=r.get('draft'); info=''
        if d:
            info=f'<p>LinkedIn review · {esc(d["audience"])} · {esc(d["language"])}</p><blockquote>{esc(d["copy"])}</blockquote><p>Source: <a href="{esc(d["source_url"])}" rel="noreferrer">SuperJar public website</a></p>'
        cards.append(f'<article class="{("draft" if d else "quiet")}"><h2><small>{i:02d}</small> {esc(r.get("event",r["input"]))} <span>{esc(r["outcome"])}</span></h2>{info}<details><summary>Evidence and decision</summary><pre>{esc(json.dumps(r,ensure_ascii=False,indent=2))}</pre></details></article>')
    body=''.join(cards)
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>ProofPost · Founder review</title><style>
:root{{background:#f6f5ef;color:#17211c;font:16px/1.55 system-ui,sans-serif}}main{{max-width:860px;margin:auto;padding:5vh 5vw}}h1{{font-size:clamp(2.7rem,8vw,5rem);line-height:1;letter-spacing:-.06em;margin:.35em 0}}header p{{max-width:46ch;color:#41514a}}.eyebrow,small{{color:#20634b;font:700 .82rem monospace;letter-spacing:.12em}}article{{background:#fff;border:1px solid #c5cec4;border-radius:14px;margin:12px 0;padding:14px 20px}}article.draft{{background:#ecf3e9;border-color:#477d5f}}h2{{font-size:1rem;display:flex;flex-wrap:wrap;align-items:center;gap:12px;margin:0 0 5px}}h2 span{{margin-left:auto;background:#dde8db;padding:3px 8px;border-radius:7px;font:.82rem monospace}}blockquote{{margin:10px 0;padding:14px;background:#fff;border-left:4px solid #34795b;white-space:pre-wrap;overflow-wrap:anywhere}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;font:.84rem/1.5 monospace}}summary{{cursor:pointer;color:#365845}}a{{color:#175941}}
</style></head><body><main><header><div class="eyebrow">PROOFPOST / LOCAL REVIEW</div><h1>Post the proof.<br>Skip the noise.</h1><p>One source-backed LinkedIn draft when new evidence fits your goal. Nothing is published automatically.</p></header>{body}</main></body></html>'''


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--catalog',type=Path,default=Path('fixtures/catalog.json'))
    p.add_argument('--events',type=Path,default=Path('fixtures/events.jsonl'))
    p.add_argument('--db',default=':memory:');p.add_argument('--local-port',type=int)
    p.add_argument('--trace',type=Path);p.add_argument('--html',type=Path);p.add_argument('--demo',action='store_true')
    a=p.parse_args()
    paths=[a.catalog.resolve(),a.events.resolve()]+[x.resolve() for x in (a.trace,a.html) if x]
    if a.db!=':memory:': paths.append(Path(a.db).resolve())
    if len(set(paths))!=len(paths):p.error('Use separate paths for inputs, database and outputs')
    rows=run(a.catalog,a.events,a.local_port,a.db,a.demo)
    if a.trace:a.trace.write_text(''.join(pack(r)+'\n' for r in rows),encoding='utf-8')
    if a.html:a.html.write_text(html_report(rows),encoding='utf-8')
    for r in rows: print(r.get('event',r['input']),r['outcome'],r.get('draft',{}).get('angle',''))

if __name__=='__main__':main()
