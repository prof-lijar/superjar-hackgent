import json,tempfile,unittest
from pathlib import Path
from engine import Engine,pack,source_url
from proofpost import run,html_report

C=Path('fixtures/catalog.json'); E=Path('fixtures/events.jsonl')
EXPECTED='quiet-unverified quiet-unverified draft-for-review duplicate-event quiet-repeated-proof profile-saved quiet-off-goal draft-for-review withdrawn stale-review quiet-withdrawn profile-saved draft-for-review approved-local-copy'.split()

class ProofPostTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.rows=run(C,E,demo=True)

    def test_full_replay(self): self.assertEqual([r['outcome'] for r in self.rows],EXPECTED)

    def test_exact_sources_and_calls(self):
        for r in self.rows:
            if 'draft' not in r: continue
            d=r['draft']
            self.assertIn(d['verified_fact'],d['copy'])
            self.assertIn(d['source_url'],d['copy'])
            self.assertEqual(r['agent']['tool_calls'],['read_public_brief'])

    def test_personalization_changes_angle_and_language(self):
        a,b=(self.rows[i]['draft'] for i in (2,7))
        self.assertEqual(a['proof'],b['proof'])
        self.assertEqual((a['angle'],a['language'],b['angle'],b['language']),('classroom','ko','build','en'))

    def test_private_never_reaches_agent_or_trace(self):
        e=Engine(':memory:',json.loads(C.read_text()),lambda _:self.fail('model must not be called'))
        self.assertEqual(e.accept({'id':'p','kind':'proof','proof':'private-note','body':'PRIVATE_SENTINEL'},'t:1')['outcome'],'quiet-unverified')
        self.assertNotIn('PRIVATE_SENTINEL',pack(self.rows))
        e.db.close()

    def test_no_posting(self):
        self.assertTrue(all(r['published'] is False for r in self.rows))
        self.assertNotIn('copy',self.rows[9]);self.assertIn('copy',self.rows[-1])

    def test_no_unapproved_hype(self):
        e=Engine(':memory:',json.loads(C.read_text()),lambda _: {'angle':'invent-revenue'})
        r=e.accept({'id':'bad','kind':'proof','proof':'campus'},'t:2')
        self.assertEqual(r['outcome'],'needs-human-review');self.assertNotIn('draft',r)
        e.db.close()

    def test_dedup_survives_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            db=Path(folder)/'test.sqlite'; catalog=json.loads(C.read_text())
            event={'id':'daily','kind':'proof','proof':'campus'}
            a=Engine(db,catalog,lambda _:{'angle':'classroom'});a.accept(event,'t:1');a.db.close()
            b=Engine(db,catalog,lambda _:self.fail('duplicate hit model'))
            self.assertEqual(b.accept(event,'t:1')['outcome'],'duplicate-event')
            self.assertEqual(b.accept(dict(event,id='repeat'),'t:2')['outcome'],'quiet-repeated-proof')
            self.assertEqual(b.accept(dict(event,proof='fractions'),'t:1')['outcome'],'id-conflict'); b.db.close()

    def test_source_allowlist(self):
        self.assertTrue(source_url('https://super-jar.com/ko'))
        for url in ('http://super-jar.com/','https://super-jar.com.evil.example/','https://a@super-jar.com/','https://super-jar.com/?x=1'):
            self.assertFalse(source_url(url))

    def test_html_escapes_event_data(self):
        page=html_report([{'event':'<script>','input':'a:1','outcome':'quiet'}]);self.assertNotIn('<script>',page);self.assertIn('&lt;script&gt;',page)

if __name__=='__main__':unittest.main()
