#!/usr/bin/env python3
"""Safe reading, schema validation, caps, and sha256 provenance for --decisions-file."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from review_context import ContextError
import review_decisions


def valid_item(**overrides):
    item = {
        'topic': 'No legacy config compatibility',
        'decision': 'rejected',
        'reason': 'Explicit non-goal; fail-fast avoids compatibility bloat.',
    }
    item.update(overrides)
    return item


def valid_doc(items=None, **overrides):
    doc = {'schema_version': 1, 'decisions': [valid_item()] if items is None else items}
    doc.update(overrides)
    return doc


class LoadDecisionsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='delegate-decisions.')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / 'decisions.json'

    def write_bytes(self, data):
        self.path.write_bytes(data)
        return str(self.path)

    def write_json(self, value):
        return self.write_bytes(json.dumps(value, ensure_ascii=False).encode('utf-8'))

    def assert_error(self, target, expected_code, forbidden=()):
        with self.assertRaises(ContextError) as caught:
            review_decisions.load(target)
        code = str(caught.exception)
        self.assertEqual(code, expected_code)
        for marker in forbidden:
            self.assertNotIn(marker, code)

    def test_valid_dispositions_optional_fields_and_provenance(self):
        payload = valid_doc([
            valid_item(topic='t1', decision='rejected', reason='r1', finding_title='Old suggestion'),
            valid_item(topic='t2', decision='accepted_tradeoff', reason='r2', finding_index=1),
            valid_item(topic='t3', decision='deferred', reason='r3', finding_title='Deferred item', finding_index=100),
        ])
        raw = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        target = self.write_bytes(raw)
        sha256, items = review_decisions.load(target)
        self.assertEqual(sha256, hashlib.sha256(raw).hexdigest())
        self.assertEqual(len(items), 3)
        self.assertEqual(items[0], {
            'topic': 't1', 'decision': 'rejected', 'reason': 'r1', 'finding_title': 'Old suggestion',
        })
        self.assertEqual(items[1], {
            'topic': 't2', 'decision': 'accepted_tradeoff', 'reason': 'r2', 'finding_index': 1,
        })
        self.assertEqual(items[2], {
            'topic': 't3', 'decision': 'deferred', 'reason': 'r3',
            'finding_title': 'Deferred item', 'finding_index': 100,
        })
        src = review_decisions.source(sha256, items)
        self.assertEqual(src, {'sha256': sha256, 'count': 3})
        self.assertEqual(set(src), {'sha256', 'count'})

    def test_empty_decisions_list_is_valid_noop(self):
        raw = json.dumps({'schema_version': 1, 'decisions': []}).encode('utf-8')
        sha256, items = review_decisions.load(self.write_bytes(raw))
        self.assertEqual(items, [])
        self.assertEqual(review_decisions.source(sha256, items), {
            'sha256': hashlib.sha256(raw).hexdigest(),
            'count': 0,
        })

    def test_boundary_limits_pass(self):
        items = [valid_item(topic='t' * 200, reason='r' * 1000, finding_title='f' * 200, finding_index=100)
                 for _ in range(10)]
        target = self.write_json(valid_doc(items))
        _, loaded = review_decisions.load(target)
        self.assertEqual(len(loaded), 10)

        fifty = [valid_item(topic='t-%d' % i, reason='r') for i in range(50)]
        _, loaded_fifty = review_decisions.load(self.write_json(valid_doc(fifty)))
        self.assertEqual(len(loaded_fifty), 50)

        exact_items = [valid_item(topic='t-%d' % i, reason='x' * 950) for i in range(32)]
        exact_items.append(valid_item(topic='t-pad', reason='x'))
        exact_doc = {'schema_version': 1, 'decisions': exact_items}
        base_len = len(json.dumps(exact_doc).encode('utf-8'))
        pad = 32768 - base_len + 1
        self.assertLessEqual(pad, 1000)
        exact_doc['decisions'][-1]['reason'] = 'x' * pad
        raw = json.dumps(exact_doc).encode('utf-8')
        self.assertEqual(len(raw), 32768)
        sha256, loaded_max = review_decisions.load(self.write_bytes(raw))
        self.assertEqual(sha256, hashlib.sha256(raw).hexdigest())
        self.assertEqual(len(loaded_max), 33)

    def test_unreadable_inputs_fail_with_fixed_code_without_leaking(self):
        secret_name = str(self.root / 'SECRET_PATH.json')
        self.assert_error(secret_name, 'decisions_file_unreadable', forbidden=('SECRET_PATH', str(self.root)))

        real = self.root / 'real.json'
        real.write_text(json.dumps(valid_doc()), encoding='utf-8')
        link = self.root / 'link.json'
        os.symlink(real, link)
        self.assert_error(str(link), 'decisions_file_unreadable', forbidden=('link.json', 'real.json'))

        directory = self.root / 'subdir'
        directory.mkdir()
        self.assert_error(str(directory), 'decisions_file_unreadable', forbidden=('subdir',))

        self.assert_error(self.write_bytes(b' ' * 32769), 'decisions_file_unreadable')
        self.assert_error(self.write_bytes(b'{"schema_version":1,"decisions":[]}\x00'), 'decisions_file_unreadable')
        self.assert_error(self.write_bytes(b'\xff\xfe{"schema_version":1}'), 'decisions_file_unreadable')
        self.assert_error(self.write_bytes(b'{bad json'), 'decisions_file_unreadable', forbidden=('bad json',))
        self.assert_error(self.write_bytes(b'{"schema_version":1,"schema_version":1,"decisions":[]}'),
                          'decisions_file_unreadable')
        for non_obj in (b'[]', b'"SECRET_STR"', b'123', b'null'):
            self.assert_error(self.write_bytes(non_obj), 'decisions_file_unreadable', forbidden=('SECRET_STR',))

    def test_invalid_schema_and_limits_fail_with_fixed_code_without_leaking(self):
        invalid_docs = [
            {},
            {'schema_version': 1},
            {'decisions': []},
            {'schema_version': 1, 'decisions': [], 'extra': 'SECRET_VAL'},
            {'schema_version': 2, 'decisions': []},
            {'schema_version': '1', 'decisions': []},
            {'schema_version': True, 'decisions': []},
            {'schema_version': 1, 'decisions': 'not-a-list'},
            {'schema_version': 1, 'decisions': [valid_item(topic='t-%d' % i) for i in range(51)]},
            {'schema_version': 1, 'decisions': ['not-a-dict']},
            {'schema_version': 1, 'decisions': [{'topic': 't', 'decision': 'rejected'}]},
            {'schema_version': 1, 'decisions': [valid_item(extra='SECRET_KEY')]},
            {'schema_version': 1, 'decisions': [valid_item(topic='')]},
            {'schema_version': 1, 'decisions': [valid_item(topic='   \t\n')]},
            {'schema_version': 1, 'decisions': [valid_item(topic=123)]},
            {'schema_version': 1, 'decisions': [valid_item(topic='t' * 201)]},
            {'schema_version': 1, 'decisions': [valid_item(reason='')]},
            {'schema_version': 1, 'decisions': [valid_item(reason='   ')]},
            {'schema_version': 1, 'decisions': [valid_item(reason=None)]},
            {'schema_version': 1, 'decisions': [valid_item(reason='r' * 1001)]},
            {'schema_version': 1, 'decisions': [valid_item(decision='approved')]},
            {'schema_version': 1, 'decisions': [valid_item(decision='REJECTED')]},
            {'schema_version': 1, 'decisions': [valid_item(decision=1)]},
            {'schema_version': 1, 'decisions': [valid_item(finding_title='')]},
            {'schema_version': 1, 'decisions': [valid_item(finding_title='  ')]},
            {'schema_version': 1, 'decisions': [valid_item(finding_title=1)]},
            {'schema_version': 1, 'decisions': [valid_item(finding_title='f' * 201)]},
            {'schema_version': 1, 'decisions': [valid_item(finding_index=0)]},
            {'schema_version': 1, 'decisions': [valid_item(finding_index=101)]},
            {'schema_version': 1, 'decisions': [valid_item(finding_index=-1)]},
            {'schema_version': 1, 'decisions': [valid_item(finding_index='1')]},
            {'schema_version': 1, 'decisions': [valid_item(finding_index=True)]},
            {'schema_version': 1, 'decisions': [valid_item(finding_index=False)]},
        ]
        for doc in invalid_docs:
            with self.subTest(doc=doc):
                self.assert_error(self.write_json(doc), 'decisions_file_invalid',
                                  forbidden=('SECRET_VAL', 'SECRET_KEY', str(self.path)))


if __name__ == '__main__':
    unittest.main()
