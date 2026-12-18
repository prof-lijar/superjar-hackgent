#!/usr/bin/env python3
"""HackGent's bounded cold-build trial. Codex does the implementation."""
import argparse, hashlib, json, os, re, shutil, signal, socket, subprocess
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTEST = HERE / 'competitions' / 'langchain-personal-agent-2026'


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def write_state(root, state):
    tmp=root/'run.json.tmp'
    tmp.write_text(json.dumps(state,indent=2)+chr(10),encoding='utf-8')
    tmp.replace(root/'run.json')


def assess(lines):
    result={'events':0,'files_changed_items':0,'test_count':0,'thread_started':False,'turn_completed':False,'demo_exit_zero':False}
    for line in lines:
        try: event=json.loads(line)
        except ValueError: continue
        result['events']+=1
        kind=event.get('type')
        if kind=='thread.started': result['thread_started']=True
        if kind=='turn.completed': result['turn_completed']=True
        if kind!='item.completed': continue
        item=event.get('item') or {}
        if item.get('type')=='file_change' and item.get('status')=='completed': result['files_changed_items']+=1
        if item.get('type')!='command_execution' or item.get('exit_code')!=0: continue
        command=item.get('command',''); output=item.get('aggregated_output','')
        if 'python3 -m unittest discover -s tests' in command:
            match=re.search(r'Ran ([0-9]+) tests? in ', output)
            if match and re.search(r'^OK\s*$',output,re.M): result['test_count']=max(result['test_count'],int(match.group(1)))
        if 'python3 -m founder_marketing demo' in command: result['demo_exit_zero']=True
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run_id', help='New local run identifier; existing runs are never modified')
    args=parser.parse_args()
    if socket.gethostname()!='superjar01': parser.error('This trial runs on superjar01')
    if not re.fullmatch(r'cold-marketing-[a-z0-9-]{1,40}',args.run_id): parser.error('Invalid run ID')
    if CONTEST.resolve()!=CONTEST or not CONTEST.is_dir(): parser.error('Contest folder must be a real directory')
    runs=CONTEST/'hackgent-builds'
    runs.mkdir(exist_ok=True)
    if runs.resolve()!=runs: parser.error('Refuse redirected runs directory')
    codex=shutil.which('codex')
    if not codex: parser.error('Codex CLI not on PATH')
    brief=(CONTEST/'hackgent-cold-build-brief.md').read_text(encoding='utf-8')
    if not brief or len(brief)>14000: parser.error('Missing or oversized operator brief')
    os.umask(0o077)
    root=runs/args.run_id; root.mkdir()
    project=root/'project'; project.mkdir()
    (root/'input-brief.md').write_text(brief,encoding='utf-8')
    state={'state':'starting','run_id':args.run_id,'host':socket.gethostname(),'started_at':utc(),
           'engine':'codex exec','source_sha256':hashlib.sha256(brief.encode()).hexdigest(),'initial_entry_count':len(list(project.iterdir()))}
    write_state(root,state)
    cmd=[codex,'-a','never','exec','--ignore-user-config','--skip-git-repo-check',
         '--sandbox','workspace-write','-c','sandbox_workspace_write.network_access=false',
         '-c','web_search="disabled"','--json','--color','never','-C',str(project),'-']
    try:
        with (root/'events.jsonl').open('w') as out,(root/'engine.stderr.log').open('w') as err:
            worker=subprocess.Popen(cmd,cwd=project,stdin=subprocess.PIPE,stdout=out,stderr=err,text=True,start_new_session=True)
            state.update(state='running',worker_pid=worker.pid);write_state(root,state)
            try: worker.communicate(brief,timeout=2400)
            except subprocess.TimeoutExpired:
                os.killpg(worker.pid,signal.SIGTERM)
                try: worker.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(worker.pid,signal.SIGKILL);worker.wait()
                state['timed_out']=True
        with (root/'events.jsonl').open(encoding='utf-8',errors='replace') as log:
            checks=assess(log)
        targets=['README.md','PLAN.md','founder_marketing/__main__.py','submission/demo.md','evidence/demo.jsonl']
        missing=[f for f in targets if not (project/f).is_file() or (project/f).is_symlink() or not (project/f).resolve().is_relative_to(project)]
        good=worker.returncode==0 and checks['thread_started'] and checks['turn_completed'] and checks['test_count']>=6 and checks['demo_exit_zero'] and not missing
        state.update(state='passed' if good else 'needs-review',exit_code=worker.returncode,checks=checks,missing=missing)
    except OSError as exc:
        state.update(state='launcher-error',error=str(exc))
    state['finished_at']=utc();write_state(root,state)
    print(json.dumps(state,indent=2),flush=True)
    return 0 if state['state']=='passed' else 1


if __name__=='__main__': raise SystemExit(main())
