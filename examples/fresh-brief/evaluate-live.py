"""Run five independent synthetic briefs through live inference."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from file_brief import SourceFolder, FileBriefModel, prepare

CASES = [
    ('education', ['lesson-outline', 'accessibility-check'], ['lesson-outline'], ['accessibility-check']),
    ('robotics', ['safety-checklist', 'demo-outline'], ['safety-checklist'], ['demo-outline']),
    ('startup', ['founder-video', 'budget-sheet'], ['budget-sheet'], ['founder-video']),
    ('research', ['data-summary'], ['data-summary'], []),
    ('community', ['venue-plan', 'volunteer-roster'], [], ['venue-plan', 'volunteer-roster']),
]

for i, (name, required, present, missing) in enumerate(CASES):
    deadline = f'2027-02-{i+10:02d}T1{i}:30:00+09:00'
    brief = '\n'.join([name+' (synthetic)', 'Deadline: '+deadline]+['Required: '+x for x in required])+'\n'
    inventory = '\n'.join(['Present: '+x for x in present] or ['Nothing on file.'])+'\n'
    start=monotonic()
    result={'case':name,'mode':'local-model','brief':brief,'inventory':inventory,'expected_missing':missing}
    with TemporaryDirectory() as path:
        root=Path(path)
        (root/'brief-v1.txt').write_text(brief,encoding='utf-8')
        (root/'inventory.txt').write_text(inventory,encoding='utf-8')
        try:
            card, sources=prepare(SourceFolder(root),FileBriefModel(local_port=18081),1)
            assert card['deadline']==deadline and sorted(card['missing'])==sorted(missing) and sorted(card['required'])==sorted(required)
            assert set(card['sources'])==set(sources)
            result.update(outcome='passed',card=card,cited_text=sources)
        except (ValueError, AssertionError, OSError) as err:
            result.update(outcome='rejected',error=f'{type(err).__name__}: {err}')
    result['elapsed_seconds']=round(monotonic()-start,2)
    print(json.dumps(result),flush=True)
