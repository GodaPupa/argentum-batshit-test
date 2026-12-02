"""Draft source-integrity controls; this is not dispatch authority or qualification."""
from pathlib import Path
import hashlib
import json
import re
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
INVENTORY = NAMESPACE + '/SPELL_FACE_SUCCESSOR_01/PROSPECTIVE_ORDINARY_INVENTORY_DRAFT_02.json'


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


def validate_inventory(manifest, test_bytes, audit_bytes, historical_audit):
    text = test_bytes.decode('utf-8')
    names = re.findall(r'^\s*test\("([^\"]+)"\)', text, re.M)
    require(len(names) == len(set(names)) == 17, 'exact distinct new test names')
    prefix = 'mtg-sets/2023/tests\tcom.wingedsheep.engine.scenarios.AdventureSpellFaceCostRegressionTest\t'
    require(manifest['state'] == 'DRAFT_NOT_FROZEN' and manifest['identities'] == [prefix + n for n in names],
            'exact prospective test identities')
    require(manifest['baseline_total'] == 19429 and manifest['baseline_historical_skips'] == 43 and
            manifest['additive_total'] == 17 and manifest['successor_total'] == 19446 and
            manifest['added_skips'] == 0 and manifest['test_sha256'] == hashlib.sha256(test_bytes).hexdigest(),
            'prospective inventory and test bytes')
    start = b'    # Successor: retain all baseline identities and add only the seventeen frozen regressions.\n'
    end = b"    require(sum(ordinary.values())==19446 and sum(baseline['ordinary']['skips'].values())==43,'spell-face ordinary inventory count drift')\n"
    require(audit_bytes.count(start) == audit_bytes.count(end) == 1, 'one bounded audit addition')
    before, tail = audit_bytes.split(start)
    addition, after = tail.split(end)
    require(before + after == historical_audit, 'all historical audit bytes preserved')
    rows = ["    spell_face_names=("] + ['        ' + repr(n) + ',' for n in names] + [
        '    )',
        "    spell_face_rows=Counter({'mtg-sets/2023/tests\\tcom.wingedsheep.engine.scenarios.AdventureSpellFaceCostRegressionTest\\t'+name:1 for name in spell_face_names})",
        "    require(len(spell_face_names)==len(spell_face_rows)==17 and not (set(spell_face_rows)&set(ordinary)),'spell-face exact additive ordinary identities')",
        '    ordinary.update(spell_face_rows)',
    ]
    require(addition.decode('utf-8') == '\n'.join(rows) + '\n', 'exact audit identities and checks')


def validate_source(source):
    git('merge-base', '--is-ancestor', BASE, source)
    require(raw(source, AUTHORITY) == raw(BASE, AUTHORITY), 'original successor grant')
    delta = set(git('diff', '--name-only', BASE, source).decode().splitlines())
    outside = {p for p in delta if not p.startswith(NAMESPACE + '/')}
    require(outside == DRAFT_CHANGED | ADDED | {PINS}, 'only authorized draft paths')
    old = json.loads(raw(PREDECESSOR, PINS))
    new = json.loads(raw(source, PINS))
    validate_pins(old, new, lambda path: raw(source, path))
    validate_inventory(json.loads(raw(source, INVENTORY)), raw(source, TEST), raw(source, AUDIT),
                       raw(PREDECESSOR, AUDIT))
    return old, new


if __name__ == '__main__':
    require(len(sys.argv) == 2, 'usage: verify_source_draft.py SOURCE_COMMIT')
    validate_source(sys.argv[1])
    print(json.dumps({'state': 'DRAFT_SOURCE_BINDINGS_PASS_NOT_DISPATCHABLE',
                      'source': sys.argv[1], 'bindings': 381, 'formal_qualification_started': 0}))
