"""Synthetic negative controls for the additive ordinary-inventory adapter."""
from collections import Counter
from pathlib import Path
import tempfile
import unittest
import audit_v3


class FakeAuditor:
    def __init__(self, ordinary, skips):
        self.ordinary = ordinary
        self.skips = skips
        self.calls = []
        self.duplicate = False
        self.bad_result = False
        self.fail_before_ordinary = False

    def check_rows(self, directory, expected, skips=None, negative=None):
        self.calls.append((Path(directory).name, Counter(expected), Counter(skips or {}), negative))
        if Path(directory).name != 'ordinary':
            return {'rows': 67, 'skips': 0, 'failures': 0}
        return {'rows': 19446 if self.bad_result else sum(Counter(expected).values()),
                'skips': sum(Counter(skips or {}).values()), 'failures': 0}

    def audit_all(self, evidence):
        if self.fail_before_ordinary:
            raise ValueError('historical auditor failure')
        normal = self.check_rows(Path(evidence) / 'normal', {'normal': 1})
        ordinary = self.check_rows(Path(evidence) / 'ordinary', self.ordinary, self.skips)
        if self.duplicate:
            self.check_rows(Path(evidence) / 'ordinary', self.ordinary, self.skips)
        return {'normal': normal, 'ordinary': ordinary}


class AdditiveAuditTests(unittest.TestCase):
    def setUp(self):
        self.old = Counter({f'old-{i:05d}': 1 for i in range(19446)})
        self.skips = Counter({f'old-{i:05d}': 1 for i in range(43)})
        extended = self.old.copy()
        extended[audit_v3.NEW_IDENTITY] = 1
        self.inventory = dict(schema='manual-transmission/post-failure-inventory/v1',
                              baseline_ordinary=19429, prior_additions=17,
                              prior_ordinary=19446, new_additions=1, ordinary_total=19447,
                              ordinary_pass_required=19404, historical_skips=43,
                              new_identity=audit_v3.NEW_IDENTITY,
                              source_auditor_sha256=audit_v3.FROZEN_AUDITOR_SHA256,
                              prior_ordinary_multiset_sha256=audit_v3.counter_sha256(self.old),
                              ordinary_multiset_sha256=audit_v3.counter_sha256(extended),
                              historical_skip_multiset_sha256=audit_v3.counter_sha256(self.skips))
        self.base = FakeAuditor(self.old, self.skips)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def run_audit(self):
        return audit_v3.audit_with_base(self.base, self.tmp.name, self.inventory)

    def test_only_one_identity_is_added_and_other_gate_is_unchanged(self):
        old_method = self.base.check_rows
        result = self.run_audit()
        self.assertEqual(result['ordinary'], {'rows': 19447, 'skips': 43, 'failures': 0})
        self.assertEqual(self.base.check_rows, old_method)
        self.assertEqual(self.base.calls[0][1], Counter({'normal': 1}))
        observed = self.base.calls[1][1]
        self.assertEqual(observed - self.old, Counter({audit_v3.NEW_IDENTITY: 1}))
        self.assertFalse(self.old - observed)
        self.assertEqual(self.base.calls[1][2], self.skips)

    def test_rejects_drift_in_historical_identity_with_same_count(self):
        self.base.ordinary = self.old.copy()
        del self.base.ordinary['old-00000']
        self.base.ordinary['unexpected'] = 1
        with self.assertRaises(ValueError): self.run_audit()

    def test_rejects_skip_identity_drift_with_same_count(self):
        self.base.skips = self.skips.copy()
        del self.base.skips['old-00000']
        self.base.skips['old-00043'] = 1
        with self.assertRaises(ValueError): self.run_audit()

    def test_rejects_new_identity_already_in_baseline(self):
        self.base.ordinary = self.old.copy()
        del self.base.ordinary['old-00000']
        self.base.ordinary[audit_v3.NEW_IDENTITY] = 1
        with self.assertRaises(ValueError): self.run_audit()

    def test_rejects_wrong_ordinary_result(self):
        self.base.bad_result = True
        with self.assertRaises(ValueError): self.run_audit()

    def test_rejects_duplicate_ordinary_audit(self):
        self.base.duplicate = True
        with self.assertRaises(ValueError): self.run_audit()

    def test_propagates_historical_failure_and_restores_checker(self):
        self.base.fail_before_ordinary = True
        old_method = self.base.check_rows
        with self.assertRaisesRegex(ValueError, 'historical auditor failure'): self.run_audit()
        self.assertEqual(self.base.check_rows, old_method)


if __name__ == '__main__':
    unittest.main()
