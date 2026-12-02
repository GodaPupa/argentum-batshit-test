"""Draft source-integrity controls; this is not dispatch authority or qualification."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[7]
RECORD = 'experiments/manual-transmission/research/surge-bushwhacker-consolidated-proposal-20261114'
NAMESPACE = 'experiments/manual-transmission/autonomy/clean-room-recovery-20261124/lint-followup-20261124/host-requalification-20261124'
AUTHORITY = NAMESPACE + '/SPELL_FACE_SUCCESSOR_01/AUTHORIZATION.json'
BASE = '8ba711c0395fedc59be5aff50c6034b3314a665c'
PREDECESSOR = '9ae883029afe28e1969179b00343e2ebafc836e8'
PINS = RECORD + '/CANDIDATE_PINS.json'
AUDIT = RECORD + '/audit_reports.py'
VERIFIER = RECORD + '/verify_dispatch.py'
COST = 'rules-engine/src/main/kotlin/com/wingedsheep/engine/mechanics/mana/CostCalculator.kt'
HANDLER = 'rules-engine/src/main/kotlin/com/wingedsheep/engine/handlers/actions/spell/CastSpellHandler.kt'
FROM_ZONE = 'rules-engine/src/main/kotlin/com/wingedsheep/engine/legalactions/enumerators/CastFromZoneEnumerator.kt'
CONTEXT = 'rules-engine/src/main/kotlin/com/wingedsheep/engine/legalactions/EnumerationContext.kt'
ENUMERATOR = 'rules-engine/src/main/kotlin/com/wingedsheep/engine/legalactions/enumerators/CastSpellEnumerator.kt'
TEST = 'mtg-sets/2023/tests/src/test/kotlin/com/wingedsheep/engine/scenarios/AdventureSpellFaceCostRegressionTest.kt'
ADDED = {CONTEXT, ENUMERATOR, TEST}
DRAFT_CHANGED = {COST, HANDLER, FROM_ZONE, AUDIT}


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def raw(revision, path):
    return git('show', revision + ':' + path)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_pins(old, new, read):
    require({k: v for k, v in old.items() if k != 'bindings'} ==
            {k: v for k, v in new.items() if k not in ('bindings', 'spell_face_successor')},
            'historical pin metadata changed')
    previous, actual = old['bindings'], new['bindings']
    require(len(previous) == 378 and len(actual) == 381, 'binding counts')
    require(set(actual) == set(previous) | ADDED and not (set(previous) & ADDED), 'binding paths')
    require({p for p in previous if previous[p] != actual[p]} == DRAFT_CHANGED, 'changed historical bindings')
    for path in actual:
        data = read(path)
        require(actual[path] == {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)},
                'source binding ' + path)
    meta = new['spell_face_successor']
    require(meta['state'] == 'DRAFT_NOT_FROZEN' and meta['qualification_started'] == 0,
            'draft not executable')
    require(meta['ordinary_baseline'] == 19429 and meta['ordinary_additive'] == 17 and
            meta['ordinary_total'] == 19446 and meta['historical_skips'] == 43,
            'ordinary inventory contract')


def validate_source(source):
    git('merge-base', '--is-ancestor', BASE, source)
    require(raw(source, AUTHORITY) == raw(BASE, AUTHORITY), 'original successor grant')
    delta = set(git('diff', '--name-only', BASE, source).decode().splitlines())
    outside = {p for p in delta if not p.startswith(NAMESPACE + '/')}
    require(outside == DRAFT_CHANGED | ADDED | {PINS}, 'only authorized draft paths')
    old = json.loads(raw(PREDECESSOR, PINS))
    new = json.loads(raw(source, PINS))
    validate_pins(old, new, lambda path: raw(source, path))
    return old, new


if __name__ == '__main__':
    require(len(sys.argv) == 2, 'usage: verify_source_draft.py SOURCE_COMMIT')
    validate_source(sys.argv[1])
    print(json.dumps({'state': 'DRAFT_SOURCE_BINDINGS_PASS_NOT_DISPATCHABLE',
                      'source': sys.argv[1], 'bindings': 381, 'formal_qualification_started': 0}))
