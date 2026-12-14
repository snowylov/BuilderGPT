"""Exercise the offline task in isolated temporary workspaces."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from compact import monitor


class MonitorTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / 'trial-checkpoints' / monitor.VERSION
        self.home.mkdir(parents=True)
        self.status = self.home / 'last-check.json'
        self.scores = self.home / 'compact-scores.json'

    def check(self):
        result = monitor.check_once(self.root)
        self.assertEqual(result, json.loads(self.status.read_text()))
        self.assertEqual(self.status.stat().st_mode & 0o077, 0)
        return result

    def test_waiting_and_skip(self):
        first = self.check()
        self.assertTrue(first['changed'])
        self.assertEqual(first['state'], 'waiting')
        self.assertFalse(first['joint_pass'])
        self.assertEqual(first['stage2_status'], 'locked')
        with patch.object(monitor, 'verify', side_effect=AssertionError('Unnecessary recheck')):
            self.assertFalse(self.check()['changed'])

    def test_wrong_version_or_corrupt_files(self):
        self.scores.write_text('[{"version": "other","text": "private contents"}]')
        self.assertEqual(self.check()['state'], 'invalid')
        self.assertNotIn('private contents',self.status.read_text())
        self.scores.write_text('{')
        self.assertFalse(self.check()['joint_pass'])
        self.status.write_text('[')
        self.assertEqual(self.check()['state'], 'invalid')

    def test_stale_success_cannot_pass(self):
        saved = dict(self.check(), joint_pass=True, stage1_pass=True, state='review_pass')
        self.status.write_text(json.dumps(saved))
        self.assertFalse(self.check()['joint_pass'])

    def test_conflicts(self):
        self.scores.write_text('[]')
        (self.root / 'protocol.json').write_text('{}')  # unrelated file ignored
        self.assertEqual(set(monitor.snapshot(self.root)), {'development_data'})
        (self.home.parent / 'holdout.jsonl').write_text('{}')
        with self.assertRaises(ValueError):
            monitor.snapshot(self.root)
        self.assertEqual(self.check()['state'], 'invalid')

    def test_disallow_two_exports(self):
        self.scores.write_text('[]')
        (self.home / 'first-attempts.jsonl').write_text('{}')
        self.assertEqual(self.check()['state'], 'invalid')

    def test_changed_scores_trigger_real_analysis(self):
        self.check()
        from compact.deck import TASKS
        task = TASKS[0]
        rows = [dict(task_id=task['id'], version=monitor.VERSION, variant=variant, seconds=i+1,
                     correct=False, format_mismatch=False, input=task['counts'][i], output=4)
                for i,variant in enumerate(('baseline','compact'))]
        self.scores.write_text(json.dumps(rows))
        result = self.check()
        self.assertTrue(result['changed'])
        self.assertEqual(result['development_pairs'],1)
        self.assertEqual(result['stage2_status'],'locked')
        self.assertFalse(result['joint_pass'])
        (self.home / 'audit.csv').write_text('mismatched')
        self.assertEqual(self.check()['state'], 'invalid')
