import json, subprocess, time
from pathlib import Path
p = Path('.hackgent/hackgent-demo.cast')
tmp = p.with_suffix('.tmp')
t0 = time.monotonic()
with tmp.open('w') as cast:
    print(json.dumps({'version':2,'width':100,'height':26,'title':'HackGent on Raspberry Pi 5'}),file=cast)
    def emit(text):
        print(text,flush=True)
        print(json.dumps([round(time.monotonic()-t0,3),'o',text.replace('\n','\r\n')+'\r\n']),file=cast,flush=True)
    emit('HackGent | When the brief changes, the checklist changes.\n')
    emit('Sample brief (v1)\n'+Path('examples/fresh-brief/brief-v1.txt').read_text().strip())
    emit('Correction (v2)\n'+Path('examples/fresh-brief/brief-v2.txt').read_text().strip())
    emit('\nRunning the replay on this Raspberry Pi using local Qwen...')
    cmd=['.venv-replay/bin/python','-u','file_brief.py','examples/fresh-brief','--local-port','18081']
    count=0
    with subprocess.Popen(cmd,stdout=subprocess.PIPE,text=True) as run:
        for line in run.stdout:
            row=json.loads(line)
            assert row['mode']=='local-model'
            count+=1
            emit('\n'+str(count)+'. '+row['decision'])
            card=row.get('card')
            if card:
                emit('  Deadline: '+card['deadline'])
                emit('  Missing: '+', '.join(card['missing']))
                emit('  Evidence: '+', '.join(card['sources']))
        assert run.wait()==0 and count==6
    emit('\nThe old approval was rejected. A verified receipt is still required.\nNo external submission was made.')
tmp.replace(p)
