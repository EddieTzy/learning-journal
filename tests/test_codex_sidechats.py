"""Synthetic database tests; never read the developer's conversations."""
import importlib.util
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/sync_codex_sidechats.py'
spec = importlib.util.spec_from_file_location('collector', SCRIPT)
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.app = self.root / 'app'
        self.app.mkdir()
        with sqlite3.connect(self.app / 'state_5.sqlite') as db:
            db.executescript('''
                CREATE TABLE threads(id TEXT PRIMARY KEY,title TEXT,
                  attached_thread_parent_id TEXT,created_at INTEGER,archived INTEGER DEFAULT 0);
                INSERT INTO threads VALUES('main','Course',NULL,1,0);
                INSERT INTO threads VALUES('qa','Question','main',2,0);
                INSERT INTO threads VALUES('admin','Publishing','main',3,0);
                INSERT INTO threads VALUES('unknown','New chat','main',4,0);
                INSERT INTO threads VALUES('unrelated','Other course',NULL,5,0);
            ''')
        with sqlite3.connect(self.app / 'thread_history_1.sqlite') as db:
            db.executescript('''
                CREATE TABLE thread_turns(thread_id TEXT,turn_id TEXT,status TEXT);
                CREATE TABLE thread_items(thread_id TEXT,turn_id TEXT,item_id TEXT,
                  item_json TEXT,created_at_ms INTEGER,rollout_ordinal INTEGER,
                  item_type TEXT);
                INSERT INTO thread_turns VALUES('qa','turn1','completed');
                INSERT INTO thread_turns VALUES('qa','turn2','inProgress');
                INSERT INTO thread_turns VALUES('admin','turn1','completed');
            ''')
        self.add('qa', 'q1', 'userMessage', 'What is a vector?', 1)
        self.add('qa', 'a1', 'agentMessage', 'A vector has components.', 2)
        self.add('admin', 'secret', 'userMessage', 'Excluded content', 3)
        self.config = self.root / 'sync.json'
        self.config.write_text(json.dumps(dict(parent_thread_id='main', output_dir='inbox',
            sources={'qa': {'purpose': 'concept-qa'},
                     'admin': {'purpose': 'exclude', 'reason': 'administrative'}})))

    def add(self, tid, mid, kind, text, ordinal, turn='turn1', phase='final_answer'):
        item = (dict(type=kind, content=[dict(type='text', text=text)]) if kind == 'userMessage'
                else dict(type=kind, text=text, phase=phase))
        with sqlite3.connect(self.app / 'thread_history_1.sqlite') as db:
            db.execute('INSERT INTO thread_items VALUES(?,?,?,?,?,?,?)',
                       (tid, turn, mid, json.dumps(item), ordinal, ordinal, kind))

    def run_sync(self):
        return collector.sync(self.app, self.config)

    def test_scope_and_exclusion(self):
        result = self.run_sync()
        self.assertEqual([x['id'] for x in result['collected']], ['qa'])
        self.assertEqual([x['id'] for x in result['pending']], ['unknown'])
        self.assertFalse((self.root/'inbox/admin.json').exists())
        self.assertNotIn('Excluded content', ''.join(p.read_text() for p in
                         (self.root/'inbox').iterdir()))

    def test_idempotent_files_and_state(self):
        self.assertEqual(self.run_sync()['new_messages'], 2)
        before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns)
                  for p in (self.root/'inbox').iterdir()}
        result = self.run_sync()
        self.assertEqual(result['new_messages'], 0)
        self.assertEqual(result['changed_sources'], 0)
        after = {p.name: (p.read_bytes(), p.stat().st_mtime_ns)
                 for p in (self.root/'inbox').iterdir()}
        self.assertEqual(before, after)

    def test_late_message_in_existing_turn(self):
        self.run_sync()
        self.add('qa', 'q2', 'userMessage', 'What about dimensions?', 4)
        result = self.run_sync()
        self.assertEqual(result['new_messages'], 1)
        data = json.loads((self.root/'inbox/qa.json').read_text())
        self.assertEqual(len(data['messages']), 3)

    def test_edited_message_has_single_identity(self):
        self.run_sync()
        state_path = self.root/'inbox/collection-state.json'
        state = json.loads(state_path.read_text())
        state['sources']['qa']['merged_message_ids'] = ['q1','a1']
        state_path.write_text(json.dumps(state))
        with sqlite3.connect(self.app/'thread_history_1.sqlite') as db:
            db.execute('UPDATE thread_items SET item_json=? WHERE item_id=?',
                       (json.dumps(dict(type='agentMessage',phase='final_answer',
                                        text='A corrected explanation.')), 'a1'))
        result = self.run_sync()
        self.assertEqual(result['new_messages'], 0)
        self.assertEqual(result['updated_messages'], 1)
        data = json.loads((self.root/'inbox/qa.json').read_text())
        self.assertEqual(sum(m['message_id']=='a1' for m in data['messages']), 1)
        state = json.loads(state_path.read_text())
        self.assertEqual(state['sources']['qa']['merged_message_ids'], ['q1'])

    def test_only_submitted_user_and_completed_final_answers(self):
        self.add('qa', 'comment', 'agentMessage', 'Planning', 4, phase='commentary')
        self.add('qa', 'partial', 'agentMessage', 'Not finished', 5, turn='turn2')
        self.add('qa', 'q2', 'userMessage', 'Submitted new question', 6, turn='turn2')
        self.run_sync()
        data = json.loads((self.root/'inbox/qa.json').read_text())
        self.assertEqual([m['message_id'] for m in data['messages']], ['q1','a1','q2'])

    def test_app_databases_unchanged(self):
        before = {p.name: p.read_bytes() for p in self.app.iterdir()}
        self.run_sync()
        self.assertEqual(before, {p.name:p.read_bytes() for p in self.app.iterdir()})

    def test_history_shrink_preserves_archive(self):
        self.run_sync()
        before = (self.root/'inbox/qa.json').read_bytes()
        with sqlite3.connect(self.app/'thread_history_1.sqlite') as db:
            db.execute("DELETE FROM thread_items WHERE item_id='a1'")
        with self.assertRaisesRegex(ValueError, 'History shrank'):
            self.run_sync()
        self.assertEqual(before, (self.root/'inbox/qa.json').read_bytes())

    def test_nested_sidechat_discovery(self):
        with sqlite3.connect(self.app/'state_5.sqlite') as db:
            db.execute("INSERT INTO threads VALUES('nested','Follow-up','qa',6,0)")
        found = {s['id'] for s in collector.discover(self.app, 'main')}
        self.assertIn('nested', found)
        self.assertNotIn('unrelated', found)

    def test_new_sidechat_is_pending_without_copying_content(self):
        self.run_sync()
        with sqlite3.connect(self.app/'state_5.sqlite') as db:
            db.execute("INSERT INTO threads VALUES('new','A new concept','main',7,0)")
        self.add('new', 'new-q', 'userMessage', 'New concept question', 10)
        result = self.run_sync()
        self.assertIn('new', [s['id'] for s in result['pending']])
        self.assertFalse((self.root/'inbox/new.json').exists())
        config = json.loads(self.config.read_text())
        config['sources']['new'] = {'purpose':'concept-qa'}
        self.config.write_text(json.dumps(config))
        self.assertEqual(self.run_sync()['new_messages'], 1)

    def test_missing_sidechat_retains_archive_and_merge_state(self):
        self.run_sync()
        before = (self.root/'inbox/qa.json').read_bytes()
        with sqlite3.connect(self.app/'state_5.sqlite') as db:
            db.execute("DELETE FROM threads WHERE id='qa'")
        result = self.run_sync()
        self.assertEqual(result['source_states']['qa']['status'], 'missing-from-local-index')
        self.assertEqual(before,(self.root/'inbox/qa.json').read_bytes())
        state = json.loads((self.root/'inbox/collection-state.json').read_text())
        self.assertEqual(len(state['sources']['qa']['message_hashes']), 2)

    def test_detached_archived_and_restored_are_distinct(self):
        self.run_sync()
        with sqlite3.connect(self.app/'state_5.sqlite') as db:
            db.execute("UPDATE threads SET attached_thread_parent_id=NULL WHERE id='qa'")
        self.assertEqual(self.run_sync()['source_states']['qa']['status'], 'detached')
        with sqlite3.connect(self.app/'state_5.sqlite') as db:
            db.execute("UPDATE threads SET attached_thread_parent_id='main', archived=1 WHERE id='qa'")
        self.assertEqual(self.run_sync()['source_states']['qa']['status'], 'archived')
        with sqlite3.connect(self.app/'state_5.sqlite') as db:
            db.execute("UPDATE threads SET archived=0 WHERE id='qa'")
        result = self.run_sync()
        self.assertEqual(result['source_states']['qa']['status'], 'active')
        self.assertEqual(result['new_messages'], 0)

    def test_rename_keeps_message_identity(self):
        self.run_sync()
        with sqlite3.connect(self.app/'state_5.sqlite') as db:
            db.execute("UPDATE threads SET title='Renamed' WHERE id='qa'")
        result = self.run_sync()
        self.assertEqual(result['new_messages'], 0)
        data = json.loads((self.root/'inbox/qa.json').read_text())
        self.assertEqual(data['source']['title'], 'Renamed')
        self.assertEqual(len(data['messages']), 2)

    def test_optional_primary_and_sidechat_increment_together(self):
        config = json.loads(self.config.read_text())
        config['include_primary'] = True
        self.config.write_text(json.dumps(config))
        self.add('main','main-q','userMessage','Explain a concept',1)
        self.assertEqual(self.run_sync()['new_messages'], 3)
        self.add('main','main-q2','userMessage','A follow-up',8)
        self.add('qa','side-q2','userMessage','A deeper follow-up',9)
        self.assertEqual(self.run_sync()['new_messages'], 2)
        self.assertEqual(self.run_sync()['new_messages'], 0)

    def test_starting_turn_excludes_earlier_text(self):
        self.add('qa','new-q','userMessage','New topic',8,turn='turn2')
        messages = collector.read_messages(self.app,'qa',start_turn='turn2')
        self.assertEqual([m['message_id'] for m in messages], ['new-q'])
        with self.assertRaisesRegex(ValueError,'starting turn'):
            collector.read_messages(self.app,'qa',start_turn='missing')

    def test_optional_receipt_has_counts_without_conversation_text(self):
        config=json.loads(self.config.read_text())
        config['record_runs']=True
        self.config.write_text(json.dumps(config))
        self.run_sync()
        self.run_sync()
        raw=(self.root/'inbox/run-receipts.jsonl').read_text()
        receipts=[json.loads(line) for line in raw.splitlines()]
        self.assertEqual([r['new_messages'] for r in receipts],[2,0])
        self.assertEqual(receipts[0]['unmerged_messages'],2)
        self.assertNotIn('What is a vector',raw)


if __name__ == '__main__':
    unittest.main()
