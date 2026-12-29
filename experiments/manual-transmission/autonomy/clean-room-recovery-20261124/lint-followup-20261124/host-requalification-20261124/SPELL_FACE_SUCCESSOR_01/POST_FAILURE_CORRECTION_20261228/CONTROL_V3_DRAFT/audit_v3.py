"""Preserve the frozen auditor and admit exactly one new ordinary identity."""

from collections import Counter
from pathlib import Path
import hashlib
import json
import types

FROZEN_AUDITOR_SHA256 = 'f48978c55cab18803d291422e48c8cc52e69c5bc8341cf5d3cba3021880ce8da'
RECORD = 'experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114'
NEW_IDENTITY = ('mtg-sets/2026/tests\tcom.wingedsheep.engine.scenarios.'
                'InsideInformationScenarioTest\ta free cast still displays and pays a mana tax as well as life')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def counter_sha256(counter):
    canonical = json.dumps(dict(sorted(Counter(counter).items())), ensure_ascii=False,
                           separators=(',', ':')).encode()
    return hashlib.sha256(canonical).hexdigest()


def load_frozen_auditor(path):
    path = Path(path)
    code = path.read_bytes()
    require(hashlib.sha256(code).hexdigest() == FROZEN_AUDITOR_SHA256,
            'frozen historical auditor bytes changed')
    module = types.ModuleType('_manual_post_failure_frozen_auditor')
    module.__file__ = str(path)
    exec(compile(code, str(path), 'exec'), module.__dict__)
    return module


def audit_with_base(base, evidence, inventory):
    """Delegate every gate to the historical auditor, extending only ordinary rows."""
    require(inventory['schema'] == 'manual-transmission/post-failure-inventory/v1', 'inventory schema')
    required = dict(baseline_ordinary=19429, prior_additions=17, prior_ordinary=19446,
                    new_additions=1, ordinary_total=19447, ordinary_pass_required=19404,
                    historical_skips=43, new_identity=NEW_IDENTITY,
                    source_auditor_sha256=FROZEN_AUDITOR_SHA256)
    require(all(inventory.get(k) == v and type(inventory.get(k)) is type(v)
                for k, v in required.items()), 'exact additive inventory contract')
    original_check = base.check_rows
    ordinary_dir = (Path(evidence) / 'ordinary').resolve()
    ordinary_calls = 0

    def check_rows(directory, expected, skips=None, negative=None):
        nonlocal ordinary_calls
        if Path(directory).resolve() != ordinary_dir:
            return original_check(directory, expected, skips, negative)
        ordinary_calls += 1
        require(ordinary_calls == 1 and negative is None, 'one positive ordinary audit')
        old = Counter(expected)
        old_skips = Counter(skips or {})
        require(sum(old.values()) == 19446 and sum(old_skips.values()) == 43,
                'historical ordinary and skip counts')
        require(NEW_IDENTITY not in old and NEW_IDENTITY not in old_skips,
                'new identity must be genuinely additive and unskipped')
        require(counter_sha256(old) == inventory['prior_ordinary_multiset_sha256'] and
                counter_sha256(old_skips) == inventory['historical_skip_multiset_sha256'],
                'historical ordinary and skip identities')
        extended = old.copy()
        extended[NEW_IDENTITY] = 1
        require(counter_sha256(extended) == inventory['ordinary_multiset_sha256'],
                'exact new ordinary identities')
        result = original_check(directory, extended, old_skips, negative)
        require(result == {'rows': 19447, 'skips': 43, 'failures': 0},
                'new ordinary result must pass with exactly 43 historical skips')
        return result

    base.check_rows = check_rows
    try:
        result = base.audit_all(evidence)
    finally:
        base.check_rows = original_check
    require(ordinary_calls == 1 and result['ordinary'] ==
            {'rows': 19447, 'skips': 43, 'failures': 0}, 'complete ordinary audit')
    return result


def audit_all(evidence, *, auditor_path=None, inventory_path=None):
    if auditor_path is None:
        root = next(p for p in Path(__file__).resolve().parents if (p / '.git').exists())
        auditor_path = root / RECORD / 'audit_reports.py'
    if inventory_path is None:
        inventory_path = Path(__file__).resolve().parent / 'INVENTORY_V3.json'
    inventory = json.loads(Path(inventory_path).read_text())
    return audit_with_base(load_frozen_auditor(auditor_path), evidence, inventory)
